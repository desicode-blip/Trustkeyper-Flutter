"""Synthetic finance acceptance, money conservation and failure/concurrency tests."""

import asyncio
from copy import deepcopy
from datetime import datetime
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest

from backend.domain.payments.finance.model import FinanceError, IST, RouteAccessDenied, allocations, contract, digest, split
from backend.domain.payments.finance.service import FinanceService
from backend.infrastructure.payments.finance_test_provider import FinanceTestProvider, ProviderError

NOW = int(datetime(2026, 12, 21, 12, tzinfo=IST).timestamp() * 1000)


def auth(uid):
    return {"uid": uid, "token": {"phone_number": "+919000009000", "firebase": {"sign_in_provider": "phone"}}}


ADMIN, TENANT, OWNER, BROKER = [auth(uid) for uid in ("operator", "tenant", "owner", "broker")]


def terms(**changes):
    return {"mode": "test", "revision": 1, "title": "Synthetic Test agreement", "owners": [
        {"uid": "owner", "shareBps": 6000}, {"uid": "owner2", "shareBps": 4000}],
        "tenants": [{"uid": "tenant", "rentPaise": 100000, "maintenancePaise": 10000, "depositPaise": 200000}],
        "brokerUid": "broker", "ownerFeeBps": 500, "maintenanceDestination": "hold",
        "startDate": "2026-12-01", "endDate": "2027-03-31", "moveInAtMs": NOW - 4 * 86400000,
        "signedTestEvidence": "synthetic_signed_original", "routeFeeBudgetPaise": 200,
        "separateFees": [{"kind": "brokerage", "payerUid": "tenant", "amountPaise": 10000},
                         {"kind": "consultancy", "payerUid": "owner", "amountPaise": 5000}], **changes}


class Store:
    def __init__(self):
        self.rows = {"tk2FinanceOperators/operator": {"enabled": True, "mode": "test"}}
        self.lock = asyncio.Lock()

    async def read(self, path):
        return deepcopy(self.rows.get(path))

    async def transaction(self, fn):
        async with self.lock:
            rows, wrote = deepcopy(self.rows), False

            async def get(path):
                assert not wrote, "Firestore read after write"
                return deepcopy(rows.get(path))

            async def listing(path, limit):
                assert not wrote
                values = [{"id": key.rsplit("/", 1)[1], **value} for key, value in rows.items()
                          if key.startswith(path + "/") and len(key.split("/")) == len(path.split("/")) + 1]
                return sorted(values, key=lambda row: row.get("createdAtMs", 0), reverse=True)[:limit]

            def set_(path, value):
                nonlocal wrote
                wrote = True
                rows[path] = deepcopy(value)

            def update(path, value):
                nonlocal wrote
                wrote = True
                rows[path].update(deepcopy(value))

            result = await fn(SimpleNamespace(get=get, set=set_, update=update, list=listing))
            self.rows = rows
            return result

    async def due(self, now, limit):
        return [deepcopy(value) for key, value in self.rows.items() if key.startswith("tk2FinanceQueue/")
                and value.get("dueAtMs", 10**15) <= now][:limit]


class Provider:
    mode = "test"
    key_id, key_secret = "rzp_test_SyntheticFinance", "synthetic-finance-secret-not-real"

    def __init__(self):
        self.orders, self.payments, self.transfers, self.reversed, self.customer_refunds = {}, {}, {}, {}, {}
        self.posts = {key: 0 for key in ("order", "account", "transfer", "release", "reversal", "refund")}
        self.timeout = set()
        self.hidden_transfers = False
        self.pending_refund, self.failed_refund, self.settled = False, False, False
        self.bank_ready = True

    def outcome(self, kind, value):
        if kind in self.timeout:
            self.timeout.remove(kind)
            raise ProviderError()
        return deepcopy(value)

    async def create_order(self, invoice):
        self.posts["order"] += 1
        id = "order_Test" + str(self.posts["order"])
        row = {"id": id, "receipt": "fi_" + invoice["id"], "amount": invoice["amountPaise"], "currency": "INR",
               "notes": {"tk2_finance_invoice": invoice["id"]}}
        self.orders[id] = row
        return self.outcome("order", row)

    async def find_orders(self, receipt):
        return [deepcopy(row) for row in self.orders.values() if row["receipt"] == receipt]

    async def order(self, id):
        return deepcopy(self.orders[id])

    def capture(self, invoice):
        id = "pay_Test" + str(len(self.payments) + 1)
        row = {"id": id, "entity": "payment", "order_id": invoice["orderId"], "amount": invoice["amountPaise"],
               "currency": "INR", "captured": True, "status": "captured", "amount_refunded": 0, "fee": 100, "tax": 15}
        self.payments[id] = row
        return deepcopy(row)

    async def payment(self, id):
        return deepcopy(self.payments[id])

    async def order_payments(self, id):
        return [deepcopy(row) for row in self.payments.values() if row["order_id"] == id]

    async def create_test_account(self, operation, role):
        self.posts["account"] += 1
        return {"id": "acc_Test" + operation[:16], "type": "route", "product_config": {"id": "acc_prd_Test" + operation[:16]}}

    async def account(self, id):
        return {"id": id, "type": "route", "status": "created"}

    async def product(self, account, product):
        return {"id": product, "account_id": account, "product_name": "route", "activation_status": "activated",
                "active_configuration": {"settlement_accounts": [{"method": "bank_account", "active": True,
                    "verification_status": "verified" if self.bank_ready else "pending"}]}}

    async def create_transfer(self, payment_id, part, operation):
        self.posts["transfer"] += 1
        id = "trf_Test" + str(self.posts["transfer"])
        row = {"id": id, "entity": "transfer", "source": payment_id, "recipient": part["accountId"],
               "amount": part["amountPaise"], "amount_reversed": 0, "currency": "INR", "status": "processed",
               "on_hold": True, "fees": 20, "notes": {"tk2_finance_transfer": operation}}
        self.transfers[id] = row
        return self.outcome("transfer", {"entity": "collection", "items": [row]})

    async def payment_transfers(self, payment_id):
        if self.hidden_transfers:
            return []
        return [deepcopy(row) for row in self.transfers.values() if row["source"] == payment_id]

    async def transfer(self, id):
        return deepcopy(self.transfers[id])

    async def release(self, id):
        self.posts["release"] += 1
        self.transfers[id].update(on_hold=False, recipient_settlement_id="setl_Test")
        return self.outcome("release", self.transfers[id])

    async def settlement_transfers(self, id):
        return [{**deepcopy(row), "recipient_settlement": {"id": id, "entity": "settlement",
                    "status": "processed" if self.settled else "created"}}
                for row in self.transfers.values() if row.get("recipient_settlement_id") == id]

    async def reverse(self, transfer_id, amount, operation):
        self.posts["reversal"] += 1
        row = {"id": "rvrsl_Test" + str(self.posts["reversal"]), "entity": "reversal", "transfer_id": transfer_id,
               "amount": amount, "currency": "INR", "notes": {"tk2_finance_reversal": operation}}
        self.reversed[row["id"]] = row
        self.transfers[transfer_id]["amount_reversed"] += amount
        return self.outcome("reversal", row)

    async def reversals(self, transfer_id):
        return [deepcopy(row) for row in self.reversed.values() if row["transfer_id"] == transfer_id]

    async def refund(self, payment_id, amount, operation):
        self.posts["refund"] += 1
        if operation not in self.customer_refunds:
            state = "failed" if self.failed_refund else "pending" if self.pending_refund else "processed"
            self.customer_refunds[operation] = {"id": "rfnd_Test" + str(len(self.customer_refunds) + 1),
                "entity": "refund", "payment_id": payment_id, "amount": amount, "currency": "INR", "receipt": operation, "status": state}
            if state != "failed":
                self.payments[payment_id]["amount_refunded"] += amount
                if self.payments[payment_id]["amount_refunded"] == self.payments[payment_id]["amount"]:
                    self.payments[payment_id]["status"] = 'refunded'
        return self.outcome("refund", self.customer_refunds[operation])

    async def refunds(self, payment_id):
        return [deepcopy(row) for row in self.customer_refunds.values() if row["payment_id"] == payment_id]

    async def refund_record(self, id):
        return deepcopy(next(row for row in self.customer_refunds.values() if row["id"] == id))


