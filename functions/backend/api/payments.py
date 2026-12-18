"""Test rent-checkout APIs and raw-byte webhook; no payment rules in handlers."""

from backend.api.common import service_endpoint
from backend.api.options import DOCUMENT
from backend.api.transport import onRequest
from backend.domain.payments.rent_payments import createRentPaymentService, PaymentError
from backend.infrastructure.payments.razorpay_test_provider import razorpayTestProvider
from backend.infrastructure.firebase.secrets import defineSecret
from backend.infrastructure.repositories.records import RecordRepository
from backend.shared.compat import resolve
from backend.shared.diagnostics import report_failure

KEY_ID = defineSecret("RAZORPAY_TEST_KEY_ID")
KEY_SECRET = defineSecret("RAZORPAY_TEST_KEY_SECRET")
WEBHOOK_SECRET = defineSecret("RAZORPAY_TEST_WEBHOOK_SECRET")
SETTINGS = {**DOCUMENT, "secrets": [KEY_ID, KEY_SECRET]}


def payments(request):
    return createRentPaymentService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "provider": razorpayTestProvider(KEY_ID.value(), KEY_SECRET.value()),
        }
    )


async def webhook(request, response):
    if request["method"] != "POST":
        response.status(405).send("POST required")
        return
    try:
        result = await resolve(
            payments(request)["webhook"](
                request["rawBody"],
                request["get"]("x-razorpay-signature"),
                WEBHOOK_SECRET.value(),
                request["get"]("x-razorpay-event-id"),
            )
        )
        response.status(200).json(result)
    except Exception as error:
        expected = isinstance(error, PaymentError) and error.code in (
            "permission-denied",
            "invalid-argument",
        )
        if not expected:
            report_failure(error, "webhook")
        response.status(400 if expected else 503).json(
            {"error": "Webhook not confirmed"}
        )


ENDPOINTS = {
    name: service_endpoint(
        SETTINGS,
        payments,
        action,
        (PaymentError,),
        "Payment status could not be confirmed. Check status before trying another payment.",
        code="unavailable",
    )
    for name, action in [
        ("quoteRentPayment", "quote"),
        ("beginRentPayment", "begin"),
        ("confirmRentPayment", "confirm"),
        ("reconcileRentPayment", "reconcile"),
    ]
}
ENDPOINTS["razorpayTestWebhook"] = onRequest(
    {**SETTINGS, "secrets": [KEY_ID, KEY_SECRET, WEBHOOK_SECRET]}, webhook
)
