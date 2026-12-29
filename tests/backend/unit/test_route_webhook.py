"""Offline Route recovery tests. No real credentials or payment requests."""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from google.api_core.exceptions import AlreadyExists

from backend.api import route_webhook
from backend.api.transport import HttpResponse
from backend.domain.payments.finance.model import FinanceError
from backend.domain.payments.route_events import EVENTS, INBOX, receive, recover
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.infrastructure.repositories import live_visit_records
from test_live_onboarding import applicant, LOGIN, FORM, DEST
from test_live_visits import live, NOW

SECRET = "s" * 40
PATH = "tkLiveOnboarding/broker"
HINT = INBOX + "acc_Example"


class Inbox:
    def __init__(self, store):
        self.store = store

    async def create_hint(self, path, data):
        if path in self.store.rows:
            return False
        self.store.rows[path] = data
        return True


def event(status="activated", account="acc_Example", product="acc_prd_Example", **changes):
    body = {"entity": "event", "account_id": account, "event": "product.route." + status,
            "payload": {"merchant_product": {"entity": {"merchant_id": account, "id": product,
                        "activation_status": status}, "data": {"private": "never persist this"}}}, **changes}
    raw = json.dumps(body).encode()
    return dict(raw=raw, event_id="evt_1", secret=SECRET, now=lambda: NOW,
                signature=hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest())


@pytest.mark.parametrize("name", EVENTS)
async def test_early_late_duplicate_and_reordered_events_cannot_verify(applicant, name):
    x = applicant
    inbox = Inbox(x.store)
    assert await receive(inbox, **event(EVENTS[name])) == "received"
    before = dict(x.store.rows[HINT])
    assert "private" not in str(before)
    assert await receive(inbox, **event("needs_clarification")) == "duplicate"
    assert await receive(inbox, **{**event(), "event_id": "other"}) == "duplicate"
    assert x.store.rows[HINT] == before
    original = x.provider.create_linked

    async def partial(*args):
        result = await original(*args)
        result.pop("product_config")
        return result
    x.provider.create_linked = partial
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "pending"
    assert x.store.rows[PATH]["target"]["productId"] == "acc_prd_Example"
    assert DEST not in x.store.rows
    await recover(x.service, "acc_Example")
    assert DEST not in x.store.rows and x.store.rows[HINT]["state"] == "already_bound"
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert len(x.calls) == 1


@pytest.mark.parametrize("kwargs", [
    {"mode": "test"}, {"account_id": "acc_other"}, {"account": "../bad"},
    {"product": "acc_Wrong"}, {"payload": {}}, {"entity": "invalid"}])
async def test_invalid_event_cannot_write(applicant, kwargs):
    with pytest.raises(FinanceError):
        await receive(Inbox(applicant.store), **event(**kwargs))
    assert HINT not in applicant.store.rows


async def test_lost_registration_recovered_by_reference_only_after_fresh_check(applicant):
    x = applicant
    x.lost = True
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    await receive(Inbox(x.store), **event())
    await recover(x.service, "acc_Example")
    assert x.store.rows[PATH]["candidateProductId"] == "acc_prd_Example"
    assert DEST not in x.store.rows
    x.bank = "verified"
    phone = x.phone
    x.phone = "9000000000"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    x.phone = phone
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert len(x.calls) == 1


async def test_unrelated_reference_is_ignored_and_api_outage_retries(applicant):
    x = applicant
    await receive(Inbox(x.store), **event())
    async def down(key):
        raise VisitPaymentError("unavailable", "Offline")
    x.provider.account = down
    await recover(x.service, "acc_Example")
    assert x.store.rows[HINT]["state"] == "retry"
    x.clock[0] = x.store.rows[HINT]["dueAtMs"]
    async def unrelated(key):
        return {"id": key, "type": "route", "reference_id": "tk" + "a" * 18}
    x.provider.account = unrelated
    await recover(x.service, "acc_Example")
    assert x.store.rows[HINT]["state"] == "unmatched"
    assert not x.calls and PATH not in x.store.rows and DEST not in x.store.rows


async def test_changed_settlement_after_interruption_cannot_be_linked(applicant):
    x = applicant
    account, product = x.provider.account, x.provider.product
    async def down(key):
        raise VisitPaymentError("unavailable", "Offline")
    x.provider.account = down
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    assert x.store.rows[PATH]["candidateSettlementAccountId"] == "sa_Example"
    x.provider.account = account
    async def changed(*args):
        data = await product(*args)
        data["active_configuration"]["settlement_accounts"][0]["id"] = "sa_Other"
        return data
    x.bank = "verified"
    x.provider.product = changed
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    assert DEST not in x.store.rows