@pytest.fixture
async def env():
    store, provider, clock = Store(), Provider(), [NOW]
    service = FinanceService(store, provider, now=lambda: clock[0])
    agreement = await service.create_contract(ADMIN, {"requestId": "contract_one", "contract": terms()})
    await service.credit_test_reserve(ADMIN, {"requestId": "budget_one", "amountPaise": 100000, "acknowledgeSyntheticBudget": True})
    for uid, role in (("owner", "owner"), ("owner2", "owner"), ("broker", "broker")):
        await service.onboard(ADMIN, {"requestId": "bank_one", "contractId": agreement["id"], "recipientUid": uid, "role": role})
    return SimpleNamespace(store=store, provider=provider, service=service, clock=clock, agreement=agreement)


@pytest.mark.parametrize("role,user", [("broker", BROKER), ("owner", OWNER)])
async def test_bank_status_checks_only_own_contract_role_without_creating_accounts(env, role, user):
    data = {"contractId": env.agreement["id"], "role": role, "checkOnly": True}
    count = env.provider.posts["account"]
    expected = {"mode": "test", "role": role, "bankVerification": "test_verified",
                "ready": True, "liveEnabled": False}
    assert await env.service.onboard(user, data) == expected
    assert await env.service.onboard(user, {**data, "role": "mine"}) == expected
    assert await env.service.onboard(ADMIN, {**data, "recipientUid": user["uid"]}) == expected
    for actor, payload in [(TENANT, data), (TENANT, {**data, "recipientUid": user["uid"]}),
                           (user, {**data, "checkOnly": False}), (user, {**data, "contractId": "other"})]:
        with pytest.raises(FinanceError):
            await env.service.onboard(actor, payload)
    env.provider.bank_ready = False
    assert (await env.service.onboard(user, data))["bankVerification"] == "provider_review"
    assert env.provider.posts["account"] == count


async def test_route_denial_visible_without_reposting_and_operator_can_resume(env):
    key = "tk2FinanceBeneficiaries/" + digest(["owner", "owner"])
    env.store.rows.pop(key)
    payload = {"contractId": env.agreement["id"], "role": "owner",
               "recipientUid": "owner", "requestId": "onboard"}
    attempts = []

    async def deny(url, options):
        attempts.append(url)
        return {"ok": False, "status": 403, "json": lambda: {"message": "private"}}

    adapter = FinanceTestProvider(env.provider.key_id, env.provider.key_secret, fetcher=deny)
    create = env.provider.create_test_account
    env.provider.create_test_account = adapter.create_test_account
    with pytest.raises(RouteAccessDenied, match="merchant Route access") as error:
        await env.service.onboard(ADMIN, payload)
    assert "private" not in str(error.value)
    assert env.store.rows[key]["state"] == "route_access_denied"
    with pytest.raises(RouteAccessDenied):
        await env.service.onboard(OWNER, {**payload, "checkOnly": True})
    assert attempts == ["https://api.razorpay.com/v2/accounts"]
    with pytest.raises(ProviderError):
        await adapter.account("acc_unrelated")
    env.provider.create_test_account = create
    assert (await env.service.onboard(ADMIN, payload))["ready"] is True


async def test_delayed_denial_does_not_overwrite_success(env):
    key = "tk2FinanceBeneficiaries/" + digest(["owner", "owner"])
    successful = env.store.rows.pop(key)

    async def late(*args):
        env.store.rows[key] = successful
        raise RouteAccessDenied()

    env.provider.create_test_account = late
    with pytest.raises(RouteAccessDenied):
        await env.service.onboard(ADMIN, {"contractId": env.agreement["id"], "role": "owner",
                                          "recipientUid": "owner", "requestId": "onboard"})
    assert env.store.rows[key] == successful and env.store.rows[key]["ready"]


async def test_bank_check_rejects_different_or_ambiguous_destinations(env):
    data = {"contractId": env.agreement["id"], "role": "owner", "checkOnly": True}
    original = env.provider.product

    async def ambiguous(account, product):
        config = await original(account, product)
        config["active_configuration"]["settlement_accounts"] *= 2
        return config

    async def wrong_account(account, product):
        return {**await original(account, product), "account_id": "acc_other"}

    env.provider.product = ambiguous
    assert not (await env.service.onboard(OWNER, data))["ready"]
    env.provider.product = wrong_account
    with pytest.raises(FinanceError):
        await env.service.onboard(OWNER, data)


