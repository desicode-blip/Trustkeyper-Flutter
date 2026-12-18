"""Shared callable dispatch; API modules choose services and public error text."""

from backend.api.transport import Endpoint, HttpsError
from backend.shared.compat import UNDEFINED, resolve
from backend.shared.diagnostics import report_failure


def request_data(request):
    value = request.get("data")
    return {} if value is None or value is UNDEFINED else value


async def execute(
    operation, known_errors, message, *, code="internal", label="request"
):
    try:
        return await resolve(operation())
    except known_errors as error:
        raise HttpsError(error.code, error.message) from None
    except Exception as error:
        report_failure(error, label)
        raise HttpsError(code, message) from None


def service_endpoint(
    settings, factory, action, known_errors, message, *, code="internal"
):
    async def handle(request):
        def operation():
            return factory(request)[action](request_data(request))

        return await execute(operation, known_errors, message, code=code, label=action)

    return Endpoint(
        "callable",
        settings,
        handle,
        {
            "api_module": factory.__module__,
            "factory": factory.__name__,
            "action": action,
        },
    )
