"""Payment safety and recovery tests; all identities/provider records are synthetic."""

import asyncio
from copy import deepcopy
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest

from backend.domain.payments.visit_payments import (
    VisitPaymentError,
    VisitPaymentService,
    completion_fields,
)
from backend.domain.tk2.tk2 import createTk2Service
from backend.infrastructure.payments.visit_test_provider import (
    RazorpayVisitTestProvider,
)
from backend.shared.compat import Buffer, resolve

NOW = 1_800_000_000_000
AUTH = {
    "uid": "tenant",
    "token": {
        "phone_number": "+919000000123",
        "firebase": {"sign_in_provider": "phone"},
    },
}
BROKER = {**AUTH, "uid": "broker"}
DATA = {
    "requestId": "synthetic_request_01",
    "listingId": "home",
    "name": "Test Tenant",
    "at": NOW + 86_400_000,
}


class Store:
    def __init__(self):
        self.rows = {
            "tk2Listings/home": {
                "brokerUid": "broker",
                "active": True,
                "fee": 137,
                "vf": 0,
                "vt": 23,
            }
        }
        self.lock = asyncio.Lock()

    async def read(self, path):
        return deepcopy(self.rows.get(path))

    def timestamp(self):
        return NOW

    async def transaction(self, fn):
        async with self.lock:
            rows = deepcopy(self.rows)
            wrote = False

            async def get(path):
                assert not wrote, (
                    "Firestore transactions must perform every read before writing"
                )
                return deepcopy(rows.get(path))

            def set_(path, data):
                nonlocal wrote
                wrote = True
                rows[path] = deepcopy(data)

            def update(path, data):
                nonlocal wrote
                wrote = True
                rows[path].update(deepcopy(data))

            result = await fn(SimpleNamespace(get=get, set=set_, update=update))
            self.rows = rows
            return result


class Provider:
    key_id = "rzp_test_Synthetic01"
    key_secret = "synthetic-test-secret-not-a-real-key"

    def __init__(self):
        self.orders = {}
        self.payments = {}
        self.refunds = {}
        self.created = 0
        self.refund_posts = 0
        self.timeout_order = False
        self.timeout_refund = False

    async def create_order(self, body):
        self.created += 1
        order = {**deepcopy(body), "id": f"order_Synthetic{self.created}"}
        self.orders[order["id"]] = order
        if self.timeout_order:
            raise VisitPaymentError("unavailable", "Synthetic ambiguous response")
        return order

    async def find_orders(self, receipt):
        return [deepcopy(o) for o in self.orders.values() if o["receipt"] == receipt]

    async def order(self, order_id):
        return deepcopy(self.orders[order_id])

    async def order_payments(self, order_id):
        return [
            deepcopy(p) for p in self.payments.values() if p["order_id"] == order_id
        ]

    async def payment(self, payment_id):
        return deepcopy(self.payments[payment_id])

    async def payment_refunds(self, payment_id):
        return [dict(row, receipt=key) for key, row in self.refunds.items() if row["payment_id"] == payment_id]

    async def create_refund(self, payment_id, amount, key):
        self.refund_posts += 1
        self.refunds.setdefault(
            key,
            {
                "id": "rfnd_Synthetic01",
                "payment_id": payment_id,
                "amount": amount,
                "currency": "INR",
                "status": "processed",
            },
        )
        if self.timeout_refund:
            self.timeout_refund = False
            raise VisitPaymentError("unavailable", "Synthetic ambiguous refund")
        return deepcopy(self.refunds[key])

    async def refund(self, refund_id):
        return deepcopy(next(r for r in self.refunds.values() if r["id"] == refund_id))

    def capture(self, result, **fields):
        payment = {
            "id": "pay_Synthetic01",
            "order_id": result["checkout"]["order_id"],
            "amount": result["amountPaise"],
            "currency": "INR",
            "status": "captured",
            "captured": True,
            "fee": 323,
            "tax": 49,
            "amount_refunded": 0,
            **fields,
        }
        self.payments[payment["id"]] = payment
        return payment


@pytest.fixture
def env():
    store, provider = Store(), Provider()
    clock = [NOW]
    service = VisitPaymentService(
        store, provider, now=lambda: clock[0], code=lambda: "4821"
    )
    return SimpleNamespace(store=store, provider=provider, clock=clock, service=service)


