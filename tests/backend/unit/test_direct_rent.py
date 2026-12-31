"""Direct rent: two owners, several homes, joint owners, retries, disputes and access.

Every name, phone number, UPI ID and amount here is made up.
"""

import asyncio
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from backend.domain.admin.portal import AdminError, AdminPortal
from backend.domain.payments.direct_rent import model
from backend.domain.payments.direct_rent.model import DirectRentError
from backend.domain.payments.direct_rent.office import RentOffice
from backend.domain.payments.direct_rent.service import DirectRent, rupees
from backend.domain.payments.finance.model import IST

ASHA, BALU, CHITRA = "+919000000001", "+919000000002", "+919000000003"  # owners
TARUN, UMA, STRANGER = "+919000000011", "+919000000012", "+919000000099"


def at(text):
    return int(datetime.fromisoformat(text).replace(tzinfo=IST).timestamp() * 1000)


def login(number, uid=None):
    return {"uid": uid or "u" + number[-2:], "token": {"phone_number": number, "firebase": {"sign_in_provider": "phone"}}}


OFFICE = {"uid": "boss", "token": {"email": "boss@example.invalid", "firebase": {"sign_in_provider": "phone"}}}


class Store:
    """Firestore's rules that matter here: reads before writes, and one transaction wins."""

    def __init__(self):
        self.rows = {"users/boss": {"roles": ["admin"], "displayName": "Office"}}
        self.lock = asyncio.Lock()

    async def read(self, path):
        return deepcopy(self.rows.get(path))

    def timestamp(self):
        return "now"

    async def transaction(self, handler):
        async with self.lock:
            rows, wrote = deepcopy(self.rows), []

            async def get(path):
                assert not wrote, f"read {path} after a write"
                await asyncio.sleep(0)
                return deepcopy(rows.get(path))

            def put(path, value):
                assert path.count("/") == 1 and all(path.split("/"))
                wrote.append(path)
                rows[path] = deepcopy(value)

            result = await handler(SimpleNamespace(get=get, set=put))
            self.rows = rows
            return result

    def under(self, collection):
        return [{**deepcopy(value), "id": key.split("/")[1]} for key, value in self.rows.items() if key.startswith(collection + "/")]

    async def find(self, collection, field, operator, value, limit=500):
        return [row for row in self.under(collection) if (value in row.get(field, []) if operator == "array_contains" else row.get(field) == value)][:limit]

    async def newest(self, collection, field, limit):
        return sorted(self.under(collection), key=lambda row: -row[field])[:limit]

    async def sample(self, collection, limit):
        return self.under(collection)[:limit]