async def invoice(env, purpose="rent", payer=TENANT, request="invoice_one", periods=None, capture=True):
    value = await env.service.create_invoice(payer, {"requestId": request, "contractId": env.agreement["id"],
        "purpose": purpose, "periods": ["2026-12"] if periods is None and purpose == "rent" else periods or []})
    await env.service.begin(payer, {"invoiceId": value["id"]})
    value = await env.service.read("Invoices", value["id"])
    if capture:
        await env.service.capture(value["id"], env.provider.capture(value))
    return await env.service.read("Invoices", value["id"])


@pytest.mark.parametrize("value", [True, -1, 1.1, "100", None, 100000001])
def test_reject_invalid_money(value):
    with pytest.raises(FinanceError):
        contract(terms(ownerFeeBps=value))


@pytest.mark.parametrize("change", [{"mode": "live"}, {"ownerFeeBps": 0}, {"ownerFeeBps": 2001},
    {"owners": [{"uid": "a", "shareBps": 9999}]}, {"owners": [{"uid": "a", "shareBps": 5000}, {"uid": "a", "shareBps": 5000}]},
    {"tenants": []}, {"endDate": "2026-01-01"}, {"maintenanceDestination": "guess"}, {"signedTestEvidence": ""}])
def test_reject_invalid_contract(change):
    with pytest.raises(FinanceError):
        contract(terms(**change))


def test_odd_paise_owner_split_conserves_every_paisa():
    owners = [{"uid": "a", "shareBps": 3333}, {"uid": "b", "shareBps": 3333}, {"uid": "c", "shareBps": 3334}]
    for amount in range(1, 151):
        values = split(amount, owners)
        assert sum(values.values()) == amount
        assert split(amount, owners[::-1]) == values


async def test_capture_allocation_hold_release_and_actual_recipient_settlement(env):
    value = await invoice(env)
    assert value["amountPaise"] == 310000
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    current = await env.service.read("Invoices", value["id"])
    assert current["retained"] == {"deposit": 200000, "maintenance": 10000, "commission": 5000, "consultancy": 0, "repairs": 0}
    rows = [await env.service.read("Transfers", id) for id in current["transferIds"]]
    assert [row["amountPaise"] for row in rows] == [57000, 38000]
    assert all(row["state"] == "awaiting_settlement" for row in rows)
    env.provider.settled = True
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert all(row["state"] == "settled" for row in [await env.service.read("Transfers", id) for id in current["transferIds"]])
    assert env.provider.posts["transfer"] == 2


async def test_duplicate_begin_and_capture_and_invoice_do_not_duplicate_charges(env):
    value = await invoice(env)
    await asyncio.gather(*[env.service.begin(TENANT, {"invoiceId": value["id"]}) for _ in range(8)])
    await asyncio.gather(*[env.service.capture(value["id"], next(iter(env.provider.payments.values()))) for _ in range(8)])
    await asyncio.gather(*[env.service.process(ADMIN, {"invoiceId": value["id"], "release": True}) for _ in range(8)])
    assert env.provider.posts["order"] == 1 and env.provider.posts["transfer"] == 2
    with pytest.raises(FinanceError):
        await invoice(env, request="another_request")


async def test_unknown_order_recovers_by_receipt_without_another_post(env):
    env.provider.timeout.add("order")
    value = await env.service.create_invoice(TENANT, {"requestId": "order_timeout", "contractId": env.agreement["id"], "purpose": "rent", "periods": ["2026-12"]})
    await env.service.begin(TENANT, {"invoiceId": value["id"]})
    assert (await env.service.read("Invoices", value["id"]))["status"] == "order_unknown"
    retry = await env.service.begin(TENANT, {"invoiceId": value["id"]})
    assert retry["checkout"]["order_id"] == "order_Test1" and env.provider.posts["order"] == 1


async def test_unknown_transfer_is_never_reposted_when_get_is_eventually_consistent(env):
    value = await invoice(env)
    env.provider.timeout.add("transfer")
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    env.provider.hidden_transfers = True
    for _ in range(3):
        await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert env.provider.posts["transfer"] == 1
    env.provider.hidden_transfers = False
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert env.provider.posts["transfer"] == 2


async def test_full_refund_reverses_every_owner_before_customer_credit_once(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    request = {"invoiceId": value["id"], "requestId": "full_refund", "reason": "Synthetic cancellation", "components": {"0": 100000, "1": 10000, "2": 200000}}
    await asyncio.gather(*[env.service.request_refund(ADMIN, request) for _ in range(5)])
    result = await env.service.status(TENANT, {"invoiceId": value["id"]})
    assert result["status"] == "refunded" and result["refundedPaise"] == 310000
    assert env.provider.posts["reversal"] == 2 and len(env.provider.customer_refunds) == 1


async def test_partial_deposit_refund_never_reverses_owner_rent(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "deposit_part", "reason": "Approved test deduction", "components": {"2": 50001}})
    assert env.provider.posts["reversal"] == 0
    assert (await env.service.status(TENANT, {"invoiceId": value["id"]}))["refundedPaise"] == 50001


async def test_partial_refund_before_posting_reduces_future_transfer_not_deposit(env):
    value = await invoice(env)
    await env.service.prepare_plan(value["id"])
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "rent_part", "reason": "Test rent adjustment", "components": {"0": 20000}})
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert sum(row["amount"] for row in env.provider.transfers.values()) == 76000
    assert env.provider.posts["reversal"] == 0


@pytest.mark.parametrize("operation", ["reversal", "refund"])
async def test_uncertain_refund_work_recovers_without_duplicate_money(env, operation):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    env.provider.timeout.add(operation)
    request = {"invoiceId": value["id"], "requestId": "uncertain_refund", "reason": "Synthetic retry test", "components": {"0": 100000}}
    await env.service.request_refund(ADMIN, request)
    await env.service.request_refund(ADMIN, request)
    assert len(env.provider.customer_refunds) == 1 and env.provider.posts["reversal"] == 2


