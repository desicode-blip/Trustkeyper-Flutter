"""Server-owned commission rules. All four rates are integer basis points."""

from backend.domain.admin.holds import broker_path
from backend.domain.payments.finance.model import record, require

POLICY = "tk2FinanceConfig/brokerCommission"
SOURCES = ("visit", "brokerage", "rent", "consultancy")


def valid_rates(rates):
    return (isinstance(rates, dict) and set(rates) == set(SOURCES)
            and all(type(v) is int and 0 <= v <= 10000 for v in rates.values()))


def effective(policy, control):
    custom = (control.get("commissionEpoch") == policy.get("epoch", 0)
              and control.get("commissionRates") is not None)
    rates = control["commissionRates"] if custom else policy.get("defaultRates")
    require(rates is None or valid_rates(rates), "Review the property agent commission settings.")
    return {"commissionRates": rates, "commissionCustom": custom}


async def snapshot(tx, uid, source="visit"):
    policy = record(await tx.get(POLICY))
    control = record(await tx.get(broker_path(uid)))
    rates = effective(policy, control)["commissionRates"]
    # Only the rate relevant to this payment may leave the admin-only policy.
    field = "brokerShareBps" if source in ("rent", "consultancy") else "commissionBps"
    return {field: rates[source] if rates is not None else None,
            "commissionRevision": policy.get("revision", 0)}