class World:
    def __init__(self, now="2027-01-02T10:00"):
        self.store, self.time, self.count = Store(), at(now), 0
        self.people = DirectRent(self.store, now=lambda: self.time)
        self.office = RentOffice(self.store, AdminPortal(self.store).admin, now=lambda: self.time)

    def next(self):
        self.count += 1
        self.time += 1000
        return f"request-{self.count:04d}"

    async def switch(self, enabled=True, links=False):
        await self.office.save_settings(OFFICE, {"enabled": enabled, "personalLinks": links, "note": "Practice run"})

    async def home(self, title, owners, tenants, rent=7_500_000, shares=None, **changes):
        return await self.office.save_home(OFFICE, {
            "requestId": self.next(), "title": title, "owners": [{"name": f"Owner {n[-2:]}", "phone": n} for n in owners],
            "tenants": [{"name": f"Tenant {n[-2:]}", "phone": n} for n in tenants], "rentPaise": rent, "dueDay": 5,
            "shares": [{"ownerPhone": n, "amountPaise": p} for n, p in (shares or {owners[0]: rent}).items()],
            "startDate": "2027-01-01", "endDate": "2027-11-30", **changes})

    async def details(self, owner, upi="asha.demo@examplebank", kind="business", name=None, approve=True, **changes):
        payee = await self.office.add_payee(OFFICE, {"requestId": self.next(), "ownerPhone": owner, "ownerName": f"Owner {owner[-2:]}", "type": "upi",
            "upiId": upi, "upiKind": kind, "accountKind": "resident", "name": name or f"Owner {owner[-2:]}", **changes})
        if approve:
            await self.approve(payee)
        return payee

    async def approve(self, payee, **changes):
        return await self.office.check_payee(OFFICE, {"payeeId": payee["id"], "approve": True, "how": "upi_name", "note": "Seen in a UPI app",
                                                     "confirmName": payee["name"], **changes})

    async def rent(self, number, role="tenant", title=None, month="2027-01"):
        rows = (await self.people.home(login(number), {}))["invoices"]
        return next(row for row in rows if row["role"] == role and row["month"] == month and title in (None, row["title"]))

    async def begin(self, number=TARUN, invoice=None, amount=None, method="upi_app", request=None, **changes):
        invoice = invoice or await self.rent(number)
        return await self.people.begin(login(number), {"invoiceId": invoice["id"], "amountPaise": amount or invoice["leftPaise"],
            "payeeMark": invoice["payTo"]["mark"], "method": method, "app": "gpay", "requestId": request or self.next(), **changes})

    async def say(self, attempt, outcome="paid", number=TARUN, **changes):
        self.time += 1000
        return await self.people.report(login(number), {"attemptId": attempt["id"], "outcome": outcome, **changes})

    async def answer(self, attempt, received=True, number=ASHA, **changes):
        self.time += 1000
        return await self.people.confirm(login(number), {"attemptId": attempt["id"], "received": received, **changes})

    async def sort(self, attempt, action, note="Spoke to the owner on a call", **changes):
        self.time += 1000
        return await self.office.sort_payment(OFFICE, {"attemptId": attempt["id"], "action": action, "note": note, **changes})


@pytest.fixture
async def world():
    result = World()
    await result.switch()
    await result.home("Demo Heights 101", [ASHA], [TARUN])
    await result.details(ASHA)
    return result


async def refused(awaitable, *words, error=DirectRentError):
    with pytest.raises(error) as caught:
        await awaitable
    for word in words:
        assert word in caught.value.message
    return caught.value


# ------------------------------------------------------------------- the link


async def test_link_is_built_from_saved_data(world):
    payment = await world.begin()
    link = urlsplit(payment["link"])
    assert (link.scheme, link.netloc) == ("upi", "pay")
    assert parse_qs(link.query) == {"pa": ["asha.demo@examplebank"], "pn": ["Owner 01"], "am": ["75000.00"], "cu": ["INR"],
                                    "tn": ["Rent January 2027"], "tr": [payment["reference"]]}
    assert "pa=asha.demo%40examplebank&pn=Owner%2001&am=75000.00&cu=INR&tn=Rent%20January%202027" in payment["link"]
    assert payment["reference"].isalnum() and len(payment["reference"]) <= 35
    assert payment["prefilled"] is True


def test_link_cannot_be_changed_by_a_name():
    link = model.upi_link({"upiId": "a.b@bank", "name": "A&am=1.00&pa=evil@bank"}, 1_234_505, "Rent", "TK1")
    assert parse_qs(urlsplit(link).query)["am"] == ["12345.05"] and parse_qs(urlsplit(link).query)["pa"] == ["a.b@bank"]


async def test_personal_upi_ids_are_copied_or_scanned_until_the_office_turns_links_on():
    world = World()
    await world.switch()
    await world.home("Demo Heights 101", [ASHA], [TARUN])
    await world.details(ASHA, kind="personal")
    assert (await world.rent(TARUN))["payTo"]["prefilled"] is False
    await world.switch(links=True)
    assert (await world.rent(TARUN))["payTo"]["prefilled"] is True


def test_qr_gives_the_upi_id_and_only_a_real_merchant_code():
    found = model.read_qr("UPI://pay?pa=Shop.Demo%40bank&pn=Demo%20Shop&mc=6513&am=1&mode=02")
    assert found == {"upiId": "shop.demo@bank", "qrName": "Demo Shop", "merchantCode": "6513"}
    assert model.read_qr("upi://pay?pa=a.b@bank&mc=0000")["merchantCode"] == ""
    for bad in ("https://example.invalid/?pa=a@bank", "upi://pay?pn=Nobody", "", None, "upi://pay?pa=not-an-id"):
        with pytest.raises(DirectRentError):
            model.read_qr(bad)


