"""Broker-initiated settlement bank changes on an existing Route account."""
import re
import uuid

from backend.domain.payments.finance.live_review import check_destination, provider_id
from backend.domain.payments.finance.model import require, reference, record
from backend.domain.payments.live_onboarding import application, eligible, fresh_login, matches_phone, status
from backend.domain.payments.visit_payments import VisitPaymentError


async def ensure_clear(store, tx, uid):
    payments = await store.broker_payments(tx, uid)
    require(len(payments) <= 300, "Contact support to check your payment history before changing banks.")
    for ref, payment in payments:
        if (payment.get("mode") != "live" or payment.get("amountPaise") == 0
                or payment.get("state") == "abandoned"):
            continue
        require(payment.get("state") == "captured", "Finish the open checkout before changing banks.")
        visit = record(await tx.get("tk2Visits/" + reference(ref)))
        settled = visit.get("settlementStatus") == "settled"
        refunded = (visit.get("status") == "cancelled" and visit.get("refundStatus") == "processed"
                    and visit.get("refundAmountPaise") == payment.get("amountPaise"))
        waived = (visit.get("status") == "done" and visit.get("penaltyVisit") is True
                  and visit.get("brokerEntitlementPaise") == 0)
        require(visit.get("brokerUid") == uid and visit.get("paymentMode") == "live"
                and (settled or refunded or waived),
                "Wait for pending visits, refunds and payouts to finish before changing banks.")


async def change_bank(service, auth, data):
    """Replace only this broker's own settlement bank. Never retarget existing orders."""
    uid, phone = service.identity(auth)
    path = "tkLiveOnboarding/" + reference(uid)
    dest = "tkLiveBeneficiaries/" + uid
    now = service.now()
    fresh_login(auth, now)
    body = application(data, phone, replacing=True)
    await service.store.transaction(lambda tx: eligible(tx, uid))
    row = record(await service.store.read(path))
    target = record(row.get("target"))
    require(row.get("state") == "verified" and target.get("uid") == uid
            and target.get("role") == "broker" and row.get("accountId") == target.get("accountId"),
            "Check payout status before changing banks.")
    account_id = provider_id(target.get("accountId"), "acc")
    product_id = provider_id(target.get("productId"), "acc_prd")
    account = await service.provider.account(account_id)
    require(matches_phone(account.get("phone"), phone)
            and account.get("reference_id") == row.get("reference")
            and str(account.get("legal_business_name", "")).strip().casefold() == data["name"].casefold(),
            "Use the same legal name and verified phone as your current payout account.")
    require(await check_destination(service.provider, target, account=account)
            == "verified_provider_destination", "Your current bank needs review.")
    operation = str(uuid.uuid4())

    async def lock(tx):
        await eligible(tx, uid)
        current = record(await tx.get(path))
        beneficiary = record(await tx.get(dest))
        owner = record(await tx.get("tkLiveRouteOwners/" + account_id))
        require(current == row and owner.get("uid") == uid and owner.get("mode") == "live"
                and beneficiary.get("approved") is True and beneficiary.get("ownershipVerified") is True
                and beneficiary.get("mode") == "live"
                and all(beneficiary.get(k) == v for k, v in target.items())
                and not await tx.get("tkLiveBrokerReviews/" + uid),
                "This account changed or needs review. Check payout status.")
        await ensure_clear(service.store, tx, uid)
        tx.update(dest, {"approved": False, "changeId": operation})
        tx.update(path, {"state": "changing", "changeId": operation, "changeRequestedAtMs": now})
        return beneficiary

    previous = await service.store.transaction(lock)
    try:
        product = await service.provider.update_bank(account_id, product_id, body)
    except VisitPaymentError as error:
        # A timeout could mean the PATCH succeeded. Never retry it or enable the old bank.
        if error.code in ("invalid-argument", "not-sent"):
            async def reject(tx):
                current = record(await tx.get(path))
                locked = record(await tx.get(dest))
                if (current.get("changeId") == operation and current.get("state") == "changing"
                        and locked == {**previous, "approved": False, "changeId": operation}):
                    tx.set(dest, previous)
                    tx.update(path, {"state": "verified"})
            await service.store.transaction(reject)
            if error.code == "not-sent":
                raise VisitPaymentError("unavailable", "Bank change not sent. Try again later.") from None
        raise
    message = "Razorpay did not confirm the new bank. Payouts are paused for support review."
    entries = record(product.get("active_configuration")).get("settlement_accounts")
    require(product.get("id") == product_id and product.get("account_id") == account_id
            and product.get("product_name") == "route" and isinstance(entries, list), message)
    active = [record(item) for item in entries if record(item).get("active") is True]
    require(len(active) == 1 and active[0].get("method") == "bank_account", message)
    bank = record(active[0].get("bank_account"))
    last = data["number"][-2:]
    number = bank.get("account_number")
    require(bank.get("code") == data["ifsc"] and bank.get("currency") == "INR"
            and isinstance(number, str) and (number == data["number"]
                or re.fullmatch(r"[xX*]+" + last, number))
            and active[0].get("id") != target["settlementAccountId"], message)
    new_target = {**target, "settlementAccountId": provider_id(active[0].get("id"), "sa")}

    async def save(tx):
        current = record(await tx.get(path))
        locked = record(await tx.get(dest))
        require(current.get("changeId") == operation and current.get("state") == "changing"
                and locked.get("changeId") == operation and locked.get("approved") is False, message)
        tx.update(path, {"state": "bank_pending", "target": new_target, "last2": last,
                         "consentedAtMs": now})

    await service.store.transaction(save)
    # Only a fresh provider GET and transactional ownership check can re-enable payouts.
    return await status(service, auth)
