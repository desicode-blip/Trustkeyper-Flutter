"""Private operator review of existing real Route recipients and receipts.

No customer data, gateway IDs or bank details belong in the returned report.
A successful read never approves a beneficiary or authorizes money movement.
"""

import hashlib
import hmac
import json
import re

from backend.domain.payments.finance.model import money, record, reference, require


def provider_id(value, prefix):
    require(isinstance(value, str) and re.fullmatch(prefix + r"_[A-Za-z0-9]{1,64}", value),
            "Invalid provider reference.", "invalid-argument")
    return value


def validate_destination(row):
    require(set(row) <= {"role", "uid", "accountId", "productId", "settlementAccountId"}
            and row.get("role") in ("broker", "owner"), "Invalid recipient fields.")
    require(not reference(row.get("uid")).startswith("tk_finance_synthetic_"),
            "Sandbox identities cannot be used in a Live review.")
    provider_id(row.get("accountId"), "acc")
    if "productId" in row:
        provider_id(row["productId"], "acc_prd")
    if "settlementAccountId" in row:
        provider_id(row["settlementAccountId"], "sa")


def validate_review(request):
    """Validate the entire private input before making any provider request."""
    require(isinstance(request, dict) and request.get("mode") == "live"
            and request.get("project") == "trustkeyper"
            and set(request) <= {"mode", "project", "contract", "recipients", "receipt"},
            "Expected a TrustKeyper Live review.")
    if "contract" not in request:
        recipients = request.get("recipients")
        require("receipt" not in request and isinstance(recipients, list) and len(recipients) == 1,
                "Single-recipient review cannot include a receipt.")
        validate_destination(record(recipients[0]))
        return
    contract = record(request.get("contract"))
    require(set(contract) == {"id", "revision", "brokerUid", "ownerUids"},
            "Use a reviewed contract with explicit app roles.")
    reference(contract["id"])
    money(contract["revision"], positive=True)
    owners = contract["ownerUids"]
    require(isinstance(owners, list) and 1 <= len(owners) <= 5
            and len({reference(uid) for uid in owners}) == len(owners), "Invalid owner list.")
    expected = {("broker", reference(contract["brokerUid"])), *(("owner", uid) for uid in owners)}
    recipients = request.get("recipients")
    require(isinstance(recipients, list) and len(recipients) == len(expected),
            "Review every property agent and owner on the contract.")
    accounts = set()
    for item in recipients:
        row = record(item)
        validate_destination(row)
        principal = (row["role"], row["uid"])
        account = row["accountId"]
        require(principal in expected and account not in accounts, "Ambiguous role or repeated account.")
        expected.remove(principal)
        accounts.add(account)
    if "receipt" in request:
        receipt = record(request["receipt"])
        require(set(receipt) == {"invoiceId", "orderId", "paymentId", "amountPaise", "transfers"},
                "Use an approved invoice and expected transfers.")
        reference(receipt["invoiceId"])
        provider_id(receipt["orderId"], "order")
        provider_id(receipt["paymentId"], "pay")
        amount = money(receipt["amountPaise"], positive=True)
        plans = receipt["transfers"]
        require(isinstance(plans, list) and len(plans) < 100, "Invalid transfer plan.")
        seen, total = set(), 0
        for plan in plans:
            require(set(record(plan)) == {"accountId", "operationId", "amountPaise"}
                    and provider_id(plan["accountId"], "acc") in accounts, "Unapproved destination.")
            operation = reference(plan["operationId"])
            require(operation not in seen, "Duplicate transfer operation.")
            seen.add(operation)
            total += money(plan["amountPaise"], positive=True)
        require(total <= amount, "Transfers exceed the reviewed payment.")


def registration_key(uid, account_id, product_id, ref, submitted):
    """Opaque deployment selector for one reviewed registration, never a credential."""
    fields = ["route-registration-v1", uid, account_id, product_id, ref, submitted]
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def penny_scope(provider, uid, account, product_id, submitted):
    if type(submitted) is not int or submitted <= 0 or not isinstance(uid, str) or not uid:
        return False
    pilot = getattr(provider, "penny_registration", None)
    cutoff = getattr(provider, "penny_from", None)
    if pilot is not None:
        expected = registration_key(uid, account.get("id"), product_id, account.get("reference_id"), submitted)
        return cutoff is None and isinstance(pilot, str) and hmac.compare_digest(expected, pilot)
    return type(cutoff) is int and 0 < cutoff <= submitted


