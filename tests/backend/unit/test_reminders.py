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


async def test_pending_bank_registers_without_a_workspace_and_preserves_mutes(env):
    env.store.rows.pop("tk2Brokers/broker")
    form = {"token": DEVICE["token"], "expectedUid": "broker", "bankOnly": True}
    with pytest.raises(ReminderError):
        await env.service.register(AUTH, {**form, "expectedUid": "other"})
    assert await env.service.register(AUTH, form) == {"registered": True, "bankAlerts": True}
    device, = await env.store.devices("broker")
    assert await env.service.send_bank_alert(device, "broker", "event") == "accepted"
    message, = env.sent
    assert message["data"] == {"kind": "tk2_reminder", "category": "bank_verified", "screen": "notifications"}
    assert message["android"]["priority"] == "high"
    assert "verified" in message["notification"]["body"]
    assert AUTH["token"]["phone_number"] not in str(message)
    await env.service.register(AUTH, {**DEVICE, "bankAlerts": False})
    assert (await env.service.register(AUTH, form))["bankAlerts"] is False
    stored = await env.store.read(f"{DEVICES}/{device}")
    assert stored["slots"] == DEVICE["slots"] and stored["visits"] is True
    assert await env.service.send_bank_alert(device, "broker", "event") == "skipped"
    assert len(env.sent) == 1


@pytest.mark.parametrize("reason", ["expired", "logout", "switch", "invalid"])
async def test_bank_alert_device_safety(env, reason):
    await env.service.register(AUTH, {**DEVICE, "bankOnly": True})
    device, = await env.store.devices("broker")
    if reason == "expired":
        env.clock[0] += 33 * 1440 * MINUTE
    if reason == "logout":
        await env.service.register(AUTH, {**DEVICE, "remove": True})
    if reason == "switch":
        await env.service.register({**AUTH, "uid": "other"}, {**DEVICE, "bankOnly": True})
    if reason == "invalid":
        async def invalid(payload):
            return {"responses": [{"success": False, "error": {"code": "messaging/registration-token-not-registered"}}]}
        env.service.send = invalid
    assert await env.service.send_bank_alert(device, "broker", "event") == "skipped"
    if reason == "invalid":
        assert not await env.store.devices("broker")
    assert not env.sent


async def test_push_retries_only_failed_device_and_stops_after_change(env):
    from backend.domain.notifications.bank_alerts import BankAlerts, queue_verified
    store = env.store
    store.set("users/broker", {"roles": ["broker"], "approvalStatus": "approved"})
    store.set("tkLiveRouteOwners/acc_Test", {"uid": "broker", "mode": "live"})
    bank = {"uid": "broker", "role": "broker", "mode": "live", "approved": True,
            "ownershipVerified": True, "accountId": "acc_Test", "productId": "acc_prd_Test",
            "settlementAccountId": "sa_Test", **queue_verified(store, "broker", NOW)}
    store.set("tkLiveBeneficiaries/broker", bank)
    sent = []
    async def push(device, uid, event):
        sent.append(device)
        return "retry" if device == "bad" else "accepted"
    async def devices(uid):
        return ["good", "bad"]
    store.devices = devices
    worker = BankAlerts(store, None, None, lambda: env.clock[0], channels={"push"}, push=push)
    await asyncio.gather(worker.run(), worker.run())
    assert sent == ["good", "bad"]
    env.clock[0] += 3 * MINUTE
    await worker.run()
    assert sent == ["good", "bad", "bad"]
    bank["approved"] = False
    env.clock[0] += 6 * MINUTE
    await worker.run()
    assert len(sent) == 3


async def test_bank_notification_is_os_visible_and_short_lived(monkeypatch):
    from backend.infrastructure.firebase import messaging as transport
    messages = []
    def simulate(message):
        messages.append(message)
        return SimpleNamespace(responses=[SimpleNamespace(success=True, exception=None)])
    monkeypatch.setattr(transport.messaging, "send_each_for_multicast", simulate)
    await transport.getMessaging()["sendEachForMulticast"]({
        "tokens": [DEVICE["token"]], "data": {"category": "bank_verified"},
        "notification": {"title": "TrustKeyper", "body": "Payout bank verified"},
        "android": {"priority": "high", "notification": {"tag": "bank-event"}}})
    message, = messages
    assert message.notification.body == "Payout bank verified"
    assert message.apns.headers["apns-push-type"] == "alert"
    assert message.android.ttl == 3600 and message.android.notification.tag == "bank-event"


async def test_owner_house_rings_the_agent_once_and_follows_its_own_setting(env):
    await env.service.register(AUTH, {**DEVICE, "visits": False, "slots": []})
    env.store.rows = {k: v for k, v in env.store.rows.items() if not k.startswith(ALERTS)}
    # A house the agent added has no owner invite: no alert.
    env.store.set("tk2Private/own", {"brokerUid": "broker"})
    await env.service.queue_owner_house("own")
    env.store.set("tk2Private/house", {"brokerUid": "broker", "ownerUid": "owner", "inviteId": "invite"})
    await env.service.queue_owner_house("house")
    await env.service.run()
    await env.service.queue_owner_house("house")
    await env.service.run()
    assert [p["data"]["category"] for p in env.sent] == ["owner_house"]
    env.store.set("tk2Private/next", {"brokerUid": "broker", "ownerUid": "owner", "inviteId": "invite2"})
    env.store.set("tk2Brokers/broker", {"notify": {"off": ["owners"]}})
    await env.service.queue_owner_house("next")
    await env.service.run()
    assert len(env.sent) == 1


async def test_phone_alerts_carry_a_sound(monkeypatch):
    from backend.infrastructure.firebase import messaging as fcm

    seen = []
    monkeypatch.setattr(fcm.messaging, "send_each_for_multicast",
                        lambda message: seen.append(message) or SimpleNamespace(responses=[]))
    await fcm.getMessaging()["sendEachForMulticast"]({"tokens": ["t"], "data": {"category": "owner_house"}})
    assert seen[0].apns.payload.aps.sound == "default"
    assert seen[0].android.notification.sound == "default"
