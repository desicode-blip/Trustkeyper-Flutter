"""Separate production webhook. No API credentials, client endpoints or money writes."""

import os
import time

from backend.api.options import STANDARD
from backend.api.transport import onRequest
from backend.domain.payments.finance.live_events import receive
from backend.domain.payments.finance.model import FinanceError
from backend.infrastructure.firebase.app import initializeApp
from backend.infrastructure.repositories.records import RecordRepository
from backend.shared.diagnostics import report_failure


def production(env):
    targets = [env[key] for key in ("GCLOUD_PROJECT", "GOOGLE_CLOUD_PROJECT") if env.get(key)]
    return (bool(targets) and set(targets) == {"trustkeyper"}
            and not any(value for key, value in env.items()
                        if key.endswith("_EMULATOR_HOST") or key == "FUNCTIONS_EMULATOR"))


async def webhook(request, response):
    if request["method"] != "POST":
        response.status(405).send("POST required")
        return
    try:
        if not production(os.environ) or initializeApp().project_id != "trustkeyper":
            response.status(503).send("Unavailable")
            return
        await receive(RecordRepository(), raw=request["rawBody"],
                      signature=request["get"]("x-razorpay-signature"),
                      event_id=request["get"]("x-razorpay-event-id"),
                      secret=os.getenv("RAZORPAY_LIVE_WEBHOOK_SECRET"),
                      merchant=os.getenv("RAZORPAY_LIVE_MERCHANT_ACCOUNT"),
                      now=lambda: int(time.time() * 1000))
    except Exception as error:
        if isinstance(error, FinanceError) and error.code in ("invalid-argument", "permission-denied"):
            response.status(400).send("Invalid request")
            return
        report_failure(error, "live_finance.webhook")
        response.status(503).send("Retry later")
        return
    response.status(200).json({"received": True})


def endpoints(env):
    if not production(env):
        return {}
    from backend.infrastructure.firebase.secrets import defineSecret

    secrets = [defineSecret("RAZORPAY_LIVE_WEBHOOK_SECRET"), defineSecret("RAZORPAY_LIVE_MERCHANT_ACCOUNT")]
    return {"tkLiveFinanceWebhook": onRequest(
        {**STANDARD, "maxInstances": 1, "secrets": secrets}, webhook)}
