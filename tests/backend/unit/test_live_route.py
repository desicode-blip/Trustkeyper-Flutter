"""Offline only. The reader always uses our fake transport in successful cases."""
import hashlib
from io import StringIO
import sys
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

import pytest

from backend.domain.payments.finance.live_review import review
from backend.domain.payments.finance.model import FinanceError
from backend.infrastructure.payments.live_route_reader import LiveRouteReader

KEY = "rzp_" + "live_" + "OfflineSample"
PIN = hashlib.sha256(KEY.encode()).hexdigest()
CLI = Path(__file__).resolve().parents[3] / "scripts/review-live-route.py"


def collection(rows):
    return {"entity": "collection", "count": len(rows), "items": rows}


@pytest.fixture
def case():
    destination = []
    paths = {}
    plans, rows = [], []
    for role, amount in (("broker", 1000), ("owner", 8000)):
        account, product, bank = "acc_" + role, "acc_prd_" + role, "sa_" + role
        destination.append({"role": role, "uid": "private_" + role, "accountId": account,
                            "productId": product, "settlementAccountId": bank})
        path = "v2/accounts/" + account
        paths[path] = {"id": account, "status": "created", "type": "route", "email": "private@example.invalid"}
        paths[path + "/products/" + product] = {
            "account_id": account, "id": product, "activation_status": "activated", "product_name": "route",
            "active_configuration": {"settlement_accounts": [
                {"id": bank, "active": True, "method": "bank_account", "verification_status": "verified",
                 "bank_account": {"currency": "INR", "account_number": "private"}}]}}
        plans.append({"accountId": account, "operationId": role, "amountPaise": amount})
        rows.append({"entity": "transfer", "id": "trf_" + role, "source": "pay_sample",
                     "amount": amount, "recipient": account, "currency": "INR", "amount_reversed": 0,
                     "fees": amount // 100, "tax": amount // 500, "status": "processed", "on_hold": False,
                     "notes": {"tk2_finance_transfer": role}, "settlement_status": "settled",
                     "recipient_settlement_id": "setl_" + role})
        paths["v1/transfers?recipient_settlement_id=setl_" + role +
              "&expand%5B%5D=recipient_settlement&count=100&skip=0"] = collection([
                  {**rows[-1], "recipient_settlement": {"id": "setl_" + role, "entity": "settlement",
                                                        "status": "processed"}}])
    request = {"project": "trustkeyper", "mode": "live", "recipients": destination,
               "contract": {"id": "private", "revision": 1, "brokerUid": "private_broker",
                            "ownerUids": ["private_owner"]},
               "receipt": {"orderId": "order_sample", "invoiceId": "private", "paymentId": "pay_sample",
                           "amountPaise": 10000, "transfers": plans}}
    order = paths["v1/orders/order_sample"] = {
        "entity": "order", "id": "order_sample", "currency": "INR", "amount": 10000, "status": "paid",
        "receipt": "fi_private", "notes": {"tk2_finance_invoice": "private"}}
    payment = paths["v1/payments/pay_sample"] = {
        "entity": "payment", "id": "pay_sample", "order_id": "order_sample", "currency": "INR",
        "amount": 10000, "amount_refunded": 0, "captured": True, "status": "captured", "fee": 236, "tax": 36}
    paths["v1/payments/pay_sample/transfers?count=100"] = collection(rows)
    calls = []

    async def fetch(url, options):
        calls.append((url, options["method"], "body" in options))
        value = paths[url.removeprefix("https://api.razorpay.com/")]
        return {"ok": True, "status": 200, "json": lambda: value}

    provider = LiveRouteReader(KEY, "x" * 24, PIN, fetcher=fetch)
    product = paths["v2/accounts/acc_owner/products/acc_prd_owner"]
    return SimpleNamespace(reader=provider, data=request, paths=paths, calls=calls, rows=rows,
                           payment=payment, order=order, account=paths["v2/accounts/acc_owner"],
                           product=product, banks=product["active_configuration"]["settlement_accounts"])


