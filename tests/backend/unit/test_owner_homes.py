"""What a house owner sees about their homes, and what stays hidden."""
import json
from datetime import datetime

import pytest

from backend.domain.admin.rent import INDIA
from backend.domain.owners.homes import OwnerHomes, OwnerHomesError

NOW = int(datetime(2027, 1, 10, 12, tzinfo=INDIA).timestamp() * 1000)
OWNER = {"uid": "sita", "token": {"phone_number": "+919000000123", "firebase": {"sign_in_provider": "phone"}}}
LISTING = {"property": {"rooms": "2 BHK", "address": "1303, Lake View, Kokapet", "city": "Hyderabad", "sizeSqFt": 1200, "furnishing": "Semi"},
           "society": "Lake View", "locality": "Kokapet", "door": "1303", "rent": 40000, "deposit": 80000, "createdAt": 5,
           "note": "Owner will take 35k", "ownerBrokerage": 20000, "brokerage": 7777, "photos": ["https://x.test/a.jpg", "/phone/b.jpg"]}
HOUSE = {"id": "m1", "listingId": "h1", "tenantName": "Arjun", "tenantPhone": "+919000000999", "rent": 42000,
         "agreementStart": "2026-11-01", "agreementEnd": "2027-09-30", "feeValue": 5,
         "paid": [{"month": "2026-11", "kind": "rent", "amount": 42000, "at": 7}, {"month": "2026-12", "kind": "rent", "amount": 20000, "at": 8}]}


class Store:
    def __init__(self):
        self.rows = {
            "users/sita": {"roles": ["broker"]},
            "tk2Brokers/ravi": {"name": "Ravi", "phone": "+919000000001"},
            "tk2Invites/i1": {"brokerUid": "ravi", "ownerUid": "sita", "listingId": "h1", "papers": {"Aadhaar front": "tk2/owners/i1/a"}},
            "tk2Private/h1": {"brokerUid": "ravi", "ownerUid": "sita", "inviteId": "i1", "listing": LISTING,
                              "ownerAnswers": {"keys": "Security", "keyName": "Ramu"}},
            "tk2Listings/h1": {"active": True}}

    async def read(self, path):
        return self.rows.get(path)

    def under(self, collection):
        return [{**row, "id": key.rsplit("/", 1)[1]} for key, row in self.rows.items() if key.rsplit("/", 1)[0] == collection]

    async def find(self, collection, field, value):
        return [row for row in self.under(collection) if row.get(field) == value]

    async def managed(self, broker):
        return self.under(f"tk2Brokers/{broker}/managed")


async def read(store, auth=OWNER):
    return await OwnerHomes(store, now=lambda: NOW).read(auth)


@pytest.mark.asyncio
async def test_a_vacant_home_shows_what_the_owner_entered_whatever_the_saved_role():
    page = await read(Store())
    home, = page["homes"]
    assert (home["title"], home["state"], home["shown"], home["months"]) == ("2 BHK · Lake View", "vacant", True, [])
    assert home["address"] == "1303, Lake View, Kokapet"
    assert home["photos"] == ["https://x.test/a.jpg"]
    assert home["keys"] == ["Security has the keys", "Ramu"] and home["papers"] == ["Aadhaar front"]
    assert (home["agentName"], home["agentPhone"]) == ("Ravi", "+919000000001")


@pytest.mark.asyncio
async def test_an_occupied_home_shows_rent_received_and_no_private_agent_data():
    store = Store()
    store.rows["tk2Brokers/ravi/managed/m1"] = {"deleted": False, "data": HOUSE}
    home, = (await read(store))["homes"]
    assert (home["state"], home["tenantName"], home["rentRupees"]) == ("occupied", "Arjun", 42000)
    assert [(row["month"], row["state"], row["receivedRupees"]) for row in home["months"]] == [
        ("2027-01", "late", 0), ("2026-12", "part", 20000), ("2026-11", "paid", 42000)]
    sent = json.dumps(home)
    for hidden in ("35k", "20000,", "7777", "9000000999", "feeValue", "tk2/owners"):
        assert hidden not in sent.replace('"receivedRupees": 20000,', "").replace('"paidByTenantRupees": 20000,', "")


