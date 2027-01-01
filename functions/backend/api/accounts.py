"""Account/profile/role endpoints. No Firestore queries or provider calls here."""

import time

from backend.api.common import service_endpoint
from backend.api.options import DOCUMENT, STANDARD
from backend.domain.accounts.account_closure import (
    AccountClosureError,
)
from backend.domain.accounts.account_deletion import AccountDeletion
from backend.domain.accounts.account_profile import (
    createAccountProfileService,
    AccountProfileError,
)
from backend.domain.accounts.account_roles import (
    createAccountRoleService,
    AccountRoleError,
)
from backend.domain.accounts.onboarding_approval import OnboardingApproval
from backend.infrastructure.files.account_files import AccountFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.identity.accounts import account_identity
from backend.infrastructure.repositories.accounts import AccountRepository
from backend.infrastructure.repositories.records import RecordRepository


def profile(request):
    return createAccountProfileService(
        {
            "auth": request.get("auth"),
            "store": AccountRepository(),
            "identity": account_identity(),
        }
    )


def closure(request):
    return AccountDeletion(
        request.get("auth"),
        AccountRepository(),
        account_identity(),
        AccountFiles(getStorage()["bucket"]()),
        now=lambda: int(time.time() * 1000),
    )


def approval(request):
    return OnboardingApproval(
        request.get("auth"),
        AccountRepository(),
        AccountFiles(getStorage()["bucket"]()).photo_saved,
        now=lambda: int(time.time() * 1000),
    )


def roles(request):
    return createAccountRoleService(
        {"auth": request.get("auth"), "store": RecordRepository()}
    )


_account_error = "Your account request could not be confirmed. Please retry."
_role_error = "This role could not be opened. Retry without logging out."
ENDPOINTS = {}
for name, factory, action in [
    ("readAccountProfile", profile, "read"),
    ("saveAccountProfile", profile, "save"),
    ("readAccountClosure", closure, "read"),
    ("closeAccount", closure, "close"),
    ("listAccountClosures", closure, "list"),
    ("finishAccountClosure", closure, "finish"),
    ("restoreClosedAccount", closure, "restore"),
]:
    ENDPOINTS[name] = service_endpoint(
        # Deleting a broker's photos and records can take longer than a read.
        DOCUMENT if action in ("close", "finish") else STANDARD,
        factory,
        action,
        (AccountProfileError, AccountClosureError),
        _account_error,
    )
ENDPOINTS["approveAfterOnboarding"] = service_endpoint(
    STANDARD,
    approval,
    "approve",
    (AccountClosureError,),
    "Your account could not be approved yet. Please retry.",
)
for name, action in [
    ("readAccountRoles", "read"),
    ("selectAccountRole", "select"),
    ("addAccountRole", "add"),
]:
    ENDPOINTS[name] = service_endpoint(
        STANDARD, roles, action, (AccountRoleError,), _role_error
    )
