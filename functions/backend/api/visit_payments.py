"""Visit payment API composition; financial policy stays in the domain."""

import os

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.transport import onCall, onRequest
from backend.domain.payments.visit_payments import (
    VisitPaymentError,
    VisitPaymentService,
)
from backend.infrastructure.firebase.payment_secrets import (
    KEY_ID,
    KEY_SECRET,
    WEBHOOK_SECRET,
)
from backend.infrastructure.payments.visit_test_provider import (
    RazorpayVisitTestProvider,
)
from backend.infrastructure.repositories.records import RecordRepository
from backend.shared.diagnostics import report_failure

SETTINGS = {**DOCUMENT, "timeoutSeconds": 90, "secrets": [KEY_ID, KEY_SECRET]}


def service():
    project = os.environ.get("GCLOUD_PROJECT") or os.environ.get(
        "GOOGLE_CLOUD_PROJECT", ""
    )
    if project != "trustkeyper-app-staging" and not project.startswith("demo-"):
        raise VisitPaymentError(
            "failed-precondition", "Visit checkout is enabled on staging only."
        )
    return VisitPaymentService(
        RecordRepository(), RazorpayVisitTestProvider(KEY_ID.value, KEY_SECRET.value)
    )


def callable_handler(action):
    async def handler(request):
        async def operation():
            return await getattr(service(), action)(
                request.get("auth"), request_data(request)
            )

        return await execute(
            operation,
            (VisitPaymentError,),
            "Payment status is uncertain. Check status before paying again.",
            code="unavailable",
            label=f"visit.payment.{action}",
        )

    return onCall(SETTINGS, handler)


async def webhook(request, response):
    if request["method"] != "POST":
        response.status(405).send("POST required")
        return
    try:
        result = await service().webhook(
            request["rawBody"],
            request["get"]("x-razorpay-signature"),
            WEBHOOK_SECRET.value,
        )
        response.status(200).json(result)
    except Exception as error:
        expected = isinstance(error, VisitPaymentError) and error.code in (
            "permission-denied",
            "invalid-argument",
        )
        if not expected:
            report_failure(error, "visit.payment.webhook")
        response.status(400 if expected else 503).json(
            {"error": "Webhook not confirmed"}
        )


ENDPOINTS = {
    "tk2BeginVisitPayment": callable_handler("begin"),
    "tk2VisitPaymentStatus": callable_handler("status"),
    "tk2ConfirmVisitPayment": callable_handler("confirm"),
    "tk2CancelVisit": callable_handler("cancel"),
    "tk2AbandonVisitPayment": callable_handler("abandon"),
    "tk2RazorpayTestWebhook": onRequest(
        {**SETTINGS, "secrets": [KEY_ID, KEY_SECRET, WEBHOOK_SECRET]}, webhook
    ),
}