@pytest.mark.asyncio
async def test_rent_the_agent_collects_counts_only_once_it_is_sent_on():
    store = Store()
    store.rows["tk2Brokers/ravi/managed/m1"] = {"data": {**HOUSE, "collectsRent": True, "paid": [
        *HOUSE["paid"], {"month": "2026-11", "kind": "payout", "amount": 39900, "at": 9}]}}
    home, = (await read(store))["homes"]
    assert [(row["state"], row["receivedRupees"]) for row in home["months"]] == [("late", 0), ("withAgent", 0), ("paid", 39900)]


@pytest.mark.asyncio
@pytest.mark.parametrize("deal,state", [
    ({}, "moving"), ({"b": {"ended": "owner"}}, "vacant"), ({"b": {"handover": {"at": 9}}, "t": {"keysOk": True}}, "occupied"),
    ({"brokerUid": "other"}, "vacant")])
async def test_a_move_in_changes_the_status(deal, state):
    store = Store()
    store.rows["tk2Deals/d1"] = {"brokerUid": "ravi", "listingId": "h1", "tenantName": "Arjun", "createdAt": 3, **deal}
    assert (await read(store))["homes"][0]["state"] == state


@pytest.mark.asyncio
async def test_after_the_tenant_leaves_a_managed_home_is_vacant_again():
    store = Store()
    store.rows["tk2Deals/d1"] = {"brokerUid": "ravi", "listingId": "h1", "createdAt": 3, "b": {"handover": {"at": 9}}, "t": {"keysOk": True}}
    store.rows["tk2Brokers/ravi/managed/m1"] = {"data": {**HOUSE, "tenantName": "", "tenantPhone": ""}}
    assert (await read(store))["homes"][0]["state"] == "vacant"


@pytest.mark.asyncio
async def test_marked_rented_out_is_occupied():
    store = Store()
    store.rows["tk2Private/h1"]["inactive"] = {"reason": "Rented out by someone else", "since": 4}
    home, = (await read(store))["homes"]
    assert (home["state"], home["shown"], home["sinceMs"]) == ("occupied", False, 4)


@pytest.mark.asyncio
async def test_only_a_verified_contact_finds_homes_the_agent_typed_in():
    store = Store()
    store.rows["tk2Private/h2"] = {"brokerUid": "ravi", "ownerContact": "+919000000123", "listing": LISTING}
    store.rows["tk2Private/h3"] = {"brokerUid": "ravi", "ownerContact": "+919000000123", "ownerUid": "someone", "listing": LISTING}
    store.rows["tk2Brokers/ravi/managed/m2"] = {"data": {**HOUSE, "id": "m2", "listingId": "", "title": "Villa 7", "ownerPhone": "90000 00123"}}
    assert {row["id"] for row in (await read(store))["homes"]} == {"h1", "h2", "m-m2"}
    unverified = {"uid": "sita", "token": {"email": "x@y.test", "email_verified": False}}
    assert {row["id"] for row in (await read(store, unverified))["homes"]} == {"h1"}


@pytest.mark.asyncio
async def test_strangers_see_nothing_and_signed_out_or_paused_people_are_refused():
    store = Store()
    stranger = {"uid": "x", "token": {"phone_number": "+919000000777", "firebase": {"sign_in_provider": "phone"}}}
    assert (await read(store, stranger))["homes"] == []
    for auth, code in ((None, "unauthenticated"), ({"uid": "off"}, "permission-denied")):
        store.rows["users/off"] = {"paused": True}
        with pytest.raises(OwnerHomesError) as error:
            await read(store, auth)
        assert error.value.code == code


@pytest.mark.asyncio
async def test_an_opened_link_without_a_home_is_waiting():
    store = Store()
    store.rows["tk2Invites/i2"] = {"brokerUid": "ravi", "brokerName": "Ravi", "ownerUid": "sita", "houseName": "Flat 9"}
    assert (await read(store))["waiting"] == [{"houseName": "Flat 9", "agentName": "Ravi", "agentPhone": ""}]
