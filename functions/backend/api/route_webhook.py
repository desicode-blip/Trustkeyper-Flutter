"""Production Route discovery endpoint with its own secret and create-only identity."""
import os
import time
from functools import cache

from backend.api.tk2_environment import PRODUCTION, target
from backend.api.transport import onRequest
from backend.domain.payments.finance.model import FinanceError
from backend.domain.payments.route_events import receive
from backend.infrastructure.firebase.app import initializeApp
from backend.infrastructure.repositories.live_visit_records import RouteInbox
from backend.shared.diagnostics import report_failure

SECRET = "TK_ROUTE_WEBHOOK_SECRET"
RUNTIME = "tk-route-inbox@trustkeyper.iam.gserviceaccount.com"


async def webhook(request, response):
    if request["method"] != "POST":
        return response.status(405).send("POST required")
    try:
        if (target(os.environ) != PRODUCTION or initializeApp().project_id != PRODUCTION
                or os.getenv("K_SERVICE") != "tkroutewebhook"):
            return response.status(503).send("Unavailable")
        await receive(RouteInbox(), raw=request["rawBody"],
                      signature=request["get"]("x-razorpay-signature"),
                      event_id=request["get"]("x-razorpay-event-id"),
                      secret=os.getenv(SECRET), now=lambda: int(time.time() * 1000))
    except FinanceError as exc:
        if exc.code in ("invalid-argument", "permission-denied"):
            return response.status(400).send("Invalid request")
        return response.status(503).send("Unavailable")
    except Exception as error:
        report_failure(error, "route.inbox")
        return response.status(503).send("Retry later")
    return response.status(200).json({"received": True})


@cache
def secret():
    from backend.infrastructure.firebase.secrets import defineSecret
    return defineSecret(SECRET)


def endpoints(env):
    if target(env) != PRODUCTION:
        return {}
    return {"tkRouteWebhook": onRequest({
        "region": "asia-south1", "serviceAccount": RUNTIME, "maxInstances": 2,
        "timeoutSeconds": 15, "memory": "256MiB", "invoker": "public",
        "secrets": [secret()]}, webhook)}
