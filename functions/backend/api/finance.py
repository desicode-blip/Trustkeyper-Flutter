"""Staging-only finance entry points. No financial decisions in this layer."""

import os

from backend.api.tk2_environment import sandbox
from backend.api.common import execute, request_data
from backend.api.visit_payments import service as visit_service
from backend.api.options import DOCUMENT
from backend.api.transport import Endpoint, onCall, onRequest
from backend.domain.payments.finance.model import FinanceError
from backend.domain.payments.finance.service import FinanceService
from backend.infrastructure.firebase.payment_secrets import KEY_ID, KEY_SECRET, WEBHOOK_SECRET
from backend.infrastructure.payments.finance_test_provider import FinanceTestProvider
from backend.infrastructure.repositories.finance_records import FinanceRepository
from backend.shared.diagnostics import report_failure

SETTINGS = {**DOCUMENT, "timeoutSeconds": 180, "maxInstances": 1, "secrets": [KEY_ID, KEY_SECRET]}


def service():
    if not sandbox(os.environ):
        raise FinanceError("failed-precondition", "Finance is enabled on staging Test mode only.")
    return FinanceService(FinanceRepository(), FinanceTestProvider(KEY_ID.value, KEY_SECRET.value))


def callable_handler(action):
    async def handler(request):
        return await execute(lambda: getattr(service(), action)(request.get("auth"), request_data(request)),
            (FinanceError,), "Finance status is uncertain. Refresh before another payment or payout.",
            code="unavailable", label="finance." + action)
    return onCall(SETTINGS, handler)


async def webhook(request, response):
    if request["method"] != "POST":
        response.status(405).send("POST required")
        return
    try:
        result = await service().webhook(request["rawBody"], request["get"]("x-razorpay-signature"), WEBHOOK_SECRET.value)
        response.status(200).json(result)
    except Exception as error:
        expected = isinstance(error, FinanceError) and error.code in ("invalid-argument", "permission-denied")
        if not expected:
            report_failure(error, "finance.webhook")
        response.status(400 if expected else 503).json({"error": "Webhook not confirmed"})


async def reconcile_due(_):
    finance = service()
    visits = visit_service()
    # Keep the authenticated, Test-only schedule. One denied request must
    # not starve other visit refunds or otherwise eligible transfers.
    try:
        due = await finance.store.due_visit_refunds(finance.now(), 3)
        for visit_id in due:
            try:
                await visits.recover_refund(visit_id)
            except Exception as error:
                report_failure(error, "finance.visit_refund")
    except Exception as error:
        report_failure(error, "finance.pending_refunds")
    return await finance.process_due()


ENDPOINTS = {name: callable_handler(action) for name, action in (
    ("tk2FinanceCatalog", "catalog"), ("tk2FinanceCreateContract", "create_contract"),
    ("tk2FinanceOnboard", "onboard"), ("tk2FinanceBindSandbox", "bind_sandbox"),
    ("tk2FinanceCreateInvoice", "create_invoice"), ("tk2FinanceBegin", "begin"),
    ("tk2FinanceConfirm", "confirm"), ("tk2FinanceList", "list_records"), ("tk2FinanceStatus", "status"),
    ("tk2FinanceProcess", "process"), ("tk2FinanceRefund", "request_refund"),
    ("tk2FinanceRetryRefund", "retry_refund"), ("tk2FinanceReserve", "credit_test_reserve"),
    ("tk2FinanceRetryTransfer", "retry_transfer"),
    ("tk2FinanceAdoptVisit", "adopt_visit"),
    ("tk2FinanceSeedScenario", "seed_scenario"),
)}
ENDPOINTS["tk2FinanceWebhook"] = onRequest({**SETTINGS, "secrets": [KEY_ID, KEY_SECRET, WEBHOOK_SECRET]}, webhook)
ENDPOINTS["tk2FinanceReconcile"] = Endpoint("schedule", {**SETTINGS, "schedule": "every 5 minutes"}, reconcile_due)
