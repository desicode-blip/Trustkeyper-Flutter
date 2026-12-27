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
                "legal_business_name": FORM["name"],
                "status": "created", "type": "route"}

    async def create(body, operation):
        assert body["tnc_accepted"] and body["phone"] == LOGIN["token"]["phone_number"]
        assert body["business_type"] == "individual"
        assert not {"pan", "legal_info", "stakeholder", "confirmNumber"} & body.keys()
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
    assert result == {"state": "pending", "last2": "99", "canEdit": True}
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


@pytest.mark.parametrize("change", [{"confirmNumber": "11"}, {"name": "A B"}, {"consent": False}, {"ifsc": ""}])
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
    with pytest.raises(FinanceError):
        await applicant.service.my_listings(LOGIN, {})
    applicant.bank = "verified"
    assert (await applicant.service.onboard(LOGIN, FORM))["state"] == "verified"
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


CHANGE = {"name": FORM["name"], "consent": True, "number": "000000000088",
          "confirmNumber": "000000000088", "ifsc": "YYYY0000000"}
DEST = "tkLiveBeneficiaries/broker"


@pytest.fixture
def editable(applicant):
    x = applicant
    x.bank = "verified"
    x.changes = 0
    x.new_id = "sa_New"
    x.fault = None
    original = x.provider.product

    async def payments(tx, uid):
        return [(path.split("/")[1], row) for path, row in x.store.rows.items()
                if path.startswith("tk2VisitPayments/") and row.get("brokerUid") == uid]

    async def product(account, key):
        result = await original(account, key)
        if x.changes and not x.fault:
            entry = result["active_configuration"]["settlement_accounts"][0]
            entry.update({"id": x.new_id, "bank_account": {"currency": "INR", "account_number": "XXXX88",
                         "code": CHANGE["ifsc"]}})
        return result

    async def update(account, key, body):
        assert account == "acc_Example" and key == "acc_prd_Example"
        assert set(body) == {"settlement_accounts", "tnc_accepted"}
        assert body["settlement_accounts"][0]["bank_account"]["account_number"] == CHANGE["number"]
        assert not x.store.rows.get(DEST, {}).get("approved")
        x.changes += 1
        if x.fault:
            raise VisitPaymentError(x.fault, "Provider error")
        x.bank = "pending"
        return await product(account, key)

    x.store.broker_payments = payments
    x.provider.product = product
    x.provider.update_bank = update
    return x


async def test_bank_edit_must_reverify_and_never_accept_client_destination(editable):
    x = editable
    assert (await x.service.onboard(LOGIN, FORM))["canEdit"]
    result = await x.service.change_bank(LOGIN, {**CHANGE, "accountId": "acc_Other", "uid": "other"})
    assert result == {"state": "pending", "last2": "88", "canEdit": True}
    assert all(CHANGE[k] not in str(x.store.rows) for k in ("name", "number", "ifsc"))
    assert x.store.rows[DEST]["approved"] is False
    with pytest.raises(FinanceError):
        await x.service.begin(AUTH, request())
    with pytest.raises(FinanceError):
        await x.service.change_bank(LOGIN, CHANGE)
    x.bank = "verified"
    x.new_id = "sa_Unexpected"
    assert (await x.service.bank_status(LOGIN, {}))["state"] != "verified"
    x.new_id = "sa_New"
    assert await x.service.bank_status(LOGIN, {}) == {"state": "verified", "last2": "88", "canEdit": True}
    assert x.changes == 1 and x.store.rows[DEST]["approved"] is True
    ref = await capture(x)
    assert x.store.rows["tk2VisitPayments/" + ref]["route"]["settlementAccountId"] == "sa_New"