@pytest.mark.parametrize("value", ["", "name", "name@", "@bank", "a b@bank", "name@bank&am=1", "name@1bank", None, 5])
def test_bad_upi_ids(value):
    with pytest.raises(DirectRentError):
        model.upi_id(value)


def test_money_words():
    assert [rupees(v) for v in (100, 7_500_000, 12_345_678_905)] == ["₹1", "₹75,000", "₹12,34,56,789.05"]


# ------------------------------------------------------------ owner's details


async def test_details_need_a_named_check_before_anyone_can_pay():
    world = World()
    await world.switch()
    await world.home("Demo Heights 101", [ASHA], [TARUN])
    payee = await world.details(ASHA, approve=False)
    invoice = await world.rent(TARUN)
    assert not invoice["payeeReady"] and "payTo" not in invoice
    await refused(world.approve(payee, confirmName="Someone else"), "different")
    await refused(world.approve(payee, how="looks fine"), "how you checked")
    await world.approve(payee)
    assert (await world.rent(TARUN))["payTo"]["upiId"] == "asha.demo@examplebank"


async def test_entered_once_and_used_for_every_home_of_that_owner(world):
    await world.home("Demo Heights 202", [ASHA], [UMA], rent=4_000_000)
    await world.home("Balu House", [BALU], [UMA], rent=3_000_000)
    assert (await world.rent(UMA, title="Demo Heights 202"))["payTo"]["upiId"] == "asha.demo@examplebank"
    assert not (await world.rent(UMA, title="Balu House"))["payeeReady"]
    await world.details(BALU, "balu.demo@examplebank")
    assert (await world.rent(UMA, title="Balu House"))["payTo"]["upiId"] == "balu.demo@examplebank"
    assert (await world.rent(TARUN))["payTo"]["upiId"] == "asha.demo@examplebank"


async def test_other_name_and_nri_accounts_need_a_clear_yes(world):
    payee = await world.details(BALU, "spouse.demo@examplebank", name="Balu's Spouse", approve=False)
    await refused(world.approve(payee), "not in the owner's name")
    await world.approve(payee, otherNameOk=True)
    nri = await world.details(CHITRA, "chitra.demo@examplebank", accountKind="nro", approve=False)
    await refused(world.approve(nri), "NRI")
    await world.approve(nri, nriOk=True)


async def test_owner_can_send_new_details_but_not_switch_them_on(world):
    sent = await world.people.propose_payee(login(ASHA), {"requestId": world.next(), "type": "upi", "upiId": "asha.new@examplebank",
                                                         "upiKind": "business", "accountKind": "resident", "name": "Owner 01"})
    assert sent["state"] == "pending"
    assert (await world.rent(TARUN))["payTo"]["upiId"] == "asha.demo@examplebank"
    await world.approve(sent)
    # Even approved, it is not used until the office says for which house.
    assert (await world.rent(TARUN))["payTo"]["upiId"] == "asha.demo@examplebank"
    await refused(world.people.propose_payee(login(STRANGER), {"requestId": world.next(), "type": "upi"}), "not added your house")


async def test_changed_upi_id_never_moves_an_unpaid_month_quietly(world):
    old = await world.rent(TARUN)
    new = await world.details(ASHA, "asha.new@examplebank")
    lease = old["leaseId"]
    await refused(world.office.use_payee(OFFICE, {"payeeId": new["id"], "leaseIds": [lease], "moveUnpaid": False}), "confirm")
    result = await world.office.use_payee(OFFICE, {"payeeId": new["id"], "leaseIds": [lease], "moveUnpaid": False, "confirm": True})
    assert result["movedMonths"] == 0
    assert (await world.rent(TARUN))["payTo"]["upiId"] == "asha.demo@examplebank"
    world.time = at("2027-02-02T10:00")
    assert (await world.rent(TARUN, month="2027-02"))["payTo"]["upiId"] == "asha.new@examplebank"
    result = await world.office.use_payee(OFFICE, {"payeeId": new["id"], "leaseIds": [lease], "moveUnpaid": True, "confirm": True})
    assert result["movedMonths"] == 1
    changed = await world.rent(TARUN)
    assert changed["payeeChangedAtMs"] and changed["payTo"]["upiId"] == "asha.new@examplebank"
    # A screen opened before the change cannot pay the new account without showing it first.
    error = await refused(world.begin(invoice=old), "changed")
    assert error.code == "aborted"


