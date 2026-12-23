"""No provider connectivity, production credentials or real database required."""
from copy import deepcopy
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest

from backend.api import live_finance
from backend.api.transport import HttpResponse, bind_export
from backend.domain.payments.finance.live_events import INDEXES, receive
from backend.domain.payments.finance.model import FinanceError

MERCHANT = "acc_offline"
SECRET = "x" * 32


class Store:
    def __init__(self):
        self.rows = {}
        self.reads = []

    async def transaction(self, handler):
        writes = {}

        async def get(path):
            assert not writes
            self.reads.append(path)
            return self.rows.get(path)

        outcome = await handler(SimpleNamespace(get=get, set=writes.__setitem__))
        self.rows.update(writes)
        return outcome


def event(name="payment.captured", **changes):
    kind, field, prefix, _ = INDEXES[name]
    body = {"account_id": MERCHANT, "entity": "event", "event": name,
            "payload": {kind: {"entity": {"entity": kind, field: prefix + "_example",
                                          "email": "private@example.invalid"}}}, **changes}
    raw = json.dumps(body).encode()
    return {"raw": raw, "event_id": "offline_event",
            "signature": hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest(),
            "secret": SECRET, "merchant": MERCHANT, "now": lambda: 1}


@pytest.mark.parametrize("name", list(INDEXES))
async def test_only_own_events_are_queued_once_and_never_move_money(name):
    store = Store()
    args = event(name)
    assert await receive(store, **args) == "ignored" and not store.rows
    _, _, prefix, index = INDEXES[name]
    key = f"tkLive{index}/{prefix}_example"
    binding = {"mode": "live", "merchantAccountId": MERCHANT,
               "batchId" if index == "Settlements" else "invoiceId": "local"}
    store.rows[key] = binding.copy()
    assert await receive(store, **args) == "queued"
    snapshot = deepcopy(store.rows)
    assert await receive(store, **args) == "duplicate"
    assert await receive(store, **{**args, "event_id": "retry"}) == "duplicate"
    assert snapshot == store.rows and store.rows[key] == binding
    assert len(store.rows) == 3
    entry = next(v for k, v in store.rows.items() if k.startswith("tkLiveEvents/"))
    assert entry["state"] == "pending_reconciliation" and entry["subject"] == "local"
    assert entry["scope"] == ("settlement" if index == "Settlements" else "invoice")
    assert "private" not in json.dumps(store.rows)


@pytest.mark.parametrize("change", [
    {"raw": b"{}"}, {"event_id": "../invalid"}, {"secret": ""}, {"signature": None},
    {"raw": b" " * 512001}, {"merchant": "acc_other"}])
async def test_invalid_signature_headers_or_configuration_do_not_reach_database(change):
    store = Store()
    with pytest.raises(FinanceError):
        await receive(store, **{**event(), **change})
    assert not store.reads


async def test_test_mode_and_duplicate_delivery_with_changed_body():
    store = Store()
    with pytest.raises(FinanceError):
        await receive(store, **event(mode="test"))
    key = "tkLiveOrders/order_example"
    store.rows[key] = {"mode": "test", "merchantAccountId": MERCHANT, "invoiceId": "inv"}
    with pytest.raises(FinanceError):
        await receive(store, **event())
    store.rows[key]["mode"] = "live"
    assert await receive(store, **event()) == "queued"
    with pytest.raises(FinanceError):
        await receive(store, **event("payment.failed"))
    assert len(store.rows) == 3


def test_webhook_discovery_excludes_all_staging_and_emulated_environments():
    for env in ({}, {"GCLOUD_PROJECT": "trustkeyper-app-staging"},
                {"GCLOUD_PROJECT": "trustkeyper", "GOOGLE_CLOUD_PROJECT": "other"},
                {"GCLOUD_PROJECT": "trustkeyper", "FIRESTORE_EMULATOR_HOST": "localhost"}):
        assert live_finance.endpoints(env) == {}
    endpoints = live_finance.endpoints({"GCLOUD_PROJECT": "trustkeyper"})
    assert list(endpoints) == ["tkLiveFinanceWebhook"]
    func = bind_export("tkLiveFinanceWebhook", endpoints["tkLiveFinanceWebhook"])
    assert {item["key"] for item in func.__firebase_endpoint__.secretEnvironmentVariables} == {
        "RAZORPAY_LIVE_WEBHOOK_SECRET", "RAZORPAY_LIVE_MERCHANT_ACCOUNT"}


async def test_http_rejects_staging_and_returns_retry_only_for_storage_failures(monkeypatch):
    monkeypatch.setattr(live_finance.os, "environ", {"GCLOUD_PROJECT": "trustkeyper-app-staging"})
    data = event()
    headers = {"x-razorpay-event-id": data["event_id"], "x-razorpay-signature": data["signature"]}
    request = {"method": "POST", "get": headers.get, "rawBody": data["raw"]}
    response = HttpResponse()
    await live_finance.webhook(request, response)
    assert response.status_code == 503
    monkeypatch.setattr(live_finance.os, "environ", {"GCLOUD_PROJECT": "trustkeyper",
        "RAZORPAY_LIVE_MERCHANT_ACCOUNT": MERCHANT, "RAZORPAY_LIVE_WEBHOOK_SECRET": SECRET})
    monkeypatch.setattr(live_finance, "initializeApp", lambda: SimpleNamespace(project_id="trustkeyper"))
    monkeypatch.setattr(live_finance, "RecordRepository", Store)
    await live_finance.webhook({**request, "method": "GET"}, response)
    assert response.status_code == 405
    await live_finance.webhook({**request, "rawBody": b"changed"}, response)
    assert response.status_code == 400
    await live_finance.webhook(request, response)
    assert response.status_code == 200 and json.loads(response.body) == {"received": True}

    async def unavailable(*args, **kwargs):
        raise RuntimeError("private")

    monkeypatch.setattr(live_finance, "receive", unavailable)
    await live_finance.webhook(request, response)
    assert response.status_code == 503 and "private" not in response.body