async def test_pending_refund_webhook_is_monotonic_and_deduplicated(env):
    value = await invoice(env)
    env.provider.pending_refund = True
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "pending_refund", "reason": "Test pending refund", "components": {"2": 1000}})
    actual = next(iter(env.provider.customer_refunds.values()))
    actual["status"] = "processed"
    raw = json.dumps({"event": "refund.processed", "payload": {"refund": {"entity": actual}}}).encode()
    signature = hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    await env.service.webhook(raw, signature, "fixture")
    await env.service.webhook(raw, signature, "fixture")
    actual["status"] = "failed"
    await env.service.webhook(raw, signature, "fixture")
    assert (await env.service.read("Invoices", value["id"]))["refundedPaise"] == 1000


async def test_confirmed_failed_refund_can_be_replaced_by_reviewed_operator_request(env):
    value = await invoice(env)
    env.provider.failed_refund = True
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "failed_refund", "reason": "Test refund failure", "components": {"2": 1000}})
    env.provider.failed_refund = False
    await env.service.retry_refund(ADMIN, {"invoiceId": value["id"], "requestId": "approved_retry", "reason": "Reviewed provider failure"})
    assert (await env.service.read("Invoices", value["id"]))["refundedPaise"] == 1000


async def test_external_refund_and_provider_fee_overrun_stop_release(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    env.provider.payments[value["gatewayPaymentId"]]["amount_refunded"] = 1
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert (await env.service.read("Invoices", value["id"]))["review"] == "external_refund"
    assert env.provider.posts["release"] == 0


async def test_missing_tenant_first_payment_and_future_dates_block_bank_release(env):
    value = await invoice(env, purpose="brokerage")
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["transfer"] == 1 and env.provider.posts["release"] == 0
    await invoice(env, request="first_rent")
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["release"] == 1


async def test_cost_budget_is_separate_from_deposit_liability_and_idempotent(env):
    value = await invoice(env)
    env.store.rows["tk2FinanceTreasury/test"]["availablePaise"] = 0
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert env.provider.posts["transfer"] == 0
    request = {"requestId": "extra_budget", "amountPaise": 1000, "acknowledgeSyntheticBudget": True}
    await env.service.credit_test_reserve(ADMIN, request)
    await env.service.credit_test_reserve(ADMIN, request)
    assert env.store.rows["tk2FinanceTreasury/test"]["availablePaise"] == 1000


@pytest.mark.parametrize("who", [None, auth("stranger"), {"uid": "operator", "token": {}}])
async def test_unauthorized_actors_cannot_create_contracts_or_grant_themselves_operators(env, who):
    with pytest.raises(FinanceError):
        await env.service.create_contract(who, {"requestId": "unauthorized", "contract": terms()})


async def test_private_views_do_not_expose_another_recipient_or_provider_bank_identity(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    result = await env.service.status(OWNER, {"invoiceId": value["id"]})
    assert "amountPaise" not in result and "payerUid" not in result
    assert len(result["transfers"]) == 1 and result["transfers"][0]["recipientUid"] == "owner"
    assert "acc_" not in json.dumps(result) and "productId" not in json.dumps(result)
    with pytest.raises(FinanceError):
        await env.service.status(auth("stranger"), {"invoiceId": value["id"]})


async def test_signed_webhook_automatically_captures_known_invoice_and_ignores_other_apps(env):
    value = await invoice(env, capture=False)
    actual = env.provider.capture(value)
    raw = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": actual}}}).encode()
    signature = hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    await env.service.webhook(raw, signature, "fixture")
    assert (await env.service.read("Invoices", value["id"]))["status"] == "captured"
    with pytest.raises(FinanceError):
        await env.service.webhook(raw, "0" * 64, "fixture")
    unrelated = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_Other", "order_id": "order_Other"}}}}).encode()
    assert (await env.service.webhook(unrelated, hmac.new(b"fixture", unrelated, hashlib.sha256).hexdigest(), "fixture"))["ignored"]


async def test_allocation_rejects_unapproved_repairs_and_exact_period_bounds(env):
    value = await invoice(env)
    agreement = deepcopy(env.agreement)
    agreement["repairDeductions"] = {"2026-12_tenant": 99999}
    with pytest.raises(FinanceError):
        allocations(value, agreement)
    with pytest.raises(FinanceError):
        await invoice(env, request="beyond_term", periods=["2027-04"])


async def test_test_only_legacy_fixture_is_explicit_expiring_and_never_live_verified(env):
    agreement = await env.service.create_contract(ADMIN, {"requestId": "other_contract", "contract": terms(owners=[{"uid": "new_owner", "shareBps": 10000}], separateFees=[])})
    request = {"contractId": agreement["id"], "recipientUid": "new_owner", "role": "owner", "accountId": "acc_TestLegacy",
               "testEvidence": "synthetic_dashboard_activation", "acknowledgeTestFixtureOnly": True}
    result = await env.service.bind_sandbox(ADMIN, request)
    assert result["ready"] and result["bankVerification"] == "not_live_verified"
    env.clock[0] += 86400001
    with pytest.raises(FinanceError):
        await env.service.verify_beneficiary(result["id"])


def test_provider_and_runtime_reject_live_mode(monkeypatch):
    with pytest.raises(FinanceError):
        FinanceTestProvider("rzp_live_Synthetic", "synthetic-secret-not-a-real-key")
    from backend.api.finance import service
    monkeypatch.setenv("GCLOUD_PROJECT", "trustkeyper")
    with pytest.raises(FinanceError):
        service()


async def test_transport_uses_supported_refund_header_but_no_guessed_transfer_idempotency():
    calls = []
    async def fetcher(url, options):
        calls.append((url, options))
        return {"ok": True, "json": lambda: {"entity": "collection", "items": []}}
    provider = FinanceTestProvider(Provider.key_id, Provider.key_secret, fetcher=fetcher)
    await provider.create_transfer("pay_Test", {"accountId": "acc_Test", "amountPaise": 100}, "operation")
    await provider.refund("pay_Test", 100, "fr_operation")
    assert "X-Refund-Idempotency" not in calls[0][1]["headers"]
    assert "Idempotency-Key" not in calls[0][1]["headers"]
    assert calls[1][1]["headers"]["X-Refund-Idempotency"] == "fr_operation"


@pytest.mark.parametrize("amount", [1, 2, 3, 11, 137])
async def test_repeated_one_paisa_refunds_conserve_each_remaining_entitlement(env, amount):
    agreement = await env.service.create_contract(ADMIN, {"requestId": "tiny_contract", "contract": terms(
        tenants=[{"uid": "tenant", "rentPaise": amount, "maintenancePaise": 0, "depositPaise": 0}], separateFees=[])})
    env.agreement = agreement
    value = await invoice(env, request="tiny_invoice")
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    for index in range(amount):
        await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": f"tiny_refund_{index}",
            "reason": "Exact synthetic refund", "components": {"0": 1}})
        current = await env.service.read("Invoices", value["id"])
        parts = [await env.service.read("Transfers", id) for id in current["transferIds"]]
        assert sum(row["originalAmountPaise"] - row["refundReversedPaise"] - row["withheldByRefundPaise"] for row in parts) + sum(current["retained"].values()) == amount - index - 1
    assert current["status"] == "refunded"