async def test_a_payment_on_its_way_keeps_its_old_account(world):
    payment = await world.begin()
    new = await world.details(ASHA, "asha.new@examplebank")
    lease = (await world.rent(TARUN))["leaseId"]
    result = await world.office.use_payee(OFFICE, {"payeeId": new["id"], "leaseIds": [lease], "moveUnpaid": True, "confirm": True})
    assert (result["movedMonths"], result["keptMonths"]) == (0, 1)
    assert world.store.rows[f"tkRentAttempts/{payment['id']}"]["payee"]["upiId"] == "asha.demo@examplebank"


async def test_owner_can_stop_wrong_details_at_once(world):
    payee = (await world.people.home(login(ASHA), {}))["payees"][0]
    started = await world.begin(request="request-same")
    await refused(world.people.answer_payee(login(BALU), {"payeeId": payee["id"], "correct": True}), "private")
    await world.people.answer_payee(login(ASHA), {"payeeId": payee["id"], "correct": False, "note": "Not my UPI ID"})
    invoice = await world.rent(TARUN)
    assert not invoice["payeeReady"] and "upiId" not in invoice["payTo"]
    # Not even the payment that was already started gives the link again.
    await refused(world.people.begin(login(TARUN), {"invoiceId": invoice["id"], "amountPaise": started["amountPaise"], "method": "upi_app",
        "payeeMark": invoice["payTo"]["mark"], "requestId": "request-same"}), "being checked")
    await refused(world.people.answer_payee(login(ASHA), {"payeeId": payee["id"], "correct": True}), "check these details again")


async def test_same_details_are_not_saved_twice(world):
    await refused(world.details(ASHA, " ASHA.demo@examplebank "), "already saved")


# --------------------------------------------------------------------- paying


async def test_full_payment_reaches_every_screen(world):
    payment = await world.begin()
    assert (await world.rent(TARUN))["state"] == "payment_initiated"
    await world.say(payment, bankReference="312345678901")
    assert (await world.rent(TARUN))["state"] == "awaiting_confirmation"
    assert (await world.rent(ASHA, "owner"))["awaitingPaise"] == 7_500_000
    await world.answer(payment)
    for number, role in ((TARUN, "tenant"), (ASHA, "owner")):
        row = await world.rent(number, role)
        assert (row["state"], row["verification"], row["leftPaise"]) == ("paid", "owner_confirmed", 0)
        assert row["attempts"][0]["bankReference"] == "312345678901" and row["attempts"][0]["reference"] == payment["reference"]
    office = await world.office.overview(OFFICE, {})
    assert office["invoices"][0]["state"] == "paid" and office["invoices"][0]["verification"] == "owner_confirmed"
    assert {"payment_started", "payment_reported", "payment_confirmed"} <= {row["action"] for row in office["history"]}
    assert "upiId" not in (await world.rent(TARUN))["payTo"]


async def test_tenant_alone_never_makes_it_paid(world):
    payment = await world.begin()
    await world.say(payment, bankReference="312345678901")
    world.time += 90 * 86_400_000
    row = await world.rent(TARUN)
    assert row["state"] == "awaiting_confirmation" and row["confirmedPaise"] == 0
    await refused(world.answer(payment, number=TARUN), "Only the owner")