async def booked(env):
    result = await env.service.begin(AUTH, DATA)
    env.provider.capture(result)
    return await env.service.status(AUTH, {"paymentId": result["id"]})


def signed(env, result):
    value = f"{result['checkout']['order_id']}|pay_Synthetic01".encode()
    return hmac.new(env.provider.key_secret.encode(), value, hashlib.sha256).hexdigest()


async def test_price_phone_and_booking_code_are_owned_by_server(env):
    result = await env.service.begin(
        AUTH, {**DATA, "amountPaise": 1, "phone": "+919000000999", "code": "0000"}
    )
    assert result["amountPaise"] == 13700 and result["mode"] == "test"
    assert result["checkout"]["prefill"]["contact"] != AUTH["token"]["phone_number"]
    assert result["checkout"]["prefill"]["name"] != DATA["name"]
    assert not any(path.startswith("tk2Visits/") for path in env.store.rows)
    env.provider.capture(result)
    confirmation = await env.service.confirm(
        AUTH,
        {
            "paymentId": result["id"],
            "gatewayPaymentId": "pay_Synthetic01",
            "signature": signed(env, result),
        },
    )
    assert confirmation["visit"]["code"] == "4821"
    assert confirmation["visit"]["customerPhone"] == AUTH["token"]["phone_number"]
    assert confirmation["visit"]["paymentStatus"] == "captured"
    assert confirmation["visit"]["settlementStatus"] == "not_due"
    assert "key_secret" not in json.dumps(confirmation)


async def test_free_visit_never_contacts_payment_provider(env):
    env.store.rows["tk2Listings/home"]["fee"] = 0
    result = await env.service.begin(AUTH, DATA)
    assert result["state"] == "free" and result["visit"]["paymentStatus"] == "free"
    assert result["visit"]["code"] == "4821" and env.provider.created == 0


async def test_parallel_retries_reserve_one_order_and_keep_frozen_price(env):
    results = await asyncio.gather(*(env.service.begin(AUTH, DATA) for _ in range(5)))
    assert len({r["id"] for r in results}) == 1 and env.provider.created == 1
    env.store.rows["tk2Listings/home"]["fee"] = 500
    assert (await env.service.begin(AUTH, DATA))["amountPaise"] == 13700
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, {**DATA, "at": DATA["at"] + 1000})


async def test_lost_order_response_recovers_by_receipt_without_reposting(env):
    env.provider.timeout_order = True
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, DATA)
    result = await env.service.begin(AUTH, DATA)
    assert (
        result["checkout"]["order_id"] == "order_Synthetic1"
        and env.provider.created == 1
    )


async def test_missing_order_after_ambiguous_post_remains_uncertain(env):
    env.provider.timeout_order = True
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, DATA)
    env.provider.orders.clear()
    result = await env.service.begin(AUTH, DATA)
    assert (
        result["state"] == "creating"
        and "checkout" not in result
        and env.provider.created == 1
    )


@pytest.mark.parametrize(
    "auth",
    [
        None,
        {"uid": "email", "token": {}},
        {"uid": "fake", "token": {"phone_number": "+919000000123"}},
    ],
)
async def test_unverified_identity_cannot_start_payment(env, auth):
    with pytest.raises(VisitPaymentError):
        await env.service.begin(auth, DATA)
    assert env.provider.created == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"fee": -1},
        {"fee": 501},
        {"fee": True},
        {"fee": 1.5},
        {"active": False},
        {"brokerUid": "tenant"},
    ],
)
async def test_invalid_or_inactive_listing_cannot_charge(env, changes):
    env.store.rows["tk2Listings/home"].update(changes)
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, DATA)
    assert env.provider.created == 0


@pytest.mark.parametrize(
    "data",
    [
        {"at": NOW},
        {"at": "tomorrow"},
        {"requestId": "../bad"},
        {"name": ""},
        {"listingId": "missing"},
    ],
)
async def test_invalid_booking_input_is_rejected(env, data):
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, {**DATA, **data})
    assert env.provider.created == 0


