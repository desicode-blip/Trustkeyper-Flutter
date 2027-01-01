"""The team starts an owner's onboarding for a broker."""

import os

from backend.api.common import execute, request_data
from backend.api.options import DOCUMENT
from backend.api.tk2_environment import PRODUCTION, STAGING_SITE, target
from backend.api.transport import onCall
from backend.domain.admin.owner_links import OwnerLinks
from backend.domain.admin.portal import AdminError
from backend.infrastructure.repositories.owner_links import OwnerLinkRepository

# The same addresses as Tk2Cloud.webUrl in the app.
LIVE_SITE = "https://trustkeyper.com/visits"


async def owner_link(request):
    def operation():
        live = target(os.environ) == PRODUCTION
        desk = OwnerLinks(OwnerLinkRepository(), site=LIVE_SITE if live else STAGING_SITE + "/", live=live)
        return desk.create(request.get("auth"), request_data(request))

    return await execute(operation, (AdminError,), "The link could not be made. Try again.", label="admin.owner_link")


ENDPOINTS = {"tk2AdminOwnerLink": onCall({**DOCUMENT, "timeoutSeconds": 30}, owner_link)}