async def test_retries_and_double_taps_make_one_payment(world):
    invoice = await world.rent(TARUN)
    rows = await asyncio.gather(*(world.begin(invoice=invoice, request="request-same") for _ in range(5)),
                                *(world.begin(invoice=invoice) for _ in range(5)))
    assert len({row["id"] for row in rows}) == 1 and len(world.store.under("tkRentAttempts")) == 1
    await world.say(rows[0])
    await world.say(rows[0])
    await refused(world.begin(invoice=invoice), "Do not pay again")
    await world.answer(rows[0])
    await world.answer(rows[0])
    row = await world.rent(TARUN)
    assert row["confirmedPaise"] == 7_500_000
    await refused(world.begin(invoice=invoice), "Do not pay again")


async def test_missing_callback_keeps_the_payment_open(world):
    payment = await world.begin()
    row = await world.rent(TARUN)
    assert row["openAttemptId"] == payment["id"]
    await refused(world.begin(amount=100_000), "First tell us")
    await refused(world.answer(payment, received=False), "has not said")
    # The owner may still see the money and confirm it.
    await world.answer(payment)
    assert (await world.rent(TARUN))["state"] == "paid"


@pytest.mark.parametrize("outcome", ["cancelled", "failed"])
async def test_cancelled_and_failed_payments_can_be_tried_again(world, outcome):
    first = await world.begin()
    await world.say(first, outcome)
    row = await world.rent(TARUN)
    assert (row["state"], row["lastResult"], row["leftPaise"]) == ("due", outcome, 7_500_000)
    second = await world.begin()
    assert second["id"] != first["id"] and second["reference"] != first["reference"]


async def test_failed_payment_that_arrives_later_is_flagged(world):
    first = await world.begin()
    await world.say(first, "failed")
    second = await world.begin()
    await world.say(second)
    late = await world.say(first)
    assert late["issue"] == "more_than_due"
    await world.answer(first)
    await world.answer(second)
    office = await world.office.overview(OFFICE, {})
    assert office["invoices"][0]["problems"] == ["paid_too_much"] and office["invoices"][0]["confirmedPaise"] == 15_000_000


async def test_part_payments_over_two_days(world):
    first = await world.begin(amount=5_000_000)
    await world.say(first)
    row = await world.rent(TARUN)
    assert (row["state"], row["leftPaise"]) == ("awaiting_confirmation", 2_500_000)
    await refused(world.begin(amount=2_500_001), "Only ₹25,000")
    second = await world.begin(amount=2_500_000)
    await world.answer(first)
    await world.say(second)
    await world.answer(second)
    assert (await world.rent(TARUN))["state"] == "paid"


async def test_owner_got_a_different_amount(world):
    payment = await world.begin()
    await world.say(payment)
    await world.answer(payment, amountPaise=7_000_000)
    row = await world.rent(TARUN)
    assert (row["state"], row["leftPaise"]) == ("partly_paid", 500_000)
    assert (await world.office.overview(OFFICE, {}))["invoices"][0]["problems"] == ["different_amount"]


async def test_one_bank_reference_counts_once(world):
    await world.home("Balu House", [BALU], [UMA])
    await world.details(BALU, "balu.demo@examplebank")
    await world.say(await world.begin(), bankReference="3123 4567 8901")
    other = await world.begin(UMA)
    error = await refused(world.say(other, number=UMA, bankReference="312345678901"), "already used")
    assert error.code == "already-exists"
    assert (await world.rent(UMA))["state"] == "payment_initiated"
    rows = {row["title"]: row["problems"] for row in (await world.office.overview(OFFICE, {}))["invoices"]}
    assert rows == {"Demo Heights 101": [], "Balu House": ["duplicate_reference"]}
    await world.say(other, number=UMA, bankReference="412345678901")
    assert (await world.rent(UMA))["attempts"][0]["issue"] == ""
    await refused(world.say(other, number=UMA, bankReference="12345"), "12 digits")


async def test_not_received_goes_to_the_office_and_blocks_a_second_payment(world):
    payment = await world.begin()
    await world.say(payment, bankReference="312345678901")
    await world.answer(payment, received=False)
    assert (await world.rent(TARUN))["state"] == "disputed"
    await refused(world.begin(), "Check the amount")  # nothing left to pay
    assert "not_received" in (await world.office.overview(OFFICE, {}))["invoices"][0]["problems"]
    await world.sort(payment, "ask_again")
    assert (await world.rent(TARUN))["state"] == "awaiting_confirmation"
    await world.sort(payment, "not_paid")
    assert (await world.rent(TARUN))["leftPaise"] == 7_500_000