async def test_order_creation_is_rate_limited_and_retries_do_not_consume_quota(env):
    for number in range(10):
        await env.service.begin(AUTH, {**DATA, "requestId": f"attempt_{number}"})
    with pytest.raises(VisitPaymentError) as error:
        await env.service.begin(AUTH, {**DATA, "requestId": "attempt_11"})
    assert error.value.code == "resource-exhausted" and env.provider.created == 10
    await env.service.begin(AUTH, {**DATA, "requestId": "attempt_0"})
    assert env.provider.created == 10


@pytest.mark.parametrize(
    "fields",
    [
        {"amount": 1},
        {"currency": "USD"},
        {"order_id": "order_Other"},
        {"captured": False},
        {"amount_refunded": 100},
    ],
)
async def test_mismatched_capture_never_creates_visit(env, fields):
    result = await env.service.begin(AUTH, DATA)
    env.provider.capture(result, **fields)
    with pytest.raises(VisitPaymentError):
        await env.service.confirm(
            AUTH,
            {
                "paymentId": result["id"],
                "gatewayPaymentId": "pay_Synthetic01",
                "signature": signed(env, result),
            },
        )
    assert not any(p.startswith("tk2Visits/") for p in env.store.rows)


async def test_authorized_is_not_captured_and_wrong_signature_is_rejected(env):
    result = await env.service.begin(AUTH, DATA)
    env.provider.capture(result, status="authorized", captured=False)
    assert "visit" not in await env.service.status(AUTH, {"paymentId": result["id"]})
    with pytest.raises(VisitPaymentError) as error:
        await env.service.confirm(
            AUTH,
            {
                "paymentId": result["id"],
                "gatewayPaymentId": "pay_Synthetic01",
                "signature": "0" * 64,
            },
        )
    assert error.value.code == "permission-denied"


async def test_own_status_recovers_without_callback_and_blocks_other_accounts(env):
    result = await env.service.begin(AUTH, DATA)
    env.provider.capture(result)
    recovered = await env.service.status(AUTH, {"requestId": DATA["requestId"]})
    assert recovered["visit"]["code"] == "4821"
    with pytest.raises(VisitPaymentError):
        await env.service.status(BROKER, {"paymentId": result["id"]})


@pytest.mark.parametrize("raw_type", [bytes, Buffer])
async def test_raw_webhook_and_replay_create_one_visit_and_preserve_completion(
    env, raw_type
):
    result = await env.service.begin(AUTH, DATA)
    payment = env.provider.capture(result)
    raw = json.dumps(
        {"event": "payment.captured", "payload": {"payment": {"entity": payment}}}
    ).encode()
    secret = "synthetic-webhook-only"
    signature = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    await env.service.webhook(raw_type(raw), signature, secret)
    visit_path = f"tk2Visits/{result['id']}"
    env.store.rows[visit_path]["status"] = "done"
    await asyncio.gather(
        *(env.service.webhook(raw, signature, secret) for _ in range(4))
    )
    assert env.store.rows[visit_path]["status"] == "done"
    assert len([p for p in env.store.rows if p.startswith("tk2VisitCaptures/")]) == 1
    with pytest.raises(VisitPaymentError):
        await env.service.webhook(raw + b" ", signature, secret)


async def test_webhook_recovers_missing_order_mapping_from_own_order_notes(env):
    result = await env.service.begin(AUTH, DATA)
    payment = env.provider.capture(result)
    del env.store.rows[f"tk2VisitOrders/{payment['order_id']}"]
    raw = json.dumps(
        {"event": "order.paid", "payload": {"payment": {"entity": payment}}}
    ).encode()
    signature = hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    await env.service.webhook(raw, signature, "fixture")
    assert env.store.rows[f"tk2Visits/{result['id']}"]["paymentStatus"] == "captured"


async def test_private_code_confirmation_records_entitlement_without_claiming_payout(
    env,
):
    result = await booked(env)
    tk2 = createTk2Service({"store": env.store, "now": lambda: DATA["at"]})
    assert (
        await resolve(
            tk2["confirmVisit"](BROKER, {"visitId": result["id"], "code": "4821"})
        )
    )["result"] == "done"
    visit = env.store.rows[f"tk2Visits/{result['id']}"]
    assert (
        visit["brokerEntitlementPaise"] == 13015 and visit["commissionPaise"] == 685 and visit["gatewayFeePaise"] == 323
        and visit["settlementStatus"] == "test_only"
    )
    with pytest.raises(VisitPaymentError):
        completion_fields({"paymentVersion": 1, "paymentStatus": "ready"})


