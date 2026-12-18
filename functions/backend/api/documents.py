"""Broker document-request API; private file work stays in its adapter."""

from backend.api.common import service_endpoint
from backend.api.options import DOCUMENT
from backend.domain.documents.document_requests import (
    createDocumentRequestService,
    DocumentRequestError,
)
from backend.infrastructure.files.document_request_files import documentRequestFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.records import RecordRepository


def documents(request):
    repository = RecordRepository()
    return createDocumentRequestService(
        {
            "auth": request.get("auth"),
            "store": repository,
            "files": documentRequestFiles(
                repository.database, getStorage()["bucket"]()
            ),
        }
    )


ENDPOINTS = {
    name: service_endpoint(
        DOCUMENT,
        documents,
        action,
        (DocumentRequestError,),
        "Document request failed. Check your connection and retry.",
    )
    for name, action in [
        ("createDocumentRequest", "create"),
        ("readDocumentRequest", "read"),
        ("recordDocumentRequest", "record"),
        ("beginDocumentUpload", "begin"),
        ("completeDocumentUpload", "complete"),
    ]
}
