"""Atomic bridge from an earned Test visit into the server finance queue."""

from backend.shared.compat import call, get
from backend.domain.payments.finance.model import digest


def enqueue_earned_visit(tx, visit_id, visit, now):
    if (visit.get("paymentVersion") == 1 and visit.get("paymentMode") == "test"
            and visit.get("paymentStatus") == "captured" and visit.get("status") in ("done", "noShow")
            and (visit.get("brokerEntitlementPaise", 0) > 0 or visit.get("commissionPaise", 0) > 0
                 or visit.get("settlementStatus") == "fee_pending")):
        call(get(tx, "set", False), "tk2FinanceQueue/visit_" + digest(visit_id), {
            "mode": "test", "kind": "visit", "visitId": visit_id,
            "dueAtMs": now, "createdAtMs": now})
