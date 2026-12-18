from backend.api.common import service_endpoint
from backend.api.options import STANDARD
from backend.domain.accounts.manager_callbacks import (
    createManagerCallbackService,
    ManagerCallbackError,
)
from backend.infrastructure.identity.accounts import phone_for_user
from backend.infrastructure.repositories.records import RecordRepository


def callbacks(request):
    return createManagerCallbackService(
        {
            "auth": request.get("auth"),
            "phoneForUser": phone_for_user,
            "store": RecordRepository(order_field="updatedAtMs"),
        }
    )


ENDPOINTS = {
    name: service_endpoint(
        STANDARD,
        callbacks,
        action,
        (ManagerCallbackError,),
        "The callback could not be saved. Keep the page open and retry.",
    )
    for name, action in [
        ("readManagerCallback", "read"),
        ("listManagerCallbacks", "list"),
        ("recordManagerCallback", "record"),
    ]
}
