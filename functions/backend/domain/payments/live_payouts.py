"""One payment-bound Route operation for each earned Live visit."""
from backend.domain.admin.holds import money_paused
from backend.domain.payments.finance.live_review import check_destination, provider_id
from backend.domain.payments.finance.model import require, ROUTE_MIN_PAISE
from backend.domain.payments.live_visits import destination
from backend.domain.payments.live_onboarding import eligible
from backend.domain.payments.visit_payments import identifier, record
from backend.domain.payments import visit_policy


def allocation(ref, payment, visit):
    amount, status = visit.get("amountPaise"), visit.get("status")
    require(payment.get("id") == visit.get("paymentReference") == ref
            and payment.get("mode") == visit.get("paymentMode") == "live"
            and payment.get("state") == visit.get("paymentStatus") == "captured"
            and payment.get("currency") == "INR"
            and visit.get("allocationPolicy") == visit_policy.POLICY
            and type(amount) is int and 0 < amount <= 50000
            and all(payment.get(k) == visit.get(k) for k in (
                "listingId", "brokerUid", "customerUid", "amountPaise", "gatewayPaymentId", "allocationPolicy"))
            and status in ("done", *visit_policy.TENANT_CANCEL), "Visit is not eligible.")
    require(status != "done" or type(visit.get("doneAt")) is int, "Visit confirmation missing.")
    refund, share, gross = visit_policy.split(amount, status, visit.get("penaltyAppliedPaise", 0))
    require(visit.get("brokerEntitlementPaise") == share and visit.get("commissionPaise") == gross
            and visit.get("refundAmountPaise", 0) == refund
            and visit.get("refundStatus") == ("processed" if refund else "not_required"),
            "Check the visit allocation and refund first.")
    return share, refund


async def payout(service, ref):
    identifier(ref)
    store, provider = service.store, service.provider
    visit_path, payment_path = "tk2Visits/" + ref, "tk2VisitPayments/" + ref
    op_path = "tkLiveVisitTransfers/" + ref
    payment = record(await store.read(payment_path))
    visit = record(await store.read(visit_path))
    amount, refund = allocation(ref, payment, visit)
    if not amount:
        return "not_required"
    require(amount >= ROUTE_MIN_PAISE, "Below the Route minimum.")
    target = payment["route"]
    pid = provider_id(payment["gatewayPaymentId"], "pay")
    actual = await provider.payment(pid)
    require(actual.get("id") == pid and actual.get("order_id") == payment["orderId"]
            and actual.get("amount") == payment["amountPaise"] and actual.get("currency") == "INR"
            and actual.get("status") == "captured" and actual.get("captured") is True
            and actual.get("amount_refunded") == refund and not actual.get("dispute_id"),
            "Provider capture mismatch.")
    rows = await provider.payment_refunds(pid)
    require(len(rows) == int(bool(refund)) and (not refund or (
        rows[0].get("id") == visit.get("refundId") and rows[0].get("amount") == refund
        and rows[0].get("payment_id") == pid and rows[0].get("currency") == "INR"
        and rows[0].get("status") == "processed")), "Refund history needs review.")
    existing = await provider.transfers(pid)
    plan = {"paymentId": pid, "amountPaise": amount, "accountId": target["accountId"],
            "brokerUid": payment["brokerUid"], "mode": "live"}
    if not existing and not record(await store.read(op_path)):
        require(await check_destination(provider, target) == "verified_provider_destination",
                "Bank verification required.")

        async def claim(tx):
            previous = record(await tx.get(op_path))
            if previous:
                return False
            latest = record(await tx.get(visit_path))
            order = record(await tx.get(payment_path))
            uid = payment["brokerUid"]
            await eligible(tx, uid)
            recipient = destination(await tx.get("tkLiveBeneficiaries/" + uid), uid)
            require(allocation(ref, order, latest) == (amount, refund)
                    and order["gatewayPaymentId"] == pid and order["route"] == target == recipient
                    and not await money_paused(tx, uid), "Property agent destination or visit changed.")
            tx.set(op_path, {**plan, "state": "sending", "startedAtMs": service.now()})
            return True

        # Payment-bound transfers have no guaranteed POST deduplication. Once claimed,
        # recover by GET even after a timeout or process crash. Never blindly resend.
        if await store.transaction(claim):
            await provider.send_share(pid, target["accountId"], amount, ref)
            existing = await provider.transfers(pid)
    if not existing:
        return "checking"
    require(len(existing) == 1, "Multiple transfers need review.")
    row = existing[0]
    transfer_id = provider_id(row.get("id"), "trf")
    require(row.get("source") == pid and row.get("recipient") == target["accountId"]
            and row.get("amount") == amount and row.get("currency") == "INR"
            and row.get("amount_reversed") == 0 and record(row.get("notes")).get("tk_visit") == ref
            and row.get("status") in ("pending", "created", "processed", "failed"),
            "Unexpected or reversed transfer.")
    state = row["status"]
    if state == "processed" and row.get("settlement_status") == "settled" and row.get("recipient_settlement_id"):
        state = "settled"

    async def save(tx):
        old = record(await tx.get(op_path))
        require(all(old.get(k) == v for k, v in plan.items())
                and old.get("transferId", transfer_id) == transfer_id, "Unrecognized transfer.")
        if old.get("state") == "settled" or (old.get("state") == "processed" and state in ("pending", "created")):
            return old["state"]
        tx.update(op_path, {"state": state, "transferId": transfer_id, "checkedAtMs": service.now()})
        tx.update(visit_path, {"settlementStatus": state})
        return state
    return await store.transaction(save)
