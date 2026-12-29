"""No credentials, network or real accounts. Drive the production domain against a fake."""
import asyncio
import pytest

from backend.api import live_visits as api
from backend.domain.payments.finance.model import FinanceError
from backend.domain.payments.live_payouts import payout
from backend.domain.payments.live_recovery import reconcile
from backend.domain.payments.live_visits import LiveVisits
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.infrastructure.payments.visit_live_provider import LiveVisitProvider
from unit.test_visit_payments import Store, Provider, NOW, AUTH, BROKER, DATA, signed
from types import SimpleNamespace


class Gateway(Provider):
    mode = "live"

    def __init__(self):
        super().__init__()
        self.sent = []
        self.timeout = False

    async def account(self, account):
        return {"id": account, "type": "route", "status": "created"}

    async def product(self, account, product):
        return {"account_id": account, "id": product, "activation_status": "activated",
                "product_name": "route", "active_configuration": {"settlement_accounts": [
                    {"active": True, "method": "bank_account", "id": "sa_Example",
                     "bank_account": {"currency": "INR"}, "verification_status": "verified"}]}}

    async def transfers(self, pid):
        return self.sent.copy()

    async def send_share(self, pid, account, amount, ref):
        self.sent.append({"id": "trf_Example", "amount": amount, "currency": "INR",
                          "source": pid, "recipient": account, "status": "processed",
                          "amount_reversed": 0, "notes": {"tk_visit": ref}})
        if self.timeout:
            raise VisitPaymentError("unavailable", "Lost response")

    async def create_refund(self, payment_id, amount, key):
        try:
            return await super().create_refund(payment_id, amount, key)
        finally:
            self.payments[payment_id]["amount_refunded"] = amount


@pytest.fixture
def live():
    store, gateway, clock = Store(), Gateway(), [NOW]
    store.rows["users/broker"] = {"roles": ["broker"], "approvalStatus": "approved"}
    store.rows["tkLiveBeneficiaries/broker"] = {
        "mode": "live", "role": "broker", "uid": "broker", "accountId": "acc_Example",
        "productId": "acc_prd_Example", "settlementAccountId": "sa_Example",
        "approved": True, "ownershipVerified": True}
    return SimpleNamespace(store=store, provider=gateway, clock=clock,
        service=LiveVisits(store, gateway, now=lambda: clock[0], code=lambda: "4821"))


def request(fee=137):
    return {**DATA, "expectedAmountPaise": fee * 100, "accountId": "acc_Attacker"}


async def capture(live):
    result = await live.service.begin(AUTH, request())
    assert result["mode"] == "live" and "prefill" not in result["checkout"]
    live.provider.capture(result)
    confirmation = await live.service.confirm(AUTH, {"paymentId": result["id"],
        "gatewayPaymentId": "pay_Synthetic01", "signature": signed(live, result)})
    assert confirmation["visit"]["paymentMode"] == "live"
    live.clock[0] = DATA["at"]
    return result["id"]


def mobile_number(value, kind="Int64Value"):
    return {"@type": "type.googleapis.com/google.protobuf." + kind, "value": str(value)}


@pytest.mark.parametrize("kind", ["Int64Value", "UInt64Value", None])
async def test_live_callable_visit_link_and_checkout(live, monkeypatch, kind):
    monkeypatch.setattr(api, "service", lambda: live.service)

    def number(value):
        return mobile_number(value, kind) if kind else value

    listing = "mobile_listing"
    publish = {"action": "publish", "listingId": listing, "title": "Testing property",
               "active": True, "fee": number(10)}
    link = await api.handle({"auth": BROKER, "data": publish})
    assert link == {"listingId": listing, "active": True, "fee": 10}
    assert type(live.store.rows["tk2Listings/" + listing]["fee"]) is int
    checkout = {**DATA, "listingId": listing, "action": "begin", "at": number(DATA["at"]),
                "expectedAmountPaise": number(1000)}
    result = await api.handle({"auth": AUTH, "data": checkout})
    assert result["checkout"]["amount"] == 1000
    saved = live.store.rows["tk2VisitPayments/" + result["id"]]
    assert saved["at"] == DATA["at"] and type(saved["at"]) is int
    retry = await api.handle({"auth": AUTH, "data": checkout})
    assert retry["id"] == result["id"] and retry["checkout"]["order_id"] == result["checkout"]["order_id"]


