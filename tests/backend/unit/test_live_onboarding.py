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


@pytest.mark.parametrize("change", [{"approvalStatus": "rejected"}, {"paused": True}, {"roles": ["owner"]}])
async def test_blocked_broker_or_other_sign_in(applicant, change):
    email = {**LOGIN, "token": {**LOGIN["token"], "firebase": {"sign_in_provider": "custom"}}}
    with pytest.raises((FinanceError, VisitPaymentError)):
        await applicant.service.onboard(email, FORM)
    applicant.store.rows["users/broker"].update(change)
    with pytest.raises(FinanceError):
        await applicant.service.onboard(LOGIN, FORM)
    assert not applicant.calls


@pytest.mark.parametrize("status", ["pending", None])
async def test_first_bank_needs_no_review_or_second_code(applicant, status):
    """The phone code from sign-up is enough, however long ago it was."""
    applicant.store.rows["users/broker"]["approvalStatus"] = status
    old = {**LOGIN, "token": {**LOGIN["token"], "auth_time": LOGIN["token"]["auth_time"] - 90 * 86400}}
    applicant.bank = "verified"
    assert (await applicant.service.onboard(old, FORM))["state"] == "verified"
    # Moving the payouts to another account still asks for a recent code.
    with pytest.raises(FinanceError, match="verify your phone again"):
        await applicant.service.change_bank(old, {**FORM, "number": "98765432109", "confirmNumber": "98765432109"})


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


@pytest.mark.parametrize("change", ["none", "suspended", "owner", "paused", "bank", "role"])
async def test_saved_status_only_reuses_an_active_binding(applicant, change):
    x = applicant
    x.bank = "verified"
    first = await x.service.onboard(LOGIN, FORM)
    assert first["state"] == "verified"
    rows = x.store.rows

    async def unexpected(*args):
        pytest.fail("Navigation must not request verification again")

    x.provider.account = x.provider.product = unexpected
    if change == "suspended":
        rows["tkLiveBeneficiaries/broker"]["verificationSuspended"] = True
    elif change == "owner":
        rows["tkLiveRouteOwners/acc_Example"]["uid"] = "other"
    elif change == "paused":
        rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    elif change == "bank":
        rows["tkLiveBeneficiaries/broker"]["settlementAccountId"] = "sa_Other"
    elif change == "role":
        rows["users/broker"]["roles"] = []
    saved = await x.service.bank_status(LOGIN, {"preferSaved": True})
    if change == "none":
        assert saved == first
    else:
        assert saved["state"] in ("review", "paused", "profile")


async def test_saved_pending_still_checks_and_manual_refresh_can_revoke(applicant):
    x = applicant
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {"preferSaved": True}))["state"] == "verified"
    x.phone = "9000000000"
    assert (await x.service.bank_status(LOGIN, {"preferSaved": False}))["state"] == "review"
    assert (await x.service.bank_status(LOGIN, {"preferSaved": True}))["state"] == "review"


@pytest.fixture
def observed(penny, monkeypatch):
    """Production adapter with synthetic managed-account responses only."""
    import asyncio
    from backend.infrastructure.payments.visit_live_provider import LiveVisitProvider
    x = penny
    sleep = asyncio.sleep

    async def no_backoff(_):
        await sleep(0)

    monkeypatch.setattr(asyncio, "sleep", no_backoff)
    x.provider.penny_from = None
    x.provider.penny_registration = "f" * 64  # a different broker's pilot stays active
    x.store.rows["users/broker"]["phone"] = x.phone
    x.details.update(status="verification_pending", can_submit=True)
    x.lookup = []
    x.managed = True
    x.provider.bank_observation = LiveVisitProvider.bank_observation.__get__(x.provider)

    async def read(path):
        assert path == "beta/accounts/acc_Example"
        x.lookup.append(path)
        return {"id": "acc_Example", "entity": "account", "managed": x.managed, "live": True,
                "activation_details": x.details, "tnc_accepted": x.accepted,
                "fund_transfer": {"destination": x.penny_id}}

    x.provider.request = read
    monkeypatch.setattr("backend.infrastructure.payments.visit_live_provider.time.time", lambda: x.clock[0] / 1000)
    return x


