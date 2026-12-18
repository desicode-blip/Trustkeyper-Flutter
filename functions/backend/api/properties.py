"""Owner property and listing lifecycle endpoints."""

from backend.api.common import service_endpoint
from backend.api.options import IMPORT
from backend.domain.properties.owner_properties import (
    createOwnerPropertyService,
    OwnerPropertyError,
)
from backend.domain.properties.owner_lifecycle import createOwnerLifecycleService
from backend.infrastructure.files.owner_contract_files import ownerContractFiles
from backend.infrastructure.files.owner_property_files import ownerPropertyFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.properties import OwnerPropertyRepository
from backend.infrastructure.repositories.records import RecordRepository


def properties(request):
    return createOwnerPropertyService(
        {
            "auth": request.get("auth"),
            "store": OwnerPropertyRepository(),
            "files": ownerPropertyFiles(getStorage()["bucket"]()),
        }
    )


def lifecycle(request):
    bucket = getStorage()["bucket"]()
    return createOwnerLifecycleService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "files": ownerContractFiles(bucket),
            "photos": ownerPropertyFiles(bucket),
        }
    )


ENDPOINTS = {}
for name, action in [
    ("listOwnerProperties", "list"),
    ("readOwnerProperty", "read"),
    ("saveOwnerPropertyStep", "save"),
    ("beginOwnerPropertyPhotos", "beginPhotos"),
    ("completeOwnerPropertyPhotos", "completePhotos"),
    ("readOwnerPropertyPhoto", "readPhoto"),
    ("requestOwnerPropertyPlan", "requestPlan"),
    ("recordOwnerPropertyCheck", "recordCheck"),
]:
    ENDPOINTS[name] = service_endpoint(
        IMPORT,
        properties,
        action,
        (OwnerPropertyError,),
        "Your property could not be saved. Keep this form open and retry.",
    )
for name, action in [
    ("beginOwnerContractUpload", "beginContract"),
    ("completeOwnerContractUpload", "completeContract"),
    ("readOwnerContract", "readContract"),
    ("changeOwnerPropertyLifecycle", "change"),
    ("readPublicOwnerListing", "readPublic"),
    ("enquireOwnerListing", "enquire"),
]:
    ENDPOINTS[name] = service_endpoint(
        IMPORT,
        lifecycle,
        action,
        (OwnerPropertyError,),
        "This property action was not confirmed. Refresh and retry.",
    )
