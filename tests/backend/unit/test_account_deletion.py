"""Deleting a broker account: what blocks it, what goes, what stays."""

import copy

import pytest

from backend.domain.accounts.account_closure import AccountClosureError
from backend.domain.accounts.account_deletion import (
    BOOKED, CHECKOUT, DEALING, HELD, UNPAID, AccountDeletion, deal_open, money_open, safe)
from backend.infrastructure.files.account_files import AccountFiles

NOW = 1_800_000_000_000
UID, OTHER = "broker_1", "broker_2"
CONSENT = {"operationId": "op", "confirmed": True, "reason": "stopped", "note": "private note"}


class Store:
    def __init__(self, data):
        self.data, self.fail = data, None

    def _find(self, collection, field, uid, array=False):
        return [(path.split("/")[1], copy.deepcopy(row)) for path, row in self.data.items()
                if path.startswith(collection + "/") and path.count("/") == 1
                and (uid in (row.get(field) or []) if array else row.get(field) == uid)]

    async def transaction(self, handler):
        store, draft = self, copy.deepcopy(self.data)

        class Tx:
            async def get(self, path):
                return copy.deepcopy(draft.get(path))

            def set(self, path, value):
                draft[path] = value

            def update(self, path, value):
                draft[path] = {**draft[path], **value}

            async def related(self, collection, field, uid, array):
                return [row for _, row in store._find(collection, field, uid, array)]

            async def rows(self, collection, field, uid):
                return store._find(collection, field, uid)
        result = await handler(Tx())
        self.data = draft
        return result

    async def pending(self):
        return [row for path, row in self.data.items()
                if path.startswith("accountClosures/") and row["status"] in ("closing", "closed", "restoring")]

    async def read(self, path):
        return copy.deepcopy(self.data.get(path))

    async def rows(self, collection, field, uid, *, array=False):
        return self._find(collection, field, uid, array)

    async def each(self, rows, action):
        for row in rows:
            await action(*row)

    async def change(self, path, data):
        self.data[path] = {**self.data[path], **data}

    async def replace(self, path, data):
        self.data[path] = data

    async def erase(self, path, *, keep_document=False):
        if self.fail and path.startswith(self.fail):
            raise RuntimeError("synthetic outage")
        for key in list(self.data):
            if key.startswith(path + "/") or (key == path and not keep_document):
                del self.data[key]


class Files:
    def __init__(self, names):
        self.names = set(names)

    async def delete(self, folder, *, keep=()):
        self.names = {n for n in self.names if not n.startswith(folder) or n.startswith(tuple(keep))}


class World:
    def __init__(self):
        mine = {"brokerUid": UID}
        self.store = Store({
            f"users/{UID}": {"roles": ["broker"], "displayName": "Synthetic", "phone": "+910000000000"},
            f"users/{UID}/pushDevices/a": {"token": "t"},
            "users/admin": {"roles": ["admin"]},
            f"users/{OTHER}": {"roles": ["broker"]},
            f"tk2Brokers/{UID}": {"name": "Synthetic"}, f"tk2Brokers/{UID}/tenants/x": {"data": {}},
            f"tk2Brokers/{OTHER}": {"name": "Other"},
            "tk2Listings/home": {**mine, "active": True}, "tk2Private/home": mine,
            "tk2Private/hidden": mine,
            "tk2Listings/theirs": {"brokerUid": OTHER, "active": True}, "tk2Private/theirs": {"brokerUid": OTHER},
            "tk2Invites/invite": mine, "tk2PhotoDrops/drop": mine, "tk2TenantLinks/link": mine,
            "tk2Trips/t_home": mine, "tk2Trips/t_done": mine,
            "tk2Deals/t_done": {**mine, "b": {"ended": "tenant"}},
            "tk2Visits/v": {**mine, "status": "done", "refundStatus": "not_required",
                            "brokerEntitlementPaise": 9500, "settlementStatus": "settled"},
            "tk2VisitPayments/v": {**mine, "mode": "live", "amountPaise": 10000, "state": "captured"},
            "agreements/signed": {**mine, "status": "completed", "participantUids": [UID, "t"], "propertyId": "let"},
            "agreements/draft": {**mine, "status": "draft", "participantUids": [UID]},
            "properties/let": {**mine, "participantUids": [UID]},
            "properties/empty": {**mine, "participantUids": [UID]},
            "brokerDocumentRequests/r1": {**mine, "draftId": "draft"}, "documentRequestSecrets/r1": {"token": "s"},
            "brokerDocumentRequests/r2": {**mine, "draftId": "signed"},
            "tk2ReminderDevices/d": {"uid": UID}, "tkLiveOnboarding/" + UID: {"last2": "11"},
            "tkLiveBeneficiaries/" + UID: {"uid": UID, "approved": True, "accountId": "acc_1"},
        })
        self.files = Files([
            "tk2/listings/home/1", "tk2/listings/theirs/1", "tk2/listings/hidden/1", "tk2/drops/drop/1",
            "tk2/ownerPhotos/invite/1", f"users/{UID}/documents/onboarding/aadhaar-front",
            f"users/{UID}/documents/onboarding/selfie", f"users/{UID}/documents/drafts/signed/revisions/1/a",
            f"users/{UID}/documents/drafts/draft/revisions/1/a", f"users/{OTHER}/documents/onboarding/selfie",
            "agreements/signed/final.pdf", "agreements/draft/a", "properties/let/1", "properties/empty/1",
            "tk2/visits/v/pass", "tk2/deals/t_done/a"])
        self.logins, self.disabled = {UID, OTHER, "admin"}, []

    def service(self, uid=UID, age=0):
        async def delete(uid):
            self.logins.discard(uid)

        async def disable(uid):
            self.disabled.append(uid)

        async def revoke(uid):
            pass
        auth = {"uid": uid, "token": {"auth_time": (NOW - age) / 1000}} if uid else None
        return AccountDeletion(auth, self.store, {"delete": delete, "disable": disable, "revoke": revoke},
                               self.files, now=lambda: NOW)


