"""Repair reporting and approval/completion workflow API bindings."""

from backend.api.common import service_endpoint
from backend.api.options import DOCUMENT
from backend.domain.repairs.repair_reports import createRepairReportService, RepairError
from backend.domain.repairs.repair_workflow import (
    createRepairWorkflowService,
    RepairWorkflowError,
)
from backend.infrastructure.files.repair_report_files import repairReportFiles
from backend.infrastructure.files.repair_completion_files import repairCompletionFiles
from backend.infrastructure.firebase.storage import getStorage
from backend.infrastructure.repositories.records import RecordRepository


def reports(request):
    return createRepairReportService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "files": repairReportFiles(getStorage()["bucket"]()),
        }
    )


def workflow(request):
    return createRepairWorkflowService(
        {
            "auth": request.get("auth"),
            "store": RecordRepository(),
            "files": repairCompletionFiles(getStorage()["bucket"]()),
        }
    )


ENDPOINTS = {}
for name, action in [
    ("beginRepairReport", "begin"),
    ("submitRepairReport", "submit"),
    ("readRepairPhoto", "readPhoto"),
]:
    message = (
        "This private photo could not be opened. Try again."
        if action == "readPhoto"
        else "Report could not be saved. Keep this form open and retry."
    )
    settings = {**DOCUMENT, "concurrency": 1} if action == "readPhoto" else DOCUMENT
    ENDPOINTS[name] = service_endpoint(
        settings, reports, action, (RepairError,), message
    )
for name, action in [
    ("readRepair", "read"),
    ("createInspectionRepair", "fromPhoto"),
    ("recordRepairQuote", "quote"),
    ("approveRepairQuote", "approve"),
    ("scheduleRepairVisit", "schedule"),
    ("beginRepairCompletion", "beginCompletion"),
    ("completeRepair", "complete"),
    ("confirmRepairOutcome", "confirm"),
    ("readRepairEvidence", "readFile"),
]:
    settings = (
        {**DOCUMENT, "concurrency": 1}
        if action in ("complete", "readFile")
        else DOCUMENT
    )
    ENDPOINTS[name] = service_endpoint(
        settings,
        workflow,
        action,
        (RepairWorkflowError,),
        "This repair could not be saved. Keep the page open and retry.",
    )
