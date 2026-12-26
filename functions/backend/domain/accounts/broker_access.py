"""Check broker permissions in the same transaction as the protected work."""

import re


async def broker_approved(tx, uid, profile, *, actor=None):
    if not isinstance(profile, dict) or profile.get("approvalStatus") != "approved":
        return False
    # An owner or tenant responding to an existing request is not using broker tools.
    if actor is not None and (not isinstance(actor, dict) or actor.get("uid") != uid):
        return True
    if getattr(tx, "requires_live_bank", False) is not True:
        return True
    if (not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", uid)
            or profile.get("paused") or "broker" not in (profile.get("roles") or [])):
        return False
    bank = await tx.get("tkLiveBeneficiaries/" + uid)
    if not (isinstance(bank, dict) and bank.get("uid") == uid and bank.get("role") == "broker"
            and bank.get("approved") is True and bank.get("ownershipVerified") is True
            and bank.get("mode") == "live" and not bank.get("verificationSuspended") and all(
                isinstance(bank.get(field), str) and re.fullmatch(prefix + r"_[A-Za-z0-9]{1,64}", bank[field])
                for field, prefix in (("accountId", "acc"), ("productId", "acc_prd"), ("settlementAccountId", "sa")))):
        return False
    hold = await tx.get("tk2AdminBrokers/" + uid)
    return not (isinstance(hold, dict) and hold.get("moneyPaused") is True)
