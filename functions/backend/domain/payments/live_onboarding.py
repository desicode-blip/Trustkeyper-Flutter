"""Broker-owned Route registration. Store references and a keyed retry digest only."""
import hmac
import json
import re
import uuid

from backend.domain.admin.holds import money_paused
from backend.domain.payments.finance.live_review import check_destination, provider_id
from backend.domain.payments.finance.model import require, reference, record
from backend.domain.payments.visit_payments import VisitPaymentError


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
        require(not old.get("accountId"), "Your request was submitted. Check payout status.")
        require(now >= old.get("retryAtMs", 0), "Wait a minute, then check payout status.")
        require(old.get("attempts", 0) < 6, "Contact support to review the previous attempts.")
        retry = old.get("state") == "sending"
        require(not retry or hmac.compare_digest(old["digest"], digest),
                "The previous request is unresolved. Retry with the same details or contact support.")
        row = {"state": "sending", "digest": digest, "operation": old["operation"] if retry else str(uuid.uuid4()),
               "last2": data["number"][-2:], "consentedAtMs": now, "retryAtMs": now + 60000,
               "retry": retry, "attempts": old.get("attempts", 0) + 1}
        tx.set(path, row)
        return row

    row = await service.store.transaction(reserve)
    operation = row["operation"]
    ref = "tk" + operation.replace("-", "")[:18]
    try:
        result = await service.provider.create_linked({**body, "reference_id": ref}, operation)
    except VisitPaymentError as exc:
        if exc.code in ("invalid-argument", "already-exists", "failed-precondition") and not row["retry"]:
            async def reject(tx):
                current = record(await tx.get(path))
                if current == row:
                    state = "review" if exc.code == "already-exists" else "correction"
                    tx.update(path, {"state": state})
            await service.store.transaction(reject)
        raise
    require(result.get("reference_id") == ref and result.get("type") == "route"
            and matches_phone(result.get("phone"), phone) and result.get("mode", "live") == "live",
            "Razorpay account details need support review.")
    product = record(result.get("product_config"))
    banks = record(product.get("active_configuration")).get("settlement_accounts") or []
    require(len(banks) == 1 and banks[0].get("method") == "bank_account",
            "Razorpay bank details need support review.")
    details = record(banks[0].get("bank_account"))
    require(str(details.get("account_number", "")).endswith(row["last2"])
            and details.get("code", data["ifsc"]) == data["ifsc"],
            "Razorpay returned different bank details. Contact support.")
    target = {"uid": uid, "role": "broker", "accountId": provider_id(result.get("id"), "acc"),
              "productId": provider_id(product.get("id"), "acc_prd"),
              "settlementAccountId": provider_id(banks[0].get("id"), "sa")}

    async def save(tx):
        current = record(await tx.get(path))
        require(current.get("operation") == operation and current.get("target", target) == target,
                "Your application changed. Check payout status.")
        if not current.get("target"):
            tx.update(path, {"state": "pending", "target": target, "reference": ref,
                             "accountId": target["accountId"]})
    await service.store.transaction(save)
    return await status(service, auth)


async def status(service, auth):
    uid, phone = service.identity(auth)
    path = "tkLiveOnboarding/" + reference(uid)
    dest = "tkLiveBeneficiaries/" + uid
    if not approved(record(await service.store.read("users/" + uid))):
        return {"state": "profile"}
    if record(await service.store.read("tk2AdminBrokers/" + uid)).get("moneyPaused"):
        return {"state": "paused"}
    row = record(await service.store.read(path))
    if row.get("state") == "changing":
        return {"state": "changing"}
    if not row.get("target"):
        if await service.store.read("tkLiveBrokerReviews/" + uid):
            await service.verify_broker(auth, {})
            return {"state": "verified"}
        if await service.store.read(dest):
            return {"state": "review"}
        return {"state": row.get("state", "new")}
    target = row["target"]
    account = await service.provider.account(target["accountId"])
    if account.get("reference_id") != row["reference"] or not matches_phone(account.get("phone"), phone):
        return {"state": "review"}
    result = await check_destination(service.provider, target, account=account)
    response = {"last2": row["last2"]}
    if row.get("state") == "bank_pending" and result == "bank_changed":
        return {**response, "state": "pending"}
    if result != "verified_provider_destination":
        pending = result in ("product_review", "bank_review")
        return {**response, "state": "pending" if pending else "review"}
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
        else:
            require(current["state"] == "pending", "Payouts need support review.")
            tx.set(owner, {"uid": uid, "mode": "live"})
            tx.set(dest, {**target, "approved": True, "ownershipVerified": True,
                           "mode": "live", "verifiedAtMs": service.now()})
            tx.update(path, {"state": "verified"})
        return {**response, "state": "verified", "canEdit": True}
    return await service.store.transaction(activate)