def penny_destination(provider, activation, settlement, account, product_id, submitted, uid, *, observed=False):
    """Bind a bank to this specific linked account, product, activation and registration."""
    number, code = settlement.get("account_number"), settlement.get("ifsc_code")
    bank, activated = activation.get("bankId"), activation.get("activatedAt")
    ref = account.get("reference_id")
    if not (type(submitted) is int and submitted > 0 and isinstance(uid, str) and uid
            and (observed or penny_scope(provider, uid, account, product_id, submitted))
            and type(activated) is int and submitted <= activated
            and (observed or not getattr(provider, "penny_registration", None) or activated - submitted <= 900)
            and isinstance(bank, str) and re.fullmatch(r"ba_[A-Za-z0-9]{1,64}", bank)
            and isinstance(ref, str) and re.fullmatch(r"tk[a-f0-9]{18}", ref)
            and isinstance(number, str) and re.fullmatch(r"[0-9Xx*]{3,18}[0-9]{2}", number)
            and isinstance(code, str) and re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", code)
            and settlement.get("currency", "INR") == "INR"):
        return None
    binding = ["route-penny-v1", account["id"], product_id, ref, bank, activated, submitted, number, code]
    if observed:
        # A distinct signed binding records a server-observed verification cycle.
        # It cannot be substituted for a pilot credential or a prior bank.
        binding = ["route-observed-v1", uid, *binding[1:]]
    digest = hmac.digest(provider.key_secret.encode(), json.dumps(binding).encode(), "sha256").hex()
    return {"legacyBankId": bank, "pennySubmittedAt": submitted, "pennyBinding": digest}


async def check_penny_destination(provider, row, account, product):
    # Legacy records cannot switch to a different bank or override a modern result.
    config = record(product.get("active_configuration"))
    embedded = record(record(account.get("product_config")).get("active_configuration"))
    submitted = row.get("pennySubmittedAt")
    if ("settlementAccountId" in row or "settlement_accounts" in config
            or "settlement_accounts" in embedded or row.get("role") != "broker"
            or type(submitted) is not int or submitted <= 0):
        return "ambiguous_destination"
    observed = not penny_scope(provider, row.get("uid"), account, product["id"], submitted)
    if observed:
        if not hasattr(provider, "bank_observation"):
            return "ambiguous_destination"
        activation = await provider.bank_observation(account["id"], submitted)
        if isinstance(activation, dict) and activation.get("status") != "activated":
            return "bank_review"
    else:
        activation = await provider.linked_activation(account["id"], submitted=submitted)
    if activation == "verification_pending":
        return "bank_review"
    if activation == "verification_failed":
        return "bank_rejected"
    if not isinstance(activation, dict):
        return "bank_verification_unavailable"
    expected = penny_destination(provider, activation, record(config.get("settlements")),
                                 account, product["id"], submitted, row["uid"], observed=observed)
    if not expected or not all(row.get(k) == v for k, v in expected.items()):
        return "bank_changed"
    return "verified_provider_destination"


async def check_destination(provider, row, *, account=None):
    account_id = row["accountId"]
    if account is None:
        account = await provider.account(account_id)
    require(account.get("id") == account_id and account.get("type") == "route",
            "Linked account mismatch.")
    if (account.get("mode", "live") != "live" or "tk2_finance_synthetic" in record(account.get("notes"))
            or str(account.get("email", "")).strip().lower().endswith((".test", ".invalid"))
            or str(account.get("reference_id", "")).lower().startswith("tk2test_")):
        return "excluded_test_account"
    if account.get("status") != "created":
        return "account_review"
    embedded = record(account.get("product_config")).get("id")
    product_id = row.get("productId") or embedded
    if not product_id:
        return "product_reference_required"
    if embedded and embedded != product_id:
        return "product_changed"
    product = await provider.product(account_id, provider_id(product_id, "acc_prd"))
    require(product.get("id") == product_id and product.get("account_id") == account_id
            and product.get("product_name") == "route", "Route product mismatch.")
    if product.get("activation_status") in ("rejected", "needs_clarification"):
        return "product_" + product["activation_status"]
    if product.get("activation_status") != "activated":
        return "product_review"
    if "legacyBankId" in row:
        return await check_penny_destination(provider, row, account, product)
    entries = record(product.get("active_configuration")).get("settlement_accounts")
    if entries is None and embedded == product_id:
        # Some product responses only include legacy settlements. Accept bank
        # evidence only from the matching product in a fresh linked-account GET.
        config = record(account.get("product_config"))
        if config.get("product_name") == "route" and config.get("activation_status") == "activated":
            entries = record(config.get("active_configuration")).get("settlement_accounts")
    if not isinstance(entries, list) or not entries:
        return "bank_verification_unavailable"
    if any(type(record(entry).get("active")) is not bool for entry in entries):
        return "ambiguous_destination"
    active = [entry for entry in entries if entry["active"]]
    if len(active) != 1 or active[0].get("method") != "bank_account":
        return "ambiguous_destination"
    bank = active[0]
    if not row.get("settlementAccountId"):
        return "bank_reference_required"
    if bank.get("id") != row["settlementAccountId"]:
        return "bank_changed"
    if record(bank.get("bank_account")).get("currency") != "INR":
        return "currency_review"
    if bank.get("verification_status") in ("failed", "rejected"):
        return "bank_rejected"
    if bank.get("verification_status") != "verified":
        return "bank_review"
    return "verified_provider_destination"


