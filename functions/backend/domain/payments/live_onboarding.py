"""Broker-owned Route registration. Store references and a keyed retry digest only."""
import hmac
import json
import re
import uuid

from backend.domain.admin.holds import money_paused
from backend.domain.payments.finance.live_review import check_destination, provider_id, penny_destination, penny_scope
from backend.domain.payments.finance.model import FinanceError, require, reference, record
from backend.domain.payments.route_events import INBOX, REQUESTS, request_reference
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.shared.diagnostics import provider_event


def approved(profile):
    return (isinstance(profile.get("roles"), list) and "broker" in profile["roles"]
            and profile.get("approvalStatus") == "approved" and not profile.get("paused"))


async def eligible(tx, uid):
    require(approved(record(await tx.get("users/" + uid))) and not await money_paused(tx, uid),
            "An approved, active broker profile is required for payouts.", "permission-denied")


def matches_phone(value, phone):
    # The fetch API can return a national number even when creation used E.164.
    return (isinstance(value, str) and re.fullmatch(r"\+91[6-9][0-9]{9}", phone) is not None
            and value in (phone, phone[1:], phone[3:]))


def application(data, phone, *, replacing=False):
    def field(key, pattern):
        value = data.get(key)
        require(isinstance(value, str) and re.fullmatch(pattern, value),
                "Check your name, email, IFSC and account details.", "invalid-argument")
        return value

    require(data.get("consent") is True and re.fullmatch(r"\+91[6-9]\d{9}", phone),
            "Use your verified Indian mobile number and accept the Route terms.")
    name = field("name", r"[A-Za-z][A-Za-z .'-]{3,199}")
    bank = field("number", r"[0-9]{5,20}")
    require(bank == data.get("confirmNumber"), "Account numbers must match.", "invalid-argument")
    body = {"tnc_accepted": True, "settlement_accounts": [
        {"method": "bank_account", "bank_account": {
            "account_number": bank, "beneficiary_name": name, "currency": "INR",
            "code_type": "ifsc", "code": field("ifsc", r"[A-Z]{4}0[A-Z0-9]{6}"),
            "is_default": True}}]}
    if replacing:
        return body
    email = field("email", r"[^\s@]{1,64}@[a-zA-Z0-9.-]{1,150}\.[A-Za-z]{2,24}")
    require(not email.lower().endswith((".test", ".invalid")), "Use your business email.")
    # Route's field specification reserves legal_info.pan for company PANs.
    # Construct an allowlisted individual request even for legacy app versions.
    return {**body, "type": "route", "business_type": "individual",
            "email": email, "phone": phone, "legal_business_name": name}


def fresh_login(auth, now):
    signed = record(auth["token"]).get("auth_time")
    require(type(signed) is int and -60 <= now // 1000 - signed <= 900
            and record(auth["token"].get("firebase")).get("sign_in_provider") == "phone",
            "Sign out and verify your phone again before submitting bank details.")


