"""Approve a property agent's account once its onboarding is complete.

Only TrustKeyper's own approval, which used to be given by hand. It does not
touch Razorpay: paid visits still wait for Razorpay's check of the bank.
An account the team rejected or paused is never approved here.
"""

import re

from backend.domain.accounts.account_closure import AccountClosureError
from backend.domain.admin.holds import money_paused

PAPERS = ("aadhaar-front", "aadhaar-back", "selfie")


class ApprovalError(AccountClosureError):
    """Shares the account endpoints' error shape."""


def record(value):
    return value if isinstance(value, dict) else {}


def require(condition, message, code="failed-precondition"):
    if not condition:
        raise ApprovalError(code, message)


def has_bank(broker):
    """A bank the agent confirmed as their own in the onboarding."""
    methods = record(record(record(broker).get("account")).get("payout")).get("methods")
    return any(
        row.get("type") == "bank" and row.get("consentAt")
        and re.fullmatch(r"[0-9]{5,20}", str(row.get("accountNumber") or ""))
        and re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", str(row.get("ifsc") or ""))
        for row in map(record, methods if isinstance(methods, list) else []))


class OnboardingApproval:
    def __init__(self, auth, store, photo_saved, *, now):
        self.auth, self.store, self.photo_saved, self.now = record(auth), store, photo_saved, now

    def __getitem__(self, action):
        return {"approve": self.approve}[action]

    def _open(self, profile):
        """True when it still waits for approval, False when it has it."""
        roles = profile.get("roles")
        require(isinstance(roles, list) and "broker" in roles,
                "This login is not set up as a property agent.", "permission-denied")
        status = profile.get("approvalStatus") or "pending"
        require(status in ("pending", "approved") and not profile.get("paused")
                and not profile.get("accountClosure"),
                "TrustKeyper needs to check this account. Call us.", "permission-denied")
        return status == "pending"

    async def approve(self, data=None):
        uid = self.auth.get("uid")
        require(isinstance(uid, str) and re.fullmatch(r"[\w-]{1,128}", uid, re.ASCII),
                "Log in again.", "unauthenticated")
        if not self._open(record(await self.store.read("users/" + uid))):
            return {"state": "approved"}
        for paper in PAPERS:
            require(await self.photo_saved(f"users/{uid}/documents/onboarding/{paper}"),
                    "Add your Aadhaar and your photo first.")

        async def save(tx):
            # Read again here: the team may have rejected or paused it meanwhile.
            profile = record(await tx.get("users/" + uid))
            if not self._open(profile):
                return
            require(has_bank(await tx.get("tk2Brokers/" + uid)), "Add your bank account first.")
            require(not await money_paused(tx, uid), "TrustKeyper needs to check this account. Call us.",
                    "permission-denied")
            stamp = self.store.timestamp()
            tx.update("users/" + uid, {
                "approvalStatus": "approved", "approvedBy": "onboarding",
                "approvedAt": stamp, "updatedAt": stamp})
            tx.set(f"adminAuditLogs/onboarding_approval_{uid}_{self.now()}", {
                "action": "broker.approvedAfterOnboarding", "targetPath": "users/" + uid,
                "actorUid": uid, "brokerUid": uid, "adminName": "Automatic",
                "atMs": self.now(), "createdAt": stamp})

        await self.store.transaction(save)
        return {"state": "approved"}
