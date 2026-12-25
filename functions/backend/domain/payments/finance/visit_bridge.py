"""Atomic bridge from an earned Test visit into the server finance queue."""

from backend.domain.payments import visit_policy
from backend.shared.compat import call, get
from backend.domain.payments.finance.model import digest


def enqueue_earned_visit(tx, visit_id, visit, now):
    eligible = visit.get("status") in ("done", "noShow")
    if visit.get("allocationPolicy") == visit_policy.POLICY:
        eligible = visit.get("status") == "done" or (
            visit.get("status") in visit_policy.TENANT_CANCEL and visit.get("refundStatus") == "processed")
    if eligible and visit.get("paymentMode") == "live" and visit.get("paymentStatus") == "captured":
        tx.set("tkLiveVisitQueue/" + visit_id, {"dueAtMs": now, "kind": "payout"})
        return
    if (eligible and visit.get("paymentVersion") == 1 and visit.get("paymentMode") == "test"
            and visit.get("paymentStatus") == "captured"
            and (visit.get("brokerEntitlementPaise", 0) > 0 or visit.get("commissionPaise", 0) > 0
                 or visit.get("settlementStatus") == "fee_pending")):
        call(get(tx, "set", False), "tk2FinanceQueue/visit_" + digest(visit_id), {
            "mode": "test", "kind": "visit", "visitId": visit_id,
            "dueAtMs": now, "createdAtMs": now})
