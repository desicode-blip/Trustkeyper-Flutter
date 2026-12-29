"""Production-only visit callable and private scheduler, separate from Test finance."""
import asyncio
import os
import re
from functools import cache

from backend.api.common import execute, request_data
from backend.shared.diagnostics import provider_event
from backend.api.tk2_environment import PRODUCTION, target
from backend.api.transport import Endpoint, onCall
from backend.domain.payments.finance.model import FinanceError, require
from backend.domain.payments.live_recovery import reconcile
from backend.domain.payments.live_onboarding import refresh_pending
from backend.domain.payments.route_events import recover
from backend.domain.payments.live_visits import LiveVisits
from backend.domain.payments.visit_payments import VisitPaymentError, record
from backend.domain.tk2.tk2 import Tk2Error
from backend.infrastructure.firebase.app import initializeApp
from backend.infrastructure.payments.visit_live_provider import LiveVisitProvider
from backend.infrastructure.repositories.live_visit_records import LiveVisitRecords

RUNTIME = "tk-live-visits@trustkeyper.iam.gserviceaccount.com"
ACTIONS = ("onboard", "change_bank", "bank_status", "verify_broker", "history", "my_listings", "listing", "publish", "begin", "confirm", "status", "abandon", "cancel", "complete", "receipt")


def service():
    require(target(os.environ) == PRODUCTION and initializeApp().project_id == PRODUCTION
            and os.getenv("TK_LIVE_VISIT_EGRESS") == "tk-razorpay-egress"
            and os.getenv("K_SERVICE") in ("tklivevisits", "tklivevisitrecovery"),
            "Live visits are unavailable.", "unavailable")
    return LiveVisits(LiveVisitRecords(), LiveVisitProvider(
        os.getenv("RAZORPAY_LIVE_KEY_ID"), os.getenv("RAZORPAY_LIVE_KEY_SECRET"),
        penny_from=os.getenv("TK_ROUTE_PENNY_TEST_FROM"),
        penny_registration=os.getenv("TK_ROUTE_PENNY_REGISTRATION"),
        reviewed_credit=os.getenv("TK_ROUTE_REVIEWED_CREDIT"),
        mandatory_from=os.getenv("TK_ROUTE_MANDATORY_PENNY_FROM")))


def _visit_numbers(action, data):
    """Decode Firebase mobile Longs only for the three integer visit inputs."""
    fields = {"publish": ("fee",), "begin": ("expectedAmountPaise", "at")}
    result = data.copy()
    for key in fields.get(action, ()):
        value = data.get(key)
        # Python's callable SDK leaves these wrappers intact. All supported
        # amounts and timestamps fit in 14 digits. Domain limits still apply.
        if (isinstance(value, dict) and value.keys() == {"@type", "value"}
                and value["@type"] in ("type.googleapis.com/google.protobuf.Int64Value",
                                       "type.googleapis.com/google.protobuf.UInt64Value")
                and isinstance(value["value"], str)
                and re.fullmatch(r"0|[1-9][0-9]{0,13}", value["value"])):
            result[key] = int(value["value"])
    return result


async def handle(request):
    async def operation():
        data = record(request_data(request))
        action = data.get("action")
        require(action in ACTIONS, "Unknown visit action.", "invalid-argument")
        auth = request.get("auth")
        try:
            LiveVisits.identity(auth)
            return await getattr(service(), action)(auth, _visit_numbers(action, data))
        except VisitPaymentError as exc:
            if action in ("confirm", "status") and exc.code == "permission-denied":
                # Log only a fixed category, never the signature or user/order details.
                category = {
                    "Verify your own phone before booking.": "phone",
                    "This payment does not belong to your account.": "ownership",
                    "Payment signature could not be verified.": "signature",
                }.get(exc.message, "access")
                provider_event("visit." + action, error_type=category)
            raise

    return await execute(operation, (VisitPaymentError, FinanceError, Tk2Error),
                         "Check your booking status before paying again.",
                         code="unavailable", label="live.visit")


async def worker(_):
    visits = service()
    jobs = await visits.store.due(visits.now())
    if not jobs and visits.now() < int(os.getenv("TK_PREFLIGHT_UNTIL_MS", "0")):
        # Short rollout check, read-only. Never log provider responses.
        await visits.provider.request("orders?count=1")
        await visits.provider.request("transfers?count=1")
        print("Live visit network, credentials and Route reads verified.", flush=True)
    for ref in jobs:
        await reconcile(visits, ref)
    # No outbound calls in the public webhook. Resolve missing account
    # references here using the existing restricted production network.
    if os.getenv("TK_ROUTE_RECOVERY") == "enabled":
        accounts = await visits.store.route_hints(visits.now())
        await asyncio.gather(*(recover(visits, account) for account in accounts))
        brokers = await visits.store.bank_checks(visits.now())
        # One unavailable account must not block the existing settlement job.
        outcomes = await asyncio.gather(*(refresh_pending(visits, uid) for uid in brokers),
                                        return_exceptions=True)
        if any(isinstance(result, Exception) for result in outcomes):
            provider_event("razorpay.route", error_type="bank_retry_incomplete")


@cache
def _secrets():
    from backend.infrastructure.firebase.secrets import defineSecret
    return [defineSecret(name) for name in ("RAZORPAY_LIVE_KEY_ID", "RAZORPAY_LIVE_KEY_SECRET")]


def endpoints(env):
    if target(env) != PRODUCTION or env.get("TK_LIVE_VISIT_EGRESS") != "tk-razorpay-egress":
        return {}
    settings = {"region": "asia-south1", "serviceAccount": RUNTIME, "maxInstances": 2,
                "memory": "512MiB", "secrets": _secrets(), "timeoutSeconds": 120}
    return {
        "tkLiveVisits": onCall({**settings, "invoker": "public"}, handle),
        "tkLiveVisitRecovery": Endpoint("schedule", {**settings, "maxInstances": 1,
            "timeoutSeconds": 540, "schedule": "every 5 minutes"}, worker),
    }
