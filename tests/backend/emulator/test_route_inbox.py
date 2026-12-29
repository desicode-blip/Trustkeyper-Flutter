"""Concurrent signed deliveries against an isolated, anonymous Firestore emulator."""
import asyncio
import hashlib
import hmac
import json
import os
import re
import uuid
from types import SimpleNamespace
import pytest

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
    assert await store.recent_route_hints(1, 2) == [account]
    assert await store.recent_route_hints(2, 3) == []

    async def lookup(key):
        return {"id": key, "reference_id": ref, "type": "route"}
    service = SimpleNamespace(provider=SimpleNamespace(account=lookup), store=store, now=lambda: 10)
    await recover(service, account)
    assert (await store.read(INBOX + account))["state"] == "matched"
    assert await store.route_hints(12) == []
    assert await store.recent_route_hints(0, 12) == []
    assert (await store.read("tkLiveOnboarding/broker"))["candidateProductId"] == product
    assert not (await client.document("tkLiveBeneficiaries/broker").get()).exists
    assert await deliver() == "duplicate"
    assert await store.route_hints(12) == []


@pytest.mark.parametrize("composite", [False, True])
async def test_scheduled_bank_verification_with_real_query_and_fake_provider(composite):
    from backend.domain.payments.live_onboarding import refresh_pending
    from backend.domain.payments.live_visits import LiveVisits
    from unit.test_live_visits import Gateway
    from unit.test_visit_payments import BROKER, NOW

    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-banks-" + uuid.uuid4().hex[:12], credentials=AnonymousCredentials())
    store = records.LiveVisitRecords(Database(client))
    phone = BROKER["token"]["phone_number"]
    await client.document("users/broker").set(
        {"phone": phone, "roles": ["broker"], "approvalStatus": "approved"})
    clock = [NOW]

    class FakeBank(Gateway):
        async def create_linked(self, body, operation):
            self.ref = body["reference_id"]
            if composite:
                return {**await self.account("acc_Synthetic"), "product_config": {
                    "id": "acc_prd_Synthetic", "product_name": "route",
                    "activation_status": "activated", "active_configuration": {
                        "settlement_accounts": [{"id": "ba_Synthetic", "active": True,
                            "method": "bank_account", "verification_status": "pending",
                            "bank_account": {"account_number": "XXXXXXXX99", "currency": "INR",
                                             "code_type": "ifsc", "code": "ZZZZ0000000"}}]}}}
            return {"id": "acc_Synthetic", "reference_id": self.ref,
                    "product_config": {"id": "acc_prd_Synthetic"}}

        async def account(self, key):
            return {**await super().account(key), "reference_id": self.ref, "phone": phone}

        async def product(self, account, key):
            return {"id": key, "account_id": account, "product_name": "route",
                    "activation_status": "activated", "active_configuration": {
                        "settlements": {"account_number": "XXXXXXXX99", "ifsc_code": "ZZZZ0000000"}}}

        async def bank_observation(self, key, submitted):
            if composite and clock[0] == NOW:
                return "unconfirmed"
            return {"status": "activated" if clock[0] > NOW else "verification_pending",
                    "bankId": "ba_Synthetic", "activatedAt": submitted + 15}

    service = LiveVisits(store, FakeBank(), now=lambda: clock[0])
    auth = {**BROKER, "token": {**BROKER["token"], "auth_time": NOW // 1000}}
    data = {"name": "Example Person", "email": "broker@example.org",
            "number": "000000000099", "confirmNumber": "000000000099",
            "ifsc": "ZZZZ0000000", "consent": True}
    from backend.domain.notifications.bank_alerts import BankAlerts, COLLECTION
    from backend.infrastructure.repositories.notifications import ReminderRepository
    repo = ReminderRepository(Database(client))
    from backend.domain.notifications.reminders import ReminderService
    pushes = []

    async def fcm(payload):
        pushes.append(payload)
        return {"responses": [{"success": True}]}

    reminders = ReminderService(repo, fcm, lambda: clock[0])
    await reminders.register(auth, {"token": "synthetic-pending-broker-token", "bankOnly": True})
    assert (await service.onboard(auth, data))["state"] == "pending"
    # No more requests from the app until after background delivery.
    assert not await store.bank_checks(NOW)
    clock[0] += 300000
    assert await store.bank_checks(clock[0]) == ["broker"]
    await asyncio.gather(refresh_pending(service, "broker"), refresh_pending(service, "broker"))
    assert not await store.bank_checks(clock[0] + 86400000)
    assert (await store.read("tkLiveOnboarding/broker"))["bankChecks"] == 1
    assert len(await repo.due_ids(COLLECTION, clock[0])) == 3
    deliveries = []

    async def address(uid, profile, channel):
        assert uid == "broker"
        return "synthetic"

    async def send(channel, contact, event):
        deliveries.append((channel, event))
        return "accepted"

    worker = BankAlerts(repo, address, send, lambda: clock[0],
                        channels={"email", "sms", "push"}, push=reminders.send_bank_alert)
    await asyncio.gather(worker.run(), worker.run())
    assert len(pushes) == 1 and pushes[0]["data"]["category"] == "bank_verified"
    assert sorted(channel for channel, _ in deliveries) == ["email", "sms"]
    assert len({event for _, event in deliveries}) == 1
    assert (await service.bank_status(auth, {"preferSaved": True}))["state"] == "verified"
    assert not await repo.due_ids(COLLECTION, clock[0] + 86400000)
    client.close()