async def test_single_recipient_lookup_before_contract_can_never_reconcile(case):
    del case.data["contract"]
    case.data["recipients"].pop()
    with pytest.raises(FinanceError):
        await review(case.reader, case.data)
    assert not case.calls
    del case.data["receipt"]
    result = await review(case.reader, case.data)
    assert result["scope"] == "single_recipient" and not result["payoutAuthorized"]
    assert len(case.calls) == 2
    case.data["recipients"][0]["uid"] = "tk_finance_synthetic_broker"
    with pytest.raises(FinanceError):
        await review(case.reader, case.data)
    assert len(case.calls) == 2


async def test_live_reader_is_get_only_redacted_and_counts_tax_once(case):
    case.rows.reverse()
    result = await review(case.reader, case.data)
    assert len(case.calls) == 9
    assert all(url.startswith("https://api.razorpay.com/") and method == "GET" and not body
               for url, method, body in case.calls)
    assert not result["payoutAuthorized"] and not result["recipientOwnershipAssessed"]
    assert all(item["state"] == "verified_provider_destination" for item in result["destinations"])
    receipt = result["receipt"]
    assert receipt["transferStates"] == ["provider_settled"] * 2
    assert not receipt["bankCreditConfirmed"]
    assert receipt["processedTransferPaise"] == 9000
    assert receipt["providerCostsPaise"] == 326
    assert receipt["routeTaxIncludedPaise"] == 18
    assert receipt["gatewayTaxIncludedPaise"] == 36
    assert [t["feePaise"] for t in receipt["transferCosts"]] == [10, 80]
    assert all(word not in json.dumps(result) for word in ("private", "acc_", "pay_", "sa_", "trf_", KEY))


@pytest.mark.parametrize("change", ["uid", "account", "revision", "mode", "path", "amount", "plan", "extra"])
async def test_invalid_input_stops_before_network(case, change):
    data, rows = case.data, case.data["recipients"]
    if change == "uid":
        rows[0]["uid"] = "other"
    elif change == "account":
        rows[1]["accountId"] = rows[0]["accountId"]
    elif change == "revision":
        data["contract"]["revision"] = True
    elif change == "mode":
        data["mode"] = "test"
    elif change == "path":
        rows[1]["accountId"] = "acc_../query"
    elif change == "amount":
        data["receipt"]["amountPaise"] = 100
    elif change == "plan":
        data["receipt"]["transfers"][1]["operationId"] = "broker"
    else:
        rows[0]["bankDetails"] = "private"
    with pytest.raises(FinanceError):
        await review(case.reader, data)
    assert not case.calls


@pytest.mark.parametrize("change,state", [
    ("pending", "bank_review"), ("replaced", "bank_changed"), ("legacy", "bank_verification_unavailable"),
    ("two", "ambiguous_destination"), ("missing", "product_reference_required"),
    ("synthetic", "excluded_test_account"), ("test", "excluded_test_account"),
    ("changed", "product_changed"), ("unapproved", "bank_reference_required")])
async def test_never_upgrade_partial_or_synthetic_evidence(case, change, state):
    del case.data["receipt"]
    row = case.data["recipients"][1]
    if change == "pending":
        case.banks[0]["verification_status"] = "pending"
    elif change == "replaced":
        case.banks[0]["id"] = "sa_new"
    elif change == "legacy":
        case.product["active_configuration"] = {"settlements": {}}
    elif change == "two":
        case.banks.append(case.banks[0].copy())
    elif change == "missing":
        del row["productId"]
    elif change == "synthetic":
        case.account["notes"] = {"tk2_finance_synthetic": "true"}
    elif change == "test":
        case.account["reference_id"] = "tk2test_sample"
    elif change == "changed":
        case.account["product_config"] = {"id": "acc_prd_other"}
    else:
        del row["settlementAccountId"]
    result = await review(case.reader, case.data)
    assert result["destinations"][1]["state"] == state and not result["payoutAuthorized"]
    assert all("/v2/accounts/" in call[0] for call in case.calls)


@pytest.mark.parametrize("change", ["refunded", "reversal", "wrong", "duplicate", "tax", "order",
                                    "product", "settlement", "truncated"])
