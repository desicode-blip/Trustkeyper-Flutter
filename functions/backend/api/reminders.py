"""Authenticated device subscription and IAM-only scheduled dispatch."""
import os
import re

from backend.api.common import execute, request_data
from backend.api.transport import Endpoint, onCall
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


def _worker_settings():
    # Firebase populates GCLOUD_PROJECT during function discovery. Only the
    # staging scheduler should use the dedicated messaging identity.
    project = os.getenv("GCLOUD_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT", "")
    if project == "trustkeyper-app-staging":
        return {"serviceAccount": f"tk2-reminder-worker@{project}.iam.gserviceaccount.com"}
    return {}


def service():
    project = os.getenv("GCLOUD_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT", "")
    if project != "trustkeyper-app-staging" and not project.startswith("demo-"):
        raise ReminderError("failed-precondition", "Staging only.")
    return ReminderService(ReminderRepository(), getMessaging()["sendEachForMulticast"])


async def register(request):
    return await execute(
        lambda: service().register(request.get("auth"), _registration_data(request)),
        (ReminderError,), "Unable to update reminders.", label="reminders.register",
    )


async def dispatch(_):
    await service().run()


ENDPOINTS = {
    "tk2RegisterReminders": onCall(
        {"region": "asia-south1", "maxInstances": 3, "invoker": "public"}, register
    ),
    "tk2SendReminders": Endpoint("schedule", {
        **_worker_settings(),
        "region": "asia-south1", "maxInstances": 1, "timeoutSeconds": 120,
        "schedule": "every 1 minutes",
    }, dispatch),
}
