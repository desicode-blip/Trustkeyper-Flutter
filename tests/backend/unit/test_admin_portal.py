"""Admin portal: access, honest numbers, problem checks and the two switches."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.domain.admin.holds import BOOKINGS_STOPPED, MONEY_PAUSED
from backend.domain.admin.portal import AdminError, AdminPortal
from backend.domain.admin.problems import rupees
from backend.domain.admin.rows import houses_of
from backend.domain.payments.finance.model import FinanceError, digest
from backend.domain.payments.visit_payments import VisitPaymentError, VisitPaymentService
from tests.backend.unit import test_finance as finance
from tests.backend.unit import test_visit_payments as visits

NOW = 1_800_000_000_000
HOUR, DAY = 3_600_000, 86_400_000
ADMIN = {"uid": "boss", "token": {"email": "boss@example.invalid", "firebase": {"sign_in_provider": "phone"}}}
COLLECTIONS = {"brokers": "tk2Brokers", "listings": "tk2Listings", "visits": "tk2Visits", "payments": "tk2VisitPayments",
               "invites": "tk2Invites", "tenantLinks": "tk2TenantLinks", "deals": "tk2Deals", "invoices": "tk2FinanceInvoices",
               "transfers": "tk2FinanceTransfers", "queue": "tk2FinanceQueue", "contracts": "tk2FinanceContracts",
               "controls": "tk2AdminBrokers", "notes": "tk2AdminProblems", "users": "users", "private": "tk2Private",
               "liveTransfers": "tkLiveVisitTransfers", "liveQueue": "tkLiveVisitQueue", "beneficiaries": "tkLiveBeneficiaries",
               "onboarding": "tkLiveOnboarding"}


def bank(number="001122334821", holder="Ravi Kumar"):
    return {"payout": {"primary": "m1", "methods": [
        {"id": "m1", "type": "bank", "bank": "HDFC Bank", "accountNumber": number, "ifsc": "HDFC0000001", "holder": holder}]}}


class Store:
    def __init__(self):
        self.truncated, self.mode, self.logins = [], "test", []
        self.rows = {
            "users/boss": {"roles": ["admin"], "displayName": "Asha"},
            "users/ravi": {"roles": ["broker"], "approvalStatus": "approved"},
            "tk2FinanceOperators/boss": {"enabled": True, "mode": "test"},
            "tk2Brokers/ravi": {"name": "Ravi Kumar", "phone": "+919000000001", "account": {**bank(), "city": "Hyderabad"},
                                "managed": [{"id": "h1", "title": "Flat 4", "docs": [
                                    {"id": "d1", "kind": "ownerAadhaar", "path": "cloud:tk2/people/ravi/managed/h1/1.pdf", "addedAt": NOW - DAY},
                                    {"id": "d2", "kind": "other", "name": "x.pdf", "path": "cloud:tk2/people/other/managed/h1/1.pdf"},
                                    {"id": "d3", "kind": "cheque", "path": "/phone/only.jpg"}]}]},
            "tk2Listings/home": {"t": "2 BHK", "a": "High Fields, Gachibowli, Hyderabad", "rent": 40000, "fee": 300,
                                 "brokerUid": "ravi", "active": True, "bn": "Ravi Kumar"},
        }

    async def read(self, path):
        return deepcopy(self.rows.get(path))

    def timestamp(self):
        return NOW

    async def transaction(self, handler):
        rows, wrote = deepcopy(self.rows), []

        async def get(path):
            assert not wrote, "Firestore read after write"
            return deepcopy(rows.get(path))

        def set_(path, value):
            wrote.append(path)
            rows[path] = deepcopy(value)

        def update(path, value):
            assert path in rows, "Firestore update needs a saved document"
            set_(path, {**rows[path], **value})

        result = await handler(SimpleNamespace(get=get, set=set_, update=update))
        self.rows = rows
        return result

    def under(self, collection):
        return [{**deepcopy(value), "id": key.split("/")[1]} for key, value in self.rows.items() if key.split("/")[0] == collection and key.count("/") == 1]

    def records(self, kind):
        return [{**deepcopy(row["data"]), "id": key.split("/")[3], "brokerUid": key.split("/")[1]} for key, row in self.rows.items()
                if key.startswith("tk2Brokers/") and key.count("/") == 3 and key.split("/")[2] == kind and not row["deleted"]]

    async def houses(self, uid):
        return houses_of(uid, self.rows.get(f"tk2Brokers/{uid}"), [row for row in self.records("managed") if row["brokerUid"] == uid])

    async def rename_homes(self, uid, fields):
        for key, row in self.rows.items():
            if key.startswith("tk2Listings/") and row.get("brokerUid") == uid:
                row.update(fields)

    async def everything(self):
        return {"mode": self.mode, "tenants": self.records("tenants"), "managed": self.records("managed"), "logins": deepcopy(self.logins),
                **{name: self.under(collection) for name, collection in COLLECTIONS.items()}, "truncated": self.truncated}

    async def broker_audits(self, uid):
        return [row for row in self.under("adminAuditLogs") if row["brokerUid"] == uid]

    async def broker_exists(self, uid):
        return any(row.get("brokerUid") == uid for row in self.under("tk2Listings"))

    def visit(self, id="v1", **changes):
        row = {"listingId": "home", "brokerUid": "ravi", "customerUid": "t1", "customerName": "Meera", "customerPhone": "+919000000050",
               "at": NOW - DAY, "createdAtMs": NOW - 2 * DAY, "amountPaise": 30000, "status": "done", "doneAt": NOW - DAY,
               "paymentVersion": 1, "paymentMode": "test", "paymentStatus": "captured", "refundStatus": "not_required",
               "brokerEntitlementPaise": 30000, "gatewayPaymentId": f"pay_{id}", **changes}
        self.rows[f"tk2Visits/{id}"] = row
        self.rows[f"tk2VisitPayments/{id}"] = {"state": "captured", "orderId": f"order_{id}", "capturedAtMs": row["createdAtMs"],
                                               "brokerUid": row["brokerUid"], "amountPaise": row["amountPaise"]}

    def payout(self, state="settled", id="v1", *, invoice=None, **changes):
        key = digest(["visit", id])
        self.rows[f"tk2FinanceInvoices/{key}"] = {
            "sourceVisitId": id, "status": "captured", "purpose": "visit", "amountPaise": 30000, "gatewayFeePaise": 708,
            "transferIds": ["l_" + id], "createdAtMs": NOW - DAY, **(invoice or {})}
        self.rows[f"tk2FinanceTransfers/l_{id}"] = {
            "lineId": "l_" + id, "invoiceId": key, "recipientUid": "ravi", "role": "broker", "amountPaise": 30000,
            "reversedPaise": 0, "state": state, "postedAtMs": NOW - HOUR, "updatedAtMs": NOW - HOUR, **changes}
        return key


@pytest.fixture
def store():
    return Store()


def portal(store, files=None):
    return AdminPortal(store, files, now=lambda: NOW)


async def look(store):
    return await portal(store).overview(ADMIN, {})


async def problems(store):
    return {row["kind"]: row for row in (await look(store))["problems"]}


# ---------------------------------------------------------------- access

@pytest.mark.parametrize("auth, code", [
    (None, "unauthenticated"), ({}, "unauthenticated"), ({"uid": "ravi", "token": {}}, "permission-denied"),
    ({"uid": "nobody", "token": {}}, "permission-denied"),
    ({"uid": "boss", "token": {"firebase": {"sign_in_provider": "password", "identities": {"phone": ["+91"]}}}}, "permission-denied")])
@pytest.mark.parametrize("action", ["overview", "broker", "save_broker", "sort_problem", "file"])
async def test_only_a_fully_signed_in_admin_gets_in(store, auth, code, action):
    before = deepcopy(store.rows)
    with pytest.raises(AdminError) as error:
        await getattr(portal(store), action)(auth, {"uid": "ravi", "changes": {"moneyPaused": True, "reason": "test"}})
    assert error.value.code == code and store.rows == before


async def test_a_paused_admin_is_out_and_money_buttons_need_the_finance_role(store):
    assert (await look(store))["canMoveMoney"] is True
    del store.rows["tk2FinanceOperators/boss"]
    assert (await look(store))["canMoveMoney"] is False
    store.rows["users/boss"]["paused"] = True
    with pytest.raises(AdminError):
        await look(store)


# ---------------------------------------------------------------- numbers

async def test_an_empty_business_and_half_filled_records_still_open(store):
    for key in [key for key in store.rows if key.startswith(("tk2", "users/ravi")) and "Operators" not in key]:
        del store.rows[key]
    empty = await look(store)
    assert empty["brokers"] == [] and empty["problems"] == [] and empty["totals"]["paidPaise"] == 0
    store.rows.update({"tk2Brokers/blank": {}, "tk2Brokers/odd": {"name": 5, "account": "x", "managed": "x"}, "tk2Listings/bare": {},
                       "tk2Visits/bare": {}, "tk2VisitPayments/gone": {"state": "abandoned"}, "tk2Invites/bare": {},
                       "tk2TenantLinks/bare": {}, "tk2Deals/bare": {}, "tk2FinanceTransfers/bare": {"state": "cancelled"}})
    assert {row["uid"] for row in (await look(store))["brokers"]} == {"blank", "odd"}
    assert (await portal(store).broker(ADMIN, {"uid": "odd"}))["papers"] == []


async def test_a_paid_visit_adds_up_and_an_unknown_bank_fee_is_never_zero(store):
    store.visit()
    row = (await look(store))["money"][0]
    assert (row["feePaise"], row["keptPaise"], row["stage"], row["sentPaise"]) == (None, None, "ready", 0)
    store.payout()
    result = await look(store)
    row, broker = result["money"][0], result["brokers"][0]
    assert row["paidPaise"] - row["feePaise"] - row["keptPaise"] == row["brokerGetsPaise"] == row["sentPaise"] == 30000
    assert row["keptPaise"] == -708 and row["stage"] == "sent" and row["orderId"] == "order_v1"
    assert (broker["earnedPaise"], broker["sentPaise"], broker["waitingPaise"]) == (30000, 30000, 0)
    assert broker["areas"] == ["Gachibowli"] and broker["visitsDone"] == 1


@pytest.mark.parametrize("state, stage", [
    ("reserved", "ready"), ("held", "ready"), ("posting", "moving"), ("processing", "moving"), ("awaiting_settlement", "moving"),
    ("unknown", "checking"), ("failed", "failed"), ("settled", "sent"), ("reversed", "no_payout"), ("something_new", "checking")])
async def test_every_payout_state_has_a_plain_stage(store, state, stage):
    store.visit()
    store.payout(state)
    assert (await look(store))["money"][0]["stage"] == stage


@pytest.mark.parametrize("changes, stage", [
    ({"status": "booked", "brokerEntitlementPaise": 0}, "visit_waiting"),
    ({"status": "customerCancelledLate", "brokerEntitlementPaise": 0}, "no_payout"),
    ({"status": "cancelled", "brokerEntitlementPaise": 0, "refundStatus": "pending", "refundAmountPaise": 30000}, "returning"),
    ({"status": "cancelled", "brokerEntitlementPaise": 0, "refundStatus": "failed", "refundAmountPaise": 30000}, "return_failed"),
    ({"status": "cancelled", "brokerEntitlementPaise": 0, "refundStatus": "processed", "refundAmountPaise": 30000}, "returned")])
async def test_visits_without_a_payout_have_a_stage(store, changes, stage):
    store.visit(**changes)
    assert (await look(store))["money"][0]["stage"] == stage


async def test_rent_invoices_are_shown_with_each_receiver(store):
    store.rows["tk2FinanceContracts/c1"] = {"brokerUid": "ravi"}
    store.rows["tk2FinanceInvoices/rent"] = {"contractId": "c1", "status": "captured", "purpose": "rent", "title": "Flat 4 rent",
                                             "amountPaise": 100000, "gatewayFeePaise": 2000, "planCreated": True, "retained": {"commission": 5000}}
    store.rows["tk2FinanceTransfers/o"] = {"invoiceId": "rent", "recipientUid": "own", "role": "owner", "amountPaise": 95000, "state": "failed"}
    row = (await look(store))["money"][0]
    assert (row["brokerUid"], row["stage"], row["brokerGetsPaise"], row["keptPaise"]) == ("ravi", "failed", 0, 3000)


def test_rupees_use_indian_commas():
    assert [rupees(value) for value in (0, 30000, 29292, 12450000, 1234567800, -708)] == [
        "₹0", "₹300", "₹292.92", "₹1,24,500", "₹1,23,45,678", "-₹7.08"]


# ---------------------------------------------------------------- problems

async def test_a_clean_paid_visit_only_reports_the_bank_fee_we_paid(store):
    store.visit()
    store.payout()
    assert set(await problems(store)) == {"paid_fee_ourselves"}


async def test_payout_problems(store):
    store.visit()
    assert (await problems(store))["not_queued"]["canSort"] is False
    store.rows["tk2FinanceQueue/visit_" + digest("v1")] = {"lastIssue": "Beneficiary is not ready."}
    found = await problems(store)
    assert "not_queued" not in found and "Beneficiary is not ready." in found["payout_blocked"]["text"]
    store.payout("failed")
    assert (await problems(store))["payout_failed"]["action"] == "retry_payout"
    store.payout("failed", retryRequests=["a", "b", "c"])
    assert (await problems(store))["payout_failed"]["action"] == "call_broker"
    store.payout("unknown")
    assert (await problems(store))["payout_checking"]["action"] == "check_again"
    store.payout(recipientUid="someone")
    assert "wrong_person" in await problems(store)
    store.payout(invoice={"status": "pending"})
    assert "paid_no_payment" in await problems(store)
    store.payout(amountPaise=60000)
    assert (await problems(store))["paid_twice"]["amountPaise"] == 30000


@pytest.mark.parametrize("review, kind", [("multiple_captures", "charged_twice"), ("provider_dispute", "bank_dispute"),
                                          ("duplicate_transfer", "paid_twice"), ("external_refund", "needs_review")])
async def test_finance_reviews_are_explained(store, review, kind):
    store.visit()
    store.payout("held", invoice={"review": review})
    found = await problems(store)
    assert found[kind]["level"] == "urgent" and not found[kind]["canSort"] and "payout_blocked" not in found


async def test_customer_payment_problems(store):
    store.visit("a", status="booked", at=NOW + DAY, doneAt=0, brokerEntitlementPaise=0)
    store.visit("b", status="booked", at=NOW + DAY, doneAt=0, brokerEntitlementPaise=0)
    store.rows["tk2VisitPayments/lost"] = {"state": "captured", "amountPaise": 30000, "brokerUid": "ravi"}
    found = await problems(store)
    assert found["charged_twice"]["amountPaise"] == 30000 and found["paid_no_visit"]["amountPaise"] == 30000
    # With old records cut off, a missing visit proves nothing.
    store.truncated = ["visits"]
    assert "paid_no_visit" not in await problems(store)
    store.visit("c", status="cancelled", brokerEntitlementPaise=0, refundStatus="failed", refundAmountPaise=30000, doneAt=0)
    assert "return_failed" in await problems(store)
    store.visit("d", refundStatus="processed", refundAmountPaise=30000)
    store.payout(id="d")
    assert "returned_after_sent" in await problems(store)


async def test_kept_money_is_one_card_and_early_cancel_with_unknown_fee_is_fine(store):
    store.visit("early", status="customerCancelled", brokerEntitlementPaise=0, refundStatus="processed", refundAmountPaise=29400, doneAt=0)
    assert "kept_money" not in await problems(store)
    store.visit("late", status="customerCancelledLate", brokerEntitlementPaise=0, doneAt=0)
    store.visit("absent", status="noShow", brokerEntitlementPaise=15000, doneAt=0)
    kept = (await problems(store))["kept_money"]
    assert kept["amountPaise"] == 45000 and kept["canSort"]


async def test_visit_problems(store):
    store.visit("missed", status="booked", brokerEntitlementPaise=0, doneAt=0)
    store.visit("guess", failedCodes=5)
    store.visit("early", at=NOW, doneAt=NOW - 5 * HOUR)
    store.visit("free", paymentStatus="free")
    store.visit("closed", listingId="gone", status="booked", at=NOW + HOUR, brokerEntitlementPaise=0, doneAt=0)
    store.visit("self", customerPhone="9000000001")
    found = await problems(store)
    assert {"code_not_entered", "code_wrong", "code_early", "free_with_money", "home_gone", "own_home"} <= set(found)
    assert found["home_gone"]["level"] == "urgent"


async def test_broker_problems(store):
    for index in range(3):
        store.visit(f"same{index}")
        store.visit(f"no{index}", status="cancelled", brokerEntitlementPaise=0, refundStatus="processed", refundAmountPaise=30000, doneAt=0)
    store.visit("next", status="booked", at=NOW + DAY, brokerEntitlementPaise=0, doneAt=0)
    store.rows["tk2Brokers/sita"] = {"name": "Sita Rao", "phone": "9000000001", "account": bank()}
    store.rows["tk2Listings/copy"] = {**store.rows["tk2Listings/home"], "brokerUid": "sita"}
    store.rows["tk2Listings/orphan"] = {"t": "1 BHK", "a": "Kondapur", "brokerUid": "deleted"}
    store.rows["tk2AdminBrokers/ravi"] = {"bookingsStopped": True, "bankMark": "older"}
    found = await problems(store)
    assert {"same_customer", "many_cancels", "bank_shared", "phone_shared", "same_home", "broker_missing", "stopped_with_visits",
            "bank_changed", "bank_name"} <= set(found)
    store.rows["tk2Brokers/ravi"]["account"] = {}
    found = await problems(store)
    assert found["no_bank"]["level"] == "urgent" and "bank_changed" not in found
    assert all(len({row["id"] for row in rows}) == len(rows) for rows in [(await look(store))["problems"]])


# ---------------------------------------------------------------- broker page

async def test_the_broker_page_masks_the_bank_and_hides_file_paths(store):
    store.visit()
    store.rows["tk2Invites/i"] = {"brokerUid": "ravi", "ownerName": "Owner", "createdAt": NOW - HOUR, "listingId": "home"}
    store.rows["tk2Deals/d"] = {"brokerUid": "ravi", "b": {}, "t": {"keysOk": True}, "completion": {"t": {"paid": True}}}
    page = await portal(store).broker(ADMIN, {"uid": "ravi"})
    assert "001122334821" not in str(page) and "tk2/people" not in str(page)
    assert page["banks"][0]["line"] == "•••• 4821" and page["broker"]["bank"]["state"] == "unchecked"
    assert [row["canOpen"] for row in page["papers"]] == [True, False, False]
    assert {row["type"]: row["status"] for row in page["requests"]} == {"visit": "done", "owner_link": "home_added", "deal": "moved_in"}
    assert [row["atMs"] for row in page["history"]] == sorted((row["atMs"] for row in page["history"]), reverse=True)
    with pytest.raises(AdminError):
        await portal(store).broker(ADMIN, {"uid": "nobody"})


# ---------------------------------------------------------------- changes

async def save(store, **changes):
    return await portal(store).save_broker(ADMIN, {"uid": "ravi", "changes": changes})


async def test_badge_pause_and_resume_are_saved_with_a_trace(store):
    await save(store, kind="staff")
    await save(store, moneyPaused=True, reason="Wrong bank")
    await save(store, note="Calls after 6")
    row = (await look(store))["brokers"][0]
    assert (row["kind"], row["moneyPaused"], row["moneyPausedReason"], row["note"]) == ("staff", True, "Wrong bank", "Calls after 6")
    await save(store, moneyPaused=False)
    assert store.rows["tk2AdminBrokers/ravi"]["moneyPausedReason"] == ""
    history = (await portal(store).broker(ADMIN, {"uid": "ravi"}))["history"]
    assert {"Badge changed: Our staff", "Money paused: Wrong bank", "Money started again"} <= {row["text"] for row in history}
    assert "Calls after 6" not in str(store.under("adminAuditLogs"))


@pytest.mark.parametrize("changes", [
    {}, {"kind": "friend"}, {"moneyPaused": True}, {"moneyPaused": "yes", "reason": "because"}, {"reason": "alone"},
    {"note": "x" * 1001}, {"bankChecked": True}, {"bankChecked": True, "bankMark": "stale"}, {"earnedPaise": 5}])
async def test_bad_changes_save_nothing(store, changes):
    before = deepcopy(store.rows)
    with pytest.raises(AdminError):
        await save(store, **changes)
    assert store.rows == before


async def test_a_checked_bank_flags_itself_when_the_broker_changes_it(store):
    mark = (await look(store))["brokers"][0]["bank"]["mark"]
    await save(store, bankChecked=True, bankMark=mark)
    assert (await look(store))["brokers"][0]["bank"]["state"] == "checked"
    store.rows["tk2Brokers/ravi"]["account"] = bank("999988887777")
    assert (await problems(store))["bank_changed"]["level"] == "urgent"


async def test_sorted_problems_return_when_the_facts_change_and_money_cannot_be_ticked_away(store):
    store.visit("guess", failedCodes=5)
    service, row = portal(store), (await problems(store))["code_wrong"]
    await service.sort_problem(ADMIN, {"id": row["id"], "mark": row["mark"], "note": "They met", "sorted": True})
    saved = (await problems(store))["code_wrong"]
    assert saved["sorted"] and saved["note"]["by"] == "Asha"
    store.rows["tk2Visits/guess"]["failedCodes"] = 9
    assert not (await problems(store))["code_wrong"]["sorted"]
    money = (await problems(store))["not_queued"]
    with pytest.raises(AdminError, match="closes by itself"):
        await service.sort_problem(ADMIN, {"id": money["id"], "mark": money["mark"], "note": "fine", "sorted": True})
    await service.sort_problem(ADMIN, {"id": money["id"], "mark": money["mark"], "note": "Told Ajay", "sorted": False})
    assert (await problems(store))["not_queued"]["note"]["text"] == "Told Ajay"
    for bad in ({"id": "other"}, {"id": money["id"], "mark": "old"}):
        with pytest.raises(AdminError):
            await service.sort_problem(ADMIN, {"note": "fine", "sorted": False, **bad})


async def test_papers_open_only_from_the_brokers_own_record_and_leave_a_trace(store):
    details, opened = {"size": 4, "type": "application/pdf"}, []

    async def info(path):
        return details

    async def content(path):
        opened.append(path)
        return b"%PDF"

    service = portal(store, SimpleNamespace(info=info, content=content))
    listed = (await service.broker(ADMIN, {"uid": "ravi"}))["papers"]
    for row in listed[1:]:
        with pytest.raises(AdminError):
            await service.file(ADMIN, {"uid": "ravi", "documentId": row["id"]})
    for wrong in ({"size": 8 * 1024 * 1024}, {"type": "text/html"}):
        details.update({"size": 4, "type": "application/pdf", **wrong})
        with pytest.raises(AdminError):
            await service.file(ADMIN, {"uid": "ravi", "documentId": listed[0]["id"]})
    assert opened == [] and not store.under("adminAuditLogs")
    details.update({"size": 4, "type": "application/pdf"})
    assert (await service.file(ADMIN, {"uid": "ravi", "documentId": listed[0]["id"]}))["base64"] == "JVBERg=="
    assert opened == ["tk2/people/ravi/managed/h1/1.pdf"]
    assert store.under("adminAuditLogs")[0]["action"] == "broker.fileOpened"


# ---------------------------------------------------------------- switches

env = finance.env


async def test_paused_broker_money_waits_before_sending_and_goes_after_resume(env):
    await finance.invoice(env, request="first_rent")
    value = await finance.invoice(env, purpose="brokerage")
    env.store.rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    await env.service.process(finance.ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["transfer"] == 0
    assert env.store.rows[f"tk2FinanceQueue/{value['id']}"]["lastIssue"] == MONEY_PAUSED
    env.store.rows["tk2AdminBrokers/broker"] = {"moneyPaused": False}
    await env.service.process(finance.ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["transfer"] == 1 and env.provider.posts["release"] == 1


async def test_pausing_stops_money_already_held_at_the_payment_company(env):
    await finance.invoice(env, request="first_rent")
    value = await finance.invoice(env, purpose="brokerage")
    await env.service.process(finance.ADMIN, {"invoiceId": value["id"]})
    env.store.rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    with pytest.raises(FinanceError, match="paused"):
        await env.service.release(value["id"])
    assert (env.provider.posts["transfer"], env.provider.posts["release"]) == (1, 0)


async def test_stopped_bookings_refuse_new_visits_but_resume_old_checkouts():
    store, provider = visits.Store(), visits.Provider()
    service = VisitPaymentService(store, provider, now=lambda: visits.NOW, code=lambda: "1234")
    first = await service.begin(visits.AUTH, visits.DATA)
    store.rows["tk2AdminBrokers/broker"] = {"bookingsStopped": True}
    assert (await service.begin(visits.AUTH, visits.DATA))["id"] == first["id"]
    with pytest.raises(VisitPaymentError, match=BOOKINGS_STOPPED):
        await service.begin(visits.AUTH, {**visits.DATA, "requestId": "another_request"})
    assert provider.created == 1


def test_the_repository_reads_newest_first_and_says_when_it_cut_rows():
    from backend.infrastructure.repositories import admin_portal as repository

    class Query:
        def __init__(self, name):
            self.name, self.steps = name, []

        def orderBy(self, *values):
            self.steps.append(("order", *values))
            return self

        def limit(self, count):
            self.count = count
            return self

        async def get(self):
            many = self.name == "tk2Visits"
            assert many is False or self.steps == [("order", "createdAt", "desc")]
            return SimpleNamespace(docs=[SimpleNamespace(id=str(i), data=dict) for i in range(self.count if many else 1)])

    def saved(path, **data):
        return SimpleNamespace(id=path.split("/")[-1], exists=True, reference=SimpleNamespace(path=path), to_dict=lambda: data)

    class Group:
        def __init__(self, kind):
            self.kind = kind

        def limit(self, count):
            return self

        async def get(self):
            return [saved(f"tk2Brokers/ravi/{self.kind}/a", deleted=False, data={"name": "Meera"}),
                    saved(f"tk2Brokers/ravi/{self.kind}/b", deleted=True), saved(f"other/x/{self.kind}/c", deleted=False, data={})]

    async def logins(limit):
        return [{"id": "ravi"}], False

    database = SimpleNamespace(collection=Query, raw=SimpleNamespace(collection_group=Group))
    data = asyncio.run(repository.AdminPortalRepository(database, mode="live", logins=logins).everything())
    assert data["mode"] == "live" and data["logins"] == [{"id": "ravi"}]
    assert data["tenants"] == [{"name": "Meera", "id": "a", "brokerUid": "ravi"}]
    assert data["truncated"] == ["visits"] and len(data["visits"]) == 3000 and len(data["brokers"]) == 1


def rates(bps):
    return {"visit": bps, "brokerage": 123, "rent": 234, "consultancy": 345}


async def test_bulk_commission_reset_stale_writes_and_audit(store):
    service = portal(store)
    all_rates = {"scope": "all", "confirmAll": True, "rates": rates(1250), "revision": 0}
    individual = {"scope": "broker", "uid": "ravi", "rates": rates(0), "revision": 1}
    store.rows["tk2AdminBrokers/ravi"] = {"moneyPaused": True}
    await service.save_commission(ADMIN, all_rates)
    await service.save_commission(ADMIN, individual)
    row = (await look(store))["brokers"][0]
    assert row["commissionCustom"] and row["commissionRates"] == rates(0) and row["moneyPaused"]
    with pytest.raises(AdminError) as stale:
        await service.save_commission(ADMIN, all_rates)
    assert stale.value.code == "failed-precondition"
    await service.save_commission(ADMIN, {**all_rates, "revision": 2, "rates": rates(777)})
    store.rows["tk2Brokers/new"] = {"name": "New"}
    rows = (await look(store))["brokers"]
    assert len(rows) == 2 and all(r["commissionRates"] == rates(777) and not r["commissionCustom"] for r in rows)
    await service.save_commission(ADMIN, {**individual, "revision": 3, "rates": rates(150)})
    await service.save_commission(ADMIN, {**individual, "revision": 4, "rates": None})
    assert all(r["commissionRates"] == rates(777) for r in (await look(store))["brokers"])
    await service.save_commission(ADMIN, {**all_rates, "revision": 5, "rates": None})
    assert all(r["commissionRates"] is None for r in (await look(store))["brokers"])
    assert len(store.under("adminAuditLogs")) == 6


async def test_commission_requires_admin_valid_input_and_confirmation(store):
    payload = {"scope": "all", "confirmAll": True, "rates": rates(500), "revision": 0}
    for changes in [{"rates": rates(b)} for b in (True, -1, 10001, 1.5, "500")] + [
            {"rates": {"visit": 0}}, {"confirmAll": False}, {"revision": False}, {"uid": "ravi"}, {"scope": "bad"}]:
        with pytest.raises(AdminError):
            await portal(store).save_commission(ADMIN, {**payload, **changes})
    with pytest.raises(AdminError):
        await portal(store).save_commission({**ADMIN, "uid": "ravi"}, payload)
    assert "tk2FinanceConfig/brokerCommission" not in store.rows


async def test_gross_visit_costs_are_expected_and_broker_reports_are_actionable(store):
    store.visit(allocationPolicy="gross_visit_v2", brokerEntitlementPaise=28500, commissionPaise=1500)
    store.payout(amountPaise=28500)
    assert "kept_money" not in await problems(store)
    store.visit("reported", status="booked", brokerAbsence="reported", brokerReportedAtMs=NOW,
                allocationPolicy="gross_visit_v2", brokerEntitlementPaise=0)
    alerts = await problems(store)
    assert "broker_absence" in alerts and "code_not_entered" not in alerts
