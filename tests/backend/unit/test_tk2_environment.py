"""Deployment isolation. No real network, Firebase clients or service accounts."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.api import finance, payments, registry, reminders, tk2, visit_payments
from backend.api.tk2_environment import PRODUCTION, PRODUCTION_SITE, STAGING, STAGING_SITE, target
from backend.api.transport import HttpResponse, bind_export


def test_production_inventory_excludes_test_handlers_and_requires_explicit_worker(monkeypatch):
    env = {"GCLOUD_PROJECT": PRODUCTION}
    monkeypatch.setattr(registry.os, "environ", env)
    test_names = set(finance.ENDPOINTS) | set(visit_payments.ENDPOINTS) | set(payments.ENDPOINTS)
    released = registry.endpoints()
    assert not test_names.intersection(released)
    assert "tkLiveFinanceWebhook" in released
    assert not set(reminders.ENDPOINTS).intersection(released)
    env["TK2_PRODUCTION_REMINDERS"] = "enabled"
    for project in (PRODUCTION, STAGING):
        env["GCLOUD_PROJECT"] = project
        released = registry.endpoints()
        worker = bind_export("tk2SendReminders", released["tk2SendReminders"])
        assert worker.__firebase_endpoint__.serviceAccountEmail == (
            f"tk2-reminder-worker@{project}.iam.gserviceaccount.com"
        )
        assert "serviceAccount" not in released["tk2RegisterReminders"].settings
        assert test_names.intersection(released) == (test_names if project == STAGING else set())
        assert ("tkLiveFinanceWebhook" in released) == (project == PRODUCTION)


@pytest.mark.parametrize("extra", [
    {"GOOGLE_CLOUD_PROJECT": STAGING},
    {"FIREBASE_CONFIG": '{"projectId":"trustkeyper-app-staging"}'},
    {"FIREBASE_CONFIG": "invalid"},
    {"FIRESTORE_EMULATOR_HOST": "localhost"},
    {"FUNCTIONS_EMULATOR": "true"},
])
def test_mixed_target_does_not_allow_live_or_sandbox(monkeypatch, extra):
    env = {"GCLOUD_PROJECT": PRODUCTION, "TK2_PRODUCTION_REMINDERS": "enabled", **extra}
    monkeypatch.setattr(registry.os, "environ", env)
    assert not target(env)
    assert not {"tk2FinanceBegin", "tkLiveFinanceWebhook", "tk2SendReminders",
                "tk2BeginVisitPayment", "beginRentPayment"}.intersection(registry.endpoints())
    with pytest.raises(reminders.ReminderError):
        reminders.service()


@pytest.mark.parametrize("project, url, expected", [
    (STAGING, PRODUCTION_SITE + "/", STAGING_SITE),
    (PRODUCTION, STAGING_SITE + "/", None),
    (PRODUCTION, "", None),
    (PRODUCTION, PRODUCTION_SITE + ".invalid/", None),
    (PRODUCTION, PRODUCTION_SITE + "/", PRODUCTION_SITE),
])
async def test_preview_never_fetches_another_projects_shell(monkeypatch, project, url, expected):
    monkeypatch.setattr(tk2.os, "environ", {"GCLOUD_PROJECT": project, "TK2_WEB_URL": url})
    monkeypatch.setattr(tk2, "initializeApp", lambda: SimpleNamespace(project_id=project))
    html = AsyncMock(return_value="<html><head></head><body></body></html>")
    shells = []
    monkeypatch.setattr(tk2, "_shell", lambda site: shells.append(site) or SimpleNamespace(html=html))
    listing = AsyncMock(return_value=None)
    monkeypatch.setattr(tk2, "PublicListingRepository", lambda: SimpleNamespace(read_public=listing))
    response = HttpResponse()
    await tk2.preview({"path": "/p/pabc123/privatehint"}, response)
    if not expected:
        assert response.status_code == 503
        assert not shells and not listing.called
    else:
        assert shells == [expected] and response.status_code == 200
        assert f"{expected}/p/pabc123" in response.body and "privatehint" not in response.body


async def test_admin_sdk_project_must_also_match(monkeypatch):
    monkeypatch.setattr(tk2.os, "environ", {"GCLOUD_PROJECT": PRODUCTION,
        "TK2_PRODUCTION_REMINDERS": "enabled", "TK2_WEB_URL": PRODUCTION_SITE + "/"})
    for module in (tk2, reminders):
        monkeypatch.setattr(module, "initializeApp", lambda: SimpleNamespace(project_id=STAGING))
    with pytest.raises(reminders.ReminderError):
        reminders.service()
    response = HttpResponse()
    await tk2.preview({}, response)
    assert response.status_code == 503


def test_invalid_discovery_aborts_before_partial_manifest(monkeypatch):
    from backend import bootstrap

    monkeypatch.setattr(bootstrap.os, "environ", {"GCLOUD_PROJECT": PRODUCTION, "GOOGLE_CLOUD_PROJECT": STAGING})
    with pytest.raises(RuntimeError, match="target"):
        bootstrap.build_exports()
    monkeypatch.setattr(bootstrap.os, "environ", {"GCLOUD_PROJECT": PRODUCTION})
    monkeypatch.setattr(bootstrap, "initializeApp", lambda: SimpleNamespace(project_id=STAGING))
    with pytest.raises(RuntimeError, match="target"):
        bootstrap.build_exports()