async def test_webhook_for_another_integration_with_a_similar_note_is_ignored(env):
    result = await env.service.begin(AUTH, DATA)
    payment = env.provider.capture(result)
    del env.store.rows[f"tk2VisitOrders/{payment['order_id']}"]
    del env.store.rows[f"tk2VisitPayments/{result['id']}"]
    raw = json.dumps(
        {"event": "payment.captured", "payload": {"payment": {"entity": payment}}}
    ).encode()
    signature = hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    assert (await env.service.webhook(raw, signature, "fixture"))["ignored"] is True
    assert not any(p.startswith("tk2Visits/") for p in env.store.rows)


@pytest.mark.parametrize(
    "who,elapsed,status,refund,entitlement",
    [
        (BROKER, 0, "cancelled", 13700, 0),
        (AUTH, 72_000_000, "cancelled", 1370, 6850),
        (AUTH, 72_000_001, "cancelled", 1370, 6850),
        (BROKER, 86_400_000 + 900_000, "noShow", 1370, 6850),
    ],
)
async def test_cancellation_policy_uses_server_clock_and_exact_paise(
    env, who, elapsed, status, refund, entitlement
):
    result = await booked(env)
    env.clock[0] += elapsed
    cancelled = await env.service.cancel(
        who, {"visitId": result["id"], "status": status}
    )
    visit = cancelled["visit"]
    assert (
        visit["refundAmountPaise"] == refund
        and visit["brokerEntitlementPaise"] == entitlement
    )
    assert visit["refundStatus"] == ("processed" if refund else "not_required")
    assert "code" not in visit
    await env.service.cancel(who, {"visitId": result["id"], "status": status})
    assert env.provider.refund_posts == (1 if refund else 0)


async def test_early_no_show_or_foreign_cancellation_is_blocked(env):
    result = await booked(env)
    for auth in (BROKER, {**AUTH, "uid": "stranger"}):
        with pytest.raises(VisitPaymentError):
            await env.service.cancel(
                auth, {"visitId": result["id"], "status": "noShow"}
            )


async def test_refund_timeout_reuses_same_idempotency_key_and_never_marks_false_success(
    env,
):
    result = await booked(env)
    env.provider.timeout_refund = True
    cancelled = await env.service.cancel(BROKER, {"visitId": result["id"], "status": "cancelled"})
    assert cancelled["visit"]["status"] == "cancelled"
    assert env.store.rows[f"tk2Visits/{result['id']}"]["refundStatus"] == "pending"
    env.clock[0] += 300_000
    await env.service.recover_refund(result["id"])
    assert env.provider.refund_posts == 1
    status = await env.service.status(AUTH, {"paymentId": result["id"]})
    assert (
        status["visit"]["refundStatus"] == "processed"
        and len(env.provider.refunds) == 1
    )


async def test_abandoned_checkout_refunds_a_late_capture_and_never_creates_upcoming_visit(
    env,
):
    result = await env.service.begin(AUTH, DATA)
    await env.service.abandon(AUTH, {"requestId": DATA["requestId"]})
    env.provider.capture(result)
    status = await env.service.status(AUTH, {"paymentId": result["id"]})
    assert status["visit"]["status"] == "cancelled"
    assert status["visit"]["refundAmountPaise"] == 13700
    assert status["visit"]["refundStatus"] == "processed"
    assert status["visit"]["brokerEntitlementPaise"] == 0


async def test_abandon_before_delayed_begin_creates_a_tombstone(env):
    await env.service.abandon(AUTH, {"requestId": DATA["requestId"]})
    with pytest.raises(VisitPaymentError):
        await env.service.begin(AUTH, DATA)
    assert env.provider.created == 0


async def test_listing_removed_after_checkout_causes_full_refund(env):
    result = await env.service.begin(AUTH, DATA)
    env.store.rows["tk2Listings/home"]["active"] = False
    env.provider.capture(result)
    status = await env.service.status(AUTH, {"paymentId": result["id"]})
    assert (
        status["visit"]["status"] == "cancelled"
        and status["visit"]["refundAmountPaise"] == 13700
    )