@pytest.fixture
def world():
    return World()


async def blockers(world):
    result = await world.service()["read"]()
    assert result["canClose"] is (not result["blockers"])
    with_blockers = result["blockers"]
    if with_blockers:
        before = copy.deepcopy(world.store.data)
        with pytest.raises(AccountClosureError):
            await world.service()["close"](CONSENT)
        assert world.store.data == before and UID in world.logins
    return with_blockers


async def test_deletes_the_broker_and_keeps_shared_records_and_other_people(world):
    before = copy.deepcopy(world.store.data)
    assert (await world.service()["read"]())["permanent"] is True
    result = await world.service()["close"](CONSENT)
    assert result == {"closed": True, "status": "deleted", "permanent": True, "recordsRetained": True}
    data = world.store.data
    kept = {"users/admin", f"users/{OTHER}", f"tk2Brokers/{OTHER}", "tk2Listings/theirs", "tk2Private/theirs",
            "tk2Trips/t_done", "tk2Deals/t_done", "tk2Visits/v", "tk2VisitPayments/v", "agreements/signed",
            "properties/let", "brokerDocumentRequests/r2"}
    assert all(data[path] == before[path] for path in kept)
    logs = {path for path in data if path.startswith("adminAuditLogs/")}
    assert set(data) - kept - logs == {f"users/{UID}", f"accountClosures/{UID}", f"tkLiveBeneficiaries/{UID}"}
    assert data[f"tkLiveBeneficiaries/{UID}"]["approved"] is False
    assert data[f"users/{UID}"]["paused"] is True
    left = str({path: data[path] for path in data if UID in path or path in logs})
    assert not any(text in left for text in ("Synthetic", "+91", "private note"))
    assert world.files.names == {
        "tk2/listings/theirs/1", f"users/{OTHER}/documents/onboarding/selfie", "agreements/signed/final.pdf",
        f"users/{UID}/documents/drafts/signed/revisions/1/a", "properties/let/1", "tk2/visits/v/pass",
        "tk2/deals/t_done/a"}
    assert world.logins == {OTHER, "admin"}


async def test_owner_papers_used_by_a_kept_deal_stay(world):
    used, spare = "tk2/owners/invite/used.jpg", "tk2/owners/invite/spare.jpg"
    world.files.names |= {used, spare, "tk2/owners/other/1"}
    world.store.data["tk2Invites/invite"] = {"brokerUid": UID, "ownerUid": "owner", "recipient": "+910000000001"}
    world.store.data["tk2Deals/t_done"]["o"] = {"docsAt": 1, "docs": {"Aadhaar front": used, "odd": 1}}
    await world.service()["close"](CONSENT)
    assert used in world.files.names and "tk2/owners/other/1" in world.files.names
    assert spare not in world.files.names
    assert world.store.data["tk2Invites/invite"] == {"brokerUid": UID, "ownerUid": "owner"}


@pytest.mark.parametrize("field", ["brokerUid", "customerUid"])
async def test_a_booked_visit_blocks_on_either_side(world, field):
    world.store.data["tk2Visits/next"] = {field: UID, "status": "booked", "at": NOW + 1}
    assert await blockers(world) == [BOOKED]


