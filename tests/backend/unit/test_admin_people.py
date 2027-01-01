"""Whole journeys, monthly rent, unfinished sign-ups, live money and account actions."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.domain.admin.accounts import AccountDesk
from backend.domain.admin.portal import AdminError
from backend.shared.compat import DomainError
from tests.backend.unit.test_admin_portal import ADMIN, DAY, HOUR, NOW, Store

# NOW is 15 January 2027, 1:30 PM in India.
DATES = {"agreementStart": "2026-11-01", "agreementEnd": "2027-09-30"}


class Office(Store):
    """Also stands in for the records a deletion reads."""

    def __init__(self):
        super().__init__()
        self.calls, self.fail, self.files = [], "", []
        self.record("tenants", "t1", name="Meera", phone="+91 90000 00050", status="looking", createdAt=NOW - 9 * DAY, areas=["Kondapur"],
                    budget=30000, notes=[{"at": NOW - 8 * DAY, "text": "Likes lake view"}])

    def record(self, kind, id, broker="ravi", **data):
        self.rows[f"tk2Brokers/{broker}/{kind}/{id}"] = {"deleted": False, "data": {"id": id, **data}, "updatedAt": NOW}

    def house(self, id="m1", **data):
        self.record("managed", id, **{"title": "Flat 9", "ownerName": "Omar", "ownerPhone": "9000000070", "tenantName": "Meera",
                                      "tenantPhone": "9000000050", "rent": 20000, "createdAt": NOW - 90 * DAY, **DATES, **data})

    def broker_login(self, uid="halfway", **user):
        self.rows[f"users/{uid}"] = {"roles": ["broker"], "displayName": "Tara", "phone": "+919000000080", "createdAt": NOW - DAY, **user}
        self.logins.append({"id": uid, "phone": "+919000000080", "email": "", "name": "", "disabled": False, "createdMs": NOW - DAY, "lastSeenMs": NOW - DAY})

    def deal(self, **changes):
        self.rows["tk2Deals/d1"] = {
            "brokerUid": "ravi", "tenantUid": "t1", "tenantName": "Meera", "tenantPhone": "+919000000050", "verifiedOwnerUid": "o1",
            "ownerName": "Omar", "ownerPhone": "+919000000070", "title": "2 BHK", "listingId": "home", "token": 5000, "rent": 20000,
            "createdAt": NOW - 5 * DAY, "b": {}, "t": {}, "o": {}, **changes}

    # What AccountRepository offers.
    async def transaction(self, handler):
        store = self

        async def wrapped(tx):
            async def rows(collection, field, uid):
                return [(row["id"], row) for row in store.under(collection) if row.get(field) == uid]

            async def related(collection, field, uid, array):
                return [row for row in store.under(collection) if (uid in (row.get(field) or []) if array else row.get(field) == uid)]
            tx.rows, tx.related = rows, related
            return await handler(tx)
        return await super().transaction(wrapped)

    async def found(self, collection, field, uid, *, array=False):
        return [(row["id"], row) for row in self.under(collection) if (uid in (row.get(field) or []) if array else row.get(field) == uid)]

    async def each(self, rows, action):
        for row in rows:
            await action(*row)

    async def change(self, path, data):
        self.rows[path].update(data)

    async def replace(self, path, data):
        self.rows[path] = data

    async def erase(self, path, *, keep_document=False):
        for key in [key for key in self.rows if key.startswith(path + "/") or key == path and not keep_document]:
            del self.rows[key]

    def identity(self):
        def action(name):
            async def call(*values):
                if self.fail == name:
                    raise DomainError("auth/phone-number-already-exists", "taken")
                self.calls.append((name, *values))
            return call
        return {name: action(name) for name in ("disable", "enable", "revoke", "update", "delete", "read")}


@pytest.fixture
def store():
    return Office()


def desk(store):
    class Accounts:
        def __getattr__(self, name):
            return store.found if name == "rows" else getattr(store, name)

    async def delete(folder, keep=()):
        store.files.append(folder)
    return AccountDesk(store, accounts=Accounts(), identity=store.identity(), account_files=SimpleNamespace(delete=delete),
                       now=lambda: NOW, mode=store.mode)


async def look(store):
    return await desk(store).overview(ADMIN, {})


async def person(store, role="tenant"):
    row, = [row for row in (await look(store))["people"] if row["role"] == role]
    return await desk(store).person(ADMIN, {"id": row["id"]})


def states(page):
    return {step["title"]: step["state"] for step in page["person"]["journey"]}


# ------------------------------------------------------------------- people

async def test_one_phone_number_is_one_person_across_the_app_the_web_and_a_rented_home(store):
    store.visit()
    store.rows["tk2TenantLinks/l"] = {"brokerUid": "ravi", "name": "Meera", "phone": "9000000050", "status": "filled",
                                      "createdAt": NOW - 9 * DAY, "filledAt": NOW - 8 * DAY}
    store.house()
    page = await person(store)
    row = page["person"]
    assert row["name"] == "Meera" and row["group"] == "living" and row["home"] == "Flat 9" and row["visits"] == 1
    assert states(page)["Filled own details"] == "done" and states(page)["Agreement signed"] == "skip"
    assert page["wants"][:2] == ["Budget: 30000", "Areas: Kondapur"] and len(page["money"]) == 1
    assert any("Likes lake view" in entry["text"] for entry in page["history"])
    assert "9000000050" not in row["id"]


async def test_a_tenant_moves_through_the_deal_and_only_confirmed_steps_count(store):
    store.deal(t={"tokenPaid": True, "paid": True})  # Claimed by the tenant's own phone only.
    page = await person(store)
    assert page["person"]["step"] == "Token paid" and states(page)["Blocked a home"] == "now" and states(page)["Booked a visit"] == "skip"
    store.deal(completion={"t": {"tokenPaid": True, "tokenAt": NOW - 4 * DAY}}, t={"docsAt": NOW - 4 * DAY})
    data = await look(store)
    stuck = next(row for row in data["problems"] if row["kind"] == "deal_stuck")
    assert "Waiting for the owner" in stuck["text"]
    page = await person(store)
    assert page["person"]["group"] == "moving" and page["deals"][0]["stageNo"] == 2 and states(page)["Booked a visit"] == "skip"
    store.deal(b={"ended": "owner"})
    page = await person(store)
    assert page["person"]["group"] == "looking" and page["deals"][0]["stage"] == "Stopped by the owner"


async def test_the_owner_journey_follows_the_link_the_home_and_the_rent(store):
    store.rows["tk2Invites/i"] = {"brokerUid": "ravi", "ownerName": "Omar", "recipient": "+919000000070", "createdAt": NOW - 20 * DAY}
    page = await person(store, "owner")
    assert page["person"]["group"] == "invited" and states(page)["Opened the link"] == "now"
    store.rows["tk2Invites/i"].update(ownerUid="o1", listingId="home", updatedAt=NOW - 19 * DAY)
    store.rows["tk2Private/home"] = {"brokerUid": "ravi", "ownerUid": "o1", "inviteId": "i", "listing": {"createdAt": NOW - 19 * DAY},
                                     "ownerAnswers": {"ownerName": "Omar", "ownerContact": "+919000000070"}}
    page = await person(store, "owner")
    assert page["person"]["group"] == "finding" and states(page)["Tenant found"] == "now" and page["homes"][0]["title"] == "2 BHK"
    store.house(listingId="home")
    page = await person(store, "owner")
    assert page["person"]["group"] == "renting" and page["rents"][0]["tenantName"] == "Meera"
    homes = {row["id"]: row for row in (await look(store))["homes"]}
    assert homes["home"]["state"] == "rented" and homes["home"]["ownerName"] == "Omar" and homes["home"]["tenantName"] == "Meera"


async def test_moved_out_and_stopped_tenants_are_kept(store):
    store.record("tenants", "t1", name="Meera", phone="9000000050", status="off", closeReason="stopped")
    assert (await person(store))["person"]["step"] == "Stopped looking"
    store.house(tenantName="", tenantPhone="", pastTenants=[{"id": "p", "name": "Kabir", "phone": "9000000061", "from": "2026-01-01", "to": "2026-10-31"}])
    gone = next(row for row in (await look(store))["people"] if row["name"] == "Kabir")
    assert gone["group"] == "left" and gone["step"] == "Moved out"


# --------------------------------------------------------------------- rent

async def test_monthly_rent_shows_who_paid_who_is_late_and_what_the_owner_got(store):
    store.house(collectsRent=True, paid=[
        {"month": "2026-11", "kind": "rent", "at": NOW - 70 * DAY, "amount": 20000}, {"month": "2026-11", "kind": "payout", "at": NOW - 69 * DAY, "amount": 18000},
        {"month": "2026-12", "kind": "rent", "at": NOW - 40 * DAY, "amount": 12000}])
    data = await look(store)
    rent, = data["rents"]
    assert [(row["month"], row["state"]) for row in rent["months"]] == [("2027-01", "late"), ("2026-12", "part"), ("2026-11", "paid")]
    assert rent["lateMonths"] == 1 and rent["missingRupees"] == 28000 and rent["months"][2]["ownerRupees"] == 18000
    kinds = {row["kind"]: row for row in data["problems"]}
    assert kinds["rent_late"]["personId"] == rent["tenantId"] and kinds["rent_part"]["amountPaise"] == 800000 and "rent_not_passed" not in kinds
    assert data["brokers"][0]["lateRents"] == 1 and data["brokers"][0]["living"] == 1


async def test_rent_follows_the_brokers_late_day_and_the_agreement(store):
    store.rows["tk2Brokers/ravi"]["reminders"] = {"lateDay": 15}
    store.house(paid=[{"month": "2026-11", "kind": "rent", "at": NOW, "amount": 0}, {"month": "2026-12", "kind": "rent", "at": NOW, "amount": 20000}])
    assert (await look(store))["rents"][0]["months"][0]["state"] == "due"
    store.house(agreementStart="2026-11-01", agreementEnd="2026-12-31", paid=[])
    data = await look(store)
    assert [row["month"] for row in data["rents"][0]["months"]] == ["2026-12", "2026-11"]
    assert {"rent_late", "agreement_ending"} <= {row["kind"] for row in data["problems"]}
    store.house(tenantName="", tenantPhone="")
    assert (await look(store))["rents"] == []


async def test_money_kept_from_the_owner_and_old_repairs_are_flagged(store):
    store.house(collectsRent=True, paid=[{"month": "2026-11", "kind": "rent", "at": NOW - 60 * DAY, "amount": 20000}],
                repairs=[{"id": "r", "title": "Tap", "status": "new", "createdAt": NOW - 20 * DAY}, {"id": "x", "status": "closed", "createdAt": 1}])
    kinds = {row["kind"]: row for row in (await look(store))["problems"]}
    assert kinds["rent_not_passed"]["amountPaise"] == 2000000 and "20 days" in kinds["repair_open"]["text"]


# ----------------------------------------------------------------- sign-ups

async def test_unfinished_sign_ups_show_the_step_they_reached(store):
    store.broker_login()
    store.logins.append({"id": "half", "phone": "+919000000099", "email": "", "name": "", "disabled": False, "createdMs": NOW, "lastSeenMs": NOW})
    store.logins.append({"id": "boss", "phone": "", "email": "boss@example.invalid", "name": "", "disabled": False, "createdMs": 1, "lastSeenMs": 1})
    data = await look(store)
    found = {row["uid"]: row for row in data["signups"]}
    assert set(found) == {"half", "halfway"}
    assert found["half"]["stuckAt"] == "Name and details" and found["half"]["role"] == ""
    assert found["halfway"]["stuckAt"] == "Approved by TrustKeyper" and found["halfway"]["stepsDone"] == 2
    assert next(row for row in data["brokers"] if row["uid"] == "halfway")["missing"] is False
    kinds = [row["kind"] for row in data["problems"] if row["brokerUid"] == "halfway"]
    assert kinds == ["waiting_approval"]
    await desk(store).save_account(ADMIN, {"uid": "halfway", "action": "approve"})
    assert next(row for row in (await look(store))["signups"] if row["uid"] == "halfway")["stuckAt"] == "Bank added"


async def test_a_visitor_with_a_login_is_a_tenant_and_not_a_half_sign_up(store):
    store.visit()
    store.logins.append({"id": "t1", "phone": "+919000000050", "email": "", "name": "", "disabled": False, "createdMs": NOW, "lastSeenMs": NOW})
    assert "t1" not in [row["uid"] for row in (await look(store))["signups"]]


async def test_the_broker_page_counts_people_and_shows_the_journey(store):
    store.visit()
    store.house()
    page = await desk(store).broker(ADMIN, {"uid": "ravi"})
    assert page["broker"]["tenants"] == 1 and page["broker"]["owners"] == 1 and len(page["people"]) == 2 and len(page["rents"]) == 1
    steps = {row["title"]: row["state"] for row in page["journey"]}
    assert steps["Approved by TrustKeyper"] == "done" and steps["First visit done"] == "done" and steps["First money received"] == "now"
    assert any("Tenant added: Meera" == entry["text"] for entry in page["history"])


# --------------------------------------------------------------- live money

async def test_live_money_is_read_from_the_real_payout_records(store):
    store.mode = "live"
    store.visit(paymentMode="live", brokerEntitlementPaise=28500, commissionPaise=1500, settlementStatus="processed")
    store.visit("practice")
    store.rows["tkLiveVisitTransfers/v1"] = {"brokerUid": "ravi", "amountPaise": 28500, "state": "processed", "transferId": "trf_1"}
    data = await look(store)
    row, = data["money"]
    assert data["mode"] == "live" and data["canMoveMoney"] is False and row["stage"] == "moving" and row["sentPaise"] == 0
    store.rows["tkLiveVisitTransfers/v1"]["state"] = "settled"
    row, = (await look(store))["money"]
    assert row["stage"] == "sent" and row["sentPaise"] == 28500
    for state, kind in (("failed", "payout_failed"), ("odd", None)):
        store.rows["tkLiveVisitTransfers/v1"]["state"] = state
        found = [item for item in (await look(store))["problems"] if item["moneyId"] == "v1"]
        assert not kind or [item["kind"] for item in found] == [kind] and found[0]["action"] == "open_money"
    store.rows["tkLiveVisitQueue/v1"] = {"state": "review"}
    del store.rows["tkLiveVisitTransfers/v1"]
    assert "needs_review" in [item["kind"] for item in (await look(store))["problems"]]


async def test_the_live_bank_comes_from_razorpay_and_never_shows_the_number(store):
    store.mode = "live"
    store.rows["tkLiveOnboarding/ravi"] = {"state": "pending", "last2": "41"}

    async def bank():
        return next(row for row in (await look(store))["brokers"] if row["uid"] == "ravi")["bank"]
    assert await bank() == {"state": "waiting", "summary": "ending 41", "mark": ""}
    store.rows["tkLiveOnboarding/ravi"]["state"] = "rejected"
    assert (await bank())["state"] == "problem" and "bank_problem" in [row["kind"] for row in (await look(store))["problems"]]
    store.rows["tkLiveBeneficiaries/ravi"] = {"approved": True, "ownershipVerified": True, "mode": "live"}
    assert (await bank())["state"] == "verified"


# ---------------------------------------------------------- account actions

@pytest.mark.parametrize("action", ["person", "save_account", "delete_account", "save_tenant"])
async def test_account_actions_need_an_admin(store, action):
    before = deepcopy(store.rows)
    with pytest.raises(AdminError) as error:
        await getattr(desk(store), action)({"uid": "ravi", "token": {}}, {"uid": "ravi", "action": "pause", "confirm": "DELETE", "reason": "test"})
    assert error.value.code == "permission-denied" and store.rows == before and store.calls == []


async def test_admins_cannot_touch_themselves_or_other_admins(store):
    store.rows["users/second"] = {"roles": ["admin", "broker"]}
    for uid in ("boss", "second", "../x", None):
        for call in (desk(store).save_account(ADMIN, {"uid": uid, "action": "pause", "reason": "test"}),
                     desk(store).delete_account(ADMIN, {"uid": uid, "confirm": "DELETE", "reason": "test"})):
            with pytest.raises(AdminError):
                await call
    assert store.calls == [] and "paused" not in store.rows["users/second"]


async def test_pause_locks_the_login_and_bookings_and_resume_undoes_only_that(store):
    await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "pause", "reason": "Asked us to stop"})
    assert store.rows["users/ravi"]["paused"] is True and [call[0] for call in store.calls] == ["disable", "revoke"]
    row = next(row for row in (await look(store))["brokers"] if row["uid"] == "ravi")
    assert row["paused"] and row["bookingsStopped"]
    await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "resume"})
    assert store.rows["users/ravi"]["paused"] is False and store.rows["tk2AdminBrokers/ravi"]["bookingsStopped"] is False
    store.rows["tk2AdminBrokers/ravi"].update(bookingsStopped=True, bookingsStoppedReason="Complaints")
    await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "pause", "reason": "Again"})
    await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "resume"})
    assert store.rows["tk2AdminBrokers/ravi"]["bookingsStopped"] is True
    assert {"account.paused", "account.resumed"} <= {row["action"] for row in store.under("adminAuditLogs")}


async def test_edit_changes_the_login_the_profile_and_the_shared_homes(store):
    await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "edit", "changes": {
        "name": "Ravi K", "phone": "98765 43210", "email": "Ravi@Example.com", "city": "Pune"}})
    assert store.calls == [("update", "ravi", {"displayName": "Ravi K", "phoneNumber": "+919876543210", "email": "ravi@example.com", "emailVerified": False})]
    profile = store.rows["tk2Brokers/ravi"]
    assert (profile["name"], profile["phone"], profile["account"]["city"]) == ("Ravi K", "+919876543210", "Pune") and profile["account"]["payout"]
    assert store.rows["tk2Listings/home"]["bn"] == "Ravi K" and store.rows["users/ravi"]["email"] == "ravi@example.com"
    store.fail, before = "update", deepcopy(store.rows)
    with pytest.raises(AdminError, match="already uses"):
        await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "edit", "changes": {"phone": "9876543211"}})
    assert store.rows == before


@pytest.mark.parametrize("data", [{"action": "edit", "changes": {"phone": "123"}}, {"action": "edit", "changes": {"roles": ["admin"]}},
                                  {"action": "edit"}, {"action": "promote"}, {"action": "pause"}, {"action": "reject", "reason": " "}])
async def test_wrong_account_changes_save_nothing(store, data):
    before = deepcopy(store.rows)
    with pytest.raises(AdminError):
        await desk(store).save_account(ADMIN, {"uid": "ravi", **data})
    assert store.rows == before and store.calls == []


async def test_a_number_checked_by_razorpay_cannot_change(store):
    store.mode = "live"
    store.rows["tkLiveOnboarding/ravi"] = {"state": "verified"}
    with pytest.raises(AdminError, match="old number"):
        await desk(store).save_account(ADMIN, {"uid": "ravi", "action": "edit", "changes": {"phone": "9876543210"}})


async def test_a_half_finished_sign_up_can_be_deleted_even_when_paused(store):
    store.broker_login(paused=True)
    assert await desk(store).delete_account(ADMIN, {"uid": "halfway"}) == {"canDelete": True, "blockers": []}
    assert store.calls == []
    with pytest.raises(AdminError, match="short reason"):
        await desk(store).delete_account(ADMIN, {"uid": "halfway", "confirm": "DELETE"})
    assert await desk(store).delete_account(ADMIN, {"uid": "halfway", "confirm": "DELETE", "reason": "Asked by phone"}) == {"deleted": True}
    assert store.calls == [("disable", "halfway"), ("delete", "halfway")] and "displayName" not in store.rows["users/halfway"]
    store.logins = [row for row in store.logins if row["id"] != "halfway"]
    data = await look(store)
    assert "halfway" not in str([data["brokers"], data["signups"], data["people"]])


async def test_booked_visits_and_open_move_ins_block_deletion_and_finished_ones_do_not(store):
    store.visit("next", status="booked", at=NOW + DAY, doneAt=0)
    store.deal()
    answer = await desk(store).delete_account(ADMIN, {"uid": "ravi"})
    assert answer["canDelete"] is False and len(answer["blockers"]) == 2
    before = deepcopy(store.rows)
    with pytest.raises(AdminError):
        await desk(store).delete_account(ADMIN, {"uid": "ravi", "confirm": "DELETE", "reason": "test"})
    assert store.rows == before and store.calls == []
    store.visit("next")
    signed = {"signed": "x", "signedAt": NOW - 40 * DAY}
    store.deal(b={"docsOk": {"tenant": True, "owner": True}, "v": 1, "stamp": "x", "handover": {"at": NOW - 30 * DAY}, "soc": {"none": True}},
               t={"reply": {"v": 1, "ok": True}, "keysOk": True}, o={"reply": {"v": 1, "ok": True}},
               completion={"t": {"tokenPaid": True, "paid": True, **signed}, "o": {"feePaid": True, "brokPaid": True, **signed}})
    assert (await person(store))["person"]["group"] == "living"
    assert (await desk(store).delete_account(ADMIN, {"uid": "ravi", "confirm": "DELETE", "reason": "test"}))["deleted"]
    assert not any(key.startswith(("tk2Brokers/ravi", "tk2Listings/")) for key in store.rows) and "tk2Visits/next" in store.rows


async def test_an_unfinished_deletion_can_be_repeated(store):
    store.broker_login()
    store.fail = "delete"
    with pytest.raises(AdminError, match="not fully deleted"):
        await desk(store).delete_account(ADMIN, {"uid": "halfway", "confirm": "DELETE", "reason": "test"})
    store.fail = ""
    assert (await desk(store).delete_account(ADMIN, {"uid": "halfway", "confirm": "DELETE", "reason": "test"}))["deleted"]


async def test_a_tenant_in_a_brokers_list_can_be_corrected_or_removed(store):
    ask = {"brokerUid": "ravi", "recordId": "t1"}
    await desk(store).save_tenant(ADMIN, {**ask, "changes": {"name": "Meera Rao", "phone": "9000000051"}})
    saved = store.rows["tk2Brokers/ravi/tenants/t1"]
    assert saved["data"]["name"] == "Meera Rao" and saved["data"]["phone"] == "+919000000051" and saved["data"]["budget"] == 30000
    await desk(store).save_tenant(ADMIN, {**ask, "remove": True})
    assert store.rows["tk2Brokers/ravi/tenants/t1"] == {"deleted": True, "updatedAt": NOW}
    with pytest.raises(AdminError, match="no longer"):
        await desk(store).save_tenant(ADMIN, {**ask, "remove": True})


async def test_nothing_is_erased_or_paused_when_the_login_cannot_be_changed(store):
    store.broker_login()
    store.fail = "disable"
    before = deepcopy(store.rows)
    for action in (desk(store).delete_account(ADMIN, {"uid": "halfway", "confirm": "DELETE", "reason": "test"}),
                   desk(store).save_account(ADMIN, {"uid": "halfway", "action": "pause", "reason": "test"})):
        with pytest.raises(AdminError):
            await action
    assert store.rows == before


async def test_an_owner_saved_with_an_agent_role_shows_as_an_owner_of_their_agent(store):
    store.broker_login()
    store.rows["tk2Invites/link"] = {"brokerUid": "ravi", "recipient": "+919000000080", "ownerName": "Tara", "houseName": "Green 4",
                                     "ownerUid": "halfway", "listingId": "", "createdAt": NOW}
    store.rows["tk2Brokers/halfway"] = {"name": "", "phone": ""}  # Opening the app once leaves an empty one.
    data = await look(store)
    assert "halfway" not in {row["uid"] for row in (*data["signups"], *data["brokers"])}
    owner, = [row for row in data["people"] if row["role"] == "owner" and row["name"] == "Tara"]
    assert owner["brokerUids"] == ["ravi"]
    # A real agent who also lets a home stays an agent.
    store.rows["users/halfway"]["approvalStatus"] = "approved"
    assert "halfway" in {row["uid"] for row in (await look(store))["brokers"]}
