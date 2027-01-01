"""Validation and deterministic integer-paise accounting for Test finance."""

import hashlib
import json
import re
import calendar
from datetime import date, datetime, timezone, timedelta

from backend.domain.payments import visit_policy
from backend.shared.compat import DomainError

MAX_MONEY = 100_000_000
ROUTE_MIN_PAISE = 100  # Razorpay /v1/payments/:id/transfers, per recipient
KINDS = ("rent", "deposit", "maintenance", "brokerage", "consultancy", "visit")
IST = timezone(timedelta(hours=5, minutes=30))


class FinanceError(DomainError):
    pass


class RefundHistoryDenied(FinanceError):
    def __init__(self):
        super().__init__("failed-precondition",
                         "Razorpay denied Test refund access. Transfers paused until refunds can be verified.")


class RouteAccessDenied(FinanceError):
    def __init__(self):
        super().__init__("failed-precondition",
                         "Razorpay denied Test linked-account creation. Ask TrustKeyper support to check "
                         "merchant Route access. Do not resubmit bank details.")


def require(condition, message, code="failed-precondition"):
    if not condition:
        raise FinanceError(code, message)


def record(value):
    return value if isinstance(value, dict) else {}


def verified_route_bank(product):
    """Require exactly one active bank with explicit provider verification."""
    destinations = record(product.get("active_configuration")).get("settlement_accounts", [])
    require(isinstance(destinations, list) and all(isinstance(row, dict) for row in destinations),
            "Invalid settlement configuration.")
    active = [row for row in destinations if row.get("active") is True]
    return (len(active) == 1 and active[0].get("method") == "bank_account"
            and active[0].get("verification_status") == "verified")


def reference(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value),
            "Invalid finance reference.", "invalid-argument")
    return value


def money(value, *, positive=False):
    require(type(value) is int and (1 if positive else 0) <= value <= MAX_MONEY,
            "Amounts must be bounded integer INR paise.", "invalid-argument")
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:32]


def split(amount, owners):
    """Largest remainder, deterministic UID tie-break; never infer equal shares."""
    shares = [(row["uid"], amount * row["shareBps"] // 10000,
               amount * row["shareBps"] % 10000) for row in owners]
    remainder = amount - sum(row[1] for row in shares)
    winners = {row[0] for row in sorted(shares, key=lambda row: (-row[2], row[0]))[:remainder]}
    return {uid: value + (uid in winners) for uid, value, _ in shares}


