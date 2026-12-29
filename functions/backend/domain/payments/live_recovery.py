"""Recover missed callbacks and reconcile refunded or earned visits from provider records."""
import secrets

from backend.domain.payments.live_payouts import payout
from backend.domain.payments.visit_payments import record
from backend.shared.diagnostics import report_failure


async def reconcile(service, ref):
    path = "tkLiveVisitQueue/" + ref
    token = secrets.token_hex(16)

    async def claim(tx):
        row = record(await tx.get(path))
        if not row or row.get("dueAtMs", 10**15) > service.now():
            return None
        tx.update(path, {"token": token, "dueAtMs": service.now() + 600000})
        return row

    job = await service.store.transaction(claim)
    if not job:
        return
    state = "review"
    refund_due = None
    try:
        if job["kind"] == "capture":
            await service.recover_capture(ref)
            payment = record(await service.store.read("tk2VisitPayments/" + ref))
            state = "captured" if payment.get("state") == "captured" else "waiting"
        elif job["kind"] == "refund":
            await service.recover_refund(ref)
            visit = record(await service.store.read("tk2Visits/" + ref))
            state = "refunded" if visit.get("refundStatus") == "processed" else "waiting"
            # A second exponential backoff on the queue could add a day after
            # the refund itself was ready. Follow its guarded retry schedule.
            if (visit.get("refundStatus") == "pending" and not visit.get("refundId")
                    and visit.get("refundIssue") in ("insufficient_balance", "retry")):
                when = visit.get("refundCheckAtMs")
                if type(when) is int and service.now() < when < 10**15:
                    refund_due = when
        elif job["kind"] == "payout":
            state = await payout(service, ref)
    except Exception as exc:
        report_failure(exc, "live.visit.recovery")
    finished = state in ("captured", "refunded", "not_required", "settled")
    attempts = job.get("attempts", 0) + 1
    delay = min(86400000, 300000 * 2 ** min(9, attempts - 1))

    async def save(tx):
        latest = record(await tx.get(path))
        if latest.get("token") != token:
            return  # An intervening refund or OTP transaction replaced this job.
        due = refund_due if refund_due is not None else service.now() + delay
        changes = {"state": state, "attempts": attempts,
                   "dueAtMs": 10**15 if finished else due}
        tx.update(path, changes)
        if job["kind"] == "payout" and state in ("checking", "review"):
            tx.update("tk2Visits/" + ref, {"settlementStatus": state})
    await service.store.transaction(save)
    return state
