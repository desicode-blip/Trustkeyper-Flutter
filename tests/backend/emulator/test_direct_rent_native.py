"""Direct rent on a real local Firestore: queries, transactions and racing phones."""

import asyncio
import os
import uuid

from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.payments.direct_rent.model import DirectRentError
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.repositories.direct_rent import DirectRentRepository
from unit.test_direct_rent import ASHA, BALU, TARUN, UMA, World


async def test_two_owners_two_homes_and_racing_phones():
    assert os.environ.get("FIRESTORE_EMULATOR_HOST", "").startswith("127.0.0.1:")
    # A fresh demo project each time, so old records never hide a problem.
    client = AsyncClient(project="demo-rent-" + uuid.uuid4().hex[:12], credentials=AnonymousCredentials())
    await client.document("users/boss").set({"roles": ["admin"], "displayName": "Office"})
    world = World()
    world.store = world.people.store = world.office.store = DirectRentRepository(Database(client))
    world.office.check_admin.__self__.store = world.store
    await world.switch()
    await world.home("Demo Heights 101", [ASHA], [TARUN])
    await world.home("Balu House", [BALU], [UMA], rent=3_000_000)
    await world.details(ASHA)
    await world.details(BALU, "balu.demo@examplebank")

    invoice = await world.rent(TARUN)
    rows = await asyncio.gather(*(world.begin(invoice=invoice) for _ in range(6)), return_exceptions=True)
    started = {row["id"] for row in rows if isinstance(row, dict)}
    assert len(started) == 1 and len([row async for row in client.collection("tkRentAttempts").stream()]) == 1
    payment = next(row for row in rows if isinstance(row, dict))
    other = await world.begin(UMA)

    # Both tenants type the same bank reference at the same moment: one wins.
    results = await asyncio.gather(world.say(payment, bankReference="312345678901"),
                                   world.say(other, number=UMA, bankReference="312345678901"), return_exceptions=True)
    assert sum(isinstance(row, DirectRentError) for row in results) == 1 and sum(isinstance(row, dict) for row in results) == 1

    if (await world.rent(TARUN))["state"] != "awaiting_confirmation":
        await world.say(payment)
    await asyncio.gather(*(world.answer(payment) for _ in range(3)))
    assert (await world.rent(TARUN))["confirmedPaise"] == 7_500_000
    assert (await world.rent(ASHA, "owner"))["state"] == "paid"
    office = await world.office.overview({"uid": "boss", "token": {"email": "boss@example.invalid", "firebase": {"sign_in_provider": "phone"}}}, {})
    assert {row["title"]: row["state"] for row in office["invoices"]}["Demo Heights 101"] == "paid"
    assert len(office["history"]) >= 10
    client.close()
