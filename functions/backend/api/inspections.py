"""Property inspection endpoints."""

from backend.api.common import service_endpoint
from backend.api.options import DOCUMENT
from backend.domain.inspections.property_inspections import (
    createInspectionService,
    InspectionError,
)
from backend.infrastructure.files.inspection_files import inspectionFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.records import RecordRepository


def inspections(request):
    return createInspectionService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "files": inspectionFiles(getStorage()["bucket"]()),
        }
    )


ENDPOINTS = {
    name: service_endpoint(
        DOCUMENT,
        inspections,
        action,
        (InspectionError,),
        "Photo check could not be completed. Keep this screen open and retry.",
    )
    for name, action in [
        ("listPropertyInspections", "list"),
        ("beginPropertyInspection", "begin"),
        ("submitPropertyInspection", "submit"),
        ("readPropertyInspectionPhoto", "readPhoto"),
        ("reviewPropertyInspection", "review"),
    ]
}
