"""Reads the real payment records. Nothing here talks to the payment company."""

from backend.domain.admin.values import record, text, whole

MOVING = ("sending", "pending", "created", "processed")


def live_visit(visit):
    return visit.get("paymentMode") == "live"


def live_payouts(snapshot, visit):
    """One payout per earned visit, as the live payment service saved it."""
    transfer = snapshot.live_transfers.get(visit["id"])
    if not transfer:
        return []
    state = transfer.get("state")
    return [{"lineId": "", "toUid": text(transfer.get("brokerUid")), "toName": snapshot.name(transfer.get("brokerUid")),
             "role": "broker", "amountPaise": whole(transfer.get("amountPaise")),
             "stage": "sent" if state == "settled" else "failed" if state == "failed" else "moving" if state in MOVING else "checking"}]


def needs_review(snapshot, visit):
    return (visit.get("settlementStatus") == "review"
            or record(snapshot.live_queue.get(visit["id"])).get("state") == "review")


def live_bank(snapshot, uid):
    """The bank that the payment company checked, never the full number."""
    saved, asked = snapshot.beneficiaries.get(uid, {}), snapshot.onboarding.get(uid, {})
    ending = f"ending {text(asked.get('last2'))}" if text(asked.get("last2")) else "Bank"
    if (saved.get("approved") is True and saved.get("ownershipVerified") is True and saved.get("mode") == "live"
            and not saved.get("verificationSuspended")):
        return {"state": "verified", "summary": ending, "mark": ""}
    if saved.get("verificationSuspended") or asked.get("state") in ("rejected", "review"):
        return {"state": "problem", "summary": ending, "mark": ""}
    return {"state": "waiting" if asked else "none", "summary": ending if asked else "", "mark": ""}
