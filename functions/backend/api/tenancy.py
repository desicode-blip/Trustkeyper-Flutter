"""Tenancy, move-out and tenant setup API bindings."""

from backend.api.common import service_endpoint
from backend.api.options import STANDARD, DOCUMENT
from backend.domain.tenancy.tenancy_workflow import createTenancyService, TenancyError
from backend.domain.tenancy.move_out_workflow import createMoveOutService, MoveOutError
from backend.domain.tenancy.tenant_setup import (
    createTenantSetupService,
    TenantSetupError,
)
from backend.infrastructure.repositories.accounts import TenantSetupRepository
from backend.infrastructure.repositories.records import RecordRepository


def tenancy(request):
    return createTenancyService(
        {"auth": request.get("auth"), "store": RecordRepository()}
    )


def move_out(request):
    repository = RecordRepository()
    return createMoveOutService(
        {
            "auth": request.get("auth"),
            "store": repository,
            "tenancy": createTenancyService(
                {"auth": request.get("auth"), "store": repository}
            ),
        }
    )


def setup(request):
    return createTenantSetupService(
        {"auth": request.get("auth"), "store": TenantSetupRepository()}
    )


ENDPOINTS = {}
for name, action, settings in [
    ("readTenancy", "read", DOCUMENT),
    ("recordTenancyAction", "record", DOCUMENT),
    ("issueKeyConfirmationCode", "issueCode", STANDARD),
]:
    ENDPOINTS[name] = service_endpoint(
        settings,
        tenancy,
        action,
        (TenancyError,),
        "This home could not be updated. Keep the form open and retry.",
    )
for name, action, settings in [
    ("readMoveOut", "read", DOCUMENT),
    ("recordMoveOutAction", "record", DOCUMENT),
    (
        "issueKeyReturnCode",
        "issueCode",
        {**STANDARD, "cpu": "gcf_gen1", "concurrency": 1, "memory": "256MiB"},
    ),
]:
    ENDPOINTS[name] = service_endpoint(
        settings,
        move_out,
        action,
        (MoveOutError, TenancyError),
        "Move-out could not be updated. Keep this form open and retry.",
    )
for name, action in [
    ("readTenantSetup", "read"),
    ("recordTenantSetup", "record"),
    ("listTenantSetupRequests", "list"),
    ("resolveTenantSetupRequest", "resolve"),
]:
    ENDPOINTS[name] = service_endpoint(
        STANDARD,
        setup,
        action,
        (TenantSetupError,),
        "Your confirmation could not be saved. Please try again.",
    )
