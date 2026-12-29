"""Aman property records through the visit service with an in-memory gateway."""
import os
import re
import uuid

import pytest
from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.payments.live_recovery import reconcile
from backend.domain.payments.live_visits import LiveVisits
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.repositories.live_visit_records import LiveVisitRecords
from unit.test_live_visits import Gateway
from unit.test_visit_payments import AUTH, BROKER, DATA, NOW


@pytest.mark.parametrize("outcome,refund,transfer", [
    ("done", 0, 950), ("customerCancelled", 100, 500), ("cancelled", 1000, 0)
])
async def test_property_to_booking_and_broker_history(outcome, refund, transfer):
    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get("FIRESTORE_EMULATOR_HOST", ""))
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-visit-" + uuid.uuid4().hex[:14], credentials=AnonymousCredentials())
    store = LiveVisitRecords(Database(client))
    gateway = Gateway()
    clock = [NOW]
    visits = LiveVisits(store, gateway, now=lambda: clock[0], code=lambda: "4821")
    await client.document("users/broker").set({"roles": ["broker"], "approvalStatus": "approved"})
    await client.document("tkLiveBeneficiaries/broker").set({
        "uid": "broker", "mode": "live", "role": "broker", "ownershipVerified": True,
        "approved": True, "accountId": "acc_Example", "productId": "acc_prd_Example",
        "settlementAccountId": "sa_Example",
    })
    await client.document("tk2Listings/home").set({
        "brokerUid": "broker", "ownerUid": "owner", "id": "home", "t": "Garden flat",
        "active": True, "fee": 10, "vd": "all", "vf": 0, "vt": 23,
    })
    await client.document("tk2Private/home").set({"brokerUid": "broker", "listing": {"door": "Private"}})
    request = {**DATA, "expectedAmountPaise": 1000}
    order = await visits.begin(AUTH, request)
    gateway.capture(order, fee=24, tax=4)
    booking = await visits.status(AUTH, {"requestId": DATA["requestId"]})
    ref = booking["id"]
    assert booking["visit"]["listingTitle"] == "Garden flat"
    assert booking["visit"]["code"] == "4821"
    assert (await visits.begin(AUTH, request))["id"] == ref and gateway.created == 1
    history = (await visits.history(BROKER, {"broker": True}))["visits"]
    assert len(history) == 1 and history[0]["visitId"] == ref and history[0]["title"] == "Garden flat"
    assert "code" not in history[0] and "door" not in history[0]
    assert not gateway.sent
    if outcome == "done":
        clock[0] = DATA["at"]
        assert (await visits.complete(BROKER, {"visitId": ref, "code": "0000"}))["result"] == "wrong"
        assert (await visits.complete(BROKER, {"visitId": ref, "code": "4821"}))["result"] == "done"
    else:
        actor = BROKER if outcome == "cancelled" else AUTH
        await visits.cancel(actor, {"visitId": ref, "status": outcome})
    for _ in range(2):
        await reconcile(visits, ref)
    row = await store.read("tk2Visits/" + ref)
    assert row["brokerEntitlementPaise"] == transfer
    assert row.get("refundAmountPaise", 0) == refund
    assert row["refundStatus"] == ("processed" if refund else "not_required")
    assert gateway.refund_posts == int(refund > 0)
    assert [item["amount"] for item in gateway.sent] == ([transfer] if transfer else [])
    if outcome == "cancelled":
        assert (await store.read("tkLivePenalties/broker"))["waivers"] == 1
