"""Firestore acceptance for visits with synthetic messaging and payment providers."""
import asyncio
import os
import re
import uuid

import pytest
from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.notifications.reminders import ReminderService, MINUTE
from backend.domain.payments.visit_payments import VisitPaymentService
from backend.domain.tk2.tk2 import createTk2Service
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.repositories.notifications import ReminderRepository
from backend.shared.compat import resolve
from unit.test_visit_payments import AUTH, NOW, Provider


@pytest.mark.parametrize("fee", [0, 137])
async def test_plan_and_visit_use_the_same_booking_and_private_code(fee):
    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project=f"demo-trustkeyper-journey-{fee}", credentials=AnonymousCredentials())
    store = ReminderRepository(Database(client))
    suffix = uuid.uuid4().hex
    broker = {**AUTH, "uid": "broker_" + suffix}
    tenant = {**AUTH, "uid": "tenant_" + suffix}
    now = [NOW]
    sent = []

    async def send(payload):
        sent.append(payload)
        return {"responses": [{"success": True}]}

    alerts = ReminderService(store, send, lambda: now[0])
    await client.document("tk2Brokers/" + broker["uid"]).set({"name": "Synthetic broker"})
    await client.document("tk2Listings/" + suffix).set({
        "brokerUid": broker["uid"], "active": True, "fee": fee, "vf": 0, "vt": 23,
    })
    await alerts.register(broker, {"token": "demo-device-" + suffix, "visits": True, "slots": [NOW + MINUTE]})
    provider = Provider()
    checkout = VisitPaymentService(store, provider, now=lambda: now[0], code=lambda: "4821")
    request = {"requestId": suffix, "listingId": suffix, "name": "Synthetic customer", "at": NOW + 120 * MINUTE}
    result = await checkout.begin(tenant, request)
    if fee:
        provider.capture(result, fee=323, tax=49)
    visit = (await checkout.status(tenant, {"paymentId": result["id"]}))["visit"]
    assert visit["code"] == "4821"
    path = "tk2Visits/" + result["id"]
    assert "code" not in await store.read(path)
    assert (await checkout.begin(tenant, request))["id"] == result["id"]
    assert provider.created == int(fee > 0)
    for delta in (0, 1, 60):
        now[0] = NOW + delta * MINUTE
        await alerts.run()
        await alerts.run()
    assert [p["data"]["category"] for p in sent] == ["booking", "plan", "visit"]
    assert all(visit["customerName"] not in str(p) and visit["code"] not in str(p["notification"]) for p in sent)

    now[0] = request["at"]
    confirm = createTk2Service({"store": store, "now": lambda: now[0]})["confirmVisit"]
    for code, expected in [("0001", "wrong"), (visit["code"], "done"), (visit["code"], "done")]:
        checked = await resolve(confirm(broker, {"visitId": result["id"], "code": code}))
        assert checked["result"] == expected
    closed = await store.read(path)
    assert closed["brokerEntitlementPaise"] == (13015 if fee else 0)
    if fee:
        assert closed["commissionPaise"] == 685
    queued = await client.collection("tk2FinanceQueue").where("visitId", "==", result["id"]).get()
    assert len(queued) == int(fee > 0)
    client.close()


async def test_concurrent_paid_confirmations_consume_a_single_cancellation_once():
    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-trustkeyper-visit-race", credentials=AnonymousCredentials())
    store = ReminderRepository(Database(client))
    suffix = uuid.uuid4().hex
    broker = {**AUTH, "uid": "broker_" + suffix}
    tenant = {**AUTH, "uid": "tenant_" + suffix}
    await client.document("tk2Listings/" + suffix).set({
        "brokerUid": broker["uid"], "active": True, "fee": 500, "vf": 0, "vt": 23,
    })
    provider = Provider()
    checkout = VisitPaymentService(store, provider, now=lambda: NOW, code=lambda: "4821")
    request = {"requestId": suffix, "listingId": suffix, "name": "Synthetic customer", "at": NOW + 120 * MINUTE}
    result = await checkout.begin(tenant, request)
    provider.capture(result, fee=1180, tax=180)
    await checkout.status(tenant, {"paymentId": result["id"]})
    original = (await client.document("tk2Visits/" + result["id"]).get()).to_dict()
    await checkout.cancel(broker, {"visitId": result["id"], "status": "cancelled"})
    confirm = createTk2Service({"store": store, "now": lambda: request["at"]})["confirmVisit"]
    ids = ["nextA_" + suffix, "nextB_" + suffix]
    for vid in ids:
        path = "tk2Visits/" + vid
        await client.document(path).set({**original, "paymentReference": vid, "gatewayPaymentId": "pay_" + vid})
        await client.document(path + "/secret/code").set({"code": "4821"})

    async def complete(vid):
        await resolve(confirm(broker, {"visitId": vid, "code": "4821"}))
        return await store.read("tk2Visits/" + vid)

    rows = await asyncio.gather(*(complete(vid) for vid in ids))
    assert sorted(r["brokerEntitlementPaise"] for r in rows) == [0, 47500]
    assert sorted(r["commissionPaise"] for r in rows) == [2500, 50000]
    assert (await store.read("tk2VisitPenalties/" + broker["uid"]))["waivers"] == 0
    client.close()


async def test_staging_worker_finds_only_due_refunds_and_confirms_once():
    from backend.domain.payments.visit_payments import RefundAccessDenied
    from backend.infrastructure.repositories.finance_records import FinanceRepository

    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-trustkeyper-refund-retry", credentials=AnonymousCredentials())
    store = FinanceRepository(Database(client))
    suffix = uuid.uuid4().hex
    await client.document("tk2Listings/" + suffix).set({
        "brokerUid": "broker_" + suffix, "active": True, "fee": 10, "vf": 0, "vt": 23,
    })
    provider, now = Provider(), [NOW]
    checkout = VisitPaymentService(store, provider, now=lambda: now[0])
    request = {"requestId": suffix, "listingId": suffix, "name": "Test customer", "at": NOW + 120 * MINUTE}
    started = await checkout.begin(AUTH, request)
    provider.capture(started, fee=22, tax=3)
    vid = started["id"]
    await checkout.status(AUTH, {"paymentId": vid})
    original = provider.create_refund

    async def denied(*args):
        raise RefundAccessDenied()

    provider.create_refund = denied
    result = await checkout.cancel(AUTH, {"visitId": vid, "status": "cancelled"})
    assert result["visit"]["refundStatus"] == "pending"
    assert await store.due_visit_refunds(now[0], 3) == []
    now[0] += 5 * MINUTE
    assert await store.due_visit_refunds(now[0], 3) == [vid]
    provider.create_refund = original
    await asyncio.gather(checkout.recover_refund(vid), checkout.recover_refund(vid))
    assert provider.refund_posts == 1
    assert (await store.read("tk2Visits/" + vid))["refundStatus"] == "processed"
    assert await store.due_visit_refunds(now[0] + 3600000, 3) == []
    assert len(await store.due(now[0], 3)) == 1
    client.close()
