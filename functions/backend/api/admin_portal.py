"""Admin portal entry points. Access and rules live in the domain service."""

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.transport import onCall
from backend.domain.admin.portal import AdminError, AdminPortal
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.admin_portal import AdminFiles, AdminPortalRepository

SETTINGS = {**DOCUMENT, "timeoutSeconds": 60, "memory": "512MiB"}


def callable_handler(action):
    async def handler(request):
        def operation():
            files = AdminFiles(getStorage()["bucket"]()) if action == "file" else None
            return getattr(AdminPortal(AdminPortalRepository(), files), action)(request.get("auth"), request_data(request))

        return await execute(operation, (AdminError,), "Something went wrong. Try again.", label="admin." + action)
    return onCall(SETTINGS, handler)


ENDPOINTS = {name: callable_handler(action) for name, action in (
    ("tk2AdminOverview", "overview"), ("tk2AdminBroker", "broker"), ("tk2AdminSaveBroker", "save_broker"),
    ("tk2AdminSaveCommission", "save_commission"),
    ("tk2AdminSortProblem", "sort_problem"), ("tk2AdminFile", "file"),
)}