@pytest.mark.parametrize("payment,visit,expected", [
    ({}, {}, None),
    ({"state": "ready", "at": NOW + 1}, {}, CHECKOUT),
    ({"state": "creating"}, {}, CHECKOUT),
    ({"state": "ready", "at": NOW - 1}, {}, None),
    ({"state": "abandoned", "at": NOW + 1}, {}, None),
    ({"mode": "test"}, {"status": "booked"}, None),
    ({}, {"status": "booked", "settlementStatus": "not_due"}, UNPAID),
    ({}, {"settlementStatus": "pending"}, UNPAID),
    ({}, {"settlementStatus": "review"}, UNPAID),
    ({}, {"settlementStatus": "fee_pending", "brokerEntitlementPaise": 0}, UNPAID),
    ({}, {"settlementStatus": "not_due", "brokerEntitlementPaise": 0}, None),
    ({}, {"settlementStatus": "not_due", "brokerEntitlementPaise": 0, "refundStatus": "pending"}, UNPAID),
    ({}, {"settlementStatus": "not_due", "brokerEntitlementPaise": 0, "refundStatus": "failed"}, UNPAID),
    ({}, {"brokerAbsence": "reported"}, UNPAID),
    ({}, None, UNPAID),
])
def test_unfinished_money(payment, visit, expected):
    base = {"status": "done", "refundStatus": "not_required", "brokerEntitlementPaise": 9500,
            "settlementStatus": "settled"}
    payment = {"mode": "live", "amountPaise": 10000, "state": "captured", **payment}
    assert money_open(payment, {} if visit is None else {**base, **visit}, NOW) == expected


async def test_unpaid_money_an_open_deal_and_an_office_hold_block(world):
    world.store.data["tk2Visits/v"]["settlementStatus"] = "pending"
    world.store.data["tk2Deals/open"] = {"brokerUid": UID, "b": {}, "t": {}, "o": {}}
    world.store.data[f"tk2AdminBrokers/{UID}"] = {"moneyPaused": True}
    assert await blockers(world) == [UNPAID, DEALING, HELD]


def test_a_deal_is_open_until_the_tenant_lives_there():
    paid = {"paid": True, "keysOk": True}
    steps = {"steps": [{"who": "tenant"}, {"who": "b"}], "1": True}
    assert deal_open({"b": {"soc": {"none": True}}, "t": {}})
    assert not deal_open({"b": {"soc": {"none": True}}, "t": paid})
    assert deal_open({"b": {"soc": steps}, "t": paid})
    assert not deal_open({"b": {"soc": steps}, "t": {**paid, "soc": {"0": True}}})
    assert deal_open({"b": {}, "t": paid})


async def test_an_old_sign_in_or_missing_consent_deletes_nothing(world):
    before = copy.deepcopy(world.store.data)
    assert (await world.service(age=700_000)["read"]())["requiresLogin"] is True
    for service, data in [(world.service(age=700_000), CONSENT), (world.service(), {**CONSENT, "confirmed": False}),
                          (world.service(), {**CONSENT, "operationId": "../x"}), (world.service(uid=None), CONSENT)]:
        with pytest.raises(AccountClosureError):
            await service["close"](data)
    assert world.store.data == before


@pytest.mark.parametrize("who", ["same person", "admin"])
async def test_a_half_finished_deletion_can_be_finished(world, who):
    world.store.fail = "tk2Invites/"
    with pytest.raises(AccountClosureError) as error:
        await world.service()["close"](CONSENT)
    assert error.value.code == "unavailable" and UID in world.logins
    assert "tk2Listings/home" not in world.store.data
    world.store.fail = None
    if who == "admin":
        with pytest.raises(AccountClosureError):
            await world.service(uid=OTHER)["finish"]({"uid": UID})
        assert (await world.service("admin")["list"]())["requests"][0]["uid"] == UID
        await world.service("admin")["finish"]({"uid": UID})
    else:
        assert (await world.service(age=700_000)["read"]())["canClose"] is True
        await world.service(age=700_000)["close"](CONSENT)
    assert UID not in world.logins
    assert world.store.data[f"accountClosures/{UID}"]["status"] == "deleted"
    with pytest.raises(AccountClosureError):
        await world.service("admin")["restore"]({"uid": UID})


@pytest.mark.parametrize("roles", [["broker", "owner"], ["owner"], ["tenant"]])
async def test_owner_and_tenant_accounts_keep_the_older_pause(world, roles):
    world.store.data[f"users/{UID}"]["roles"] = roles
    assert "permanent" not in await world.service()["read"]()
    assert (await world.service()["close"](CONSENT))["status"] == "closed"
    assert UID in world.logins and world.disabled == [UID] and "tk2Listings/home" in world.store.data


async def test_an_admin_cannot_delete_their_own_account(world):
    with pytest.raises(AccountClosureError):
        await world.service("admin")["close"](CONSENT)
    assert "admin" in world.logins


async def test_ids_and_folders_cannot_reach_other_peoples_files():
    assert not any(map(safe, ["", "a/b", "..", "a.b", None, "a\n"]))
    for folder in ("", "users", "users/", "users//", "tk2/people//", "users/abc"):
        with pytest.raises(ValueError):
            await AccountFiles(None).delete(folder)