async def test_office_cannot_quietly_mark_paid(world):
    payment = await world.begin()
    await world.say(payment)
    await refused(world.sort(payment, "paid"), "Choose what to do")
    await refused(world.sort(payment, "owner_said", amountPaise=7_500_000), "12 digits")
    await refused(world.sort(payment, "owner_said", note="ok", amountPaise=7_500_000, bankReference="312345678901"), "what you checked")
    await world.sort(payment, "owner_said", amountPaise=7_500_000, bankReference="312345678901")
    row = await world.rent(TARUN)
    assert (row["state"], row["verification"]) == ("paid", "owner_told_office")
    await world.sort(payment, "undo")
    row = await world.rent(TARUN)
    assert (row["state"], row["verification"], row["paidAtMs"], row["confirmedPaise"]) == ("disputed", "", 0, 0)
    assert any(row["action"] == "rent.office_undo" for row in world.store.under("adminAuditLogs"))


async def test_bank_transfer_only_owner():
    world = World()
    await world.switch()
    await world.home("Demo Heights 101", [ASHA], [TARUN])
    payee = await world.office.add_payee(OFFICE, {"requestId": world.next(), "ownerPhone": ASHA, "type": "bank", "name": "Owner 01",
        "accountKind": "resident", "bank": {"number": "000111222333", "ifsc": "demo0000001", "bank": "Demo Bank"}})
    await world.approve(payee)
    invoice = await world.rent(TARUN)
    assert invoice["payTo"]["bank"]["number"] == "000111222333" and invoice["payTo"]["prefilled"] is False
    await refused(world.begin(method="upi_app"), "how to pay")
    payment = await world.begin(method="bank")
    assert "link" not in payment
    await world.say(payment, bankReference="DEMO12345678901")
    await world.answer(payment)
    assert (await world.rent(TARUN))["state"] == "paid"


# ----------------------------------------------------- joint owners and months


async def test_joint_owners_get_their_own_part_and_only_confirm_that():
    world = World()
    await world.switch()
    await world.home("Joint Villa", [ASHA, BALU, CHITRA], [TARUN], rent=10_000_000, shares={ASHA: 6_000_000, BALU: 4_000_000})
    await world.details(ASHA)
    await world.details(BALU, "balu.demo@examplebank")
    rows = [row for row in (await world.people.home(login(TARUN), {}))["invoices"]]
    assert {(row["payTo"]["upiId"], row["amountPaise"]) for row in rows} == {("asha.demo@examplebank", 6_000_000), ("balu.demo@examplebank", 4_000_000)}
    mine = next(row for row in rows if row["amountPaise"] == 6_000_000)
    payment = await world.begin(invoice=mine)
    await world.say(payment)
    await refused(world.answer(payment, number=BALU), "Only the owner")
    await world.answer(payment)
    states = {row["amountPaise"]: row["state"] for row in (await world.people.home(login(TARUN), {}))["invoices"]}
    assert states == {6_000_000: "paid", 4_000_000: "due"}
    assert [row["amountPaise"] for row in (await world.people.home(login(BALU), {}))["invoices"]] == [4_000_000]
    assert (await world.people.home(login(CHITRA), {}))["invoices"] == []


