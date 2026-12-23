"""Receive signed Live events for reconciliation. Never release funds from a callback."""

import hashlib
import json
import re

from backend.domain.payments.finance.live_review import provider_id
from backend.domain.payments.finance.model import FinanceError, record, reference, require
from backend.domain.payments.visit_payments import VisitPaymentError, verify_signature

# Each index is populated by the trusted Live ledger when a provider reference
# is bound. Test records and arbitrary invoice IDs in provider notes are ignored.
INDEXES = {
    "payment.captured": ("payment", "order_id", "order", "Orders"),
    "payment.failed": ("payment", "order_id", "order", "Orders"),
    "order.paid": ("order", "id", "order", "Orders"),
    **{f"refund.{status}": ("refund", "payment_id", "pay", "Captures")
       for status in ("created", "processed", "failed")},
    **{f"payment.dispute.{status}": ("dispute", "payment_id", "pay", "Captures")
       for status in ("created", "won", "lost", "closed", "under_review", "action_required")},
    **{f"transfer.{status}": ("transfer", "id", "trf", "Transfers")
       for status in ("processed", "failed")},
    "settlement.processed": ("settlement", "id", "setl", "Settlements"),
}


def parse(raw, signature, event_id, secret, merchant):
    require(isinstance(secret, str) and len(secret) >= 24 and isinstance(merchant, str)
            and re.fullmatch(r"acc_[A-Za-z0-9]{1,64}", merchant),
            "Webhook configuration unavailable.", "unavailable")
    require(isinstance(raw, (bytes, bytearray)) and 0 < len(raw) <= 512000,
            "Invalid payload size.", "invalid-argument")
    try:
        verify_signature(bytes(raw), signature, secret)
    except VisitPaymentError:
        raise FinanceError("permission-denied", "Invalid signature.") from None
    require(isinstance(event_id, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", event_id),
            "Invalid event reference.", "invalid-argument")
    try:
        event = record(json.loads(raw))
    except (ValueError, RecursionError):
        raise FinanceError("invalid-argument", "Invalid event.") from None
    require(event.get("entity") == "event" and event.get("account_id") == merchant
            and event.get("mode", "live") == "live", "Unexpected merchant.", "permission-denied")
    name = event.get("event")
    require(isinstance(name, str), "Invalid event name.", "invalid-argument")
    if name not in INDEXES:
        return None
    kind, field, prefix, index = INDEXES[name]
    entity = record(record(record(event.get("payload")).get(kind)).get("entity"))
    # An unrelated checkout on the same merchant may have no associated order.
    if kind == "payment" and entity.get("entity") == "payment" and entity.get(field) is None:
        return None
    require(entity.get("entity") == kind, "Missing event entity.", "invalid-argument")
    ref = provider_id(entity.get(field), prefix)
    return (name, f"tkLive{index}/{ref}", hashlib.sha256(raw).hexdigest(),
            hashlib.sha256(event_id.encode()).hexdigest())


async def receive(store, *, raw, signature, event_id, secret, merchant, now):
    parsed = parse(raw, signature, event_id, secret, merchant)
    if parsed is None:
        return "ignored"
    name, index, body_hash, delivery_hash = parsed

    async def write(tx):
        binding = record(await tx.get(index))
        if not binding:
            return "ignored"
        require(binding.get("mode") == "live" and binding.get("merchantAccountId") == merchant,
                "Review ledger mapping.", "failed-precondition")
        # A settlement can aggregate transfers across many invoices. Queue the
        # batch for reconciliation instead of crediting any individual invoice.
        scope = "settlement" if name == "settlement.processed" else "invoice"
        key = reference(binding.get("batchId" if scope == "settlement" else "invoiceId"))
        event_path = "tkLiveEvents/" + body_hash
        delivery_path = "tkLiveDeliveries/" + delivery_hash
        previous = record(await tx.get(delivery_path))
        receipt = record(await tx.get(event_path))
        require(not previous or previous.get("bodyHash") == body_hash,
                "Conflicting event delivery.", "failed-precondition")
        if receipt:
            require(receipt.get("subject") == key and receipt.get("scope") == scope,
                    "Review reassigned event.", "failed-precondition")
            return "duplicate"
        require(not previous, "Missing original receipt.", "failed-precondition")
        timestamp = now()
        tx.set(delivery_path, {"bodyHash": body_hash, "receivedAtMs": timestamp})
        tx.set(event_path, {"mode": "live", "scope": scope, "subject": key, "event": name,
                            "state": "pending_reconciliation", "receivedAtMs": timestamp})
        return "queued"

    return await store.transaction(write)
