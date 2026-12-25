"""Synthetic broker application through verification and the payout guard."""
import pytest
from test_live_visits import live, BROKER, NOW, capture, request, AUTH
from backend.domain.payments.finance.model import FinanceError
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.domain.payments.live_payouts import payout


LOGIN = {**BROKER, "token": {**BROKER["token"], "auth_time": NOW // 1000}}
FORM = {"name": "Example Person", "pan": "ZZZPX1234Z", "email": "broker@example.org",
        "number": "000000000099", "confirmNumber": "000000000099", "ifsc": "ZZZZ0000000", "consent": True}


@pytest.fixture
def applicant(live):
    del live.store.rows["tkLiveBeneficiaries/broker"]
    live.calls = []
    live.bank = "pending"
    live.phone = LOGIN["token"]["phone_number"]
    live.lost = False
    product = live.provider.product

    async def read_product(account, key):
        row = await product(account, key)
        bank = row["active_configuration"]["settlement_accounts"][0]
        bank["bank_account"]["account_number"] = "XXXXXXXX99"
        bank["verification_status"] = live.bank
        return row

    async def account(key):
        return {"id": key, "reference_id": live.calls[0][0], "phone": live.phone,
                "status": "created", "type": "route"}

    async def create(body, operation):
        assert body["tnc_accepted"] and body["phone"] == LOGIN["token"]["phone_number"]
        live.calls.append((body["reference_id"], operation))
        if live.lost:
            raise VisitPaymentError("unavailable", "Timed out")
        return {**await account("acc_Example"), "product_config": await read_product("acc_Example", "acc_prd_Example")}

    live.provider.product, live.provider.account, live.provider.create_linked = read_product, account, create
    return live


async def test_pending_verified_then_paused(applicant):
    x = applicant
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "new"
    x.phone = x.phone[3:]
    result = await x.service.onboard(LOGIN, {**FORM, "accountId": "acc_Attacker"})
    assert result == {"state": "pending", "last2": "99"}
    assert all(FORM[k] not in str(x.store.rows) for k in ("name", "email", "number", "pan", "ifsc"))
    with pytest.raises(FinanceError):
        await x.service.begin(AUTH, request())
    with pytest.raises(FinanceError):
        await x.service.onboard(LOGIN, FORM)
    x.bank = "verified"
    x.phone = "9000000000"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    x.phone = LOGIN["token"]["phone_number"][3:]
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert x.store.rows["tkLiveBeneficiaries/broker"]["accountId"] == "acc_Example"
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    x.store.rows["users/broker"]["paused"] = True
    with pytest.raises(FinanceError):
        await payout(x.service, ref)
    assert not x.provider.sent


@pytest.mark.parametrize("change", [{"confirmNumber": "11"}, {"pan": "bad"}, {"consent": False}, {"ifsc": ""}])
async def test_invalid_never_submits(applicant, change):
    with pytest.raises(FinanceError):
        await applicant.service.onboard(LOGIN, {**FORM, **change})
    assert not applicant.calls


async def test_listing_history_filters_ownership(applicant):
    async def listings(uid):
        assert uid == "broker"
        row = {"title": "Example", "fee": 17, "brokerUid": uid, "active": True, "private": True}
        return [("one", row), ("two", {**row, "brokerUid": "other"}), ("closed", {**row, "active": False})]

    applicant.store.listings = listings
    assert await applicant.service.my_listings(LOGIN, {}) == {
        "listings": [{"listingId": "one", "title": "Example", "fee": 17}]}


async def test_unapproved_or_stale(applicant):
    with pytest.raises(FinanceError):
        await applicant.service.onboard(BROKER, FORM)
    applicant.store.rows["users/broker"]["approvalStatus"] = "pending"
    with pytest.raises(FinanceError):
        await applicant.service.onboard(LOGIN, FORM)
    assert not applicant.calls


async def test_timeout_cannot_redirect_or_create_again(applicant):
    x = applicant
    x.lost = True
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    x.clock[0] += 61000
    x.lost = False
    with pytest.raises(FinanceError):
        await x.service.onboard(LOGIN, {**FORM, "name": "Changed Person"})
    await x.service.onboard(LOGIN, FORM)
    assert x.calls[0] == x.calls[1]
    x.bank = "verified"
    x.store.rows["tkLiveRouteOwners/acc_Example"] = {"uid": "another"}
    with pytest.raises(FinanceError):
        await x.service.bank_status(LOGIN, {})
    assert "tkLiveBeneficiaries/broker" not in x.store.rows
