"""Check broker permissions in the same transaction as the protected work."""

import re


PENNY_FIELDS = ("legacyBankId", "pennySubmittedAt", "pennyBinding")


def valid_bank_reference(bank):
    if not any(field in bank for field in PENNY_FIELDS):
        return bool(isinstance(bank.get("settlementAccountId"), str)
                    and re.fullmatch(r"sa_[A-Za-z0-9]{1,64}", bank["settlementAccountId"]))
    return bool("settlementAccountId" not in bank and isinstance(bank.get("legacyBankId"), str)
                and re.fullmatch(r"ba_[A-Za-z0-9]{1,64}", bank["legacyBankId"])
                and type(bank.get("pennySubmittedAt")) is int
                and 1000000000 <= bank["pennySubmittedAt"] <= 9999999999
                and isinstance(bank.get("pennyBinding"), str)
                and re.fullmatch(r"[a-f0-9]{64}", bank["pennyBinding"]))


def active_broker(profile):
    """A phone-verified broker the office has not rejected or paused."""
    return (isinstance(profile, dict) and isinstance(profile.get("roles"), list)
            and "broker" in profile["roles"] and not profile.get("paused")
            and profile.get("approvalStatus") != "rejected")


async def broker_approved(tx, uid, profile, *, actor=None):
    if not isinstance(profile, dict) or profile.get("approvalStatus") != "approved":
        return False
    # An owner or tenant responding to an existing request is not using broker tools.
    if actor is not None and (not isinstance(actor, dict) or actor.get("uid") != uid):
        return True
    if getattr(tx, "requires_live_bank", False) is not True:
        return True
    return await broker_payable(tx, uid, profile)


async def broker_payable(tx, uid, profile):
    """Visits and payouts need a Razorpay-verified bank, not a team review."""
    if (not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", uid)
            or not active_broker(profile)):
        return False
    bank = await tx.get("tkLiveBeneficiaries/" + uid)
    if not (isinstance(bank, dict) and bank.get("uid") == uid and bank.get("role") == "broker"
            and bank.get("approved") is True and bank.get("ownershipVerified") is True
            and bank.get("mode") == "live" and not bank.get("verificationSuspended")
            and valid_bank_reference(bank) and all(
                isinstance(bank.get(field), str) and re.fullmatch(prefix + r"_[A-Za-z0-9]{1,64}", bank[field])
                for field, prefix in (("accountId", "acc"), ("productId", "acc_prd")))):
        return False
    hold = await tx.get("tk2AdminBrokers/" + uid)
    return not (isinstance(hold, dict) and hold.get("moneyPaused") is True)
