"""Owner links the team makes for a broker."""
import base64
import json
import re
from types import SimpleNamespace

import pytest

from backend.domain.admin.owner_links import OwnerLinks, owner_papers
from backend.domain.admin.portal import AdminError
from backend.infrastructure.files.tk2_files import createTk2FileFinalizer
from backend.shared.compat import resolve

AUTH = {"uid": "boss", "token": {"email": "boss@example.test"}}
ASK = {"uid": "ravi", "ownerName": "Sita Rao", "houseName": "Flat 402", "recipient": "90000 00123"}


class Store:
    def __init__(self):
        self.rows = {"users/boss": {"roles": ["admin"]}, "users/ravi": {"roles": ["broker"], "email": "ravi@example.test"},
                     "tk2Brokers/ravi": {"name": "Ravi", "phone": "+919000000001"}}

    async def read(self, path):
        return self.rows.get(path)

    def timestamp(self):
        return 1

    async def owner_invites(self, uid, recipient):
        return [{**row, "id": key.split("/")[1]} for key, row in self.rows.items()
                if key.startswith("tk2Invites/") and row["brokerUid"] == uid and row["recipient"] == recipient]

    async def transaction(self, handler):
        return await handler(SimpleNamespace(get=self.read, set=self.rows.__setitem__))


def desk(store, live=False):
    return OwnerLinks(store, site="https://site.test/", live=live, now=lambda: 1)


@pytest.mark.asyncio
async def test_the_link_hides_the_broker_and_the_record_holds_it():
    store = Store()
    made = await desk(store).create(AUTH, ASK)
    invite, pack = re.fullmatch(r"https://site\.test/#i-([A-Za-z0-9]{20})-([a-z2-7]+)", made["link"]).groups()
    assert json.loads(base64.b32decode(pack.upper() + "=" * (-len(pack) % 8))) == {"yn": "Sita Rao", "yc": "+919000000123"}
    saved = store.rows["tk2Invites/" + invite]
    assert (saved["brokerUid"], saved["recipient"], saved["startedBy"]) == ("ravi", "+919000000123", "team")
    assert "ravi" not in made["link"].lower()
    assert any(row.get("action") == "broker.ownerLink" for row in store.rows.values())
    again = await desk(store).create(AUTH, ASK)
    assert again == {**made, "again": True}
    papers = await desk(store).create(AUTH, {**ASK, "ask": "papers"})
    assert papers["inviteId"] != invite
    pack = papers["link"].rsplit("-", 1)[1]
    assert json.loads(base64.b32decode(pack.upper() + "=" * (-len(pack) % 8)))["ak"] == "papers"


@pytest.mark.asyncio
@pytest.mark.parametrize("auth,change,code", [
    ({"uid": "ravi"}, {}, "permission-denied"), (None, {}, "unauthenticated"), (AUTH, {"uid": "nobody"}, "not-found"),
    (AUTH, {"recipient": "12"}, "invalid-argument"), (AUTH, {"recipient": "a@b"}, "invalid-argument"),
    (AUTH, {"recipient": "+919000000001"}, "invalid-argument"), (AUTH, {"recipient": "Ravi@example.test"}, "invalid-argument"),
    (AUTH, {"houseName": ""}, "invalid-argument"), (AUTH, {"ask": "money"}, "invalid-argument"),
])
async def test_bad_requests_make_no_link(auth, change, code):
    store = Store()
    with pytest.raises(AdminError) as error:
        await desk(store).create(auth, {**ASK, **change})
    assert error.value.code == code
    assert not [key for key in store.rows if key.startswith("tk2Invites/")]


@pytest.mark.asyncio
async def test_on_live_the_broker_must_be_payable_first():
    store = Store()
    with pytest.raises(AdminError):
        await desk(store, live=True).create(AUTH, ASK)
    store.rows["tk2Brokers/ravi"]["account"] = {"payout": {"methods": [{"id": "m"}]}}
    assert (await desk(store, live=True).create(AUTH, ASK))["link"]


def test_papers_of_other_brokers_or_folders_cannot_be_opened():
    rows = owner_papers("ravi", [
        {"id": "a", "brokerUid": "ravi", "papers": {"Aadhaar front": "tk2/owners/a/1.pdf", "Bank": "tk2/owners/b/1.pdf"}, "papersAt": 5},
        {"id": "b", "brokerUid": "other", "papers": {"Aadhaar front": "tk2/owners/b/1.pdf"}}])
    assert [(row["title"], row["canOpen"]) for row in rows] == [("Aadhaar front", True), ("Bank", False)]


@pytest.mark.asyncio
async def test_only_the_owner_of_the_link_can_finish_an_upload():
    seen = []

    async def read(path):
        seen.append(path)
        return {"brokerUid": "ravi", "ownerUid": "sita"}

    finalize = createTk2FileFinalizer({"getRecord": read, "bucket": None})
    for uid in ("ravi", "stranger"):
        with pytest.raises(Exception) as error:
            await resolve(finalize({"uid": uid}, "tk2/owners/a/1.pdf"))
        assert error.value.code == "permission-denied"
    assert set(seen) == {"tk2Invites/a"}
