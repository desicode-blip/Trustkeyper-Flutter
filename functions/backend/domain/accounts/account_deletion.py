"""Permanent deletion of a broker account.

Order matters. The claim pauses the account and re-checks every blocker in one
transaction, homes go offline first, and the login is deleted last, so a
deletion that stops half-way can be finished by the same person or an admin.

Kept: visits, payments, deals, agreements, tenancies and audit logs, because the
other people in them need them. Everything else about the broker is removed.

Accounts with an owner or admin role are not deleted here. They keep the older
closure, which pauses the login and can be undone for seven days.
"""

import hashlib
import json
import re

from backend.domain.accounts.account_closure import AccountClosureError, createAccountClosureService
from backend.domain.admin.holds import money_paused
from backend.shared.compat import resolve

REASONS = ("", "stopped", "difficult", "another_app", "other")
PRIVATE_KINDS = ("tenants", "managed", "tasks")
UPLOADS = ("tk2Uploads", "tk2/people", "repairUploads", "inspectionUploads", "agreementImportUploads")

BOOKED = "Complete or cancel booked visits before deleting your account."
UNPAID = ("A visit payment, refund or payout is not finished yet. Wait for it to finish, "
          "or ask TrustKeyper for help.")
CHECKOUT = "Someone is paying for a visit right now. Try again after it finishes."
DEALING = ("A tenant is still moving in through you. Finish or end that deal first, "
           "or ask TrustKeyper to take it over.")
HELD = "TrustKeyper has paused money for this account. Ask TrustKeyper before deleting it."


def record(value):
    return value if isinstance(value, dict) else {}


def require(condition, message, code="failed-precondition"):
    if not condition:
        raise AccountClosureError(code, message)


def safe(value):
    """A document id that can never widen a path or a storage prefix."""
    return isinstance(value, str) and re.fullmatch(r"[\w-]{1,200}", value, re.ASCII) is not None


def deletable(profile):
    roles = record(profile).get("roles")
    return isinstance(roles, list) and "broker" in roles and set(roles) <= {"broker", "tenant"}


def money_open(payment, visit, now):
    """The blocker for one visit payment, or None when nobody is owed anything."""
    if payment.get("mode") != "live" or not payment.get("amountPaise"):
        return None
    state = payment.get("state")
    if state in ("abandoned", "free"):
        return None
    if state != "captured":
        # A slot that has passed cannot be paid for any more.
        at = payment.get("at")
        return CHECKOUT if type(at) is not int or at > now else None
    entitled = visit.get("brokerEntitlementPaise")
    settlement = visit.get("settlementStatus")
    paid_out = settlement == "settled" or (entitled == 0 and settlement != "fee_pending")
    refunded = visit.get("refundStatus") in ("processed", "not_required")
    closed = visit.get("status") not in (None, "booked") and visit.get("brokerAbsence") != "reported"
    return None if paid_out and refunded and closed else UNPAID


def deal_open(deal):
    """Until the rent is paid, the keys are over and the society steps are done."""
    sides = {part: record(deal.get(part)) for part in "bto"}
    if sides["b"].get("ended"):
        return False
    society = record(sides["b"].get("soc"))
    steps = society.get("steps") if isinstance(society.get("steps"), list) else []

    def ticked(index, step):
        side = str(record(step).get("who") or "b")[0]
        return record(sides.get(side, {}).get("soc")).get(str(index)) is True
    settled = society.get("none") is True or (steps and all(ticked(*row) for row in enumerate(steps)))
    return not (sides["t"].get("paid") is True and sides["t"].get("keysOk") is True and settled)


def upcoming(visit, now):
    at = visit.get("at")
    return visit.get("status") == "booked" and (type(at) is not int or at > now - 86400000)


