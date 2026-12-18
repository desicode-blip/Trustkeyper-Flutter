"""Account/profile/role endpoints. No Firestore queries or provider calls here."""

from backend.api.common import service_endpoint
from backend.api.options import STANDARD
from backend.domain.accounts.account_closure import (
    createAccountClosureService,
    AccountClosureError,
)
from backend.domain.accounts.account_profile import (
    createAccountProfileService,
    AccountProfileError,
)
from backend.domain.accounts.account_roles import (
    createAccountRoleService,
    AccountRoleError,
)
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
    return createAccountClosureService(
        {
            "auth": request.get("auth"),
            "store": AccountRepository(),
            "identity": account_identity(),
        }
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
        STANDARD,
        factory,
        action,
        (AccountProfileError, AccountClosureError),
        _account_error,
    )
for name, action in [
    ("readAccountRoles", "read"),
    ("selectAccountRole", "select"),
    ("addAccountRole", "add"),
]:
    ENDPOINTS[name] = service_endpoint(
        STANDARD, roles, action, (AccountRoleError,), _role_error
    )
