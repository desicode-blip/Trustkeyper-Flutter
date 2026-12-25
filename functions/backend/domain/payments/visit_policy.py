"""Server policy for paid visit bookings. Amounts are integer INR paise."""

POLICY = "gross_visit_v2"
BPS = 500
TENANT_CANCEL = ("customerCancelled", "noShow")


def platform_fee(amount):
    return (amount * BPS + 5000) // 10000


def split(amount, outcome, deduction=0):
    """Return tenant refund, broker earnings and platform gross before costs."""
    if type(amount) is not int or not 0 <= amount <= 50000 or type(deduction) is not int:
        raise ValueError("Invalid visit amount")
    regular = amount - platform_fee(amount)
    if deduction and (deduction != regular or outcome != "done"):
        raise ValueError("Invalid visit deduction")
    if outcome == "done":
        return 0, regular - deduction, amount - regular + deduction
    if outcome in TENANT_CANCEL:
        refund, broker = amount // 10, amount // 2
        return refund, broker, amount - refund - broker
    if outcome == "cancelled":
        return amount, 0, 0
    raise ValueError("Unknown visit outcome")


async def penalty(tx, visit, outcome, now):
    """One waiver per broker cancellation. Only paid OTP completions consume one."""
    amount = visit["amountPaise"]
    mode = visit.get("paymentMode")
    if not amount or mode not in ("test", "live") or outcome not in ("done", "cancelled"):
        return {}
    path = ("tkLivePenalties/" if mode == "live" else "tk2VisitPenalties/") + visit["brokerUid"]
    prior = await tx.get(path) or {}
    waivers = prior.get("waivers", 0)
    if type(waivers) is not int or waivers < 0 or prior.get("mode", mode) != mode:
        raise ValueError("Invalid broker penalty balance")
    if outcome == "cancelled":
        waivers += 1
        fields = {"penaltyVisitOwed": True}
    elif waivers:
        waivers -= 1
        fields = {"penaltyAppliedPaise": amount - platform_fee(amount), "penaltyVisit": True}
    else:
        return {}
    tx.set(path, {"mode": mode, "waivers": waivers, "updatedAtMs": now})
    return {**fields, "remainingPenaltyVisits": waivers}