@pytest.mark.parametrize("fault", ["invalid-argument", "unavailable"])
async def test_uncertain_change_stays_frozen_only_explicit_rejection_rolls_back(editable, fault):
    x = editable
    await x.service.onboard(LOGIN, FORM)
    x.fault = fault
    with pytest.raises(VisitPaymentError):
        await x.service.change_bank(LOGIN, CHANGE)
    result = await x.service.bank_status(LOGIN, {})
    if fault == "invalid-argument":
        assert result["state"] == "verified" and result["last2"] == "99"
        assert x.store.rows[DEST]["approved"] is True
    else:
        assert result == {"state": "changing"} and x.store.rows[DEST]["approved"] is False
        with pytest.raises(FinanceError):
            await x.service.change_bank(LOGIN, CHANGE)
    assert x.changes == 1


async def test_invalid_bank_change_never_reaches_provider(editable):
    x = editable
    await x.service.onboard(LOGIN, FORM)
    for auth, change in [(BROKER, {}), (LOGIN, {"consent": False}), (LOGIN, {"name": "Other Person"}),
                         (LOGIN, {"confirmNumber": "000000"}), (LOGIN, {"ifsc": ""})]:
        with pytest.raises(FinanceError):
            await x.service.change_bank(auth, {**CHANGE, **change})
    x.store.rows["users/broker"]["paused"] = True
    with pytest.raises(FinanceError):
        await x.service.change_bank(LOGIN, CHANGE)
    assert x.changes == 0 and x.store.rows[DEST]["approved"] is True