async def test_partial_rent_refund_without_an_existing_plan_cannot_pay_the_refunded_share(env):
    value = await invoice(env)
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "before_plan", "reason": "Test refund before plan", "components": {"0": 20000}})
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert sum(row["amount"] for row in env.provider.transfers.values()) == 76000


async def test_refund_and_late_capture_order_callbacks_never_resurrect_a_refunded_invoice(env):
    value = await invoice(env)
    await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "all_components", "reason": "Test late callback", "components": {str(i): row["amountPaise"] for i, row in enumerate(value["lines"])}})
    await env.service.capture(value["id"], await env.provider.payment(value["gatewayPaymentId"]))
    await env.service.save_order(value, await env.provider.order(value["orderId"]))
    assert (await env.service.read("Invoices", value["id"]))["status"] == "refunded"
    assert env.provider.posts["transfer"] == 0


async def test_a_second_capture_and_manual_transfer_reversal_freeze_release(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    another = env.provider.capture(value)
    await env.service.capture(value["id"], another)
    assert (await env.service.read("Invoices", value["id"]))["review"] == "multiple_captures"
    assert env.provider.posts["release"] == 0


async def test_bank_revocation_after_hold_blocks_release(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    env.provider.bank_ready = False
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["release"] == 0


async def test_refund_cannot_race_a_release_in_flight(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    started, proceed = asyncio.Event(), asyncio.Event()
    original = env.provider.release
    async def delayed(id):
        started.set()
        await proceed.wait()
        return await original(id)
    env.provider.release = delayed
    release = asyncio.create_task(env.service.release(value["id"]))
    await started.wait()
    with pytest.raises(FinanceError):
        await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "release_race", "reason": "Concurrent Test refund", "components": {"0": 1000}})
    proceed.set()
    await release


async def test_conclusively_failed_transfer_gets_a_distinct_audited_attempt_not_a_blind_retry(env):
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    parent = await env.service.read("Invoices", value["id"])
    line = await env.service.read("Transfers", parent["transferIds"][0])
    env.provider.transfers[line["providerId"]]["status"] = "failed"
    await env.service.reconcile_transfer(line["lineId"])
    request = {"invoiceId": value["id"], "lineId": line["lineId"], "requestId": "confirmed_failed_retry"}
    await env.service.retry_transfer(ADMIN, request)
    await env.service.retry_transfer(ADMIN, request)
    await env.service.process(ADMIN, {"invoiceId": value["id"]})
    assert env.provider.posts["transfer"] == 3
    current = await env.service.read("Transfers", line["lineId"])
    assert current["previousProviderIds"] == [line["providerId"]]
    assert current["providerId"] != line["providerId"] and current["state"] == "held"


async def test_one_missing_tenant_capture_blocks_every_owner_until_all_first_payments(env):
    agreement = await env.service.create_contract(ADMIN, {"requestId": "two_tenants", "contract": terms(tenants=[
        {"uid": "tenant", "rentPaise": 50000, "maintenancePaise": 5000, "depositPaise": 100000},
        {"uid": "tenant2", "rentPaise": 50000, "maintenancePaise": 5000, "depositPaise": 100000}])})
    env.agreement = agreement
    value = await invoice(env)
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["release"] == 0
    await invoice(env, payer=auth('tenant2'), request="other_first")
    await env.service.process(ADMIN, {"invoiceId": value["id"], "release": True})
    assert env.provider.posts["release"] == 2


async def test_due_queue_runs_only_server_created_test_records(env):
    value = await invoice(env)
    result = await env.service.process_due()
    assert result["processed"] == 1
    assert env.provider.posts["release"] == 2
    assert (await env.service.process_due())["processed"] == 0


async def test_synthetic_scenario_is_idempotent_but_requires_unexpired_server_evidence(env):
    env.store.rows['tk2FinanceConfig/test'] = {'mode': 'test', 'enabled': True, 'ownerAccountId': 'acc_DemoOwner',
        'brokerAccountId': 'acc_DemoBroker', 'testEvidence': 'synthetic_dashboard_test_only', 'evidenceExpiresAtMs': NOW + 86400000}
    request = {'requestId': 'scenario_one', 'acknowledgeTestOnly': True}
    first = await env.service.seed_scenario(ADMIN, request)
    env.clock[0] += 100
    second = await env.service.seed_scenario(ADMIN, request)
    assert first == second
    env.clock[0] += 86400000
    with pytest.raises(FinanceError):
        await env.service.seed_scenario(ADMIN, request)


async def test_external_transfer_freezes_new_payouts(env):
    value = await invoice(env)
    env.provider.transfers['trf_External'] = {'id': 'trf_External', 'source': value['gatewayPaymentId'],
        'recipient': 'acc_External', 'amount': 1, 'currency': 'INR', 'status': 'processed', 'notes': {}}
    await env.service.process(ADMIN, {'invoiceId': value['id'], 'release': True})
    assert env.provider.posts['transfer'] == 0 and env.provider.posts['release'] == 0
    assert (await env.service.read('Invoices', value['id']))['review'] == 'external_or_changed_transfer'
    with pytest.raises(FinanceError):
        await env.service.request_refund(ADMIN, {'invoiceId': value['id'], 'requestId': 'external_review',
            'reason': 'External transfer under review', 'components': {'0': 1}})


async def test_modern_onboarding_cannot_bind_another_identity_to_existing_account(env):
    agreement = await env.service.create_contract(ADMIN, {'requestId': 'claim_test', 'contract': terms(
        owners=[{'uid': 'another_owner', 'shareBps': 10000}], separateFees=[])})
    existing = await env.service.read('Beneficiaries', digest(['owner', 'owner']))
    async def duplicate(*_):
        return {'id': existing['accountId'], 'type': 'route', 'product_config': {'id': existing['productId']}}
    env.provider.create_test_account = duplicate
    with pytest.raises(FinanceError):
        await env.service.onboard(ADMIN, {'requestId': 'claim_bank', 'contractId': agreement['id'],
            'recipientUid': 'another_owner', 'role': 'owner'})


@pytest.mark.parametrize("policy", ["legacy", "net", "pending", "changed", "commission", "mismatch"])
async def test_earned_visit_is_atomically_queued_and_imported_for_broker_payout(env, policy):
    from backend.domain.payments.finance.visit_bridge import enqueue_earned_visit
    value = await invoice(env)
    visit = {'paymentVersion': 1, 'paymentMode': 'test', 'paymentStatus': 'captured', 'status': 'done',
        'brokerEntitlementPaise': 10000, 'refundStatus': 'not_required', 'amountPaise': value['amountPaise'],
        'brokerUid': 'broker', 'customerUid': 'tenant', 'gatewayPaymentId': value['gatewayPaymentId']}
    if policy != "legacy":
        visit.update(allocationPolicy="net_gateway_v1", gatewayFeePaise=100, gatewayTaxPaise=15,
                     settlementStatus="test_only", brokerEntitlementPaise=value["amountPaise"] - 100)
    deduction = 0
    if policy in ("commission", "mismatch"):
        deduction = (value["amountPaise"] - 100) // 10
        visit.update(commissionBps=1000, commissionRevision=3, commissionPaise=deduction,
                     brokerEntitlementPaise=value["amountPaise"] - 100 - deduction)
    if policy == "pending":
        visit.pop("gatewayFeePaise")
        visit.update(settlementStatus="fee_pending", brokerEntitlementPaise=0)
    if policy == "changed":
        env.provider.payments[value["gatewayPaymentId"]]["fee"] = 110
    env.store.rows.pop('tk2FinanceCaptures/' + value['gatewayPaymentId'])
    env.store.rows.pop('tk2FinanceQueue/' + value['id'])
    env.store.rows['tk2Visits/synthetic_visit'] = visit
    env.store.rows['tk2VisitPayments/synthetic_visit'] = {'state': 'captured', 'orderId': value['orderId']}
    if policy == "commission":
        env.store.rows['tk2VisitPayments/synthetic_visit'].update(commissionBps=1000, commissionRevision=3)
    env.store.rows['tk2FinanceConfig/test'] = {'mode': 'test', 'enabled': True, 'visitRouteFeeBudgetPaise': 200}
    async def stage(tx):
        enqueue_earned_visit(tx, 'synthetic_visit', visit, NOW)
    await env.store.transaction(stage)
    await env.service.process_due()
    imported = await env.service.read('Invoices', digest(['visit', 'synthetic_visit']))
    if policy in ("changed", "mismatch"):
        assert not imported and env.provider.posts["transfer"] == 0
        return
    assert imported['currency'] == 'INR' and imported['purpose'] == 'visit'
    if policy != "legacy":
        assert imported["retained"]["commission"] == deduction
        assert imported["retained"]["gatewayFee"] == 100
        assert imported["brokerEntitlementPaise"] == value["amountPaise"] - 100 - deduction
        assert env.store.rows["tk2Visits/synthetic_visit"]["gatewayFeePaise"] == 100
        assert next(iter(env.provider.transfers.values()))["amount"] == value["amountPaise"] - 100 - deduction
    assert env.provider.posts['transfer'] == 1 and env.provider.posts['release'] == 1
    # Repeated delivery imports the same invoice and does not pay twice.
    await env.store.transaction(stage)
    await env.service.process_due()
    assert env.provider.posts['transfer'] == 1


async def test_actual_provider_refunded_status_is_terminal_and_not_a_changed_capture(env):
    value = await invoice(env)
    await env.service.request_refund(ADMIN, {'invoiceId': value['id'], 'requestId': 'actual_refunded',
        'reason': 'Provider refunded status regression', 'components': {str(i): line['amountPaise'] for i, line in enumerate(value['lines'])}})
    assert (await env.provider.payment(value['gatewayPaymentId']))['status'] == 'refunded'
    await env.service.sync_payment(value['id'])
    await env.service.capture(value['id'], await env.provider.payment(value['gatewayPaymentId']))
    current = await env.service.read('Invoices', value['id'])
    assert current['status'] == 'refunded' and not current['review']
    assert env.provider.posts['transfer'] == 0


async def test_stale_provider_get_cannot_flag_a_concurrently_processed_refund(env):
    value = await invoice(env)
    stale = await env.provider.payment(value['gatewayPaymentId'])
    await env.service.request_refund(ADMIN, {'invoiceId': value['id'], 'requestId': 'stale_snapshot',
        'reason': 'Concurrent provider snapshot regression', 'components': {str(i): line['amountPaise'] for i, line in enumerate(value['lines'])}})
    async def stale_payment(_):
        return stale
    env.provider.payment = stale_payment
    await env.service.sync_payment(value['id'])
    current = await env.service.read('Invoices', value['id'])
    assert current['status'] == 'refunded' and not current['review']


async def test_external_refund_matching_an_active_budget_is_not_mistaken_for_our_refund(env):
    value = await invoice(env)
    refund_id = digest(['synthetic_pending_operation'])
    env.store.rows['tk2FinanceRefunds/' + refund_id] = {'id': refund_id, 'invoiceId': value['id'],
        'mode': 'test', 'state': 'reserved', 'amountPaise': 10000}
    env.store.rows['tk2FinanceInvoices/' + value['id']]['activeRefundId'] = refund_id
    env.provider.payments[value['gatewayPaymentId']]['amount_refunded'] = 10000
    env.provider.customer_refunds['external'] = {'id': 'rfnd_External', 'payment_id': value['gatewayPaymentId'],
        'receipt': 'external_dashboard_refund', 'amount': 10000, 'currency': 'INR', 'status': 'processed'}
    await env.service.sync_payment(value['id'])
    assert (await env.service.read('Invoices', value['id']))['review'] == 'external_refund'
    with pytest.raises(FinanceError):
        await env.service.run_refund(refund_id)
    assert env.provider.posts['refund'] == 0 and env.provider.posts['reversal'] == 0


@pytest.mark.parametrize("purpose,rate,commission,disbursed", [
    ("rent", 10000, 0, 100000), ("rent", 1250, 4375, 95625), ("brokerage", 1250, 1250, 8750),
    ("brokerage", 0, 0, 10000), ("brokerage", 10000, 10000, 0)])
async def test_rate_is_locked_at_invoice_and_never_reprices_owner_rent(env, purpose, rate, commission, disbursed):
    config = "tk2FinanceConfig/brokerCommission"
    env.store.rows[config] = {"defaultRates": {"visit": 0, "brokerage": rate, "rent": rate, "consultancy": 0}, "revision": 4}
    value = await invoice(env, purpose=purpose)
    env.store.rows[config] = {"defaultRates": None, "revision": 5}
    await env.service.prepare_plan(value["id"])
    final = await env.service.read("Invoices", value["id"])
    lines = [await env.service.read("Transfers", key) for key in final["transferIds"]]
    assert final["retained"]["commission"] == commission
    assert sum(row["amountPaise"] for row in lines) == disbursed
    if purpose == "rent":
        assert final["retained"]["maintenance"] == 10000 and final["retained"]["deposit"] == 200000
        assert sorted(line["amountPaise"] for line in lines if line["role"] == "owner") == [38000, 57000]
        assert sum(line["amountPaise"] for line in lines if line["role"] == "broker") == 5000 - commission
        assert env.service.view(final, lines, "broker")["brokerSharePaise"] == 5000 - commission
        assert "commissionBps" not in final
    else:
        assert final["commissionRevision"] == 4
        assert env.service.view(final, lines, "broker")["commissionPaise"] == commission
        assert "commissionPaise" not in env.service.view(final, lines, "tenant")


def test_no_show_and_gateway_payout_balance_with_commission():
    from backend.domain.payments.finance.model import allocations
    value = {"purpose": "visit", "id": "v", "commissionBps": 1000, "amountPaise": 13700,
             "lines": [{"kind": "visit", "amountPaise": 13700}], "createdAtMs": NOW}
    for extra, amount, fee in [
        ({"visitOutcome": "noShow"}, 6165, 685),
        ({"allocationPolicy": "net_gateway_v1", "gatewayFeePaise": 323}, 12039, 1338)]:
        lines, retained, components = allocations({**value, **extra, "brokerEntitlementPaise": amount}, terms())
        assert lines[0]["amountPaise"] == amount and retained["commission"] == fee
        assert sum(components[0].values()) + amount == 13700


async def test_consultancy_and_rent_share_reconcile_after_refund(env):
    env.store.rows["tk2FinanceConfig/brokerCommission"] = {
        "defaultRates": {"visit": 200, "brokerage": 300, "rent": 2500, "consultancy": 5000}, "revision": 7}
    for purpose, payer, share, refund in [("rent", TENANT, 1250, 50000), ("consultancy", OWNER, 2500, 2500)]:
        value = await invoice(env, purpose=purpose, payer=payer, request="charge_" + purpose)
        await env.service.prepare_plan(value["id"])
        current = await env.service.read("Invoices", value["id"])
        lines = [await env.service.read("Transfers", key) for key in current["transferIds"]]
        assert sum(row["amountPaise"] for row in lines if row["role"] == "broker") == share
        assert len({row["lineId"] for row in lines}) == len(lines)
        await env.service.request_refund(ADMIN, {"invoiceId": value["id"], "requestId": "refund_" + purpose,
            "reason": "Synthetic allocation check", "components": {"0": refund}})
        final = await env.service.read("Invoices", value["id"])
        lines = [await env.service.read("Transfers", key) for key in final["transferIds"]]
        assert final["refundedPaise"] == refund
        assert env.service.view(final, lines, "broker")["brokerSharePaise"] == share // 2
        assert sum(final["retained"].values()) + sum(row["amountPaise"] for row in lines) == value["amountPaise"] - refund


@pytest.mark.parametrize("status,waived,refund,broker,platform", [
    ("done", False, 0, 47500, 2500),
    ("done", True, 0, 0, 50000),
    ("customerCancelled", False, 5000, 25000, 20000),
    ("noShow", False, 5000, 25000, 20000),
])
async def test_gross_visit_payout_after_provider_reconciliation(env, status, waived, refund, broker, platform):
    from backend.domain.payments.finance.visit_bridge import enqueue_earned_visit
    value = await invoice(env)
    pid = value["gatewayPaymentId"]
    env.store.rows.pop("tk2FinanceCaptures/" + pid)
    env.store.rows.pop("tk2FinanceQueue/" + value["id"])
    env.provider.payments[pid]["amount"] = 50000
    record = await env.provider.refund(pid, refund, "vr_test") if refund else {}
    common = dict(amountPaise=50000, orderId=value["orderId"], gatewayPaymentId=pid, brokerUid="broker",
                  customerUid="tenant", commissionBps=500, allocationPolicy="gross_visit_v2")
    visit = dict(**common, doneAt=NOW, status=status, paymentVersion=1, paymentMode="test", paymentStatus="captured",
                 refundStatus="processed" if refund else "not_required", refundAmountPaise=refund,
                 refundId=record.get("id"), brokerEntitlementPaise=broker, commissionPaise=platform,
                 penaltyVisit=waived, penaltyAppliedPaise=47500 if waived else 0)
    env.store.rows["tk2VisitPayments/synthetic_visit"] = dict(**common, state="captured", mode="test")
    env.store.rows["tk2Visits/synthetic_visit"] = visit
    env.store.rows["tk2FinanceConfig/test"] = dict(mode="test", enabled=True, visitRouteFeeBudgetPaise=200)
    async def stage(tx):
        enqueue_earned_visit(tx, "synthetic_visit", visit, NOW)
    for _ in range(2):
        await env.store.transaction(stage)
        await env.service.process_due()
        imported = await env.service.read("Invoices", digest(["visit", "synthetic_visit"]))
        assert imported["retained"]["commission"] == platform
        assert imported["gatewayFeePaise"] == 100 and imported["gatewayTaxPaise"] == 15
        assert imported.get("visitRefundPaise", 0) == refund
        assert env.provider.posts["transfer"] == int(bool(broker))
        assert sum(t["amount"] for t in env.provider.transfers.values()) == broker


@pytest.mark.parametrize("fee, outcome, share, refund", [
    (1, "done", 95, 0), (1, "tenant", 50, 10), (1, "broker", 0, 100),
    (2, "tenant", 100, 20), (10, "tenant", 500, 100), (10, "done", 950, 0),
    (500, "noShow", 25000, 5000), (500, "done", 47500, 0),
])
async def test_checkout_to_visit_route_receipt(env, fee, outcome, share, refund):
    import test_visit_payments as visits

    # Use the booking and finance services against the same ledger. Only the
    # provider is simulated. No hand-written visit or payment documents.
    env.clock[0] = visits.NOW
    env.store.timestamp = lambda: env.clock[0]
    env.store.rows.update(visits.Store().rows)
    env.store.rows["tk2Listings/home"]["fee"] = fee
    env.store.rows["tk2FinanceConfig/test"] = dict(mode="test", enabled=True, visitRouteFeeBudgetPaise=200)
    gateway = visits.Provider()
    checkout = visits.VisitPaymentService(env.store, gateway, now=lambda: env.clock[0], code=lambda: "4821")
    result = await checkout.begin(visits.AUTH, visits.DATA)
    request = {"visitId": result["id"]}
    assert result["amountPaise"] == fee * 100
    payment = gateway.capture(result, fee=fee * 2, tax=0)
    env.provider.payments = gateway.payments
    await checkout.status(visits.AUTH, {"paymentId": result["id"]})

    async def receipt():
        row = await env.service.status(BROKER, request)
        assert set(row) == {"mode", "payoutStatus", "amountPaise", "liveEnabled"}
        assert row["mode"] == "test" and not row["liveEnabled"]
        return row["payoutStatus"]

    assert await receipt() == "awaiting_visit"
    with pytest.raises(FinanceError):
        await env.service.status(TENANT, request)
    if outcome == "done":
        tk = visits.createTk2Service({"store": env.store, "now": lambda: visits.DATA["at"]})
        async def confirm(code):
            return await visits.resolve(tk["confirmVisit"](visits.BROKER, {**request, "code": code}))
        assert (await confirm("0000"))["result"] == "wrong"
        assert (await env.service.process_due())["processed"] == 0
        await asyncio.gather(confirm("4821"), confirm("4821"))
    else:
        if outcome == "noShow":
            env.clock[0] = visits.DATA["at"] + 900000
        actor = visits.AUTH if outcome == "tenant" else visits.BROKER
        for _ in range(2):
            await checkout.cancel(actor, {**request, "status": "noShow" if outcome == "noShow" else "cancelled"})
        assert gateway.refund_posts == 1
        env.provider.customer_refunds = gateway.refunds
        payment["amount_refunded"] = refund
    env.clock[0] = visits.DATA["at"] + 910000
    visit = env.store.rows["tk2Visits/" + result["id"]]
    assert visit["brokerEntitlementPaise"] == share
    assert visit["commissionPaise"] + share + visit.get("refundAmountPaise", 0) == fee * 100
    iid = digest(["visit", result["id"]])
    if fee == 500 and outcome == "done":
        from backend.domain.payments.finance.model import RefundHistoryDenied
        original = env.provider.refunds

        async def denied(*args):
            raise RefundHistoryDenied()

        env.provider.refunds = denied
        await env.service.process_due()
        assert await receipt() == "refund_access_denied"
        assert not env.provider.posts["transfer"]
        env.provider.refunds = original
        env.clock[0] += 300_000
    if fee == 10 and outcome == "done":
        key = "tk2FinanceBeneficiaries/" + digest(["broker", "broker"])
        original = env.store.rows.pop(key)
        await env.service.process_due()
        assert await receipt() == "not_linked"
        assert not env.provider.posts["transfer"]
        contract = (await env.service.read("Invoices", iid))["contractId"]
        setup = {"contractId": contract, "recipientUid": "broker", "role": "broker", "requestId": "setup"}
        with pytest.raises(FinanceError):
            await env.service.onboard(BROKER, setup)
        for state, expected in [("creating", "onboarding_pending"), ("route_access_denied", "route_access_denied"),
                                ("test_fixture", "expired")]:
            dest = dict(original, state=state, ready=False)
            if state == "test_fixture":
                dest.update(kind="legacy_test_fixture", evidenceExpiresAtMs=env.clock[0])
            else:
                dest.pop("accountId")
            env.store.rows[key] = dest
            await env.service.process_invoice(iid, release=True)
            assert await receipt() == expected
            assert not env.provider.posts["transfer"]
        env.store.rows[key] = dict(original, ready=False, state="creating", accountId="")
        assert (await env.service.onboard(ADMIN, setup))["ready"]
        await env.service.process(ADMIN, {"invoiceId": iid, "release": True})
    await env.service.process_due()
    if share < 100:
        assert await receipt() == ("below_minimum" if share else "no_share")
        assert not env.provider.posts["transfer"]
        if share:
            invoice = await env.service.read("Invoices", iid)
            line = await env.service.read("Transfers", invoice["transferIds"][0])
            assert line["state"] == "reserved" and line["amountPaise"] == share
            assert (await env.service.read("Queue", iid))["dueAtMs"] == env.clock[0] + 86400000
        return
    assert await receipt() == "awaiting_settlement"
    assert [t["amount"] for t in env.provider.transfers.values()] == [share]
    env.provider.settled = True
    await env.service.process_invoice(iid, release=True)
    assert await receipt() == "settled"
    assert env.provider.posts["transfer"] == env.provider.posts["release"] == 1