async def test_pending_refund_webhook_confirms_current_provider_status_without_regression(
    env,
):
    result = await booked(env)
    original = env.provider.create_refund

    async def pending(*args):
        refund = await original(*args)
        refund["status"] = "pending"
        env.provider.refunds[args[-1]]["status"] = "pending"
        return refund

    env.provider.create_refund = pending
    await env.service.cancel(BROKER, {"visitId": result["id"], "status": "cancelled"})
    next(iter(env.provider.refunds.values()))["status"] = "processed"
    raw = json.dumps(
        {
            "event": "refund.processed",
            "payload": {"refund": {"entity": {"id": "rfnd_Synthetic01"}}},
        }
    ).encode()
    signature = hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    await env.service.webhook(Buffer(raw), signature, "fixture")
    assert env.store.rows[f"tk2Visits/{result['id']}"]["refundStatus"] == "processed"
    next(iter(env.provider.refunds.values()))["status"] = "failed"
    await env.service.webhook(raw, signature, "fixture")
    assert env.store.rows[f"tk2Visits/{result['id']}"]["refundStatus"] == "processed"


def test_provider_refuses_live_credentials():
    with pytest.raises(VisitPaymentError):
        RazorpayVisitTestProvider("rzp_live_Synthetic", "synthetic-secret-only-12345")


async def test_refund_transport_sends_stable_supported_idempotency_header():
    seen = []

    async def fetcher(url, options):
        seen.append((url, options))
        return {"ok": True, "json": lambda: {"id": "rfnd_Synthetic01"}}

    provider = RazorpayVisitTestProvider(
        Provider.key_id, Provider.key_secret, fetcher=fetcher
    )
    await provider.create_refund("pay_Synthetic01", 13426, "vr_synthetic_operation")
    url, request = seen[0]
    assert url.endswith("/payments/pay_Synthetic01/refund")
    assert request["headers"]["X-Refund-Idempotency"] == "vr_synthetic_operation"
    assert json.loads(request["body"]) == {
        "amount": 13426,
        "speed": "normal",
        "receipt": "vr_synthetic_operation",
    }


@pytest.mark.parametrize("fee,tax,expected", [(0,0,13700), (323,49,13377), (None,0,None),
    (-1,0,None), (323,324,None), (True,0,None), (13701,0,None), (13700,0,0)])
async def test_completed_visit_uses_gateway_cost_once_or_waits_for_verification(env, fee, tax, expected):
    result = await env.service.begin(AUTH, DATA)
    # Emulate an in-flight order placed under the old net-fee rules.
    payment = env.store.rows["tk2VisitPayments/" + result["id"]]
    payment.pop("allocationPolicy")
    payment["commissionBps"] = None
    env.provider.capture(result, fee=fee, tax=tax)
    await env.service.status(AUTH, {"paymentId": result["id"]})
    tk2 = createTk2Service({"store": env.store, "now": lambda: DATA["at"]})
    await resolve(tk2["confirmVisit"](BROKER, {"visitId": result["id"], "code": "4821"}))
    visit = env.store.rows["tk2Visits/" + result["id"]]
    assert visit["brokerEntitlementPaise"] == (expected or 0)
    assert (visit["settlementStatus"] == "fee_pending") == (expected is None)
    assert any(k.startswith("tk2FinanceQueue/") for k in env.store.rows) == (expected != 0)


async def test_new_visit_uses_fixed_gross_policy_even_with_an_old_broker_override(env):
    env.store.rows["tk2FinanceConfig/brokerCommission"] = {"defaultRates": {"visit": 500, "brokerage": 0, "rent": 0, "consultancy": 0}, "epoch": 1, "revision": 2}
    env.store.rows["tk2AdminBrokers/broker"] = {"commissionRates": {"visit": 1000, "brokerage": 0, "rent": 0, "consultancy": 0}, "commissionEpoch": 1}
    result = await booked(env)
    env.store.rows["tk2AdminBrokers/broker"]["commissionRates"]["visit"] = 6000
    visit = env.store.rows["tk2Visits/" + result["id"]]
    assert visit["allocationPolicy"] == "gross_visit_v2" and visit["commissionBps"] == 500
    done = completion_fields({**visit, "gatewayFeePaise": 323})
    assert done["commissionPaise"] == 685 and done["brokerEntitlementPaise"] == 13015
    env.clock[0] += 86_400_000 + 900_000
    cancelled = await env.service.cancel(BROKER, {"visitId": result["id"], "status": "noShow"})
    assert cancelled["visit"]["brokerEntitlementPaise"] == 6850
    assert cancelled["visit"]["commissionPaise"] == 5480