async def test_unsettled_booking_cannot_be_redirected(editable):
    x = editable
    await x.service.onboard(LOGIN, FORM)
    ref = await capture(x)
    auth = {**LOGIN, "token": {**LOGIN["token"], "auth_time": x.clock[0] // 1000}}
    with pytest.raises(FinanceError, match="Wait for pending"):
        await x.service.change_bank(auth, CHANGE)
    await x.service.complete(auth, {"visitId": ref, "code": "4821"})
    x.store.rows["tk2Visits/" + ref]["settlementStatus"] = "processed"
    with pytest.raises(FinanceError, match="Wait for pending"):
        await x.service.change_bank(auth, CHANGE)
    assert x.changes == 0
    x.store.rows["tk2Visits/" + ref]["settlementStatus"] = "settled"
    assert (await x.service.change_bank(auth, CHANGE))["state"] == "pending"
    assert x.store.rows["tk2VisitPayments/" + ref]["route"]["settlementAccountId"] == "sa_Example"


async def test_bank_edit_uses_route_patch_after_network_check(monkeypatch):
    from backend.infrastructure.payments import visit_live_provider as adapter

    calls = []

    async def network(fetcher):
        calls.append("network")

    async def fake(url, options):
        assert calls == ["network"]
        assert url == "https://api.razorpay.com/v2/accounts/acc_Example/products/acc_prd_Example"
        calls.append(options["method"])
        return {"ok": False, "status": 422}

    monkeypatch.setattr(adapter, "check_egress", network)
    client = adapter.LiveVisitProvider("rzp_live_Fixture", "synthetic-placeholder-only", fetcher=fake)
    with pytest.raises(VisitPaymentError) as error:
        await client.update_bank("acc_Example", "acc_prd_Example", {"tnc_accepted": True})
    assert error.value.code == "invalid-argument"
    assert calls == ["network", "PATCH"]


async def test_concurrent_edits_submit_once(editable):
    import asyncio
    x = editable
    await x.service.onboard(LOGIN, FORM)
    results = await asyncio.gather(*(x.service.change_bank(LOGIN, CHANGE) for _ in range(2)),
                                   return_exceptions=True)
    assert x.changes == 1 and sum(isinstance(result, FinanceError) for result in results) == 1
    assert not x.store.rows[DEST]["approved"]


async def test_individual_registration_without_pan_and_legacy_input_filtering(applicant):
    from backend.domain.payments.live_onboarding import application

    new = {key: value for key, value in FORM.items() if key != "pan"}
    expected = application(new, applicant.phone)
    assert expected == application({**FORM, "legal_info": {"pan": FORM["pan"]}}, applicant.phone)
    assert set(expected) == {"type", "tnc_accepted", "email", "phone", "business_type",
                             "legal_business_name", "settlement_accounts"}
    assert (await applicant.service.onboard(LOGIN, new))["state"] == "pending"


@pytest.mark.parametrize("status,field,reason,tip", [
    (400, "settlement_accounts[0].bank_account.code", "", "IFSC"),
    (400, "legal_info.pan", "", "individual registration"),
    (400, "business_type", "", "individual broker"),
    (400, "email", "", "email"),
    (422, "settlement_accounts[0].bank_account.beneficiary_name", "", "holder name"),
    (400, "other", "feature_not_enabled", "Route access"),
    (409, "other", "", "conflict"),
    (403, "other", "", "did not authorize"),
    (500, "other", "", "did not confirm"),
])
async def test_registration_errors_use_safe_messages(applicant, status, field, reason, tip, caplog):
    from backend.infrastructure.payments.visit_transport import VisitTransport

    async def fake(url, options):
        assert url == "https://api.razorpay.com/v2/accounts" and options["method"] == "POST"
        return {"ok": False, "status": status, "json": lambda: {"error": {
            "description": FORM["number"], "field": field, "reason": reason,
            "metadata": {"sensitive": FORM["email"]}}}}

    transport = VisitTransport()
    transport.key_id, transport.key_secret, transport.fetcher = "fixture", "fixture", fake

    async def create(body, operation):
        return await transport.request("accounts", version="v2", body=body)

    applicant.provider.create_linked = create
    with pytest.raises(VisitPaymentError) as exc:
        await applicant.service.onboard(LOGIN, FORM)
    assert tip in exc.value.message
    assert FORM["number"] not in exc.value.message and FORM["email"] not in exc.value.message
    assert FORM["number"] not in caplog.text and FORM["email"] not in caplog.text
    if field == "legal_info.pan":
        assert "route.registration.invalid.pan" in caplog.text
    state = (await applicant.service.bank_status(LOGIN, {}))["state"]
    assert state == ("sending" if status == 500 else "review" if status == 409 else "correction")
    if status == 409:
        applicant.clock[0] += 61000
        with pytest.raises(FinanceError, match="support review"):
            await applicant.service.onboard(LOGIN, FORM)


@pytest.mark.parametrize("bank", ["pending", "failed"])
async def test_first_bank_edit_before_activation(editable, bank):
    x = editable
    x.bank = bank
    initial = await x.service.onboard(LOGIN, FORM)
    assert initial["state"] == ("pending" if bank == "pending" else "rejected")
    assert initial["canEdit"] and DEST not in x.store.rows
    result = await x.service.change_bank(LOGIN, CHANGE)
    assert result["state"] == "pending" and result["last2"] == "88"
    assert len(x.calls) == 1 and x.changes == 1 and DEST not in x.store.rows
    with pytest.raises(FinanceError):
        await x.service.begin(AUTH, request())
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert x.store.rows[DEST]["settlementAccountId"] == "sa_New"


async def test_rejected_edit_of_pending_registration_restores_pending(editable):
    x = editable
    x.bank = "pending"
    initial = await x.service.onboard(LOGIN, FORM)
    x.fault = "invalid-argument"
    with pytest.raises(VisitPaymentError):
        await x.service.change_bank(LOGIN, CHANGE)
    assert await x.service.bank_status(LOGIN, {}) == initial and DEST not in x.store.rows


async def test_retry_conflict_shows_reason_and_stops_more_posts(applicant):
    x = applicant
    x.lost = True
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    x.clock[0] += 61000
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "unconfirmed"

    async def conflict(*args):
        raise VisitPaymentError("already-exists", "Already registered. Contact support.")

    x.provider.create_linked = conflict
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    assert await x.service.bank_status(LOGIN, {}) == {
        "state": "review", "reason": "Already registered. Contact support."}
    with pytest.raises(FinanceError):
        await x.service.onboard(LOGIN, FORM)


async def test_account_without_product_is_retained_and_can_recover_without_post(applicant):
    x = applicant
    post, account = x.provider.create_linked, x.provider.account

    async def partial(body, operation):
        result = await post(body, operation)
        result.pop("product_config")
        return result

    x.provider.create_linked = partial
    initial = await x.service.onboard(LOGIN, FORM)
    assert initial == {"state": "pending", "canEdit": False}
    x.clock[0] += 900000
    review = await x.service.bank_status(LOGIN, {})
    assert review["state"] == "review" and "product reference" in review["reason"]
    with pytest.raises(FinanceError):
        await x.service.onboard(LOGIN, FORM)

    async def full_account(key):
        return {**await account(key), "product_config": await x.provider.product(key, "acc_prd_Example")}

    x.provider.account = full_account
    x.phone = "9000000000"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    x.phone = LOGIN["token"]["phone_number"]
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "pending"
    assert len(x.calls) == 1 and DEST not in x.store.rows
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"


async def test_recovery_never_trusts_client_or_mismatched_reference(applicant):
    x = applicant
    x.lost = True
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    x.clock[0] += 61000
    assert (await x.service.bank_status(LOGIN, {"candidateAccountId": "acc_Example"}))["state"] == "unconfirmed"
    row = x.store.rows["tkLiveOnboarding/broker"]
    row.update(candidateAccountId="acc_Example", candidateProductId="acc_prd_Example")
    original = x.calls[0]
    x.calls[0] = ("another", original[1])
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    assert DEST not in x.store.rows
    x.calls[0] = original
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert len(x.calls) == 1


async def test_provider_lookup_interruption_keeps_reference_without_reposting(applicant):
    x = applicant
    account = x.provider.account

    async def unavailable(key):
        raise VisitPaymentError("unavailable", "No response")

    x.provider.account = unavailable
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    row = x.store.rows["tkLiveOnboarding/broker"]
    assert row["candidateProductId"] == "acc_prd_Example" and FORM["ifsc"] not in str(row)
    x.provider.account = account
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "pending"
    assert len(x.calls) == 1 and DEST not in x.store.rows


async def test_revoked_bank_locks_prior_verified_record_until_verified_again(applicant):
    x = applicant
    x.bank = "verified"
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "verified"
    await x.service.broker_tools("broker")
    x.bank = "failed"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "rejected"
    with pytest.raises(FinanceError):
        await x.service.broker_tools("broker")
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    await x.service.broker_tools("broker")


@pytest.mark.parametrize("config", [{"settlements": {"account_number": "XXXXXXXX99"}}, {},
                                    {"settlement_accounts": []}])
async def test_activation_without_bank_evidence_waits_then_requires_review(applicant, config):
    x = applicant
    real_product = x.provider.product
    create = x.provider.create_linked

    async def partial(*args):
        response = await create(*args)
        response["product_config"]["active_configuration"] = config
        return response

    async def legacy(*args):
        return {**await real_product(*args), "active_configuration": config}

    x.provider.create_linked = partial
    x.provider.product = legacy
    pending = await x.service.onboard(LOGIN, FORM)
    assert pending["state"] == "pending" and not pending["canEdit"]
    assert "15 minutes" in pending["reason"] and DEST not in x.store.rows
    x.clock[0] += 899999
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "pending"
    x.clock[0] += 1
    review = await x.service.bank_status(LOGIN, {})
    assert review["state"] == "review" and "Do not register again" in review["reason"]
    assert not review["canEdit"] and DEST not in x.store.rows
    x.provider.product = real_product
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert len(x.calls) == 1


@pytest.mark.parametrize("active,expected", [(True, "review"), (False, "verified"), (None, "review")])
async def test_extra_bank_requires_unambiguous_current_destination(applicant, active, expected):
    x = applicant
    product = x.provider.product

    async def history(*args):
        response = await product(*args)
        response["active_configuration"]["settlement_accounts"].insert(
            0, {"id": "sa_previous", "method": "bank_account", "active": active})
        return response

    create = x.provider.create_linked

    async def partial(*args):
        response = await create(*args)
        response["product_config"].pop("active_configuration")
        return response

    x.provider.create_linked = partial
    x.provider.product = history
    x.bank = "verified"
    assert (await x.service.onboard(LOGIN, FORM))["state"] == expected
    assert (DEST in x.store.rows) == (expected == "verified")


async def test_missing_bank_on_an_already_verified_account_suspends_immediately(applicant):
    x = applicant
    x.bank = "verified"
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "verified"
    product = x.provider.product

    async def legacy(*args):
        return {**await product(*args), "active_configuration": {"settlements": {}}}

    x.provider.product = legacy
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    assert x.store.rows[DEST]["verificationSuspended"] is True


@pytest.mark.parametrize("lookup,expected", [
    ("verification_pending", "pending"), ("verification_failed", "rejected"),
    ("not_activated", "review"), ("activated_with_destination", "review"),
    ("unconfirmed", "review"), ("timeout", "review"), ("mismatch", "review"),
])
async def test_legacy_lookup_never_activates_or_resubmits(applicant, lookup, expected):
    x = applicant
    create, product = x.provider.create_linked, x.provider.product
    reads = []

    async def partial(*args):
        response = await create(*args)
        response.pop("product_config")
        return {**response, "product_config": {"id": "acc_prd_Example"}}

    async def legacy(*args):
        settlement = {"account_number": "XXXXXXXX99",
                      "ifsc_code": "ABCD0123456" if lookup == "mismatch" else FORM["ifsc"]}
        return {**await product(*args), "active_configuration": {"settlements": settlement}}

    async def activation(account_id):
        reads.append(account_id)
        if lookup == "timeout":
            raise VisitPaymentError("unavailable", "private provider text")
        return lookup

    x.provider.create_linked, x.provider.product = partial, legacy
    x.provider.linked_activation = activation
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert not reads
    x.clock[0] += 900000
    response = await x.service.bank_status(LOGIN, {})
    assert response["state"] == expected and response["canEdit"] is False
    assert "private provider text" not in str(response)
    assert reads == ([] if lookup == "mismatch" else ["acc_Example"])
    assert len(x.calls) == 1 and DEST not in x.store.rows
    assert "target" not in x.store.rows["tkLiveOnboarding/broker"]
    with pytest.raises(FinanceError):
        await x.service.broker_tools("broker")


@pytest.mark.parametrize("change,expected", [
    ({}, "activated_with_destination"),
    ({"activation_details": {"status": "verification_pending"}}, "verification_pending"),
    ({"activation_details": {"status": "verification_failed",
                             "bank_details_verification_error": "private provider text"}}, "verification_failed"),
    ({"activation_details": {"status": "activated", "bank_details_verification_error": "conflict"}}, "unconfirmed"),
    ({"activation_details": None}, "unconfirmed"),
    ({"fund_transfer": {"destination": "sa_Example"}}, "unconfirmed"),
    ({"id": "acc_Other"}, "unconfirmed"), ({"managed": False}, "unconfirmed"),
    ({"live": False}, "unconfirmed"), ({"entity": "other"}, "unconfirmed"),
])
async def test_legacy_read_is_scoped_and_minimal(monkeypatch, change, expected):
    from backend.infrastructure.payments import visit_live_provider as adapter
    calls = []

    async def network(fetcher):
        calls.append("network")

    async def fake(url, options):
        assert calls == ["network"]
        assert url == "https://api.razorpay.com/v1/beta/accounts/acc_Example"
        assert "body" not in options
        calls.append(options["method"])
        return {"ok": True, "json": lambda: {
            "id": "acc_Example", "entity": "account", "managed": True, "live": True,
            "activation_details": {"status": "activated", "bank_details_verification_error": None},
            "fund_transfer": {"destination": "ba_Example"}, **change}}

    monkeypatch.setattr(adapter, "check_egress", network)
    client = adapter.LiveVisitProvider("rzp_live_Fixture", "synthetic-placeholder-only", fetcher=fake)
    assert await client.linked_activation("acc_Example") == expected
    assert calls == ["network", "GET"]
    with pytest.raises(FinanceError):
        await client.linked_activation("acc_Example/other")
    assert calls == ["network", "GET"]


@pytest.fixture
def penny(applicant, monkeypatch):
    from backend.infrastructure.payments import visit_live_provider as adapter
    x = applicant
    create, product = x.provider.create_linked, x.provider.product
    x.provider.penny_from = NOW // 1000
    x.details = {"status": "activated", "activated_at": NOW // 1000 + 10,
                 "bank_details_verification_error": None, "fields_pending": []}
    x.settlement = {"account_number": "XXXXXXXX99", "ifsc_code": FORM["ifsc"]}
    x.penny_id = "ba_Synthetic"
    x.include_modern = False
    x.accepted = True
    x.reads = 0

    async def create_partial(*args):
        result = await create(*args)
        result["product_config"].pop("active_configuration")
        return result

    async def legacy(*args):
        result = await product(*args)
        result["active_configuration"] = {"settlements": x.settlement}
        if x.include_modern:
            result["active_configuration"]["settlement_accounts"] = []
        return result

    async def fake(url, options):
        assert url == "https://api.razorpay.com/v1/beta/accounts/acc_Example" and options["method"] == "GET"
        x.reads += 1
        return {"ok": True, "json": lambda: {
            "id": "acc_Example", "entity": "account", "managed": True, "live": True,
            "activation_details": x.details, "tnc_accepted": x.accepted,
            "fund_transfer": {"destination": x.penny_id}}}

    async def network(fetcher):
        assert fetcher is fake

    async def activation(account_id, *, submitted=None):
        client = adapter.LiveVisitProvider("rzp_live_Fixture", "synthetic-placeholder-only",
            fetcher=fake, penny_from=str(x.provider.penny_from) if x.provider.penny_from else None,
            penny_registration=getattr(x.provider, "penny_registration", None))
        return await client.linked_activation(account_id, submitted=submitted)

    monkeypatch.setattr(adapter, "check_egress", network)
    monkeypatch.setattr(adapter, "time", type("Clock", (), {"time": lambda: x.clock[0] // 1000}))
    x.provider.create_linked, x.provider.product = create_partial, legacy
    x.provider.linked_activation = activation
    return x


async def onboard_penny(x):
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert not x.reads
    x.clock[0] += 900000
    return await x.service.bank_status(LOGIN, {})


@pytest.mark.parametrize("reason", ["disabled", "preexisting", "activation_old", "future", "error",
                                    "missing_flag", "blank_error", "kyc", "terms", "modern", "ifsc", "bank", "invalid_id"])
async def test_legacy_rejects_insufficient_evidence(penny, reason):
    x = penny
    if reason == "disabled":
        x.provider.penny_from = None
    elif reason == "preexisting":
        x.provider.penny_from += 1
    elif reason == "activation_old":
        x.details["activated_at"] = NOW // 1000 - 1
    elif reason == "future":
        x.details["activated_at"] += 1000
    elif reason == "error":
        x.details["bank_details_verification_error"] = "error"
    elif reason == "blank_error":
        x.details["bank_details_verification_error"] = ""
    elif reason == "missing_flag":
        del x.details["bank_details_verification_error"]
    elif reason == "kyc":
        x.details["fields_pending"] = ["pending"]
    elif reason == "terms":
        x.accepted = False
    elif reason == "modern":
        x.include_modern = True
    elif reason == "ifsc":
        x.settlement["ifsc_code"] = "AAAA0000000"
    elif reason == "bank":
        x.settlement["account_number"] = "XXXXXXXX88"
    elif reason == "invalid_id":
        x.penny_id = "sa_NotABank"
    assert (await onboard_penny(x))["state"] == "review"
    assert DEST not in x.store.rows
    with pytest.raises(FinanceError):
        await x.service.begin(AUTH, request())


@pytest.mark.parametrize("change", ["id", "bank", "disabled", "failure", "activation", "none"])
async def test_penny_destination_rechecked_at_checkout_and_payout(penny, change):
    x = penny
    assert await onboard_penny(x) == {"state": "verified", "last2": "99", "canEdit": False}
    bank = x.store.rows[DEST]
    assert bank["legacyBankId"] == x.penny_id and "settlementAccountId" not in bank
    assert "XXXXXXXX99" not in str(x.store.rows) and FORM["ifsc"] not in str(x.store.rows)
    with pytest.raises(FinanceError):
        await x.service.change_bank(LOGIN, CHANGE)
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    if change == "none":
        assert await payout(x.service, ref) == "processed"
        assert await payout(x.service, ref) == "processed"
        assert len(x.provider.sent) == 1 and x.reads >= 4
        return
    if change == "id":
        x.penny_id = "ba_New"
    elif change == "bank":
        x.settlement["account_number"] = "XXXX888899"
    elif change == "disabled":
        x.provider.penny_from = None
    elif change == "failure":
        x.details["status"] = "verification_failed"
    elif change == "activation":
        x.details["activated_at"] += 1
    with pytest.raises(FinanceError):
        await payout(x.service, ref)
    assert not x.provider.sent
    assert (await x.service.bank_status(LOGIN, {}))["state"] != "verified"
    assert x.store.rows[DEST]["verificationSuspended"] is True
    with pytest.raises(FinanceError):
        await x.service.broker_tools("broker")


@pytest.mark.parametrize("variant", ["uid", "account", "product", "ref", "time", "mixed",
                                     "late", "failed", "missing_result", "removed", "approved",
                                     "omitted_error", "omitted_disabled", "omitted_immediate",
                                     "omitted_late", "omitted_terms", "omitted_pending",
                                     "blank", "blank_restricted", "blank_late", "blank_changed",
                                     "space", "empty_list", "false_value", "pending_status", "omitted_changed"])
async def test_single_penny_registration_is_exact_and_rechecked(penny, variant, caplog):
    from backend.domain.payments.finance.live_review import registration_key
    x = penny
    x.provider.penny_from = None
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    params = dict(uid="broker", account="acc_Example", product="acc_prd_Example",
                  ref=x.calls[0][0], time=NOW // 1000)
    if variant in params:
        params[variant] = NOW // 1000 - 1 if variant == "time" else "other"
    x.provider.penny_registration = registration_key(*params.values())
    if variant == "mixed":
        x.provider.penny_from = NOW // 1000
    if variant == "late":
        x.details["activated_at"] = NOW // 1000 + 901
    if variant == "failed":
        x.details["status"] = "verification_failed"
    if variant.startswith("omitted") or variant == "missing_result":
        del x.details["bank_details_verification_error"]
        x.details["can_submit"] = True
    if variant == "missing_result":
        x.details["can_submit"] = False
    if variant == "omitted_disabled":
        x.provider.penny_registration = None
    if variant == "omitted_immediate":
        x.details["activated_at"] = NOW // 1000
    if variant == "omitted_late":
        x.details["activated_at"] = NOW // 1000 + 61
    if variant == "omitted_terms":
        x.accepted = False
    if variant == "omitted_pending":
        x.details["fields_pending"] = ["required"]
    if variant.startswith("blank"):
        x.details["bank_details_verification_error"] = ""
        x.details["can_submit"] = variant != "blank_restricted"
        if variant == "blank_late":
            x.details["activated_at"] = NOW // 1000 + 61
    if variant == "space":
        x.details["bank_details_verification_error"] = " "
    if variant == "empty_list":
        x.details["bank_details_verification_error"] = []
    if variant == "false_value":
        x.details["bank_details_verification_error"] = False
    if variant == "pending_status":
        x.details["status"] = "verification_pending"
    x.clock[0] += 1000000
    result = await x.service.bank_status(LOGIN, {})
    if variant == "missing_result":
        assert "pilot_bank_result_incomplete" in caplog.text
        assert all(data not in caplog.text for data in (x.penny_id, FORM["ifsc"], x.calls[0][0]))
    if variant not in ("approved", "removed", "omitted_error", "omitted_changed", "blank", "blank_changed"):
        assert result["state"] != "verified" and DEST not in x.store.rows
        with pytest.raises(FinanceError):
            await x.service.begin(AUTH, request())
        return
    assert result["state"] == "verified"
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    if variant in ("removed", "omitted_changed", "blank_changed"):
        if variant == "removed":
            x.provider.penny_registration = None
        else:
            x.penny_id = "ba_Unexpected"
        with pytest.raises(FinanceError):
            await payout(x.service, ref)
        assert not x.provider.sent
        return
    assert await payout(x.service, ref) == "processed"
    assert await payout(x.service, ref) == "processed"
    assert len(x.provider.sent) == 1 and x.provider.sent[0]["recipient"] == "acc_Example"


@pytest.mark.parametrize("selector", ["", "0" * 63, "*", "A" * 64, "f" * 64])
async def test_mixed_penny_configuration_is_disabled(selector):
    from backend.infrastructure.payments.visit_live_provider import LiveVisitProvider
    client = LiveVisitProvider("rzp_live_Fixture", "synthetic-placeholder-only",
                               penny_from=str(NOW // 1000), penny_registration=selector)
    assert client.penny_from is None and client.penny_registration is None


async def test_pilot_ten_rupee_visit_through_bank_settlement(penny):
    from backend.domain.payments.finance.live_review import registration_key
    from backend.domain.payments.live_recovery import reconcile
    from test_live_visits import DATA, signed
    x = penny
    x.details.update(bank_details_verification_error="", can_submit=True, activated_at=NOW // 1000 + 18)
    x.provider.penny_from = None
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    x.provider.penny_registration = registration_key("broker", "acc_Example", "acc_prd_Example",
                                                      x.calls[0][0], NOW // 1000)
    x.clock[0] += 900000
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    await x.service.publish(LOGIN, {"listingId": "home", "title": "Pilot visit", "fee": 10})
    result = await x.service.begin(AUTH, request(10))
    ref = result["id"]
    assert result["checkout"]["amount"] == 1000
    x.provider.capture(result, fee=24, tax=4)
    await x.service.confirm(AUTH, {"paymentId": ref, "gatewayPaymentId": "pay_Synthetic01",
                                   "signature": signed(x, result)})
    tenant = await x.service.receipt(AUTH, {"visitId": ref})
    assert tenant["paymentStatus"] == "captured"
    assert "code" not in await x.service.receipt(LOGIN, {"visitId": ref})
    x.clock[0] = DATA["at"]
    assert (await x.service.complete(LOGIN, {"visitId": ref, "code": "0000"}))["result"] == "wrong"
    assert not x.provider.sent
    await x.service.complete(LOGIN, {"visitId": ref, "code": tenant["code"]})
    assert await reconcile(x.service, ref) == "processed"
    broker = await x.service.receipt(LOGIN, {"visitId": ref})
    assert broker["brokerEntitlementPaise"] == 950 and broker["commissionPaise"] == 50
    assert broker["settlementStatus"] == "processed"
    assert x.provider.sent[0]["amount"] == 950
    x.provider.sent[0].update(settlement_status="settled", recipient_settlement_id="setl_Example")
    x.clock[0] += 300001
    assert await reconcile(x.service, ref) == "settled"
    assert (await x.service.receipt(LOGIN, {"visitId": ref}))["settlementStatus"] == "settled"
    assert len(x.provider.sent) == 1