async def submit(service, auth, data):
    uid, phone = service.identity(auth)
    path = "tkLiveOnboarding/" + reference(uid)
    now = service.now()
    fresh_login(auth, now)
    body = application(data, phone)
    digest = hmac.digest(service.provider.key_secret.encode(), json.dumps(body, sort_keys=True).encode(),
                         "sha256").hex()

    async def reserve(tx):
        await eligible(tx, uid)
        old = record(await tx.get(path))
        require(not await tx.get("tkLiveBeneficiaries/" + uid)
                and not await tx.get("tkLiveBrokerReviews/" + uid),
                "Your account is already linked or under review. Check payout status.")
        require(old.get("state") != "review", "Your payout registration needs support review.")
        require(not old.get("accountId") and not old.get("candidateAccountId"), "Your request was submitted. Check payout status.")
        require(now >= old.get("retryAtMs", 0), "Wait a minute, then check payout status.")
        require(old.get("attempts", 0) < 6, "Contact support to review the previous attempts.")
        retry = old.get("state") == "sending"
        require(not retry or hmac.compare_digest(old["digest"], digest),
                "The previous request is unresolved. Retry with the same details or contact support.")
        row = {"state": "sending", "digest": digest, "operation": old["operation"] if retry else str(uuid.uuid4()),
               "last2": data["number"][-2:], "consentedAtMs": now, "retryAtMs": now + 60000,
               "retry": retry, "attempts": old.get("attempts", 0) + 1}
        operation = row["operation"]
        row["routingDigest"] = routing_digest(service, operation, data["ifsc"])
        lookup = REQUESTS + request_reference(operation)
        existing = record(await tx.get(lookup))
        binding = {"operation": operation, "uid": uid}
        require(not existing or existing == binding, "Registration reference conflict.")
        tx.set(lookup, binding)
        tx.set(path, row)
        return row

    row = await service.store.transaction(reserve)
    operation = row["operation"]
    ref = request_reference(operation)
    try:
        result = await service.provider.create_linked({**body, "reference_id": ref}, operation)
    except VisitPaymentError as exc:
        if exc.code in ("invalid-argument", "already-exists", "failed-precondition"):
            async def reject(tx):
                current = record(await tx.get(path))
                if current == row:
                    # A conflict on a retry can mean the original call succeeded.
                    state = "review" if exc.code == "already-exists" or row["retry"] else "correction"
                    # Only the transport's fixed, sanitised messages can reach this field.
                    tx.update(path, {"state": state, "reason": exc.message})
            await service.store.transaction(reject)
        raise
    # Keep the provider reference before parsing optional product data. If the
    # response lacks the settlement record, status can retry a GET, never a POST.
    account_id = provider_id(result.get("id"), "acc")
    candidate = {"candidateAccountId": account_id, "state": "matching"}
    product_id = record(result.get("product_config")).get("id")
    if isinstance(product_id, str) and re.fullmatch(r"acc_prd_[a-zA-Z0-9]{1,64}", product_id):
        candidate["candidateProductId"] = product_id
    # Preserve the settlement reference before the first provider lookup.
    # A masked number and verification status still require fresh validation.
    entries = record(record(result.get("product_config")).get("active_configuration")).get("settlement_accounts")
    if isinstance(entries, list) and len(entries) == 1:
        bank = record(entries[0])
        bank_id = bank.get("id")
        if (bank.get("method") == "bank_account" and isinstance(bank_id, str)
                and re.fullmatch(r"sa_[A-Za-z0-9]{1,64}", bank_id)):
            candidate["candidateSettlementAccountId"] = bank_id

    async def checkpoint(tx):
        current = record(await tx.get(path))
        require(current.get("operation") == operation and current.get("candidateAccountId", account_id) == account_id,
                "Registration changed. Refresh the status.")
        for field in ("candidateProductId", "candidateSettlementAccountId"):
            require(field not in candidate or current.get(field, candidate[field]) == candidate[field],
                    "Registration changed. Refresh the status.")
        if not current.get("target"):
            tx.update(path, candidate)

    await service.store.transaction(checkpoint)
    return await status(service, auth, created=result)


def routing_digest(service, operation, value):
    return hmac.digest(service.provider.key_secret.encode(),
                       (operation + ":" + value).encode(), "sha256").hex()


def failure(message):
    return {"state": "review", "reason": message}


def missing_bank_result(service, row, *, legacy=False):
    # The linked product can be active before asynchronous bank verification
    # finishes. Neither the older settlements object nor a timer is evidence.
    consent = row.get("consentedAtMs")
    if (row.get("state") in ("sending", "matching", "pending") and type(consent) is int
            and 0 <= service.now() - consent < 15 * 60 * 1000):
        return {"state": "pending", "last2": row["last2"], "canEdit": False,
                "reason": "Bank details submitted. Allow 15 minutes from submission, then refresh. "
                          "Do not register again."}
    provider_event("razorpay.route", error_type="legacy_settlements_only" if legacy else "bank_result_missing")
    return {**failure("Razorpay has not supplied a separate bank verification result. "
                      "Contact TrustKeyper to check the existing registration. Do not register again."),
            "last2": row["last2"], "canEdit": False}


