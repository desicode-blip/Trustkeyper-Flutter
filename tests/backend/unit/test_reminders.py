"""Scheduling never accepts recipient identities or copy from a client."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest
from firebase_functions.https_fn import FunctionsErrorCode, HttpsError

from backend.api import reminders as api
from backend.api.transport import Endpoint, bind_export
from backend.domain.notifications.reminders import (
    ALERTS, DEVICES, MINUTE, NEVER, ReminderError, ReminderService, queue_visit,
)

NOW = 1_800_000_000_000
AUTH = {"uid": "broker", "token": {"phone_number": "+919000000123", "firebase": {"sign_in_provider": "phone"}}}
DEVICE = {"token": "sample-token-for-synthetic-device", "visits": True, "slots": [NOW + MINUTE]}


def test_staging_reminder_worker_has_its_own_identity(monkeypatch):
    monkeypatch.setattr(api.os, "environ", {"GCLOUD_PROJECT": "trustkeyper-app-staging"})
    endpoint = api.ENDPOINTS["tk2SendReminders"]
    settings = {**endpoint.settings, **api.worker_settings()}
    worker = bind_export("tk2SendReminders", Endpoint("schedule", settings, api.dispatch))
    assert worker.__firebase_endpoint__.serviceAccountEmail == (
        "tk2-reminder-worker@trustkeyper-app-staging.iam.gserviceaccount.com"
    )
    assert "serviceAccount" not in api.ENDPOINTS["tk2RegisterReminders"].settings
    monkeypatch.setenv("GCLOUD_PROJECT", "demo-local")
    assert api.worker_settings() == {}
    monkeypatch.setenv("GCLOUD_PROJECT", "unrelated-project")
    assert api.worker_settings() == {}


class Store:
    def __init__(self):
        self.rows = {"tk2Brokers/broker": {"name": "Private name"}}
        self.lock = asyncio.Lock()

    async def transaction(self, fn):
        async with self.lock:
            return await fn(self)

    async def read(self, path):
        return deepcopy(self.rows.get(path))

    get = read

    def set(self, path, value):
        self.rows[path] = value

    def update(self, path, value):
        self.rows[path].update(value)

    async def due_ids(self, collection, now):
        return [k.split("/")[1] for k, v in self.rows.items()
                if k.startswith(collection + "/") and v["dueMs"] <= now]

    async def devices(self, uid):
        return [k.split("/")[1] for k, v in self.rows.items()
                if k.startswith(DEVICES + "/") and v.get("uid") == uid]


@pytest.fixture
def env():
    store = Store()
    clock = [NOW]
    sent = []
    async def send(payload):
        sent.append(payload)
        return {"responses": [{"success": True}]}
    visit = {"brokerUid": "broker", "status": "booked", "at": NOW + 120 * MINUTE}
    store.set("tk2Visits/visit", visit)
    queue_visit(store, "visit", visit, NOW)
    return SimpleNamespace(store=store, visit=visit, sent=sent, clock=clock,
                           service=ReminderService(store, send, lambda: clock[0]))


async def test_device_authorization_and_schedule_bounds(env):
    for auth, value in [(None, DEVICE), (AUTH, {}), (AUTH, {**DEVICE, "slots": [True]}),
                        (AUTH, {**DEVICE, "slots": [NOW] * 129})]:
        with pytest.raises(ReminderError):
            await env.service.register(auth, value)


@pytest.mark.parametrize("kind", ["Int64Value", "UInt64Value"])
async def test_callable_accepts_mobile_epoch_milliseconds(env, monkeypatch, kind):
    monkeypatch.setattr(api, "service", lambda: env.service)
    slot = {"@type": f"type.googleapis.com/google.protobuf.{kind}", "value": str(NOW + MINUTE)}
    data = {**DEVICE, "slots": [slot, NOW + MINUTE, NOW + 2 * MINUTE]}
    assert await api.register({"auth": AUTH, "data": data}) == {"registered": True}
    device, = [row for path, row in env.store.rows.items() if path.startswith(DEVICES + "/")]
    assert device["slots"] == [NOW + MINUTE, NOW + 2 * MINUTE]
    assert device["dueMs"] == NOW + MINUTE


async def test_callable_rejects_malformed_or_out_of_bounds_wrapped_times(env, monkeypatch):
    monkeypatch.setattr(api, "service", lambda: env.service)
    slot = {"@type": "type.googleapis.com/google.protobuf.Int64Value", "value": str(NOW + MINUTE)}
    for bad in (str(NOW + MINUTE), {**slot, "@type": "other"}, {**slot, "extra": True},
                {**slot, "value": True}, {**slot, "value": "1" * 5000},
                {**slot, "value": str(NOW + 1)}, {**slot, "value": str(NOW + 33 * 86400000)}):
        with pytest.raises(HttpsError) as error:
            await api.register({"auth": AUTH, "data": {**DEVICE, "slots": [bad]}})
        assert error.value.code == FunctionsErrorCode.INVALID_ARGUMENT
    assert not any(path.startswith(DEVICES + "/") for path in env.store.rows)


async def test_repeated_sweep_and_private_notification_payloads(env):
    await env.service.register(AUTH, {**DEVICE, "uid": "other", "body": "Private name"})
    await asyncio.gather(env.service.run(), env.service.run())
    assert len(env.sent) == 1 and "booked" in env.sent[0]["notification"]["body"]
    env.clock[0] += MINUTE
    await env.service.run()
    assert "reminder" in env.sent[-1]["notification"]["body"]
    env.clock[0] = NOW + 60 * MINUTE
    await env.service.run()
    await env.service.run()
    assert len(env.sent) == 3 and "hour" in env.sent[-1]["notification"]["body"]
    assert "Private name" not in str(env.sent)
    assert all(set(p["data"]) == {"kind", "screen", "category"} for p in env.sent)


@pytest.mark.parametrize("reason", ["logout", "switch", "mute", "closed", "missing", "stale"])
async def test_suppresses_stale_unauthorized_and_muted_alerts(env, reason):
    await env.service.register(AUTH, {**DEVICE, "slots": []})
    if reason == "logout":
        await env.service.register(AUTH, {**DEVICE, "remove": True})
    if reason == "switch":
        await env.service.register({**AUTH, "uid": "other"}, DEVICE)
    if reason == "mute":
        env.store.rows["tk2Brokers/broker"]["notify"] = {"off": ["visits"]}
    if reason == "closed":
        env.visit["status"] = "done"
    if reason == "missing":
        del env.store.rows["tk2Brokers/broker"]
    if reason == "stale":
        env.clock[0] += 35 * MINUTE
    await env.service.run()
    assert not env.sent


async def test_cancellation_drops_original_reminder_and_retry_targets_only_failures(env):
    await env.service.register(AUTH, DEVICE)
    await env.service.register(AUTH, {**DEVICE, "token": DEVICE["token"] + "2"})
    env.visit["status"] = "customerCancelled"
    queue_visit(env.store, "visit", env.visit, NOW)
    async def transient(payload):
        env.sent.append(payload)
        return {"responses": [{"success": len(env.sent) != 2}]}
    env.service.send = transient
    await env.service.run()
    env.clock[0] += 3 * MINUTE
    await env.service.run()
    notices = [p for p in env.sent if "cancelled" in p["notification"]["body"]]
    assert len(notices) == 3
    assert notices[-1]["tokens"] == notices[1]["tokens"]
    assert env.store.rows[ALERTS + "/visit_cancelled"]["dueMs"] == NEVER


async def test_invalid_token_is_retired(env):
    await env.service.register(AUTH, DEVICE)
    async def expired(_):
        return {"responses": [{"success": False, "error": {"code": "messaging/registration-token-not-registered"}}]}
    env.service.send = expired
    await env.service.run()
    assert await env.store.devices("broker") == []


@pytest.mark.parametrize("fields,kind", [
    (dict(status="customerCancelled"), "tenant_cancel"),
    (dict(status="noShow"), "tenant_cancel"),
    (dict(status="cancelled", penaltyVisitOwed=True), "waiver_due"),
    (dict(status="done", penaltyVisit=True), "waiver_used"),
    (dict(status="done", penaltyVisit=True, remainingPenaltyVisits=1), "more_waivers"),
    (dict(status="done"), "earned"),
    (dict(brokerAbsence="reported"), "absence"),
    (dict(brokerAbsence="rejected"), "review_closed"),
])
async def test_outcome_notification_is_delivered_once_and_opens_private_history(env, fields, kind):
    await env.service.register(AUTH, DEVICE)
    env.visit.update(allocationPolicy="gross_visit_v2", **fields)
    queue_visit(env.store, "visit", env.visit, NOW)
    await env.service.run()
    await env.service.run()
    update, = [p for p in env.sent if p["data"]["category"] == kind]
    assert update["data"] == {"kind": "tk2_reminder", "screen": "notifications", "category": kind}
    assert update["notification"]["body"]