async def test_one_total_goes_to_two_owners_and_trustkeyper():
    world = World()
    await world.switch()
    shares = {ASHA: 4_500_000, BALU: 3_500_000, model.US: 1_000_000}
    await refused(world.home("Fee only", [ASHA], [UMA], rent=100, shares={model.US: 100}), "one owner")
    await world.home("Joint Villa", [ASHA, BALU], [TARUN], rent=9_000_000, shares=shares)
    await world.details(ASHA)
    await world.details(BALU, "balu.demo@examplebank")
    ours = await world.office.add_payee(OFFICE, {"requestId": world.next(), "ownerPhone": model.US, "type": "upi", "upiId": "office.demo@examplebank",
        "upiKind": "business", "accountKind": "resident", "name": "TrustKeyper Demo"})
    await refused(world.approve(ours), "not in the owner's name")
    await world.approve(ours, otherNameOk=True)
    rows = (await world.people.home(login(TARUN), {}))["invoices"]
    assert sum(row["amountPaise"] for row in rows) == 9_000_000 and all(row["payeeReady"] for row in rows)
    assert {(row["kind"], row["payTo"]["upiId"]) for row in rows} == {
        ("rent", "asha.demo@examplebank"), ("rent", "balu.demo@examplebank"), ("fee", "office.demo@examplebank")}
    fee = next(row for row in rows if row["kind"] == "fee")
    payment = await world.begin(invoice=fee)
    assert parse_qs(urlsplit(payment["link"]).query)["tn"] == ["TrustKeyper fee January 2027"]
    await world.say(payment)
    # Owners neither see nor answer for our part, and the office cannot answer for an owner.
    assert "fee" not in {row["kind"] for row in (await world.people.home(login(ASHA), {}))["invoices"]}
    await refused(world.answer(payment), "Only the owner")
    await refused(world.sort(payment, "owner_said", amountPaise=1_000_000, bankReference="123456789012"), "our own account")
    await world.sort(payment, "not_received")
    await world.sort(payment, "received")
    owners = await world.begin(invoice=next(row for row in rows if row["amountPaise"] == 4_500_000))
    await world.say(owners)
    await refused(world.sort(owners, "received"), "Only the owner")
    rows = {row["amountPaise"]: row for row in (await world.people.home(login(TARUN), {}))["invoices"]}
    assert (rows[1_000_000]["state"], rows[1_000_000]["verification"]) == ("paid", "office_confirmed")
    assert rows[4_500_000]["state"] == "awaiting_confirmation" and rows[3_500_000]["state"] == "due"


async def test_months_appear_once_and_part_months_go_by_the_day():
    world = World("2027-01-20T10:00")
    await world.switch()
    await world.home("Demo Heights 101", [ASHA], [TARUN], rent=3_100_000, startDate="2027-01-17", endDate="2027-03-10")
    await asyncio.gather(*(world.people.home(login(TARUN), {}) for _ in range(4)))
    assert [row["amountPaise"] for row in world.store.under("tkRentInvoices")] == [1_500_000]
    world.time = at("2027-06-01T10:00")
    rows = (await world.people.home(login(TARUN), {}))["invoices"]
    assert [(row["month"], row["amountPaise"], row["dueDate"]) for row in rows] == [
        ("2027-03", 1_000_000, "2027-03-05"), ("2027-02", 3_100_000, "2027-02-05"), ("2027-01", 1_500_000, "2027-01-17")]
    assert all(row["overdue"] for row in rows)


async def test_correcting_a_home_fixes_unpaid_months_only(world):
    world.time = at("2027-02-02T10:00")
    payment = await world.begin(invoice=await world.rent(TARUN))
    lease = (await world.rent(TARUN))["leaseId"]
    result = await world.home("Demo Heights 101", [ASHA], [UMA], rent=8_000_000, leaseId=lease)
    assert result["keptMonths"] == 1
    assert (await world.people.home(login(TARUN), {}))["invoices"] == []  # removed tenant sees nothing
    rows = {row["month"]: row["amountPaise"] for row in (await world.people.home(login(UMA), {}))["invoices"]}
    assert rows == {"2027-01": 7_500_000, "2027-02": 8_000_000}
    await refused(world.say(payment), "private")


async def test_shares_must_add_up_and_a_home_is_added_once(world):
    await refused(world.home("Bad sum", [ASHA, BALU], [UMA], rent=100, shares={ASHA: 60, BALU: 30}), "add up")
    await refused(world.home("Self", [ASHA], [ASHA]), "different phone")
    await world.home("Listed", [ASHA], [UMA], listingId="house1")
    await refused(world.home("Listed again", [BALU], [TARUN], listingId="house1"), "already has rent")


# --------------------------------------------------------------------- access