@pytest.mark.parametrize("fee", [True, 10.0, "10", mobile_number("10.5"), mobile_number(-1),
                                 mobile_number(1), mobile_number(501), mobile_number(" 10"),
                                 mobile_number("1" * 30), mobile_number(10, "DoubleValue"),
                                 {**mobile_number(10), "unexpected": True},
                                 {**mobile_number(10), "value": 10}])
async def test_live_callable_invalid_fee_does_not_publish(live, monkeypatch, fee):
    from firebase_functions.https_fn import HttpsError
    monkeypatch.setattr(api, "service", lambda: live.service)
    publish = {"action": "publish", "listingId": "mobile_listing", "title": "Testing property",
               "active": True, "fee": fee}
    with pytest.raises(HttpsError):
        await api.handle({"auth": BROKER, "data": publish})
    assert "tk2Listings/mobile_listing" not in live.store.rows


@pytest.mark.parametrize("field,value", [("expectedAmountPaise", 1000), ("at", "bad")])
async def test_mobile_checkout_rejects_mismatched_fee_or_invalid_time(live, monkeypatch, field, value):
    from firebase_functions.https_fn import HttpsError
    monkeypatch.setattr(api, "service", lambda: live.service)
    checkout = {**request(), "action": "begin", field: mobile_number(value)}
    with pytest.raises(HttpsError):
        await api.handle({"auth": AUTH, "data": checkout})
    assert not any(path.startswith("tk2VisitPayments/") for path in live.store.rows)


def test_registry_and_keys():
    assert not api.endpoints({"GCLOUD_PROJECT": "trustkeyper-app-staging",
                              "TK_LIVE_VISIT_EGRESS": "tk-razorpay-egress"})
    assert not api.endpoints({"GCLOUD_PROJECT": "trustkeyper"})
    assert len(api.endpoints({"GCLOUD_PROJECT": "trustkeyper",
                              "TK_LIVE_VISIT_EGRESS": "tk-razorpay-egress"})) == 2
    with pytest.raises(FinanceError):
        LiveVisitProvider(Provider.key_id, Provider.key_secret)


async def test_complete_replay_and_reconcile(live):
    ref = await capture(live)
    data = {"visitId": ref}
    assert "code" not in await live.service.receipt(BROKER, data)
    with pytest.raises(FinanceError):
        await live.service.receipt({**AUTH, "uid": "unrelated"}, data)
    assert (await live.service.complete(BROKER, {**data, "code": "0000"}))["result"] == "wrong"
    with pytest.raises(FinanceError):
        await payout(live.service, ref)
    assert not live.provider.sent
    for _ in range(2):
        await live.service.complete(BROKER, {**data, "code": "4821"})
    await asyncio.gather(*(reconcile(live.service, ref) for _ in range(3)))
    assert len(live.provider.sent) == 1
    assert live.provider.sent[0]["recipient"] == "acc_Example"
    assert live.provider.sent[0]["amount"] == 13015
    assert (await live.service.receipt(BROKER, data))["settlementStatus"] == "processed"
    live.provider.sent[0].update(settlement_status="settled", recipient_settlement_id="setl_Example")
    assert await payout(live.service, ref) == "settled"
    assert len(live.provider.sent) == 1


@pytest.mark.parametrize("who,action,refund,share", [
    (BROKER, "cancelled", 13700, 0), (AUTH, "customerCancelled", 1370, 6850),
    (BROKER, "noShow", 1370, 6850)])