@pytest.mark.parametrize("charge", [0, 1180, 3000, None])
async def test_gross_split_only_after_otp_even_if_expenses_exceed_retention(env, charge):
    env.store.rows["tk2Listings/home"]["fee"] = 500
    result = await env.service.begin(AUTH, DATA)
    env.provider.capture(result, fee=charge, tax=180 if charge else 0)
    await env.service.status(AUTH, {"paymentId": result["id"]})
    tk = createTk2Service({"store": env.store, "now": lambda: DATA["at"]})
    async def enter(code):
        return await resolve(tk["confirmVisit"](BROKER, {"visitId": result["id"], "code": code}))
    assert (await enter("0000"))["result"] == "wrong"
    assert not any(k.startswith("tk2FinanceQueue/") for k in env.store.rows)
    await asyncio.gather(enter("4821"), enter("4821"))
    row = env.store.rows["tk2Visits/" + result["id"]]
    assert (row["brokerEntitlementPaise"], row["commissionPaise"]) == (47500, 2500)
    assert sum(k.startswith("tk2FinanceQueue/") for k in env.store.rows) == 1


@pytest.mark.parametrize("actor,action,offset,refund,broker,platform", [
    (AUTH, "cancelled", -14400000, 5000, 25000, 20000),
    (AUTH, "cancelled", -14399999, 5000, 25000, 20000),
    (BROKER, "noShow", 900000, 5000, 25000, 20000),
    (BROKER, "cancelled", -14400000, 50000, 0, 0),
    (BROKER, "cancelled", -14399999, 50000, 0, 0),
])
async def test_aman_cancellation_grid_and_next_paid_visit(env, actor, action, offset, refund, broker, platform):
    env.store.rows["tk2Listings/home"]["fee"] = 500
    result = await booked(env)
    original = env.store.rows["tk2Visits/" + result["id"]].copy()
    env.clock[0] = DATA["at"] + offset
    request = {"visitId": result["id"], "status": action}
    for _ in range(2):
        row = (await env.service.cancel(actor, request))["visit"]
        assert (row["refundAmountPaise"], row["brokerEntitlementPaise"], row["commissionPaise"]) == (refund, broker, platform)
    assert env.provider.refund_posts == int(refund > 0)
    assert any(k.startswith("tk2FinanceQueue/") for k in env.store.rows) == bool(broker)
    if actor == BROKER and action == "cancelled":
        tk = createTk2Service({"store": env.store, "now": lambda: DATA["at"]})
        async def complete(next_id, amount):
            path = "tk2Visits/" + next_id
            env.store.rows[path] = {**original, "amountPaise": amount}
            env.store.rows[path + "/secret/code"] = {"code": "4821"}
            for code in ("0000", "4821", "4821"):
                await resolve(tk["confirmVisit"](BROKER, {"visitId": next_id, "code": code}))
            return env.store.rows[path]["brokerEntitlementPaise"]
        assert await complete("free", 0) == 0
        assert await complete("paid1", 50000) == 0
        assert await complete("paid2", 50000) == 47500


