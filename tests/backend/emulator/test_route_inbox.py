"""Concurrent signed deliveries against an isolated, anonymous Firestore emulator."""
import asyncio
import hashlib
import hmac
import json
import os
import re
import uuid
from types import SimpleNamespace

from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.payments.route_events import INBOX, REQUESTS, receive, recover, request_reference
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.repositories import live_visit_records as records


async def test_duplicate_route_events_and_recovery(monkeypatch):
    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-route-" + uuid.uuid4().hex[:12], credentials=AnonymousCredentials())
    db = Database(client)
    monkeypatch.setattr(records, "getFirestore", lambda: db)
    store = records.LiveVisitRecords(db)
    account, product = "acc_Synthetic", "acc_prd_Synthetic"
    op = str(uuid.uuid4())
    ref = request_reference(op)
    await client.document(REQUESTS + ref).set({"uid": "broker", "operation": op})
    await client.document("tkLiveOnboarding/broker").set({"state": "sending", "operation": op})
    secret = "a" * 40
    raw = json.dumps({"entity": "event", "event": "product.route.activated", "account_id": account,
                      "payload": {"merchant_product": {"entity": {"merchant_id": account,
                      "id": product, "activation_status": "activated"}}}}).encode()
    signature = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    async def deliver():
        return await receive(records.RouteInbox(), raw=raw, secret=secret, event_id="evt_original",
                             signature=signature, now=lambda: 1)
    results = await asyncio.gather(deliver(), deliver(), deliver())
    assert sorted(results) == ["duplicate", "duplicate", "received"]
    assert await store.route_hints(1) == [account]

    async def lookup(key):
        return {"id": key, "reference_id": ref, "type": "route"}
    service = SimpleNamespace(provider=SimpleNamespace(account=lookup), store=store, now=lambda: 10)
    await recover(service, account)
    assert (await store.read(INBOX + account))["state"] == "matched"
    assert await store.route_hints(12) == []
    assert (await store.read("tkLiveOnboarding/broker"))["candidateProductId"] == product
    assert not (await client.document("tkLiveBeneficiaries/broker").get()).exists
    assert await deliver() == "duplicate"
    assert await store.route_hints(12) == []