async def legacy_status(service, uid, row, account, product, fallback):
    """Match the submission before requesting independent activation evidence."""
    account_id = account["id"]
    config = record(product.get("active_configuration"))
    settlement = record(config.get("settlements"))
    number = settlement.get("account_number")
    code = settlement.get("ifsc_code")
    digest = row.get("routingDigest")
    if (not isinstance(number, str) or not number.endswith(row["last2"])
            or not isinstance(code, str) or not isinstance(digest, str)
            or not hmac.compare_digest(digest, routing_digest(service, row["operation"], code))):
        provider_event("razorpay.route", error_type="legacy_bank_unmatched")
        return {**fallback, "reason": "We could not match Razorpay’s settlement details to your submission. "
                                     "Contact TrustKeyper to check the existing registration. Do not register again."}
    try:
        submitted_ms = row.get("consentedAtMs")
        if (type(submitted_ms) is int
                and penny_scope(service.provider, uid, account, product["id"], submitted_ms // 1000)
                and "settlement_accounts" not in config and not row.get("candidateSettlementAccountId")
                and not row.get("changeId") and row.get("state") == "matching"):
            submitted = submitted_ms // 1000
            state = await service.provider.linked_activation(account_id, submitted=submitted)
            if isinstance(state, dict):
                evidence = penny_destination(service.provider, state, settlement, account, product["id"], submitted, uid)
                if evidence:
                    return evidence
                provider_event("razorpay.route", error_type="pilot_binding_incomplete")
                state = "unconfirmed"
        else:
            state = await service.provider.linked_activation(account_id)
    except (VisitPaymentError, FinanceError):
        state = "unavailable"
    # Never log provider text or use the legacy bank destination as a settlement ID.
    labels = {
        "verification_pending": "legacy_pending",
        "verification_failed": "legacy_failed",
        "not_activated": "legacy_inactive",
        "activated_with_destination": "legacy_activated_with_destination",
        "unavailable": "legacy_lookup_unavailable",
    }
    provider_event("razorpay.route", error_type=labels.get(state, "legacy_unconfirmed"))
    if state == "verification_pending":
        return {**fallback, "state": "pending",
                "reason": "Razorpay is still verifying your bank. Refresh later. Do not register again."}
    if state == "verification_failed":
        return {**fallback, "state": "rejected",
                "reason": "Razorpay could not verify your bank. Contact TrustKeyper to correct the existing account."}
    if state == "activated_with_destination":
        return {**fallback, "reason": "Razorpay activated your account. TrustKeyper still needs confirmation "
                                     "of bank verification before payouts. Do not register again."}
    if state == "not_activated":
        return {**fallback, "reason": "Razorpay has not activated this account. Contact TrustKeyper for help."}
    return fallback


def product_problem(state):
    if state == "rejected":
        return {"state": "rejected", "canEdit": False,
                "reason": "Razorpay declined the linked account. Contact TrustKeyper before submitting again."}
    if state == "needs_clarification":
        return failure("Razorpay needs more information for this account. Contact TrustKeyper to check what is missing.")
    return None


async def match_registration(service, uid, phone, path, row, created):
    account_id = provider_id(row["candidateAccountId"], "acc")
    ref = request_reference(row["operation"])
    account = await service.provider.account(account_id)
    if not (account.get("id") == account_id and account.get("reference_id") == ref
            and account.get("type") == "route" and matches_phone(account.get("phone"), phone)
            and account.get("mode", "live") == "live"):
        return failure("The linked account does not match your original registration and verified phone.")
    product = record(account.get("product_config"))
    if created and created.get("id") == account_id and created.get("reference_id") == ref:
        product = record(created.get("product_config")) or product
    product_id = product.get("id") or row.get("candidateProductId")
    if row.get("candidateProductId") and product_id != row["candidateProductId"]:
        return failure("The Route product no longer matches the original registration.")
    if not product_id:
        hint = record(await service.store.read(INBOX + account_id))
        if hint.get("mode") == "live":
            product_id = hint.get("productId")
    if not product_id:
        if row.get("routingDigest") and 0 <= service.now() - row.get("consentedAtMs", 0) < 900000:
            return {"state": "pending", "canEdit": False}
        return failure("TrustKeyper is waiting for the Razorpay Route product reference. "
                       "Refresh status or contact support. Do not register again.")
    product_id = provider_id(product_id, "acc_prd")
    banks = record(product.get("active_configuration")).get("settlement_accounts")
    if not banks:
        product = await service.provider.product(account_id, product_id)
        require(product.get("id") == product_id and product.get("account_id") == account_id
                and product.get("product_name") == "route", "Route product mismatch.")
        banks = record(product.get("active_configuration")).get("settlement_accounts")
    issue = product_problem(product.get("activation_status"))
    if issue and not banks:
        return issue
    if banks is None or banks == []:
        if product.get("activation_status") in ("under_review", "requested"):
            return {"state": "pending", "canEdit": False}
        config = record(product.get("active_configuration"))
        result = missing_bank_result(service, row, legacy="settlements" in config)
        if (result["state"] == "review" and "settlements" in config
                and product.get("activation_status") == "activated"):
            result = await legacy_status(service, uid, row, account, product, result)
        if "legacyBankId" not in result:
            return result
        target = {"uid": uid, "role": "broker", "accountId": account_id, "productId": product_id, **result}
    else:
        if isinstance(banks, list) and len(banks) > 1 and all(
                type(record(entry).get("active")) is bool for entry in banks):
            # A deactivated historical bank must not obscure the sole active bank.
            banks = [entry for entry in banks if entry["active"]]
        if not isinstance(banks, list) or len(banks) != 1 or record(banks[0]).get("method") != "bank_account":
            provider_event("razorpay.route", error_type="ambiguous_bank_configuration")
            return failure("We could not identify one payout bank. Contact TrustKeyper before making changes.")
        if row.get("candidateSettlementAccountId", banks[0].get("id")) != banks[0].get("id"):
            return failure("The settlement bank changed during verification. Contact TrustKeyper.")
        details = record(banks[0].get("bank_account"))
        code = details.get("code")
        if (not str(details.get("account_number", "")).endswith(row["last2"])
                or (row.get("routingDigest") and code is not None and (
                    not isinstance(code, str) or not hmac.compare_digest(
                        row["routingDigest"], routing_digest(service, row["operation"], code))))):
            return failure("The bank returned by Razorpay does not match this submission. Contact TrustKeyper.")
        target = {"uid": uid, "role": "broker", "accountId": account_id, "productId": product_id,
                  "settlementAccountId": provider_id(banks[0].get("id"), "sa")}

    async def save(tx):
        await eligible(tx, uid)
        current = record(await tx.get(path))
        assigned = record(await tx.get("tkLiveRouteOwners/" + account_id))
        if current.get("operation") == row["operation"] and current.get("target") == target:
            return current
        # The worker can fill in exactly this product while the status request
        # is waiting for the provider. No other concurrent edits are accepted.
        enriched = {**row, "candidateProductId": product_id, "state": "matching"}
        require(current in (row, enriched) and not assigned and not await tx.get("tkLiveBeneficiaries/" + uid)
                and not await tx.get("tkLiveBrokerReviews/" + uid),
                "This payout account needs independent review.")
        fields = {"state": "pending", "target": target, "reference": ref, "accountId": account_id}
        tx.update(path, fields)
        return {**row, **fields}

    return await service.store.transaction(save)


async def status(service, auth, *, created=None):
    uid, phone = service.identity(auth)
    path = "tkLiveOnboarding/" + reference(uid)
    dest = "tkLiveBeneficiaries/" + uid
    if not approved(record(await service.store.read("users/" + uid))):
        return {"state": "profile"}
    if record(await service.store.read("tk2AdminBrokers/" + uid)).get("moneyPaused"):
        return {"state": "paused"}
    row = record(await service.store.read(path))
    if row.get("state") == "changing":
        if service.now() > row.get("changeRequestedAtMs", 0) + 120000:
            return failure("Razorpay did not confirm the bank change. Payouts are paused while support checks it.")
        return {"state": "changing"}
    if not row.get("target") and row.get("candidateAccountId"):
        row = await match_registration(service, uid, phone, path, row, created)
        if not row.get("target"):
            return row
    if not row.get("target"):
        if await service.store.read("tkLiveBrokerReviews/" + uid):
            await service.verify_broker(auth, {})
            return {"state": "verified"}
        if await service.store.read(dest):
            return {"state": "review"}
        state = row.get("state", "new")
        if state == "sending" and (row.get("retry") or service.now() >= row.get("retryAtMs", 0)):
            return {"state": "unconfirmed", "reason":
                    "TrustKeyper could not link the original Razorpay registration. Contact support before submitting again."}
        if state == "correction" and row.get("attempts", 0) >= 6:
            return failure("Registration attempt limit reached. Contact TrustKeyper to check previous attempts.")
        if state in ("review", "correction") and row.get("reason"):
            return {"state": state, "reason": row["reason"]}
        return {"state": state}
    target = row["target"]
    # A fresh negative result must also lock old clients relying on Firestore.
    # Leave the original destination and its ownership evidence intact.
    async def suspend_access():
        if row.get("state") != "verified":
            return

        async def suspend(tx):
            current = record(await tx.get(path))
            prior = record(await tx.get(dest))
            if (current == row and target.get("uid") == uid and prior.get("mode") == "live"
                    and prior.get("approved") is True and not prior.get("verificationSuspended")
                    and all(prior.get(k) == v for k, v in target.items())):
                tx.update(dest, {"verificationSuspended": True})
        await service.store.transaction(suspend)

    account = await service.provider.account(target["accountId"])
    if account.get("reference_id") != row["reference"] or not matches_phone(account.get("phone"), phone):
        await suspend_access()
        return failure("Razorpay account ownership could not be confirmed. Contact TrustKeyper.")
    result = await check_destination(service.provider, target, account=account)
    response = {"last2": row["last2"]}
    if row.get("state") == "bank_pending" and result == "bank_changed":
        return {**response, "state": "pending", "canEdit": False}
    if result != "verified_provider_destination":
        await suspend_access()
        issue = product_problem(result.removeprefix("product_"))
        if issue:
            return {**response, **issue}
        if result in ("bank_review", "bank_rejected", "product_review"):
            return {**response, "state": "rejected" if result == "bank_rejected" else "pending",
                    "canEdit": ("legacyBankId" not in target and result != "product_review"
                                and row["state"] in ("pending", "bank_pending"))}
        if result == "bank_verification_unavailable":
            return missing_bank_result(service, row)
        reasons = {
            "bank_changed": "Razorpay returned a different bank. Ask TrustKeyper to check your account link.",
            "account_review": "The linked account is not active at Razorpay.",
            "ambiguous_destination": "Razorpay did not report a single active bank account.",
            "product_changed": "The linked Route product has changed. Ask support to review it.",
        }
        return {**response, **failure(reasons.get(result, "TrustKeyper could not confirm the payout destination."))}
    owner = "tkLiveRouteOwners/" + target["accountId"]

    async def activate(tx):
        await eligible(tx, uid)
        current = record(await tx.get(path))
        previous = record(await tx.get(dest))
        assigned = record(await tx.get(owner))
        require(current.get("target") == target and current.get("state") in ("pending", "verified", "bank_pending")
                and (not assigned or assigned.get("uid") == uid)
                and not await tx.get("tkLiveBrokerReviews/" + uid),
                "This payout account needs independent review.")
        if current["state"] == "bank_pending":
            require(assigned.get("uid") == uid and previous.get("approved") is False
                    and previous.get("ownershipVerified") is True and previous.get("mode") == "live"
                    and previous.get("changeId") == current.get("changeId") == row["changeId"]
                    and previous.get("settlementAccountId") != target["settlementAccountId"]
                    and all(previous.get(k) == target[k] for k in ("accountId", "productId", "uid", "role")),
                    "Bank change needs support review.")
            tx.set(dest, {**target, "approved": True, "ownershipVerified": True,
                          "mode": "live", "verifiedAtMs": service.now()})
            tx.update(path, {"state": "verified"})
        elif previous:
            require(previous.get("approved") is True and previous.get("ownershipVerified") is True
                    and previous.get("mode") == "live" and assigned.get("uid") == uid
                    and all(previous.get(k) == v for k, v in target.items()),
                    "Payouts need support review.")
            if previous.get("verificationSuspended") is True:
                tx.update(dest, {"verificationSuspended": False, "verifiedAtMs": service.now()})
        else:
            require(current["state"] == "pending", "Payouts need support review.")
            tx.set(owner, {"uid": uid, "mode": "live"})
            tx.set(dest, {**target, "approved": True, "ownershipVerified": True,
                           "mode": "live", "verifiedAtMs": service.now()})
            tx.update(path, {"state": "verified"})
        return {**response, "state": "verified", "canEdit": "legacyBankId" not in target}
    return await service.store.transaction(activate)