class AccountDeletion:
    """Same five actions as the closure service it stands in front of."""

    def __init__(self, auth, store, identity, files, *, now):
        self.auth = record(auth)
        self.store, self.identity, self.files, self.now = store, identity, files, now

    def __getitem__(self, action):
        return {"read": self.read, "close": self.close, "list": self._older("list"),
                "finish": self.finish, "restore": self._older("restore")}[action]

    def _older(self, action, store=None):
        return createAccountClosureService({
            "auth": self.auth or None, "store": store or self.store,
            "identity": self.identity, "now": lambda *_: self.now()})[action]

    async def _checks(self, tx):
        """Everything that must be clear, read inside the caller's transaction."""
        uid = self.auth["uid"]

        async def same(handler, *_):
            return await resolve(handler(tx))

        # The older service still owns sign-in age, agreements, rent and payouts.
        result = dict(await resolve(self._older("read", {"transaction": same})()))
        result["blockers"] = list(result["blockers"])
        result["permanent"] = True
        if result["status"] == "closing":
            return {**result, "canClose": True, "blockers": [], "requiresLogin": False}
        found, now = [], self.now()
        for field in ("brokerUid", "customerUid"):
            visits = dict(await tx.rows("tk2Visits", field, uid))
            payments = await tx.rows("tk2VisitPayments", field, uid)
            if any(upcoming(visit, now) for visit in visits.values()):
                found.append(BOOKED)
            found += [money_open(payment, record(visits.get(key)), now) for key, payment in payments]
        for field in ("brokerUid", "tenantUid"):
            if any(deal_open(deal) for _, deal in await tx.rows("tk2Deals", field, uid)):
                found.append(DEALING)
        if await money_paused(tx, uid):
            found.append(HELD)
        result["blockers"] += [text for text in dict.fromkeys(found) if text]
        result["canClose"] = not result["blockers"]
        return result

    async def _mine(self):
        uid = self.auth.get("uid")
        require(uid, "Log in again.", "unauthenticated")
        require(safe(uid), "This account is unavailable.", "permission-denied")
        profile = record(await self.store.read("users/" + uid))
        closure = record(profile.get("accountClosure"))
        # One that was closed the older way stays restorable; never delete it by surprise.
        older = closure.get("status") in ("closing", "closed", "restoring") and closure.get("permanent") is not True
        return uid, deletable(profile) and not older

    async def read(self, data=None):
        _, permanent = await self._mine()
        if not permanent:
            return await resolve(self._older("read")())
        return await self.store.transaction(self._checks)

    async def close(self, data):
        uid, permanent = await self._mine()
        if not permanent:
            return await resolve(self._older("close")(data))
        data = record(data)
        note = data.get("note") or ""
        require(data.get("confirmed") is True and safe(data.get("operationId")),
                "Confirm the final account closure step.", "invalid-argument")
        require((data.get("reason") or "") in REASONS and isinstance(note, str) and len(note.strip()) <= 500,
                "Choose an optional reason and keep the note within 500 characters.", "invalid-argument")
        operation = hashlib.sha256(json.dumps([uid, data["operationId"]]).encode()).hexdigest()

        async def claim(tx):
            checks = await self._checks(tx)
            require(checks["canClose"], "\n".join(checks["blockers"]))
            require(not checks["requiresLogin"],
                    "For safety, confirm it is you with a new code before deleting your account.", "unauthenticated")
            profile = record(await tx.get("users/" + uid))
            current = record(profile.get("accountClosure"))
            require(deletable(profile), "This account changed. Open it again.", "aborted")
            if current.get("status") == "closing":
                return
            now = self.now()
            closure = {"status": "closing", "permanent": True, "operation": operation,
                       "requestedAtMs": now, "reason": data.get("reason") or "", "note": note.strip()}
            # Bookings read this profile in their own transaction, so no new
            # visit or payment can start once the account is paused.
            tx.update("users/" + uid, {"paused": True, "accountClosure": closure, "updatedAtMs": now})
            tx.set("accountClosures/" + uid, {
                "uid": uid, "displayName": profile.get("displayName") or "", **closure})
            tx.set("adminAuditLogs/account_closure_" + operation, {
                "action": "account_deletion_started", "actorUid": uid, "createdAtMs": now})

        await self.store.transaction(claim)
        return await self._delete(uid)

    async def finish(self, data):
        uid = record(data).get("uid")
        require(safe(uid), "Choose the pending closure.", "invalid-argument")
        closure = record(await self.store.read("accountClosures/" + uid))
        if closure.get("permanent") is not True:
            return await resolve(self._older("finish")(data))
        await resolve(self._older("list")())  # The admin check.
        require(closure.get("status") == "closing", "Only an already requested closure can be completed.")
        return await self._delete(uid)

    async def _delete(self, uid):
        try:
            await self._erase(uid)
            await resolve(self.identity["delete"](uid))
        except Exception as error:
            raise AccountClosureError(
                "unavailable", "Your account is not fully deleted yet. Try again to finish it.") from error
        now = self.now()

        async def done(tx):
            closure = record(await tx.get("accountClosures/" + uid))
            # No name, number or note stays behind.
            tx.set("accountClosures/" + uid, {
                "uid": uid, "status": "deleted", "permanent": True, "deletedAtMs": now,
                "operation": closure.get("operation", ""), "requestedAtMs": closure.get("requestedAtMs", now),
                "reason": closure.get("reason", "")})
            tx.set("adminAuditLogs/account_deleted_" + (closure.get("operation") or uid), {
                "action": "account_deleted", "targetUid": uid, "createdAtMs": now})
        await self.store.transaction(done)
        return {"closed": True, "status": "deleted", "permanent": True, "recordsRetained": True}

    async def _erase(self, uid):
        store, files = self.store, self.files

        async def rows(collection, field="brokerUid"):
            return [(key, row) for key, row in await store.rows(collection, field, uid) if safe(key)]

        homes = await rows("tk2Listings")
        private = await rows("tk2Private")
        await store.each(homes, lambda key, _: store.change("tk2Listings/" + key, {"active": False}))

        async def home(key, _=None):
            # The listing goes last: it is how a retry finds the photos again.
            await files.delete(f"tk2/listings/{key}/")
            await store.erase("tk2Private/" + key)
            await store.erase("tk2Listings/" + key)
        await store.each(list(dict([*homes, *private]).items()), home)

        deals = dict([row for field in ("brokerUid", "tenantUid") for row in await rows("tk2Deals", field)])
        # A deal can use the papers the owner sent from the sign-up link. Those stay with the deal.
        in_deals = {path for deal in deals.values()
                    for path in record(record(deal.get("o")).get("docs")).values() if isinstance(path, str)}

        async def invite(key, row):
            await files.delete(f"tk2/ownerPhotos/{key}/")
            folder = f"tk2/owners/{key}/"
            used = sorted(path for path in in_deals if path.startswith(folder))
            await files.delete(folder, keep=used)
            if used:
                # The storage rules read these two ids to let the owner open the papers.
                await store.replace("tk2Invites/" + key, {
                    "brokerUid": uid, "ownerUid": row.get("ownerUid") or ""})
            else:
                await store.erase("tk2Invites/" + key)

        async def drop(key, _):
            await files.delete(f"tk2/drops/{key}/")
            await store.erase("tk2PhotoDrops/" + key)
        await store.each(await rows("tk2Invites"), invite)
        await store.each(await rows("tk2PhotoDrops"), drop)
        await store.each(await rows("tk2TenantLinks"), lambda key, _: store.erase("tk2TenantLinks/" + key))

        # A tenant's journey on a home belongs to the deal once there is one.
        for field in ("brokerUid", "customerUid"):
            await store.each([row for row in await rows("tk2Trips", field) if row[0] not in deals],
                             lambda key, _: store.erase("tk2Trips/" + key))

        kept, homes_kept = await self._agreements(uid, rows)
        await self._older_homes(uid, rows, kept, homes_kept)

        for collection in ("tk2ReminderDevices", "tkLiveBankNotices"):
            await store.each(await rows(collection, "uid"),
                             lambda key, _, name=collection: store.erase(f"{name}/{key}"))
        for path in ("tk2AdminBrokers/", "tkLiveOnboarding/", "tkLiveBrokerReviews/", "tk2VisitPaymentLimits/",
                     "agreementImportLimits/", "tk2Brokers/"):
            await store.erase(path + uid)
        # Account numbers only, no name or bank details: past payouts point at it.
        if await store.read("tkLiveBeneficiaries/" + uid):
            await store.change("tkLiveBeneficiaries/" + uid, {"approved": False, "closed": True})

        for folder in UPLOADS:
            await files.delete(f"{folder}/{uid}/")
        # Aadhaar photos, the selfie and draft papers. Papers of a kept agreement stay with it.
        await files.delete(f"users/{uid}/", keep=[f"users/{uid}/documents/drafts/{key}/" for key in kept])

        # An empty, paused profile stops an old session from writing data back.
        profile = record(await store.read("users/" + uid))
        closure = record(profile.get("accountClosure"))
        await store.erase("users/" + uid, keep_document=True)
        await store.replace("users/" + uid, {
            "roles": ["broker"], "paused": True, "updatedAtMs": self.now(),
            "accountClosure": {"status": "closing", "permanent": True, "operation": closure.get("operation", "")}})

    async def _agreements(self, uid, rows):
        """Delete drafts nobody else can see. Returns the agreements and homes that stay."""
        kept, homes, drafts = set(), set(), []
        for key, row in await self.store.rows("agreements", "participantUids", uid, array=True):
            if (safe(key) and row.get("status") == "draft" and row.get("brokerUid") == uid
                    and set(row.get("participantUids") or []) <= {uid}):
                drafts.append((key, row))
            else:
                kept.add(key)
                homes.add(row.get("propertyId"))

        async def draft(key, _):
            await self.files.delete(f"agreements/{key}/")
            await self.store.erase("agreements/" + key)
        await self.store.each(drafts, draft)

        async def request(key, _):
            await self.files.delete(f"brokerDocumentRequests/{key}/")
            await self.store.erase("documentRequestSecrets/" + key)
            await self.store.erase("brokerDocumentRequests/" + key)

        async def invitation(key, _):
            await self.store.erase("agreementInvitationSecrets/" + key)
            await self.store.erase("agreementInvitations/" + key)
        await self.store.each([row for row in await rows("brokerDocumentRequests")
                               if row[1].get("draftId") not in kept], request)
        await self.store.each([row for row in await rows("agreementInvitations")
                               if row[1].get("agreementId") not in kept], invitation)
        return kept, homes

    async def _older_homes(self, uid, rows, kept, homes_kept):
        async def home(key, _):
            await self.files.delete(f"properties/{key}/")
            await self.store.erase("properties/" + key)
        await self.store.each([
            (key, row) for key, row in await rows("properties")
            if key not in homes_kept and row.get("activeAgreementId") not in kept
            and set(row.get("participantUids") or []) <= {uid}], home)