def partition(amount, weights):
    total = sum(weights.values())
    require(0 < amount <= total, "Refund does not fit the remaining allocation.")
    rows = [(key, amount * value // total, amount * value % total) for key, value in weights.items()]
    extra = amount - sum(row[1] for row in rows)
    winners = {row[0] for row in sorted(rows, key=lambda row: (-row[2], row[0]))[:extra]}
    return {key: value + (key in winners) for key, value, _ in rows}


def contract(data):
    require(isinstance(data, dict), "Supply a Test contract.", "invalid-argument")
    require(data.get("mode") == "test", "Only Test contracts are accepted.")
    owners, tenants = data.get("owners"), data.get("tenants")
    require(isinstance(owners, list) and 1 <= len(owners) <= 5 and
            isinstance(tenants, list) and 1 <= len(tenants) <= 5,
            "Supply explicit owners and tenants.", "invalid-argument")
    owners = [{"uid": reference(row.get("uid")), "shareBps": money(row.get("shareBps"), positive=True)} for row in owners if isinstance(row, dict)]
    tenants = [{"uid": reference(row.get("uid")), **{key: money(row.get(key)) for key in
                ("rentPaise", "depositPaise", "maintenancePaise")}} for row in tenants if isinstance(row, dict)]
    require(len(owners) == len(data["owners"]) and len(tenants) == len(data["tenants"]) and
            len({row["uid"] for row in owners}) == len(owners) and
            len({row["uid"] for row in tenants}) == len(tenants) and
            sum(row["shareBps"] for row in owners) == 10000, "Owner shares must total 10000 basis points; parties must be unique.")
    broker = reference(data.get("brokerUid"))
    require(not ({row["uid"] for row in owners} & {row["uid"] for row in tenants}), "Owner and tenant identities must differ.")
    fee = money(data.get("ownerFeeBps"))
    require(500 <= fee <= 2000, "Use the explicit 5–20% contractual fee; no default is assumed.")
    require(data.get("maintenanceDestination") in ("hold", "owners"), "Choose who receives maintenance.")
    try:
        start, end = date.fromisoformat(data["startDate"]), date.fromisoformat(data["endDate"])
    except (ValueError, TypeError, KeyError):
        raise FinanceError("invalid-argument", "Supply ISO contract start/end dates.") from None
    require(start <= end and (end - start).days <= 3660, "Invalid contract duration.")
    move_in = data.get("moveInAtMs")
    require(type(move_in) is int and 0 < move_in < 10**14, "Supply the Test move-in timestamp.")
    parties = sorted({broker, *[row["uid"] for row in owners], *[row["uid"] for row in tenants]})
    fees = []
    for row in data.get("separateFees", []):
        require(isinstance(row, dict) and row.get("kind") in ("brokerage", "consultancy") and
                row.get("payerUid") in parties, "Separate fees require an explicit payer and source.")
        fees.append({"kind": row["kind"], "payerUid": row["payerUid"], "amountPaise": money(row.get("amountPaise"), positive=True)})
    require(len(fees) <= 10, "Too many separate fees.")
    return {"mode": "test", "revision": money(data.get("revision"), positive=True),
            "title": str(data.get("title", "Test contract"))[:120], "owners": owners,
            "tenants": tenants, "brokerUid": broker, "participantUids": parties,
            "startDate": start.isoformat(), "endDate": end.isoformat(), "moveInAtMs": move_in,
            "ownerFeeBps": fee, "maintenanceDestination": data["maintenanceDestination"],
            "separateFees": fees, "signedTestEvidence": reference(data.get("signedTestEvidence")),
            "routeFeeBudgetPaise": money(data.get("routeFeeBudgetPaise")),
            "repairDeductions": {reference(k): money(v) for k, v in record(data.get("repairDeductions")).items()}}


def invoice_lines(agreement, payer, purpose, periods, first):
    if purpose == "rent":
        tenant = next((row for row in agreement["tenants"] if row["uid"] == payer), None)
        require(tenant, "Only a contract tenant can pay rent.", "permission-denied")
        require(isinstance(periods, list) and 1 <= len(periods) <= 12 and all(isinstance(row, str) for row in periods)
                and len(set(periods)) == len(periods), "Choose unique rental months.")
        lines = []
        for period in sorted(periods):
            require(isinstance(period, str) and re.fullmatch(r"\d{4}-\d{2}", period), "Invalid rental month.")
            require(agreement["startDate"][:7] <= period <= agreement["endDate"][:7] and 1 <= int(period[5:]) <= 12, "Month exceeds the contract.")
            year, month = map(int, period.split("-"))
            days = calendar.monthrange(year, month)[1]
            begin = max(date(year, month, 1), date.fromisoformat(agreement["startDate"]))
            end = min(date(year, month, days), date.fromisoformat(agreement["endDate"]))
            active_days = (end - begin).days + 1
            for kind, field in (("rent", "rentPaise"), ("maintenance", "maintenancePaise")):
                if tenant[field]:
                    amount = (tenant[field] * active_days * 2 + days) // (2 * days)
                    if amount:
                        lines.append({"kind": kind, "period": period, "amountPaise": amount})
        if first:
            require(len(periods) == 1, "First invoice includes one rental month, deposit and maintenance only.")
            if tenant["depositPaise"]:
                lines.append({"kind": "deposit", "period": "", "amountPaise": tenant["depositPaise"]})
        return lines
    require(purpose in ("brokerage", "consultancy"), "Choose a supported invoice purpose.")
    amount = sum(row["amountPaise"] for row in agreement["separateFees"] if row["payerUid"] == payer and row["kind"] == purpose)
    require(amount > 0, "There is no approved separate fee for this payer.")
    return [{"kind": purpose, "period": "", "amountPaise": amount}]


def checked_rate(value):
    require(type(value) is int and 0 <= value <= 10000, "Review the property agent commission rate.")
    return value


def cut(amount, bps):
    """Round once per line, half up, without binary floating point."""
    return (amount * checked_rate(bps) + 5000) // 10000 if bps is not None else 0


def allocations(invoice, agreement):
    recipients, retained = [], {"deposit": 0, "maintenance": 0, "commission": 0, "consultancy": 0, "repairs": 0}
    visit_refund = 0
    net_visit = invoice.get("purpose") == "visit" and invoice.get("allocationPolicy") == "net_gateway_v1"
    if net_visit:
        retained["gatewayFee"] = 0
    retained_by_component = []
    for index, line in enumerate(invoice["lines"]):
        before = dict(retained)
        amount, kind = line["amountPaise"], line["kind"]
        if kind == "deposit" or (kind == "maintenance" and agreement["maintenanceDestination"] == "hold"):
            retained[kind] += amount
            retained_by_component.append({kind: amount})
            continue
        # Only split the pre-existing platform income. Owner proceeds and
        # repair capacity use the full contractual fee, even at 100% share.
        fee = cut(amount, agreement["ownerFeeBps"]) if kind == "rent" else 0
        share = cut(fee if kind == "rent" else amount, invoice.get("brokerShareBps")) if kind in ("rent", "consultancy") else 0
        if share:
            broker = agreement["brokerUid"]
            due = agreement["moveInAtMs"] + 172800000
            if kind == "rent":
                year, month = map(int, line["period"].split("-"))
                due = max(due, int(datetime(year, month, 7, tzinfo=IST).timestamp() * 1000))
            recipients.append({"lineId": digest([invoice["id"], index, broker, "share"]),
                               "recipientUid": broker, "role": "broker", "component": index,
                               "kind": kind, "amountPaise": share, "releaseAtMs": due})
        if kind == "consultancy":
            retained[kind] += amount - share
            retained_by_component.append({kind: amount - share})
            continue
        if kind in ("brokerage", "visit"):
            bps = invoice.get("commissionBps")
            if kind == "brokerage":
                commission = cut(amount, bps)
                payout = amount - commission
            else:
                payout = money(invoice["brokerEntitlementPaise"])
                require(payout <= amount, "Visit allocation exceeds payment.")
                if invoice.get("allocationPolicy") == visit_policy.POLICY:
                    outcome = invoice.get("visitOutcome")
                    deduction = money(invoice.get("penaltyAppliedPaise", 0))
                    require(bps == visit_policy.BPS and outcome in ("done", *visit_policy.TENANT_CANCEL)
                            and amount <= 50000 and deduction in (0, amount - visit_policy.platform_fee(amount))
                            and (not deduction or outcome == "done"), "Review visit policy.")
                    visit_refund, expected, commission = visit_policy.split(amount, outcome, deduction)
                    require(visit_refund == invoice.get("visitRefundPaise", 0)
                            and visit_refund == invoice.get("refundedPaise", 0), "Visit refund changed.")
                    require(payout == expected, "Gross visit allocation changed.")
                elif net_visit:
                    fee = money(invoice["gatewayFeePaise"])
                    require(fee <= amount, "Visit cost exceeds payment.")
                    commission = cut(amount - fee, bps)
                    require(payout + commission + fee == amount, "Visit allocation changed.")
                    retained["gatewayFee"] += fee
                elif bps is not None:
                    # The unearned half of a no-show is separate from commission.
                    commission = cut(amount // 2, bps)
                    require(invoice.get("visitOutcome") == "noShow" and payout + commission == amount // 2,
                            "No-show allocation changed.")
                    retained["noShowRetention"] = amount - amount // 2
                else:
                    commission = amount - payout
            retained["commission"] += commission
            portions = {agreement["brokerUid"]: payout}
        else:
            repair = agreement["repairDeductions"].get(f"{line['period']}_{invoice['payerUid']}", 0) if kind == "rent" else 0
            # A per-invoice approved deduction is immutable and bounded by that invoice.
            require(repair <= amount - fee, "Repairs exceed the distributable rent.")
            retained["commission"] += fee - share
            retained["repairs"] += repair
            portions = split(amount - fee - repair, agreement["owners"])
        for uid, value in sorted(portions.items()):
            if value:
                if kind in ("brokerage", "visit"):
                    due = agreement["moveInAtMs"] + 172800000 if kind == "brokerage" else invoice["createdAtMs"]
                else:
                    year, month = map(int, line["period"].split("-"))
                    due = max(agreement["moveInAtMs"], int(datetime(year, month, 7, tzinfo=IST).timestamp() * 1000))
                recipients.append({"lineId": digest([invoice["id"], index, uid]), "recipientUid": uid,
                                   "role": "broker" if kind in ("brokerage", "visit") else "owner",
                                   "component": index, "kind": kind, "amountPaise": value, "releaseAtMs": due})
        retained_by_component.append({key: retained[key] - before.get(key, 0) for key in retained if retained[key] != before.get(key, 0)})
    require(sum(row["amountPaise"] for row in recipients) + sum(retained.values()) + visit_refund == invoice["amountPaise"], "Allocation does not balance.")
    return recipients, retained, retained_by_component