async def test_broker_absence_requires_authenticated_independent_review(env):
    result = await booked(env)
    request = {"visitId": result["id"], "status": "reportBrokerAbsent"}
    with pytest.raises(VisitPaymentError):
        await env.service.cancel(AUTH, request)
    env.clock[0] = DATA["at"] + 900000
    await env.service.cancel(AUTH, request)
    assert env.provider.refund_posts == 0
    for actor, action in [(AUTH, "confirmBrokerAbsent"), (BROKER, "noShow"), (AUTH, "customerCancelled")]:
        with pytest.raises(VisitPaymentError):
            await env.service.cancel(actor, {**request, "status": action})
    env.store.rows["users/admin"] = {"roles": ["admin"]}
    for _ in range(2):
        await env.service.cancel({"uid": "admin"}, {**request, "status": "confirmBrokerAbsent"})
    assert env.store.rows["tk2VisitPenalties/broker"]["waivers"] == 1
    assert env.provider.refund_posts == 1
    assert env.store.rows["tk2Visits/" + result["id"]]["refundAmountPaise"] == 13700


@pytest.mark.parametrize("state", ["failed", "pending"])
async def test_partial_refund_must_be_verified_before_queue_and_replay_is_safe(env, state):
    result = await booked(env)
    key = "vr_" + result["id"]
    env.provider.refunds[key] = dict(id="rfnd_TestVisit", payment_id="pay_Synthetic01",
                                     amount=1370, currency="INR", status=state)
    request = {"visitId": result["id"], "status": "customerCancelled"}
    row = (await env.service.cancel(AUTH, request))["visit"]
    assert row["refundStatus"] == state
    assert not any(k.startswith("tk2FinanceQueue/") for k in env.store.rows)
    assert "tk2VisitAlerts/" + result["id"] + "_tenant_cancel" in env.store.rows
    env.provider.refunds[key]["status"] = "processed"
    for _ in range(2):
        await env.service.cancel(AUTH, request)
    assert env.provider.refund_posts == 1
    assert sum(k.startswith("tk2FinanceQueue/") for k in env.store.rows) == 1


async def test_multiple_penalties_survive_wrong_code_and_only_apply_once_per_visit(env):
    result = await booked(env)
    original = env.store.rows["tk2Visits/" + result["id"]].copy()
    env.store.rows["tk2VisitPenalties/broker"] = {"mode": "test", "waivers": 1}
    await env.service.cancel(BROKER, {"visitId": result["id"], "status": "cancelled"})
    assert "tk2VisitAlerts/" + result["id"] + "_waiver_due" in env.store.rows
    tk = createTk2Service({"store": env.store, "now": lambda: DATA["at"]})
    for index, kind in enumerate(("more_waivers", "waiver_used", "earned")):
        vid = f"paid{index}"
        path = "tk2Visits/" + vid
        env.store.rows[path] = {**original, "amountPaise": 10100}
        env.store.rows[path + "/secret/code"] = {"code": "4821"}
        async def enter(code):
            await resolve(tk["confirmVisit"](BROKER, {"visitId": vid, "code": code}))
        await enter("0000")
        assert env.store.rows["tk2VisitPenalties/broker"]["waivers"] == 2 - index
        await asyncio.gather(enter("4821"), enter("4821"))
        row = env.store.rows[path]
        assert row["brokerEntitlementPaise"] == (9595 if index == 2 else 0)
        assert row["brokerEntitlementPaise"] + row["commissionPaise"] == 10100
        assert f"tk2VisitAlerts/{vid}_{kind}" in env.store.rows


async def test_dismissed_absence_restores_confirmation_without_a_penalty(env):
    result = await booked(env)
    env.clock[0] = DATA["at"] + 900000
    request = {"visitId": result["id"], "status": "reportBrokerAbsent"}
    await env.service.cancel(AUTH, request)
    tk = createTk2Service({"store": env.store, "now": lambda: env.clock[0]})
    async def confirm():
        return await resolve(tk["confirmVisit"](BROKER, {"visitId": result["id"], "code": "4821"}))
    from backend.domain.tk2.tk2 import Tk2Error
    with pytest.raises(Tk2Error):
        await confirm()
    env.store.rows["users/admin"] = {"roles": ["admin"]}
    await env.service.cancel({"uid": "admin"}, {**request, "status": "rejectBrokerAbsent"})
    with pytest.raises(VisitPaymentError):
        await env.service.cancel(AUTH, request)
    await confirm()
    assert env.store.rows["tk2Visits/" + result["id"]]["brokerEntitlementPaise"] == 13015
    assert "tk2VisitPenalties/broker" not in env.store.rows and env.provider.refund_posts == 0