def costs(entity, field):
    fee, tax = money(entity.get(field)), money(entity.get("tax"))
    require(tax <= fee, "Inconsistent provider tax.")
    return fee, tax


async def reconcile(provider, receipt):
    order = await provider.order(receipt["orderId"])
    payment = await provider.payment(receipt["paymentId"])
    amount = receipt["amountPaise"]
    require(order.get("entity") == "order" and order.get("id") == receipt["orderId"]
            and order.get("currency") == "INR" and money(order.get("amount")) == amount
            and order.get("status") == "paid"
            and order.get("receipt") == "fi_" + receipt["invoiceId"]
            and record(order.get("notes")).get("tk2_finance_invoice") == receipt["invoiceId"],
            "This order does not match the TrustKeyper invoice.")
    require(payment.get("entity") == "payment" and payment.get("id") == receipt["paymentId"]
            and payment.get("order_id") == order["id"] and payment.get("currency") == "INR"
            and money(payment.get("amount")) == amount and payment.get("captured") is True
            and payment.get("status") == "captured" and money(payment.get("amount_refunded")) == 0,
            "Payment mismatch, pending or refunded. Review separately.")
    gateway_fee, gateway_tax = costs(payment, "fee")
    rows = await provider.transfers(payment["id"])
    plans = {plan["operationId"]: plan for plan in receipt["transfers"]}
    ids, states, fees = set(), {}, {}
    transferred = route_fee = route_tax = 0
    for row in rows:
        operation = reference(record(row.get("notes")).get("tk2_finance_transfer"))
        plan = plans.pop(operation, None)
        transfer_id = provider_id(row.get("id"), "trf")
        require(plan and transfer_id not in ids and row.get("entity") == "transfer"
                and row.get("source") == payment["id"] and row.get("recipient") == plan["accountId"]
                and money(row.get("amount")) == plan["amountPaise"] and row.get("currency") == "INR"
                and money(row.get("amount_reversed")) == 0,
                "Unexpected, duplicate, changed or reversed transfer. Manual review required.")
        ids.add(transfer_id)
        fee, tax = costs(row, "fees")
        fees[operation] = {"feePaise": fee, "taxIncludedPaise": tax}
        route_fee += fee
        route_tax += tax
        state = "review"
        if row.get("status") == "processed":
            transferred += plan["amountPaise"]
            if row.get("on_hold") is True:
                state = "held"
            elif row.get("on_hold") is False:
                state = "awaiting_settlement"
                settlement_id = row.get("recipient_settlement_id")
                if settlement_id:
                    settlement = record(await provider.settlement(
                        provider_id(settlement_id, "setl"), row))
                    if (row.get("settlement_status") == "settled"
                            and settlement.get("entity") == "settlement" and settlement.get("id") == settlement_id
                            and settlement.get("status") == "processed"):
                        state = "provider_settled"
                    else:
                        state = "settlement_review"
        states[operation] = state
    return {
        "amountPaise": amount, "gatewayFeePaise": gateway_fee, "gatewayTaxIncludedPaise": gateway_tax,
        "routeFeePaise": route_fee, "routeTaxIncludedPaise": route_tax,
        "providerCostsPaise": gateway_fee + route_fee, "processedTransferPaise": transferred,
        "transferStates": [states.get(plan["operationId"], "missing") for plan in receipt["transfers"]],
        "transferCosts": [fees.get(plan["operationId"]) for plan in receipt["transfers"]],
        "bankCreditConfirmed": False,
    }


async def review(provider, request):
    validate_review(request)
    require(provider.mode == "live", "A Live reader is required.")
    results = []
    for row in request["recipients"]:
        state = await check_destination(provider, row)
        results.append({"role": row["role"], "state": state})
    report = {"mode": "live", "readOnly": True, "destinations": results,
              "scope": "contract" if "contract" in request else "single_recipient",
              "recipientOwnershipAssessed": False, "payoutAuthorized": False}
    if "receipt" in request:
        report["receipt"] = await reconcile(provider, request["receipt"])
    return report