async def test_cancel_refund_then_payout(live, who, action, refund, share):
    ref = await capture(live)
    live.clock[0] += 900001
    for _ in range(2):
        await live.service.cancel(who, {"visitId": ref, "status": action})
    assert live.provider.refund_posts == 1
    assert live.provider.payments["pay_Synthetic01"]["amount_refunded"] == refund
    await reconcile(live.service, ref)
    if share:
        assert live.provider.sent[0]["amount"] == share
    else:
        assert live.store.rows["tkLivePenalties/broker"]["waivers"] == 1
        assert not live.provider.sent


async def test_lost_callback_and_lost_transfer_response(live):
    order = await live.service.begin(AUTH, request())
    live.provider.capture(order)
    ref = order["id"]
    live.clock[0] = order_time = DATA["at"] - 1200000
    assert await reconcile(live.service, ref) == "captured"
    live.clock[0] = order_time + 1200000
    await live.service.complete(BROKER, {"visitId": ref, "code": "4821"})
    live.provider.timeout = True
    assert await reconcile(live.service, ref) == "review"
    live.clock[0] += 300001
    assert await reconcile(live.service, ref) == "processed"
    assert len(live.provider.sent) == 1


async def test_changed_recipient_or_external_refund_pauses(live):
    ref = await capture(live)
    await live.service.complete(BROKER, {"visitId": ref, "code": "4821"})
    row = live.store.rows["tkLiveBeneficiaries/broker"]
    row["accountId"] = "acc_Changed"
    with pytest.raises(FinanceError):
        await payout(live.service, ref)
    row["accountId"] = "acc_Example"
    live.provider.payments["pay_Synthetic01"]["amount_refunded"] = 100
    with pytest.raises(FinanceError):
        await payout(live.service, ref)
    assert not live.provider.sent


async def test_changed_amount_unverified_bank_and_own_listing_block_checkout(live):
    for who, data in [(AUTH, request(1)), (BROKER, request()), (AUTH, DATA)]:
        with pytest.raises(FinanceError):
            await live.service.begin(who, data)
    live.store.rows["tkLiveBeneficiaries/broker"]["ownershipVerified"] = False
    with pytest.raises(FinanceError):
        await live.service.begin(AUTH, request())
    assert live.provider.created == 0


async def test_lost_refund_recovered_before_share(live):
    ref = await capture(live)
    live.provider.timeout_refund = True
    await live.service.cancel(AUTH, {"visitId": ref, "status": "customerCancelled"})
    assert not live.provider.sent
    live.clock[0] += 300001
    await reconcile(live.service, ref)
    await reconcile(live.service, ref)
    assert live.provider.refund_posts == 1 and len(live.provider.sent) == 1


@pytest.mark.parametrize("fee", [1, 2, 9])
async def test_refund_minimum_blocks_unsupported_amounts(live, fee):
    live.store.rows["tk2Listings/home"]["fee"] = fee
    with pytest.raises(FinanceError, match="10%"):
        await live.service.begin(AUTH, request(fee))
    assert live.provider.created == 0


async def test_reviewed_broker_only_and_no_redirection(live):
    row = live.store.rows.pop("tkLiveBeneficiaries/broker")
    data = {"accountId": "acc_Attacker"}
    with pytest.raises(FinanceError):
        await live.service.verify_broker(BROKER, data)
    live.store.rows["tkLiveBrokerReviews/broker"] = dict(
        row, reviewerUid="operator", verifiedPhone=BROKER["token"]["phone_number"])
    assert await live.service.verify_broker(BROKER, data) == {"verified": True}
    assert live.store.rows["tkLiveBeneficiaries/broker"]["accountId"] == "acc_Example"
    assert live.store.rows["tkLiveRouteOwners/acc_Example"]["uid"] == "broker"
    live.store.rows["tkLiveRouteOwners/acc_Example"]["uid"] = "another"
    with pytest.raises(FinanceError):
        await live.service.verify_broker(BROKER, data)