async def test_http_isolation_and_retry(monkeypatch):
    data = event()
    env = {"GCLOUD_PROJECT": "trustkeyper", "K_SERVICE": "tkroutewebhook",
           "TK_ROUTE_WEBHOOK_SECRET": SECRET}
    assert route_webhook.endpoints({"GCLOUD_PROJECT": "trustkeyper-app-staging"}) == {}
    assert list(route_webhook.endpoints(env)) == ["tkRouteWebhook"]
    monkeypatch.setattr(route_webhook.os, "environ", env)
    monkeypatch.setattr(route_webhook, "initializeApp", lambda: SimpleNamespace(project_id="trustkeyper"))
    headers = {"x-razorpay-event-id": data["event_id"], "x-razorpay-signature": data["signature"]}
    request = {"method": "POST", "get": headers.get, "rawBody": data["raw"]}
    response = HttpResponse()
    called = []
    async def create(row, **options):
        called.append(row)
        if len(called) == 2:
            raise AlreadyExists("duplicate")
        if len(called) == 3:
            raise RuntimeError("private")
    db = SimpleNamespace(doc=lambda path: SimpleNamespace(raw=SimpleNamespace(create=create)))
    monkeypatch.setattr(live_visit_records, "getFirestore", lambda: db)
    await route_webhook.webhook({**request, "rawBody": b"changed"}, response)
    assert response.status_code == 400 and not called
    for code in (200, 200, 503):
        await route_webhook.webhook(request, response)
        assert response.status_code == code and "private" not in response.body


@pytest.mark.parametrize("activation,state", [("rejected", "rejected"),
                                             ("needs_clarification", "review"),
                                             ("under_review", "pending")])
async def test_only_a_fresh_product_check_can_change_bank_state(applicant, activation, state):
    x = applicant
    x.bank = "verified"
    assert (await x.service.onboard(LOGIN, FORM))["state"] == "verified"
    original = x.provider.product

    async def flagged(*args):
        data = await original(*args)
        data["activation_status"] = activation
        return data

    x.provider.product = flagged
    await receive(Inbox(x.store), **event("activated"))
    result = await x.service.bank_status(LOGIN, {})
    assert result["state"] == state
    assert x.store.rows[DEST]["verificationSuspended"] is True
    with pytest.raises(FinanceError):
        await x.service.broker_tools("broker")


async def test_late_event_links_existing_registration_without_reposting(applicant):
    x = applicant
    create = x.provider.create_linked

    async def incomplete(*args):
        result = await create(*args)
        result.pop("product_config")
        return result

    x.provider.create_linked = incomplete
    await x.service.onboard(LOGIN, FORM)
    x.clock[0] += 910000
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "review"
    await receive(Inbox(x.store), **event())
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "pending"
    assert DEST not in x.store.rows
    x.bank = "verified"
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "verified"
    assert len(x.calls) == 1


async def test_worker_and_status_racing_for_same_reference(applicant):
    x = applicant
    create, product = x.provider.create_linked, x.provider.product

    async def incomplete(*args):
        result = await create(*args)
        result.pop("product_config")
        return result

    x.provider.create_linked = incomplete
    await x.service.onboard(LOGIN, FORM)
    await receive(Inbox(x.store), **event())

    async def interleave(*args):
        await recover(x.service, "acc_Example")
        return await product(*args)

    x.provider.product = interleave
    assert (await x.service.bank_status(LOGIN, {}))["state"] == "pending"
    assert len(x.calls) == 1 and DEST not in x.store.rows


async def test_late_webhook_wakes_parked_check_without_client(applicant):
    from backend.domain.payments.live_onboarding import refresh_pending
    x = applicant
    x.lost = True
    with pytest.raises(VisitPaymentError):
        await x.service.onboard(LOGIN, FORM)
    x.store.rows[PATH]["nextBankCheckMs"] = 10**15
    x.store.rows["users/broker"]["phone"] = x.phone
    await receive(Inbox(x.store), **event())
    await recover(x.service, "acc_Example")
    assert x.store.rows[PATH]["nextBankCheckMs"] == x.clock[0]
    x.bank = "verified"
    await refresh_pending(x.service, "broker")
    assert len(x.calls) == 1 and x.store.rows[DEST]["ownershipVerified"]
    assert x.store.rows[PATH]["nextBankCheckMs"] == 10**15
