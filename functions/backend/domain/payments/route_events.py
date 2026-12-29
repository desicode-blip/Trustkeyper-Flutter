"""Signed Route notifications only supply lookup hints, never bank approval."""
import hashlib
import json
import re

from backend.domain.payments.finance.live_review import provider_id
from backend.domain.payments.finance.model import FinanceError, record, reference, require
from backend.domain.payments.visit_payments import VisitPaymentError, verify_signature
from backend.shared.diagnostics import report_failure

EVENTS = {"product.route." + status: status for status in (
    "activated", "needs_clarification", "under_review", "rejected")}
INBOX = "tkLiveRouteHints/"
REQUESTS = "tkLiveRouteRequests/"


def request_reference(operation):
    return "tk" + operation.replace("-", "")[:18]


def parse(raw, signature, event_id, secret):
    require(isinstance(secret, str) and len(secret) >= 32, "Webhook unavailable.", "unavailable")
    require(isinstance(raw, (bytes, bytearray)) and 0 < len(raw) <= 512000,
            "Invalid payload.", "invalid-argument")
    try:
        verify_signature(bytes(raw), signature, secret)
    except VisitPaymentError:
        raise FinanceError("permission-denied", "Invalid signature.") from None
    require(isinstance(event_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", event_id),
            "Invalid delivery.", "invalid-argument")
    try:
        event = record(json.loads(raw))
    except (ValueError, RecursionError):
        raise FinanceError("invalid-argument", "Invalid body.") from None
    require(event.get("entity") == "event" and event.get("mode", "live") == "live",
            "Unexpected source.", "permission-denied")
    name = event.get("event")
    require(isinstance(name, str), "Missing event.", "invalid-argument")
    if name not in EVENTS:
        return None
    entity = record(record(record(event.get("payload")).get("merchant_product")).get("entity"))
    account = provider_id(entity.get("merchant_id"), "acc")
    product = provider_id(entity.get("id"), "acc_prd")
    # Route product events identify the linked merchant, not the platform.
    require(event.get("account_id") == account and entity.get("activation_status") == EVENTS[name],
            "Inconsistent Route event.", "permission-denied")
    return account, product


async def receive(repo, *, raw, signature, event_id, secret, now):
    pair = parse(raw, signature, event_id, secret)
    if not pair:
        return "ignored"
    account, product = pair
    # One immutable discovery per linked account. A later event must never
    # substitute a destination, regress status or start another transfer.
    inserted = await repo.create_hint(INBOX + account, {
        "mode": "live", "productId": product, "dueAtMs": now(),
        "deliveryHash": hashlib.sha256(event_id.encode()).hexdigest()})
    return "received" if inserted else "duplicate"


async def recover(service, account):
    """Recover a lost POST response by its server-generated request reference."""
    path = INBOX + provider_id(account, "acc")
    hint = record(await service.store.read(path))
    if hint.get("dueAtMs", float("inf")) > service.now():
        return
    try:
        require(hint.get("mode") == "live", "Unexpected mode.")
        product = provider_id(hint.get("productId"), "acc_prd")
        source = await service.provider.account(account)
        ref = source.get("reference_id")
        matches = (source.get("id") == account and source.get("type") == "route"
                   and source.get("mode", "live") == "live" and isinstance(ref, str)
                   and re.fullmatch(r"tk[a-f0-9]{18}", ref))

        async def bind(tx):
            if await tx.get(path) != hint:
                return
            request = record(await tx.get(REQUESTS + ref)) if matches else {}
            state = "unmatched"
            if request.get("uid"):
                onboarding = "tkLiveOnboarding/" + reference(request["uid"])
                row = record(await tx.get(onboarding))
                if (row.get("operation") == request.get("operation") and row.get("operation")
                        and request_reference(row["operation"]) == ref
                        and row.get("candidateAccountId", account) == account
                        and row.get("candidateProductId", product) == product
                        and not row.get("target") and not row.get("accountId")
                        and row.get("state") in ("sending", "review", "matching")):
                    # Status must still match phone, request, bank and fresh
                    # authenticated provider reads before it can activate.
                    if not row.get("candidateAccountId") or not row.get("candidateProductId"):
                        fields = {"candidateAccountId": account,
                                  "candidateProductId": product, "state": "matching"}
                        if row.get("phoneBinding") and row.get("nextBankCheckMs", 10**15) >= 10**15:
                            # A late reference must wake a parked check without
                            # waiting for the client to reopen the bank form.
                            fields["nextBankCheckMs"] = service.now()
                        tx.update(onboarding, fields)
                    state = "matched"
                elif record(row.get("target")).get("accountId") == account:
                    state = "already_bound"
            tx.update(path, {"dueAtMs": 10**15, "state": state})

        await service.store.transaction(bind)
    except Exception as error:
        report_failure(error, "route.discovery")

        async def delay(tx):
            if await tx.get(path) == hint:
                attempt = hint.get("attempt", 0) + 1
                tx.update(path, {"attempt": attempt, "state": "retry" if attempt < 10 else "review",
                                 "dueAtMs": service.now() + 60000 * min(2 ** attempt, 360)
                                 if attempt < 10 else 10**15})
        await service.store.transaction(delay)