async def test_ten_rupee_link_and_cancellation(live):
    listing = {"fee": 10, "listingId": "home", "title": "Sample visit"}
    with pytest.raises(FinanceError):
        await live.service.publish(AUTH, listing)
    await live.service.publish(BROKER, listing)
    result = await live.service.begin(AUTH, request(10))
    live.provider.capture(result, fee=24, tax=4)
    await live.service.status(AUTH, {"paymentId": result["id"]})
    await live.service.cancel(AUTH, {"visitId": result["id"], "status": "customerCancelled"})
    assert await reconcile(live.service, result["id"]) == "processed"
    assert live.provider.sent[0]["amount"] == 500
    assert live.provider.payments["pay_Synthetic01"]["amount_refunded"] == 100
    assert live.store.rows["tk2Visits/" + result["id"]]["commissionPaise"] == 400


async def test_test_domain_and_unverified_bank_rejected(live):
    from unittest.mock import AsyncMock
    live.provider.account = AsyncMock(return_value={"id": "acc_Example", "type": "route",
        "status": "created", "email": "example@example.test"})
    with pytest.raises(FinanceError):
        await live.service.begin(AUTH, request())
    assert not live.provider.created


async def test_two_devices_cannot_charge_same_slot(live):
    requests = [dict(request(), requestId=f"device_{x}") for x in range(2)]
    results = await asyncio.gather(*(live.service.begin(AUTH, row) for row in requests),
                                   return_exceptions=True)
    assert sum(isinstance(row, FinanceError) for row in results) == 1
    assert live.provider.created == 1


async def test_no_transfer_if_payment_ambiguous(live):
    ref = await capture(live)
    await live.service.complete(BROKER, {"visitId": ref, "code": "4821"})
    live.provider.timeout = True
    with pytest.raises(VisitPaymentError):
        await payout(live.service, ref)
    assert len(live.provider.sent) == 1
    live.provider.sent.clear()
    assert await payout(live.service, ref) == "checking"
    assert not live.provider.sent


@pytest.mark.parametrize("ip", ["192.0.2.1", "34.14.214.239"])
async def test_live_transport_checks_ip_before_sending_gateway_headers(monkeypatch, ip):
    from backend.infrastructure.payments import visit_live_provider as adapter
    import json
    monkeypatch.setattr(adapter, "_verified_until", 0)
    calls = []

    async def fake(url, options):
        if "razorpay" not in url:
            assert set(options) == {"signal"}
            return {"ok": True, "text": lambda: ip}
        calls.append((url, options))
        return {"ok": True, "json": lambda: {}}

    gateway = LiveVisitProvider("rzp_live_Synthetic", Provider.key_secret, fetcher=fake)
    if ip != "34.14.214.239":
        with pytest.raises(FinanceError, match="network"):
            await gateway.payment("pay_Example")
        assert not calls
        return
    await gateway.create_refund("pay_Example", 100, "vr_Example1234")
    await gateway.send_share("pay_Example", "acc_Example", 500, "operation1")
    assert calls[0][0].endswith("/v1/payments/pay_Example/refund")
    assert calls[0][1]["headers"]["X-Refund-Idempotency"] == "vr_Example1234"
    assert calls[1][0].endswith("/v1/payments/pay_Example/transfers")
    assert json.loads(calls[1][1]["body"])["transfers"][0]["amount"] == 500


@pytest.mark.parametrize("change", ["missing", "replaced", "unapproved", "paused", "wrong_owner", "test"])
async def test_broker_lock_applies_to_free_links_and_direct_calls(live, change):
    rows = live.store.rows
    bank = rows["tkLiveBeneficiaries/broker"]
    if change == "missing":
        del rows["tkLiveBeneficiaries/broker"]
    elif change == "replaced":
        bank["approved"] = False
    elif change == "wrong_owner":
        bank["uid"] = "someone_else"
    elif change == "test":
        bank["mode"] = "test"
    elif change == "paused":
        rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    else:
        rows["users/broker"]["approvalStatus"] = "pending"
    rows["tk2Listings/home"]["fee"] = 0
    for operation, auth, payload in [
        (live.service.publish, BROKER, {"listingId": "home", "fee": 0, "title": "New title"}),
        (live.service.history, BROKER, {"broker": True}),
        (live.service.my_listings, BROKER, {}),
        (live.service.complete, BROKER, {"visitId": "home", "code": "1234"}),
        (live.service.begin, AUTH, request(0)),
    ]:
        with pytest.raises(FinanceError):
            await operation(auth, payload)
    assert not live.provider.sent
    assert not any(path.startswith("tkLiveVisitSlots/") for path in rows)