async def test_strangers_see_and_change_nothing(world):
    payment, invoice = await world.begin(), await world.rent(TARUN)
    empty = await world.people.home(login(STRANGER), {})
    assert (empty["invoices"], empty["payees"], empty["news"], empty["homes"]) == ([], [], [], [])
    assert "asha.demo" not in str(empty)
    await refused(world.begin(STRANGER, invoice=invoice), "private")
    await refused(world.say(payment, number=STRANGER), "private")
    await refused(world.answer(payment, number=STRANGER), "Only the owner")
    await refused(world.answer({"id": "missing"}), "Only the owner")


async def test_other_tenant_of_the_same_owner_cannot_see_the_first_rent(world):
    await world.home("Demo Heights 202", [ASHA], [UMA])
    assert {row["title"] for row in (await world.people.home(login(UMA), {}))["invoices"]} == {"Demo Heights 202"}


async def test_phone_must_be_verified_and_account_not_paused(world):
    await refused(world.people.home({}, {}), "Sign in")
    await refused(world.people.home({"uid": "u11", "token": {"phone_number": TARUN, "firebase": {"sign_in_provider": "password"}}}, {}), "Verify your phone")
    world.store.rows["users/u11"] = {"paused": True}
    await refused(world.people.home(login(TARUN), {}), "paused")


OFFICE_ACTIONS = ("overview", "save_settings", "save_home", "end_home", "add_payee", "check_payee", "use_payee", "sort_payment")


@pytest.mark.parametrize("action", OFFICE_ACTIONS)
async def test_only_admins_use_the_office(world, action):
    before = deepcopy(world.store.rows)
    for person in (login(ASHA), login(TARUN), {}):
        await refused(getattr(world.office, action)(person, {}), error=AdminError)
    assert world.store.rows == before


# ------------------------------------------------------------- switch and API


async def test_switched_off_stops_new_payments_but_finishes_started_ones(world):
    payment, other = await world.begin(amount=5_000_000), None
    await world.switch(False)
    row = await world.rent(TARUN)
    assert "upiId" not in row["payTo"]
    await world.say(payment)
    await world.answer(payment)
    with pytest.raises(DirectRentError, match=None) as caught:
        await world.begin(amount=2_500_000)
    assert other is None and "not switched on" in caught.value.message


async def test_off_until_someone_turns_it_on():
    world = World()
    await world.home("Demo Heights 101", [ASHA], [TARUN])
    result = await world.people.home(login(TARUN), {})
    assert result["enabled"] is False


async def test_home_added_from_an_existing_deal():
    world = World()
    world.store.rows["tk2Deals/deal1"] = {"listingId": "house1", "title": "Demo 2 BHK", "ownerName": "Owner 01", "ownerPhone": ASHA, "tenantName": "Tenant 11",
        "tenantPhone": TARUN, "rent": 40000, "maintenance": 2000, "b": {"terms": {"rent": 41000, "dueDay": 3, "start": "2027-01-01", "months": 11}}}
    row = (await world.office.overview(OFFICE, {}))["homesToAdd"][0]
    assert (row["rentPaise"], row["dueDay"], row["listingId"]) == (4_300_000, 3, "house1")
    await world.home(row["title"], [ASHA], [TARUN], rent=row["rentPaise"], source=row["source"], listingId=row["listingId"])
    assert (await world.office.overview(OFFICE, {}))["homesToAdd"] == []


def test_functions_are_missing_in_production_until_allowed(monkeypatch):
    from backend.api import direct_rent, live_finance, registry
    monkeypatch.setattr(live_finance, "endpoints", lambda env: {})
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "trustkeyper")
    monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
    monkeypatch.setenv("FIREBASE_CONFIG", '{"projectId":"trustkeyper"}')
    monkeypatch.setattr(registry.live_visits, "endpoints", lambda env: {})
    monkeypatch.setattr(registry.route_webhook, "endpoints", lambda env: {})
    assert not set(direct_rent.ENDPOINTS) & set(registry.endpoints())
    monkeypatch.setenv("TK2_DIRECT_RENT", "enabled")
    assert set(direct_rent.ENDPOINTS) <= set(registry.endpoints())
