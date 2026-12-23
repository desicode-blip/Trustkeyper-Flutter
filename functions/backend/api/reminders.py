"""Authenticated device subscription and IAM-only scheduled dispatch."""
import os

from backend.api.common import execute, request_data
from backend.api.transport import Endpoint, onCall
from backend.domain.notifications.reminders import ReminderError, ReminderService
from backend.infrastructure.firebase.messaging import getMessaging
from backend.infrastructure.repositories.notifications import ReminderRepository


def service():
    project = os.getenv("GCLOUD_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT", "")
    if project != "trustkeyper-app-staging" and not project.startswith("demo-"):
        raise ReminderError("failed-precondition", "Staging only.")
    return ReminderService(ReminderRepository(), getMessaging()["sendEachForMulticast"])


async def register(request):
    return await execute(
        lambda: service().register(request.get("auth"), request_data(request)),
        (ReminderError,), "Unable to update reminders.", label="reminders.register",
    )


async def dispatch(_):
    await service().run()


ENDPOINTS = {
    "tk2RegisterReminders": onCall(
        {"region": "asia-south1", "maxInstances": 3, "invoker": "public"}, register
    ),
    "tk2SendReminders": Endpoint("schedule", {
        "region": "asia-south1", "maxInstances": 1, "timeoutSeconds": 120,
        "schedule": "every 1 minutes",
    }, dispatch),
}