@pytest.mark.parametrize("outcome", ["tenant", "broker", "noShow"])
async def test_denied_refund_is_visible_and_recovers_exactly_once(env, outcome):
    from backend.domain.payments.visit_payments import RefundAccessDenied
    result = await booked(env)
    visit_id = result["id"]
    actor = AUTH if outcome == "tenant" else BROKER
    request = {"visitId": visit_id, "status": "noShow" if outcome == "noShow" else "cancelled"}
    if outcome == "noShow":
        env.clock[0] = DATA["at"] + 900_000
    original = env.provider.create_refund
    calls = []

    async def denied(*args):
        calls.append(args)
        raise RefundAccessDenied()

    env.provider.create_refund = denied
    for _ in range(2):
        response = await env.service.cancel(actor, request)
        assert response["visit"]["refundIssue"] == "provider_access_denied"
        assert response["visit"]["refundStatus"] == "pending"
        assert response["visit"]["status"] != "booked"
    assert len(calls) == 1
    assert not any(k.startswith("tk2FinanceQueue/") for k in env.store.rows)
    await env.service.recover_refund(visit_id)
    assert len(calls) == 1
    env.clock[0] += 300_000
    history = env.provider.payment_refunds
    env.provider.payment_refunds = denied
    await env.service.recover_refund(visit_id)
    assert len(calls) == 2 and len(calls[-1]) == 1
    env.provider.payment_refunds = history
    env.provider.create_refund = original
    env.clock[0] += 600_000
    await asyncio.gather(*(env.service.recover_refund(visit_id) for _ in range(3)))
    row = env.store.rows["tk2Visits/" + visit_id]
    assert row["refundStatus"] == "processed" and row["refundIssue"] == ""
    assert env.provider.refund_posts == 1
    assert len(env.provider.refunds) == 1 and list(env.provider.refunds) == [calls[0][2]]
    assert sum(k.startswith("tk2FinanceQueue/") for k in env.store.rows) == int(outcome != "broker")
    if outcome == "broker":
        assert env.store.rows["tk2VisitPenalties/broker"]["waivers"] == 1


@pytest.mark.parametrize("invalid", ["unrelated", "changed_amount", "non_test", "wrong_capture"])
async def test_scheduled_refund_fails_closed(env, invalid):
    from backend.domain.payments.visit_payments import RefundAccessDenied
    visit_id = (await booked(env))["id"]
    original = env.provider.create_refund

    async def denied(*args):
        raise RefundAccessDenied()

    env.provider.create_refund = denied
    await env.service.cancel(AUTH, {"visitId": visit_id, "status": "cancelled"})
    env.provider.create_refund = original
    row = env.store.rows["tk2Visits/" + visit_id]
    if invalid == "unrelated":
        env.provider.refunds["other"] = {"payment_id": row["gatewayPaymentId"]}
    if invalid == "changed_amount":
        row["refundAmountPaise"] += 1
    if invalid == "non_test":
        row["paymentMode"] = "live"
    if invalid == "wrong_capture":
        row["gatewayPaymentId"] = "pay_wrong"
    env.clock[0] += 300_000
    await env.service.recover_refund(visit_id)
    assert env.store.rows["tk2Visits/" + visit_id]["refundIssue"] == "review"
    assert env.provider.refund_posts == 0
    assert not any(k.startswith("tk2FinanceQueue/") for k in env.store.rows)


async def test_test_refund_transports_report_denied_without_exposing_the_provider_response():
    from backend.domain.payments.visit_payments import RefundAccessDenied
    from backend.domain.payments.finance.model import RefundHistoryDenied
    from backend.infrastructure.payments.finance_test_provider import FinanceTestProvider

    async def denied(url, options):
        return {"ok": False, "status": 403}

    visit = RazorpayVisitTestProvider(Provider.key_id, Provider.key_secret, fetcher=denied)
    with pytest.raises(RefundAccessDenied):
        await visit.create_refund("pay_Test", 100, "vr_SyntheticTest")
    with pytest.raises(RefundAccessDenied):
        await visit.payment_refunds("pay_Test")
    finance = FinanceTestProvider(Provider.key_id, Provider.key_secret, fetcher=denied)
    with pytest.raises(RefundHistoryDenied):
        await finance.refunds("pay_Test")