async def test_declined_callback_open_link_recovers_only_for_payer(live):
    x = live
    listing = {"listingId": "home", "title": "Original property", "fee": 10}
    await x.service.publish(BROKER, listing)
    order = await x.service.begin(AUTH, request(10))
    ref = order["id"]
    x.provider.capture(order, fee=24, tax=4)
    with pytest.raises(VisitPaymentError, match="signature"):
        await x.service.confirm(AUTH, {"paymentId": ref, "gatewayPaymentId": "pay_Synthetic01",
                                       "signature": "invalid"})

    async def open_checkout(tx, key, now):
        payment = await tx.get("tk2VisitPayments/" + ref)
        return payment["listingId"] == key and payment["state"] == "ready" and payment["at"] > now

    x.store.open_checkout = open_checkout
    with pytest.raises(FinanceError, match="checkout"):
        await x.service.publish(BROKER, dict(listing, active=False))
    with pytest.raises(VisitPaymentError):
        await x.service.status(BROKER, {"paymentId": ref})
    assert "tk2Visits/" + ref not in x.store.rows
    recovered = await x.service.status(AUTH, {"paymentId": ref})
    assert recovered["visit"]["status"] == "booked"
    assert recovered["visit"]["code"] == "4821"
    await x.service.publish(BROKER, dict(listing, active=False))
    visit = x.store.rows["tk2Visits/" + ref]

    async def history(uid, broker):
        return [(ref, visit), ("foreign", {**visit, "brokerUid": "other", "customerUid": "other"})]

    x.store.history = history
    for auth in (BROKER, AUTH):
        items = (await x.service.history(auth, {"broker": auth == BROKER}))["visits"]
        assert len(items) == 1 and items[0]["title"] == listing["title"]
        assert items[0]["listingId"] == "home" and "code" not in items[0]
    assert "code" not in await x.service.receipt(BROKER, {"visitId": ref})
    assert not x.provider.sent
    x.clock[0] = DATA["at"]
    await x.service.complete(BROKER, {"visitId": ref, "code": recovered["visit"]["code"]})
    assert await reconcile(x.service, ref) == "processed"
    assert [row["amount"] for row in x.provider.sent] == [950]
    assert "code" not in (await x.service.status(AUTH, {"paymentId": ref}))["visit"]


async def test_late_capture_on_closed_link_never_issues_a_visit_code(live):
    order = await live.service.begin(AUTH, request())
    live.store.rows["tk2Listings/home"]["active"] = False
    live.provider.capture(order)
    visit = (await live.service.status(AUTH, {"paymentId": order["id"]}))["visit"]
    assert visit["status"] == "cancelled" and "code" not in visit
    assert "tk2Visits/" + order["id"] + "/secret/code" not in live.store.rows
    assert not live.provider.sent


@pytest.mark.parametrize("description", [
    "Insufficient balance",
    "Your account does not have enough balance to carry out the refund operation.",
    "Your account does not have sufficient balance to instantly refund this payment.",
])
async def test_refund_failure_has_safe_diagnostics(caplog, description):
    from backend.domain.payments.visit_payments import RefundBalanceLow
    from backend.infrastructure.payments.visit_transport import VisitTransport

    async def failed(url, options):
        return {"ok": False, "status": 400, "json": lambda: {
            "error": {"description": description + " private_example"}}}

    provider = VisitTransport()
    provider.fetcher = failed
    provider.key_id = provider.key_secret = "private_example"
    with pytest.raises(RefundBalanceLow):
        await provider.create_refund("pay_private_example", 1000, "vr_private_example")
    assert "insufficient_balance" in caplog.text and "private_example" not in caplog.text


