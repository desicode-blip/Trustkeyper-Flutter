"""Broker/owner/tenant journey APIs; rendering and persistence are separate."""

import os
from functools import lru_cache

from backend.api.common import execute, request_data
from backend.api.tk2_environment import preview_site, target as firebase_target
from backend.infrastructure.firebase.app import initializeApp
from backend.api.presenters.tk2_preview import (
    tk2PreviewId,
    tk2PreviewTags,
    tk2PreviewPage,
)
from backend.api.transport import onCall, onRequest
from backend.domain.tk2.tk2 import createTk2Service, Tk2Error
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.infrastructure.files.tk2_files import createTk2FileFinalizer
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.hosting import HostedAppShell
from backend.infrastructure.repositories.records import RecordRepository
from backend.infrastructure.repositories.properties import PublicListingRepository
from backend.shared.compat import UNDEFINED, resolve
from backend.shared.diagnostics import report_failure

_base = {"region": "asia-south1", "invoker": "public", "maxInstances": 5}


async def confirm_visit(request):
    async def operation():
        service = createTk2Service({"store": RecordRepository(stamp_updates=True)})
        return await resolve(
            service["confirmVisit"](request.get("auth"), request.get("data"))
        )

    return await execute(
        operation,
        (Tk2Error, VisitPaymentError),
        "The visit could not be confirmed. Try again.",
        label="visit.confirm",
    )


async def finalize_file(request):
    async def operation():
        repository = RecordRepository()
        finalize = createTk2FileFinalizer(
            {"getRecord": repository.read, "bucket": getStorage()["bucket"]()}
        )
        data = request_data(request)
        path = data.get("path", UNDEFINED) if isinstance(data, dict) else UNDEFINED
        return await resolve(finalize(request.get("auth"), path))

    return await execute(
        operation,
        (Tk2Error,),
        "The file could not be saved. Try again.",
        label="file.finalize",
    )


@lru_cache(maxsize=2)
def _shell(site):
    return HostedAppShell(site)


async def preview(request, response):
    site = preview_site(os.environ)
    if not site or initializeApp().project_id != firebase_target(os.environ):
        response.status(503).set("Cache-Control", "no-store").send("Preview unavailable")
        return
    listing_id = tk2PreviewId(request["path"])
    listing = None
    try:
        if listing_id is not None:
            listing = await PublicListingRepository().read_public(listing_id)
            if listing is UNDEFINED:
                listing = None
    except Exception as error:
        report_failure(error, "preview.read")
        listing = None
    # A legacy share can contain a recipient-specific login hint in the
    # second path segment. Never include that hint in crawler metadata.
    canonical = f"{site}/p/{listing_id}" if listing_id else f"{site}/"
    tags = tk2PreviewTags(listing, canonical)
    try:
        page = tk2PreviewPage(await _shell(site).html(), tags)
        response.set("Cache-Control", "public, max-age=60, s-maxage=300").type(
            "html"
        ).send(page)
    except Exception as error:
        report_failure(error, "preview.shell")
        target = f"/#l-{listing_id}" if listing_id is not None else "/"
        response.set("Cache-Control", "no-cache").type("html").send(
            f'<!DOCTYPE html><html><head>\n    {tags}\n    <meta http-equiv="refresh" content="0; url={target}"></head><body><a href="{target}">Open</a></body></html>'
        )


ENDPOINTS = {
    "tk2ConfirmVisit": onCall({**_base, "timeoutSeconds": 20}, confirm_visit),
    "tk2FinalizeFile": onCall({**_base, "timeoutSeconds": 60}, finalize_file),
    "tk2Preview": onRequest(
        {**_base, "timeoutSeconds": 15, "memory": "256MiB"}, preview
    ),
}