@pytest.mark.parametrize("variant", [
    "bound_id", "full_account", "masked_only", "different_id", "same_suffix", "wrong_phone",
    "wrong_ifsc", "other_ref", "inactive", "failed", "unknown_id", "mixed", "missing_hint", "truncated",
])
async def test_composite_pending_before_destination_exists(observed, variant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = observed
    create, read = x.provider.create_linked, x.provider.request
    exact = variant in ("full_account", "same_suffix", "missing_hint")

    async def initial(*args):
        result = await create(*args)
        bank = {"account_number": FORM["number"] if exact else "XXXXXXXX99",
                "code_type": "ifsc", "code": FORM["ifsc"], "currency": "INR"}
        entry = {"method": "bank_account", "active": True, "verification_status": "pending",
                 "bank_account": bank}
        if not exact and variant != "masked_only":
            entry["id"] = x.penny_id
        if variant == "other_ref":
            result["reference_id"] = "tk" + "d" * 18
        if variant == "wrong_phone":
            result["phone"] = "+919000000001"
        if variant == "wrong_ifsc":
            bank["code"] = "ABCD0000000"
        if variant == "inactive":
            entry["active"] = False
        if variant == "truncated":
            bank["account_number"] = "000099"
        if variant == "failed":
            entry["verification_status"] = "failed"
        if variant == "unknown_id":
            entry["id"] = "other_Bank"
        result["product_config"]["active_configuration"] = {
            "settlement_accounts": [entry, entry] if variant == "mixed" else [entry]}
        return result

    async def first_read(path):
        return {**await read(path), "fund_transfer": {}}

    x.provider.create_linked, x.provider.request = initial, first_read
    assert (await x.service.onboard(LOGIN, FORM))["state"] in ("pending", "review")
    assert not notices(x) and DEST not in x.store.rows
    assert FORM["number"] not in str(x.store.rows) and FORM["ifsc"] not in str(x.store.rows)
    if variant != "missing_hint":
        x.store.rows["tkLiveRouteHints/acc_Example"] = {
            "mode": "live", "productId": "acc_prd_Example", "state": "matched"}
    if variant == "different_id":
        x.penny_id = "ba_Changed"
    if exact:
        x.settlement["account_number"] = "111111111199" if variant == "same_suffix" else FORM["number"]
    x.provider.request = read
    x.details.update(status="activated", activated_at=NOW // 1000 + 25)
    x.clock[0] += 300000
    await refresh_pending(x.service, "broker")
    assert len(x.calls) == 1
    if variant in ("bound_id", "full_account"):
        assert x.store.rows[DEST]["legacyBankId"] == x.penny_id
        assert len(notices(x)) == 3
    else:
        assert DEST not in x.store.rows and not notices(x)


@pytest.mark.parametrize("variant", ["delayed", "partial_bank", "under_review", "failed", "never_ready"])
async def test_capture_transient_pending_before_product_activation(observed, variant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = observed
    create, product, request = x.provider.create_linked, x.provider.product, x.provider.request
    phase = ["creating"]

    async def composite(*args):
        result = await create(*args)
        if variant == "partial_bank":
            result["product_config"]["active_configuration"] = {"settlement_accounts": [
                {"method": "bank_account", "bank_account": {"account_number": "XXXXXXXX99"}}]}
        return result

    async def provisioning(*args):
        result = await product(*args)
        if phase[0] != "active":
            result["activation_status"] = "under_review"
        return result

    async def observation(path):
        result = await request(path)
        if variant == "failed":
            return {**result, "activation_details": {"status": "verification_failed"}}
        if variant == "never_ready" or (phase[0] == "creating"
                and (variant == "under_review" or len(x.lookup) < 4)):
            return {**result, "fund_transfer": {}}
        return result

    x.provider.create_linked, x.provider.product, x.provider.request = composite, provisioning, observation
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert not notices(x) and DEST not in x.store.rows
    if variant == "under_review":
        assert len(x.lookup) == 7
        phase[0] = "checking"
        x.clock[0] += 300000
        await refresh_pending(x.service, "broker")
    if variant in ("failed", "never_ready"):
        assert len(x.lookup) == (1 if variant == "failed" else 7)
        assert not x.store.rows["tkLiveOnboarding/broker"].get("pendingBankId")
        return
    assert x.store.rows["tkLiveOnboarding/broker"]["pendingBankId"] == x.penny_id
    phase[0] = "active"
    x.details["status"] = "activated"
    x.clock[0] += 600000
    await refresh_pending(x.service, "broker")
    assert x.store.rows[DEST]["legacyBankId"] == x.penny_id and len(x.calls) == 1
    assert {n["channel"] for n in notices(x).values()} == {"push", "email", "sms"}


@pytest.mark.parametrize("variant", ["blank", "absent", "null"])
async def test_observed_pending_through_worker_checkout_and_payout(observed, variant):
    import asyncio
    from backend.domain.payments.live_onboarding import refresh_pending
    x = observed
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert DEST not in x.store.rows
    x.details["status"] = "activated"
    if variant == "blank":
        x.details["bank_details_verification_error"] = ""
    if variant == "absent":
        x.details.pop("bank_details_verification_error")
    x.clock[0] += 300000
    await asyncio.gather(*(refresh_pending(x.service, "broker") for _ in range(2)))
    assert (await x.service.bank_status(LOGIN, {"preferSaved": True}))["state"] == "verified"
    assert x.store.rows[DEST]["legacyBankId"] == x.penny_id
    assert len(x.calls) == 1 and len(x.lookup) == 4
    assert all(value not in str(x.store.rows["tkLiveOnboarding/broker"]) for value in
               (FORM["number"], FORM["ifsc"], x.phone))
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    assert await payout(x.service, ref) == "processed"
    assert await payout(x.service, ref) == "processed"
    assert len(x.provider.sent) == 1


@pytest.mark.parametrize("variant", ["instant", "phone", "pending", "failed", "bank", "error",
                                     "requirements", "terms", "future", "ifsc", "unmanaged", "hold",
                                     "active_bank_changed", "approval", "account", "mixed", "blank_id"])
async def test_worker_rejects_unsafe_or_incomplete_bank_results(observed, variant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = observed
    if variant == "instant":
        x.details.update(status="activated", activated_at=NOW // 1000)
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    x.clock[0] += 901000
    x.details["status"] = "activated"
    if variant == "phone":
        x.store.rows["users/broker"]["phone"] = "+919000000001"
    elif variant == "pending":
        x.details["status"] = "verification_pending"
    elif variant == "failed":
        x.details["status"] = "verification_failed"
    elif variant == "bank":
        x.penny_id = "ba_Other"
    elif variant == "error":
        x.details["bank_details_verification_error"] = "failed"
    elif variant == "requirements":
        x.details["fields_pending"] = ["pending"]
    elif variant == "terms":
        x.accepted = False
    elif variant == "future":
        x.details["activated_at"] += 99999
    elif variant == "ifsc":
        x.settlement["ifsc_code"] = "AAAA0000000"
    elif variant == "unmanaged":
        x.managed = False
    elif variant == "hold":
        x.store.rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    elif variant == "active_bank_changed":
        x.settlement["account_number"] = "XXXXXXXX23"
    elif variant == "approval":
        x.store.rows["users/broker"]["approvalStatus"] = "rejected"
    elif variant == "account":
        x.phone = "+919000000001"
    elif variant == "mixed":
        x.include_modern = True
    elif variant == "blank_id":
        x.penny_id = ""
    await refresh_pending(x.service, "broker")
    assert DEST not in x.store.rows and len(x.calls) == 1


async def test_worker_jitter_does_not_skip_next_tick(applicant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = applicant
    x.store.rows["users/broker"]["phone"] = x.phone
    await x.service.onboard(LOGIN, FORM)
    x.clock[0] = NOW + 304000
    await refresh_pending(x.service, "broker")
    assert x.store.rows["tkLiveOnboarding/broker"]["nextBankCheckMs"] == NOW + 600000
    x.bank = "verified"
    x.clock[0] = NOW + 602000
    await refresh_pending(x.service, "broker")
    assert x.store.rows[DEST]["ownershipVerified"] and len(notices(x)) == 3


async def test_worker_modern_verified_without_manual_refresh(applicant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = applicant
    x.store.rows["users/broker"]["phone"] = x.phone
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    x.bank = "verified"
    x.clock[0] += 300000
    await refresh_pending(x.service, "broker")
    assert x.store.rows[DEST]["settlementAccountId"] == "sa_Example"
    assert x.store.rows["tkLiveOnboarding/broker"]["nextBankCheckMs"] > x.clock[0] + 86400000


async def test_changed_observed_destination_prevents_transfer(observed):
    x = observed
    await x.service.onboard(LOGIN, FORM)
    x.details["status"] = "activated"
    x.clock[0] += 60000
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    x.penny_id = "ba_Different"
    with pytest.raises(FinanceError):
        await payout(x.service, ref)
    assert not x.provider.sent


def notices(x):
    return {key.split("/")[-1]: row for key, row in x.store.rows.items()
            if key.startswith("tkLiveBankNotices/")}


@pytest.mark.parametrize("mismatch", ["phone", "ref", "test", "account"])
async def test_signed_hint_cannot_redirect_a_lost_registration(observed, mismatch, monkeypatch):
    import asyncio
    x = observed
    x.lost = True
    read = x.provider.account

    async def wrong(candidate):
        account = await read(candidate)
        key, value = {"phone": ("phone", "9000000000"), "ref": ("reference_id", "tk" + "d" * 18),
                      "test": ("mode", "test"), "account": ("id", "acc_Other")}[mismatch]
        return {**account, key: value}

    async def hints(start, end):
        return ["acc_Example"]

    async def skip(delay):
        return None

    monkeypatch.setattr(asyncio, "sleep", skip)
    x.store.recent_route_hints = hints
    x.provider.account = wrong
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert "candidateAccountId" not in x.store.rows["tkLiveOnboarding/broker"]
    assert not notices(x) and DEST not in x.store.rows and not x.lookup and len(x.calls) == 1


@pytest.mark.parametrize("response", ["lost", "partial", "empty_list"])
async def test_early_discovery_catches_short_verification_window(observed, response):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = observed
    original = x.provider.create_linked
    x.details.update(can_submit=False, fields_pending=["verification"])
    x.store.rows["tkLiveRouteHints/acc_Example"] = {
        "mode": "live", "productId": "acc_prd_Example", "dueAtMs": NOW}

    async def create(*args):
        result = await original(*args)
        if response == "lost":
            raise VisitPaymentError("unavailable", "unknown")
        if response == "partial":
            return {}
        result["product_config"]["active_configuration"] = {"settlement_accounts": []}
        return result

    async def hints(start, end):
        assert start == NOW and end >= start
        return ["acc_Example"]

    x.store.recent_route_hints = hints
    x.provider.create_linked = create
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert x.store.rows["tkLiveOnboarding/broker"]["pendingBankId"] == x.penny_id
    assert not notices(x)
    x.details.update(status="activated", can_submit=True, fields_pending=[])
    x.clock[0] += 300000
    await refresh_pending(x.service, "broker")
    assert x.store.rows[DEST]["ownershipVerified"] and len(x.calls) == 1
    assert len(notices(x)) == 3


@pytest.mark.parametrize("variant", ["reviewed", "mandatory", "no_proof", "other", "old", "late",
                                     "missing_hint", "wrong_product", "changed", "future", "failed",
                                     "wrong_phone", "pending_fields", "same_second", "retry"])
async def test_fast_activation_requires_independent_proof_and_sends_once(observed, variant):
    import asyncio
    from backend.domain.notifications.bank_alerts import BankAlerts
    from backend.domain.payments.finance.live_review import registration_key
    from backend.domain.payments.live_onboarding import refresh_pending
    from backend.domain.payments.route_events import request_reference
    x = observed
    x.details.update(status="activated", activated_at=NOW // 1000 + 15, bank_details_verification_error="")
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    row = x.store.rows["tkLiveOnboarding/broker"]
    assert not row.get("pendingBankId")
    if variant != "missing_hint":
        x.store.rows["tkLiveRouteHints/acc_Example"] = {
            "mode": "live", "productId": "acc_prd_Other" if variant == "wrong_product" else "acc_prd_Example",
            "state": "matched"}
    if variant in ("mandatory", "old"):
        x.provider.mandatory_from = NOW // 1000 + int(variant == "old")
    elif variant != "no_proof":
        x.provider.reviewed_credit = registration_key(
            "other" if variant == "other" else "broker", "acc_Example", "acc_prd_Example",
            request_reference(row["operation"]), NOW // 1000)
    if variant == "late":
        x.details["activated_at"] = NOW // 1000 + 61
    if variant == "future":
        x.details["activated_at"] = NOW // 1000 + 3600
    if variant == "same_second":
        x.details["activated_at"] = NOW // 1000
    if variant == "changed":
        x.settlement["account_number"] = "XXXXXXXX12"
    if variant == "failed":
        x.details["status"] = "verification_failed"
    if variant == "wrong_phone":
        x.phone = "+919000000002"
    if variant == "pending_fields":
        x.details["fields_pending"] = ["identity"]
    if variant == "retry":
        row["retry"] = True
    x.clock[0] += 1000000
    await asyncio.gather(*(refresh_pending(x.service, "broker") for _ in range(2)))
    if variant not in ("mandatory", "reviewed"):
        assert not notices(x) and DEST not in x.store.rows
        if variant == "no_proof":
            assert x.store.rows["tkLiveOnboarding/broker"]["nextBankCheckMs"] < 10**15
        return
    assert x.store.rows[DEST]["ownershipVerified"] and len(x.calls) == 1
    assert len(notices(x)) == 3
    sent = []

    async def devices(uid):
        return ["device"]

    async def contacts(uid, profile, channel):
        return "synthetic"

    async def deliver(channel, contact, event):
        sent.append((channel, event))
        return "accepted"

    async def push(device, uid, event):
        assert uid == "broker" and device == "device"
        return await deliver("push", device, event)

    x.store.devices = devices
    alerts = BankAlerts(x.store, contacts, deliver, lambda: x.clock[0],
                        channels={"email", "push"}, push=push)
    await asyncio.gather(*(alerts.process(k) for k in list(notices(x)) * 2))
    assert sorted(c for c, _ in sent) == ["email", "push"]
    assert {event for _, event in sent} == {x.store.rows[DEST]["bankNotice"]}
    x.provider.reviewed_credit = x.provider.mandatory_from = None
    ref = await capture(x)
    await x.service.complete(LOGIN, {"visitId": ref, "code": "4821"})
    x.penny_id = "ba_Different"
    with pytest.raises(FinanceError):
        await payout(x.service, ref)
    assert not x.provider.sent


async def test_verified_notice_only_once_and_replacement_restarts_worker(editable):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = editable
    x.store.rows["users/broker"]["phone"] = x.phone
    view = {"preferSaved": True, "includeNotice": True, "savedOnly": True}
    await x.service.onboard(LOGIN, FORM)
    first = await x.service.bank_status(LOGIN, view)
    assert first["bankVerifiedAtMs"] == x.clock[0]
    assert {row["channel"] for row in notices(x).values()} == {"sms", "email", "push"}
    assert len(notices(x)) == 3
    await x.service.bank_status(LOGIN, {})
    assert len(notices(x)) == 3
    await x.service.change_bank(LOGIN, CHANGE)
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, view))["state"] == "pending"
    assert len(notices(x)) == 3
    x.clock[0] += 300000
    await refresh_pending(x.service, "broker")
    assert x.store.rows[DEST]["approved"] is True
    assert x.store.rows["tkLiveOnboarding/broker"]["nextBankCheckMs"] == 10**15
    assert len(notices(x)) == 6
    assert (await x.service.bank_status(LOGIN, view))["bankVerifiedAtMs"] == x.clock[0]
    assert all(secret not in str(notices(x)) for secret in (x.phone, FORM["email"], CHANGE["number"]))
    assert len({row["event"] for row in notices(x).values()}) == 2


async def test_parallel_delivery_keeps_one_sms_and_reuses_email_key(editable):
    import asyncio
    from backend.domain.notifications.bank_alerts import BankAlerts
    x = editable
    await x.service.onboard(LOGIN, FORM)
    sent = []

    async def contacts(uid, profile, channel):
        return "recipient"

    async def deliver(channel, address, event):
        sent.append((channel, event))
        if channel == "sms" or len(sent) <= 2:
            raise TimeoutError()
        return "accepted"

    worker = BankAlerts(x.store, contacts, deliver, lambda: x.clock[0])
    keys = list(notices(x))
    await asyncio.gather(*(worker.process(key) for key in keys * 2))
    assert len(sent) == 2
    assert {row["state"] for row in notices(x).values()} == {"uncertain", "retry", "disabled"}
    x.clock[0] += 300000
    for key in keys:
        await worker.process(key)
    assert [c for c, _ in sent].count("sms") == 1
    assert len(sent) == 3 and len({e for _, e in sent}) == 1
    assert {row["state"] for row in notices(x).values()} == {"uncertain", "accepted", "disabled"}


@pytest.mark.parametrize("reason", ["changed", "disabled", "missing", "paused", "expired"])
async def test_bank_notification_skips_stale_or_unverified_recipient(editable, reason):
    from backend.domain.notifications.bank_alerts import BankAlerts
    x = editable
    await x.service.onboard(LOGIN, FORM)
    if reason == "changed":
        await x.service.change_bank(LOGIN, CHANGE)
    if reason == "disabled":
        x.store.rows[DEST]["verificationSuspended"] = True
    if reason == "paused":
        x.store.rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    if reason == "expired":
        x.clock[0] += 86400000

    async def contacts(*args):
        assert reason == "missing"
        return None

    async def forbidden(*args):
        pytest.fail("No stale bank alert may be sent")

    worker = BankAlerts(x.store, contacts, forbidden, lambda: x.clock[0])
    for key in notices(x):
        await worker.process(key)
    assert all(row["state"] in ("no_verified_contact", "superseded", "expired", "disabled") for row in notices(x).values())


async def test_bank_replaced_during_contact_lookup_suppresses_alert(editable):
    from backend.domain.notifications.bank_alerts import BankAlerts
    x = editable
    await x.service.onboard(LOGIN, FORM)

    async def contacts(*args):
        await x.service.change_bank(LOGIN, CHANGE)
        return "synthetic"

    async def forbidden(*args):
        pytest.fail("Payout bank was changed before delivery")

    worker = BankAlerts(x.store, contacts, forbidden, lambda: x.clock[0])
    key = next(iter(notices(x)))
    await worker.process(key)
    assert notices(x)[key]["state"] == "superseded"


async def test_email_only_does_not_look_up_phone_or_retry_sms(editable):
    from backend.domain.notifications.bank_alerts import BankAlerts
    x = editable
    await x.service.onboard(LOGIN, FORM)
    looked_up = []

    async def contacts(uid, profile, channel):
        looked_up.append(channel)
        return "synthetic"

    async def deliver(channel, contact, event):
        return "accepted"

    worker = BankAlerts(x.store, contacts, deliver, lambda: x.clock[0], channels={"email"})
    for key in notices(x):
        await worker.process(key)
    assert looked_up == ["email"]
    assert {row["state"] for row in notices(x).values()} == {"disabled", "accepted"}
