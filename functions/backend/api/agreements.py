"""Review, approval, signed-copy, import and renewal API bindings."""

from backend.api.common import service_endpoint
from backend.api.options import STANDARD, DOCUMENT, IMPORT, COPY
from backend.domain.agreements.agreement_review import (
    createAgreementReviewService,
    ReviewError,
)
from backend.domain.agreements.agreement_approvals import (
    createAgreementApprovalService,
    ApprovalError,
)
from backend.domain.agreements.agreement_copies import (
    createAgreementCopyService,
    AgreementCopyError,
)
from backend.domain.agreements.agreement_imports import (
    createAgreementImportService,
    AgreementImportError,
)
from backend.domain.agreements.agreement_renewals import (
    createAgreementRenewalService,
    RenewalError,
)
from backend.infrastructure.files.agreement_copy_files import agreementCopyFiles
from backend.infrastructure.files.agreement_import_files import agreementImportFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.properties import AgreementImportRepository
from backend.infrastructure.repositories.records import RecordRepository


def review(request):
    identity = request.get("auth") or {}
    return createAgreementReviewService(
        {"uid": identity.get("uid"), "store": RecordRepository(stamp_updates=True)}
    )


def approval(request):
    return createAgreementApprovalService(
        {"auth": request.get("auth"), "store": RecordRepository()}
    )


def copies(request):
    return createAgreementCopyService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "files": agreementCopyFiles(getStorage()["bucket"]()),
        }
    )


def imports(request):
    return createAgreementImportService(
        {
            "auth": request.get("auth"),
            "store": AgreementImportRepository(),
            "files": agreementImportFiles(getStorage()["bucket"]()),
        }
    )


def renewal(request):
    return createAgreementRenewalService(
        {"auth": request.get("auth"), "store": RecordRepository()}
    )


ENDPOINTS = {}
for name, action in [
    ("requestAgreementReview", "submit"),
    ("recordAgreementReview", "record"),
]:
    ENDPOINTS[name] = service_endpoint(
        STANDARD,
        review,
        action,
        (ReviewError,),
        "Review could not be saved. Reopen the record and try again.",
    )
for name, action in [
    ("prepareAgreementApproval", "prepare"),
    ("readAgreementApproval", "read"),
    ("replyToAgreementApproval", "reply"),
]:
    ENDPOINTS[name] = service_endpoint(
        STANDARD,
        approval,
        action,
        (ApprovalError, ReviewError),
        "This reply could not be confirmed. Keep the page open and retry.",
    )
for name, action in [
    ("beginAgreementCopyUpload", "begin"),
    ("completeAgreementCopyUpload", "complete"),
    ("readAgreementCopy", "read"),
]:
    ENDPOINTS[name] = service_endpoint(
        COPY,
        copies,
        action,
        (AgreementCopyError, ReviewError),
        "This agreement copy could not be confirmed. Keep the file selected and retry.",
    )
for name, action in [
    ("beginAgreementImport", "begin"),
    ("completeAgreementImport", "complete"),
    ("listAgreementImports", "list"),
    ("readAgreementImport", "read"),
    ("recordAgreementImport", "record"),
    ("beginSignedAgreementImport", "beginSigned"),
]:
    ENDPOINTS[name] = service_endpoint(
        IMPORT,
        imports,
        action,
        (AgreementImportError,),
        "This agreement could not be processed. Keep the selected pages and retry.",
    )
ENDPOINTS["createAgreementRenewal"] = service_endpoint(
    STANDARD,
    renewal,
    "create",
    (RenewalError,),
    "Renewal could not be saved. Keep this page open and retry.",
)
