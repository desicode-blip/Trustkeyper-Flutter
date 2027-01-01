"""The owner's homes, for the owner's page on the web and in the app. Read only."""

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.transport import onCall
from backend.domain.owners.homes import OwnerHomes, OwnerHomesError
from backend.infrastructure.repositories.owner_homes import OwnerHomesRepository


async def owner_homes(request):
    return await execute(lambda: OwnerHomes(OwnerHomesRepository()).read(request.get("auth"), request_data(request)),
                         (OwnerHomesError,), "Your homes could not be loaded. Try again.", label="owner.homes")


ENDPOINTS = {"readOwnerHomes": onCall({**DOCUMENT, "timeoutSeconds": 30}, owner_homes)}
