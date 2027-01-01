"""Authenticated device subscription and IAM-only scheduled dispatch."""
import os
import re

from backend.api.common import execute, request_data
from backend.api.transport import Endpoint, onCall, onDocumentCreated
from backend.api.tk2_environment import PRODUCTION, STAGING, reminders_enabled, target
from backend.infrastructure.firebase.app import initializeApp
from backend.domain.notifications.reminders import ReminderError, ReminderService
from backend.infrastructure.firebase.messaging import getMessaging
from backend.infrastructure.repositories.notifications import ReminderRepository

_MOBILE_INTEGERS = (
    "type.googleapis.com/google.protobuf.Int64Value",
    "type.googleapis.com/google.protobuf.UInt64Value",
)


def _slot_millis(slot):
    # Android wraps Long values on the wire. Python's callable SDK leaves
    # those objects in request.data. The domain still checks minute and range.
    if (isinstance(slot, dict) and slot.keys() == {"@type", "value"}
            and slot["@type"] in _MOBILE_INTEGERS
            and isinstance(slot["value"], str)
            and re.fullmatch(r"[0-9]{1,19}", slot["value"])):
        return int(slot["value"])
    return slot


def _registration_data(request):
    data = request_data(request)
    slots = data.get("slots") if isinstance(data, dict) else None
    if isinstance(slots, list) and len(slots) <= 128:
        return {**data, "slots": [_slot_millis(slot) for slot in slots]}
    return data


def bank_channels():
    if target(os.environ) != PRODUCTION or not reminders_enabled(os.environ):
        return set()
    return {"email", "sms", "push"}.intersection(os.getenv("TK_BANK_ALERTS", "").split(","))


def worker_settings():
    project = target(os.environ)
    if project in (STAGING, PRODUCTION) and reminders_enabled(os.environ):
        settings = {"serviceAccount": f"tk2-reminder-worker@{project}.iam.gserviceaccount.com"}
        channels = bank_channels()
        names = []
        if "email" in channels:
            names.append("RESEND_API_KEY")
        if "sms" in channels:
            names.extend(["MSG91_AUTH_KEY", "MSG91_BANK_VERIFIED_TEMPLATE_ID"])
        if channels:
            # Public device registration must never inherit mail or contact access.
            settings["serviceAccount"] = f"tk2-private-alerts@{project}.iam.gserviceaccount.com"
            if names:
                settings["secrets"] = names
        return settings
    return {}


def service():
    if not reminders_enabled(os.environ) or initializeApp().project_id != target(os.environ):
        raise ReminderError("failed-precondition", "Reminders unavailable for this project.")
    return ReminderService(ReminderRepository(), getMessaging()["sendEachForMulticast"])


async def register(request):
    return await execute(
        lambda: service().register(request.get("auth"), _registration_data(request)),
        (ReminderError,), "Unable to update reminders.", label="reminders.register",
    )


async def dispatch(_):
    reminders = service()
    await reminders.run()
    channels = bank_channels()
    if channels:
        from backend.domain.notifications.bank_alerts import BankAlerts
        from backend.infrastructure.bank_messages import deliver, verified_contact

        await BankAlerts(reminders.store, verified_contact, deliver, channels=channels,
                         push=reminders.send_bank_alert).run()


async def owner_house(event):
    await service().queue_owner_house(event["params"]["listingId"])


ENDPOINTS = {
    "tk2RegisterReminders": onCall(
        {"region": "asia-south1", "maxInstances": 3, "invoker": "public"}, register
    ),
    "tk2SendReminders": Endpoint("schedule", {
        "region": "asia-south1", "maxInstances": 1, "timeoutSeconds": 120,
        "schedule": "every 1 minutes",
    }, dispatch),
    # Created once, when the owner submits; the worker above sends the alert.
    "tk2OwnerHouseAlert": onDocumentCreated({
        "document": "tk2Private/{listingId}", "region": "asia-south1", "retry": True, "maxInstances": 3,
    }, owner_house),
}
