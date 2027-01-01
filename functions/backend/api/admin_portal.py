"""Admin portal entry points. Access and rules live in the domain service."""

import os

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.tk2_environment import PRODUCTION, target
from backend.api.transport import onCall
from backend.domain.admin.accounts import AccountDesk
from backend.domain.admin.portal import AdminError
from backend.infrastructure.files.account_files import AccountFiles
from backend.infrastructure.firebase.auth import getAuth
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.identity.accounts import account_identity
from backend.infrastructure.repositories.accounts import AccountRepository
from backend.infrastructure.repositories.admin_portal import AdminFiles, AdminPortalRepository

SETTINGS = {**DOCUMENT, "timeoutSeconds": 60, "memory": "512MiB"}
# On live the portal has its own server account: it may change and delete logins,
# which the account shared by the other functions must not.
RUNTIME = "tk-admin-portal@trustkeyper.iam.gserviceaccount.com"
if target(os.environ) == PRODUCTION:
    SETTINGS["serviceAccount"] = RUNTIME
ACCOUNTS = ("save_account", "delete_account")


def desk(action):
    mode = "live" if target(os.environ) == PRODUCTION else "test"
    store = AdminPortalRepository(mode=mode)
    if action in ACCOUNTS:
        return AccountDesk(store, mode=mode, accounts=AccountRepository(), account_files=AccountFiles(getStorage()["bucket"]()),
                           identity={**account_identity(), "update": getAuth()["updateUser"]})
    return AccountDesk(store, AdminFiles(getStorage()["bucket"]()) if action == "file" else None, mode=mode)


def callable_handler(action):
    async def handler(request):
        def operation():
            return getattr(desk(action), action)(request.get("auth"), request_data(request))

        return await execute(operation, (AdminError,), "Something went wrong. Try again.", label="admin." + action)
    # Removing a person's photos and records can take longer than a read.
    return onCall({**SETTINGS, "timeoutSeconds": 300} if action == "delete_account" else SETTINGS, handler)


ENDPOINTS = {name: callable_handler(action) for name, action in (
    ("tk2AdminOverview", "overview"), ("tk2AdminBroker", "broker"), ("tk2AdminPerson", "person"),
    ("tk2AdminSaveBroker", "save_broker"), ("tk2AdminSaveCommission", "save_commission"),
    ("tk2AdminSaveAccount", "save_account"), ("tk2AdminDeleteAccount", "delete_account"), ("tk2AdminSaveTenant", "save_tenant"),
    ("tk2AdminSortProblem", "sort_problem"), ("tk2AdminFile", "file"),
)}