@pytest.mark.parametrize("scenario,amount,share", [
    ("late_capture", 1000, 0), ("broker", 1000, 0), ("tenant", 100, 500)])
async def test_low_balance_then_funded_recovery(live, scenario, amount, share):
    from backend.domain.payments.visit_payments import RefundBalanceLow

    live.store.rows["tk2Listings/home"]["fee"] = 10
    order = await live.service.begin(AUTH, request(10))
    ref = order["id"]
    if scenario == "late_capture":
        await live.service.abandon(AUTH, {"requestId": DATA["requestId"]})
    live.provider.capture(order, fee=24, tax=4)
    requests = []
    submit = live.provider.create_refund

    async def low_balance(pid, paise, key):
        requests.append((pid, paise, key))
        if len(requests) <= 2:
            raise RefundBalanceLow()
        return await submit(pid, paise, key)

    live.provider.create_refund = low_balance
    await live.service.status(AUTH, {"paymentId": ref})
    if scenario != "late_capture":
        actor, action = (AUTH, "customerCancelled") if share else (BROKER, "cancelled")
        await live.service.cancel(actor, {"visitId": ref, "status": action})
    queue = "tkLiveVisitQueue/" + ref
    visit = "tk2Visits/" + ref
    assert live.store.rows[visit]["refundIssue"] == "insufficient_balance"
    assert not live.store.rows[visit].get("refundId")
    live.store.rows[queue]["attempts"] = 6
    live.clock[0] = live.store.rows[queue]["dueAtMs"]
    assert await reconcile(live.service, ref) == "waiting"
    due = live.store.rows[queue]["dueAtMs"]
    assert due == live.store.rows[visit]["refundCheckAtMs"] == live.clock[0] + 600000
    assert not live.provider.sent and not live.provider.refunds
    live.clock[0] = due - 1
    assert await reconcile(live.service, ref) is None
    live.clock[0] = due
    await asyncio.gather(*(reconcile(live.service, ref) for _ in range(3)))
    await reconcile(live.service, ref)
    assert requests == [("pay_Synthetic01", amount, "vr_" + ref)] * 3
    assert live.provider.refund_posts == 1
    assert live.store.rows[visit]["refundStatus"] == "processed"
    assert not live.store.rows[visit]["refundIssue"]
    assert [t["amount"] for t in live.provider.sent] == ([share] if share else [])
    assert live.store.rows.get("tkLivePenalties/broker", {}).get("waivers", 0) == int(scenario == "broker")


@pytest.mark.parametrize("fee", [0, 137])
async def test_shared_property_uses_real_listing_and_protects_its_fields(live, fee):
    home = live.store.rows["tk2Listings/home"]
    home.update(id="home", t="Two bedroom flat", fee=fee, vd="all", ph=[])
    with pytest.raises(FinanceError, match="Manage this listing"):
        await live.service.publish(BROKER, {"listingId": "home", "fee": 20, "title": "Old workflow"})
    assert home["fee"] == fee and "title" not in home
    if fee:
        ref = await capture(live)
    else:
        booking = await live.service.begin(AUTH, request(0))
        assert booking["state"] == "free" and booking["visit"]["code"]
        ref = booking["id"]
    row = live.store.rows["tk2Visits/" + ref]
    assert row["listingTitle"] == home["t"] and row["listingId"] == "home"
    assert row["brokerUid"] == BROKER["uid"] and row["fee"] == fee
    assert not live.provider.sent


async def test_shared_property_off_market_or_closed_slot_never_starts_checkout(live):
    home = live.store.rows["tk2Listings/home"]
    home.update(id="home", t="Home", active=False)
    with pytest.raises(FinanceError, match="no longer available"):
        await live.service.begin(AUTH, request())
    home.update(active=True, vf=23, vt=23)
    with pytest.raises(VisitPaymentError):
        await live.service.begin(AUTH, request())
    assert not any(path.startswith("tk2VisitPayments/") for path in live.store.rows)
