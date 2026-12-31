"""Direct tenant-to-owner rent. No payment provider, secret or money movement."""

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.transport import onCall
from backend.domain.admin.portal import AdminError, AdminPortal
from backend.domain.payments.direct_rent.model import DirectRentError
from backend.domain.payments.direct_rent.office import RentOffice
from backend.domain.payments.direct_rent.service import DirectRent
from backend.infrastructure.repositories.direct_rent import DirectRentRepository

SETTINGS = {**DOCUMENT, "timeoutSeconds": 60}
MESSAGE = "We could not save or load this. Check the payment status before you pay again."


def enabled(env, sandbox):
    """Staging always has the functions. Production needs this explicit setting as well."""
    return sandbox or env.get("TK2_DIRECT_RENT") == "enabled"


def callable_handler(office, action):
    async def handler(request):
        def operation():
            store = DirectRentRepository()
            service = RentOffice(store, AdminPortal(store).admin) if office else DirectRent(store)
            return getattr(service, action)(request.get("auth"), request_data(request))

        return await execute(operation, (DirectRentError, AdminError), MESSAGE, code="unavailable", label="rent." + action)
    return onCall(SETTINGS, handler)


ENDPOINTS = {name: callable_handler(name.startswith("tkRentAdmin"), action) for name, action in (
    ("tkRentHome", "home"), ("tkRentProposePayee", "propose_payee"), ("tkRentAnswerPayee", "answer_payee"),
    ("tkRentBegin", "begin"), ("tkRentReport", "report"), ("tkRentConfirm", "confirm"),
    ("tkRentAdminOverview", "overview"), ("tkRentAdminSettings", "save_settings"), ("tkRentAdminSaveHome", "save_home"),
    ("tkRentAdminEndHome", "end_home"), ("tkRentAdminAddPayee", "add_payee"), ("tkRentAdminCheckPayee", "check_payee"),
    ("tkRentAdminUsePayee", "use_payee"), ("tkRentAdminSortPayment", "sort_payment"),
)}