async def test_conflicting_evidence_rejected(case, change):
    if change == "refunded":
        case.payment["amount_refunded"] = 1
    elif change == "reversal":
        case.rows[0]["amount_reversed"] = 1
    elif change == "wrong":
        case.rows[0]["recipient"] = "acc_unknown"
    elif change == "duplicate":
        case.rows[1] = case.rows[0]
    elif change == "tax":
        case.payment["tax"] = 237
    elif change == "order":
        case.order["notes"] = {}
    elif change == "product":
        case.product["account_id"] = "acc_other"
    elif change == "settlement":
        next(v for k, v in case.paths.items() if "setl_broker" in k)["items"][0]["source"] = "pay_other"
    else:
        case.paths["v1/payments/pay_sample/transfers?count=100"]["count"] = 3
    with pytest.raises(FinanceError):
        await review(case.reader, case.data)


@pytest.mark.parametrize("change,state", [("hold", "held"), ("failed", "review"), ("missing", "missing"),
                                          ("pending", "settlement_review")])
async def test_incomplete_transfers_not_settled(case, change, state):
    if change == "hold":
        case.rows[0]["on_hold"] = True
    elif change == "failed":
        case.rows[0]["status"] = "failed"
    elif change == "missing":
        case.paths["v1/payments/pay_sample/transfers?count=100"] = collection(case.rows[1:])
    else:
        next(v for k, v in case.paths.items() if "setl_broker" in k)["items"][0]["recipient_settlement"]["status"] = "pending"
    assert (await review(case.reader, case.data))["receipt"]["transferStates"][0] == state


@pytest.mark.parametrize("status", [301, 401, 403, 404, 500, None])
async def test_errors_are_redacted(status):
    async def fail(*args):
        if not status:
            raise TimeoutError("private")
        return {"status": status, "ok": False, "json": lambda: {"error": "private"}}

    reader = LiveRouteReader(KEY, "x" * 24, PIN, fetcher=fail)
    with pytest.raises(FinanceError) as exc:
        await reader.account("acc_private")
    assert "private" not in str(exc.value)


def test_key_pin_required():
    for key, pin in ((KEY, "a" * 64), (KEY.replace("live", "test"), PIN), (None, None)):
        with pytest.raises(FinanceError):
            LiveRouteReader(key, "x" * 24, pin)


async def test_cli_private_pipe_runs_only_approved_reader(tmp_path, case, monkeypatch):
    run = runpy.run_path(str(CLI))["run"]
    args = ["--project=trustkeyper", "--read-only", "--private-pipe"]
    path = tmp_path / "recipient.json"
    path.write_text(json.dumps(case.data))
    env = {"TRUSTKEYPER_ROUTE_REVIEW_FILE": str(path), "TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256": PIN}
    monkeypatch.setattr(sys, "stdin", StringIO(json.dumps([KEY])))
    with pytest.raises(FinanceError):
        await run(args, env)
    assert not case.calls

    def build_reader(key, secret, pin):
        return LiveRouteReader(key, secret, pin, fetcher=case.reader._fetch)

    monkeypatch.setitem(run.__globals__, "LiveRouteReader", build_reader)
    monkeypatch.setattr(sys, "stdin", StringIO(json.dumps([KEY, "x" * 24])))
    result = await run(args, env)
    assert len(case.calls) == 9 and result["readOnly"] and not result["payoutAuthorized"]
    assert KEY not in json.dumps(result)


async def test_cli_requires_private_unique_input_and_explicit_target(tmp_path, case):
    run = runpy.run_path(str(CLI))["run"]
    args = ["--project=trustkeyper", "--read-only"]
    path = tmp_path / "review.json"
    env = {"TRUSTKEYPER_ROUTE_REVIEW_FILE": str(path)}
    path.write_text('{"mode":"test","mode":"live"}')
    with pytest.raises(FinanceError, match="Duplicate"):
        await run(args, env)
    path.write_text(json.dumps(case.data))
    for options, variables in [([], env), (args, {**env, "GCLOUD_PROJECT": "trustkeyper-app-staging"}),
                               (args, {**env, "FIRESTORE_EMULATOR_HOST": "localhost"}),
                               (args, {"TRUSTKEYPER_ROUTE_REVIEW_FILE": str(CLI)}), (args, env)]:
        with pytest.raises(FinanceError):
            await run(options, variables)
    assert not case.calls
