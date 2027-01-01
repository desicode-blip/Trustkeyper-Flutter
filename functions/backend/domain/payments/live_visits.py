"""Production visit operations. Payers never supply a payout destination."""
import hashlib
from backend.domain.payments import live_bank_changes, live_onboarding
from backend.domain.accounts.broker_access import PENNY_FIELDS, valid_bank_reference
from backend.domain.admin.holds import money_paused
from backend.domain.notifications.bank_alerts import queue_verified
from backend.domain.payments.finance.live_review import check_destination, validate_destination
from backend.domain.payments.finance.model import FinanceError, require, reference
from backend.domain.payments.visit_payments import VisitPaymentService, identifier, record
from backend.domain.tk2.tk2 import createTk2Service
from backend.shared.compat import resolve


def destination(document, broker):
    row = record(document)
    require(row.get("mode") == "live" and row.get("approved") is True
            and row.get("uid") == broker and row.get("role") == "broker"
            and row.get("ownershipVerified") is True and not row.get("verificationSuspended"),
            "The property agent must finish verified Route onboarding before taking payments.")
    require(valid_bank_reference(row), "Check bank verification before accepting a booking.")
    target = {k: row.get(k) for k in ("role", "uid", "accountId", "productId")}
    validate_destination(target)
    keys = PENNY_FIELDS if "legacyBankId" in row else ("settlementAccountId",)
    target.update({key: row[key] for key in keys})
    return target


def check_fee(amount):
    # A normal refund and a Route payment transfer each require 100 paise.
    # The tenant's 10% refund is the smallest nonzero amount in this policy.
    require(amount == 0 or amount >= 1000,
            "Use ₹0 for a free visit or at least ₹10 so a 10% refund can be processed.")


class LiveVisits(VisitPaymentService):
    mode = "live"

    def __init__(self, store, provider, **kwargs):
        require(provider.mode == "live", "Live provider required.")
        super().__init__(store, provider, **kwargs)

    async def onboard(self, auth, data):
        return await live_onboarding.submit(self, auth, data)

    async def change_bank(self, auth, data):
        return await live_bank_changes.change_bank(self, auth, data)

    async def bank_status(self, auth, data):
        if data.get("preferSaved") is True:
            uid, phone = self.identity(auth)

            async def saved(tx):
                profile = record(await tx.get("users/" + uid))
                if not live_onboarding.approved(profile):
                    return {"state": "profile"}
                if await money_paused(tx, uid):
                    return {"state": "paused"}
                row = record(await tx.get("tkLiveOnboarding/" + reference(uid)))
                manual = record(await tx.get("tkLiveBrokerReviews/" + uid))
                if row.get("state") != "verified" and (row or not manual):
                    return None
                # Only server-owned, active records can authorize navigation.
                # A missing or suspended beneficiary cannot be revived by a read.
                current = record(await tx.get("tkLiveBeneficiaries/" + uid))
                try:
                    target = destination(current, uid)
                except FinanceError:
                    return {"state": "review"}
                owner = record(await tx.get("tkLiveRouteOwners/" + target["accountId"]))
                if owner.get("uid") != uid or owner.get("mode") != "live":
                    return {"state": "review"}
                notice = {}
                if data.get("includeNotice") is True and type(current.get("bankNoticeMs")) is int:
                    notice["bankVerifiedAtMs"] = current["bankNoticeMs"]
                if manual:
                    if (row or manual.get("verifiedPhone") != phone
                            or not manual.get("reviewerUid") or manual["reviewerUid"] == uid
                            or current.get("reviewerUid") != manual["reviewerUid"]
                            or destination(manual, uid) != target):
                        return {"state": "review"}
                    return {"state": "verified", **notice}
                if (row.get("target") != target or (profile.get("phone")
                        and not live_onboarding.matches_phone(profile["phone"], phone))):
                    return {"state": "review"}
                return {"state": "verified", "last2": row.get("last2"),
                        "canEdit": "legacyBankId" not in target, **notice}

            result = await self.store.transaction(saved)
            if result is not None:
                return result
            if data.get("savedOnly") is True:
                return {"state": "pending"}
            result = await live_onboarding.status(self, auth)
            if result.get("state") == "verified" and data.get("includeNotice") is True:
                return await self.store.transaction(saved) or {"state": "pending"}
            return result
        return await live_onboarding.status(self, auth)

    async def verify_broker(self, auth, data):
        """Broker can activate only an independently reviewed, preassigned destination."""
        uid, phone = self.identity(auth)
        path = "tkLiveBrokerReviews/" + reference(uid)
        reviewed = record(await self.store.read(path))
        require("legacyBankId" not in reviewed, "Legacy banks require broker-owned onboarding.")
        target = destination(reviewed, uid)
        require(reviewed.get("reviewerUid") and reviewed["reviewerUid"] != uid
                and reviewed.get("verifiedPhone") == phone, "An independent review is required.")
        require(await check_destination(self.provider, target) == "verified_provider_destination",
                "Razorpay has not verified this payout bank.")
        owner_path = "tkLiveRouteOwners/" + target["accountId"]
        dest_path = "tkLiveBeneficiaries/" + uid

        async def activate(tx):
            await live_onboarding.eligible(tx, uid)
            current = record(await tx.get(path))
            owner = record(await tx.get(owner_path))
            previous = record(await tx.get(dest_path))
            require(all(current.get(k) == reviewed.get(k) for k in
                        (*target, "reviewerUid", "verifiedPhone", "approved", "ownershipVerified", "mode"))
                    and (not owner or owner.get("uid") == uid)
                    and (not previous or destination(previous, uid) == target)
                    and not await money_paused(tx, uid),
                    "This payout account needs independent review.")
            tx.set(owner_path, {"uid": uid, "mode": "live"})
            now = self.now()
            notice = ({k: previous[k] for k in ("bankNotice", "bankNoticeMs") if k in previous}
                      if previous else queue_verified(tx, uid, now))
            tx.set(dest_path, {**target, "approved": True, "mode": "live", "ownershipVerified": True,
                               "verifiedAtMs": now, "reviewerUid": reviewed["reviewerUid"], **notice})
            return {"verified": True}
        return await self.store.transaction(activate)

    async def broker_tools(self, uid):
        async def read(tx):
            await live_onboarding.eligible(tx, uid)
            return destination(await tx.get("tkLiveBeneficiaries/" + reference(uid)), uid)
        return await self.store.transaction(read)

    async def history(self, auth, data):
        uid, _ = self.identity(auth)
        if data.get("broker") is True:
            await self.broker_tools(uid)
        rows = await self.store.history(uid, data.get("broker") is True)
        role = "brokerUid" if data.get("broker") is True else "customerUid"
        return {"visits": [{"visitId": key, "at": row.get("at"),
                            "listingId": row.get("listingId"), "title": row.get("listingTitle"),
                            "underReview": row.get("brokerAbsence") == "reported",
                            "status": row.get("status"), "fee": row.get("fee")}
                           for key, row in rows if row.get(role) == uid
                           and row.get("paymentMode") in ("live", "free")]}

    async def my_listings(self, auth, data):
        uid, _ = self.identity(auth)
        await self.broker_tools(uid)
        rows = await self.store.listings(uid)
        return {"listings": [{"listingId": key, "title": row["title"], "fee": row["fee"]}
                              for key, row in rows if row.get("active") is True
                              and row.get("brokerUid") == uid and row.get("title") and not row.get("id")]}

    async def listing(self, auth, data):
        self.identity(auth)
        listing_id = identifier(data.get("listingId"))
        row = record(await self.store.read("tk2Listings/" + listing_id))
        require(row.get("active") is True and row.get("brokerUid"), "This listing is unavailable.")
        return {"listingId": listing_id, "fee": row["fee"], "title": row.get("t") or row.get("title", ""),
                "isBroker": row.get("brokerUid") == auth["uid"],
                "mode": "live"}

    async def publish(self, auth, data):
        uid, _ = self.identity(auth)
        listing_id = identifier(data.get("listingId"))
        fee, title = data.get("fee"), data.get("title")
        require(type(fee) is int and 0 <= fee <= 500 and isinstance(title, str)
                and 2 <= len(title.strip()) <= 100, "Check the listing title and whole rupee fee.")
        if data.get("active", True) is True:
            check_fee(fee * 100)
        path = "tk2Listings/" + listing_id

        async def save(tx):
            old = record(await tx.get(path))
            require(not old or old.get("brokerUid") == uid, "This listing belongs to another property agent.",
                    "permission-denied")
            require(not old.get("id"), "Manage this listing from Properties.")
            await live_onboarding.eligible(tx, uid)
            destination(await tx.get("tkLiveBeneficiaries/" + reference(uid)), uid)
            if data.get("active", True) is not True:
                require(old, "Listing unavailable.")
                require(not await self.store.open_checkout(tx, listing_id, self.now()),
                        "A tenant checkout is still open. Keep the link active and refresh visits before closing.")
            fields = {"title": title.strip(), "fee": fee, "brokerUid": uid,
                      "active": data.get("active", True) is True, "updatedAtMs": self.now()}
            if old:
                tx.update(path, fields)
            else:
                tx.set(path, fields)
            return {"listingId": listing_id, "active": fields["active"], "fee": fee}
        return await self.store.transaction(save)

    async def begin(self, auth, data):
        uid, _ = self.identity(auth)
        listing_id = identifier(data.get("listingId"))
        request = identifier(data.get("requestId"))
        ref = hashlib.sha256(f"{uid}:{request}".encode()).hexdigest()[:32]
        prior = record(await self.store.read("tk2VisitPayments/" + ref))
        expected = data.get("expectedAmountPaise")
        require(type(expected) is int and 0 <= expected <= 50000,
                "Review the payable fee before booking.")
        target = None
        if prior:
            require(prior.get("mode") == "live" and prior.get("customerUid") == uid,
                    "This order belongs to another environment.")
        if not prior:
            row = record(await self.store.read("tk2Listings/" + listing_id))
            broker = reference(row.get("brokerUid"))
            require(row.get("active") is True, "This property is no longer available.")
            require(broker != uid, "Use a separate tenant account.")
            require(type(row.get("fee")) is int and row["fee"] * 100 == expected,
                    "The fee changed. Review the listing before paying.")
            check_fee(expected)
            target = await self.broker_tools(broker)
            require(await check_destination(self.provider, target) == "verified_provider_destination",
                    "The property agent payment destination is not ready.")
        return await super().begin(auth, {**data, "_verified": target, "_payer": uid})

    async def reservation_fields(self, tx, listing, data, payment_id):
        broker, amount = reference(listing["brokerUid"]), listing["fee"] * 100
        require(amount == data["expectedAmountPaise"] and listing.get("active") is True,
                "The fee changed. Reopen the listing.")
        # Across tabs and devices, only one payment can own the same visit slot.
        slot = hashlib.sha256(f"{data['listingId']}:{data['at']}:{data['_payer']}".encode()).hexdigest()
        slot_path = "tkLiveVisitSlots/" + slot
        previous = record(await tx.get(slot_path))
        if previous:
            old = record(await tx.get("tk2VisitPayments/" + previous["paymentId"]))
            booked = record(await tx.get("tk2Visits/" + previous["paymentId"]))
            require(old.get("state") == "abandoned" or booked.get("status") in (
                "customerCancelled", "cancelled"), "Check your existing booking before paying again.")
        target = destination(await tx.get("tkLiveBeneficiaries/" + broker), broker)
        await live_onboarding.eligible(tx, broker)
        check_fee(amount)
        require(target == data["_verified"] and not await money_paused(tx, broker),
                "This property agent cannot receive payments right now.")
        tx.set(slot_path, {"paymentId": payment_id})
        snapshot = {"listingTitle": listing.get("t") or listing.get("title", "")}
        if not amount:
            return snapshot
        tx.set("tkLiveVisitQueue/" + payment_id, {"dueAtMs": self.now() + 300000, "kind": "capture"})
        return {**snapshot, "route": target}

    async def complete(self, auth, data):
        uid, _ = self.identity(auth)
        await self.broker_tools(uid)
        identifier(data.get("visitId"))
        visit = record(await self.store.read("tk2Visits/" + data["visitId"]))
        require(visit.get("paymentMode") in ("live", "free"), "Visit unavailable.")
        service = createTk2Service({"store": self.store, "now": self.now})
        return await resolve(service["confirmVisit"](auth, data))

    async def receipt(self, auth, data):
        uid, _ = self.identity(auth)
        ref = identifier(data.get("visitId"))
        visit = record(await self.store.read("tk2Visits/" + ref))
        require(visit.get("paymentMode") in ("live", "free") and uid in
                (visit.get("brokerUid"), visit.get("customerUid")), "Visit unavailable.", "permission-denied")
        if uid == visit["brokerUid"]:
            await self.broker_tools(uid)
        fields = ("listingTitle", "status", "fee", "amountPaise", "paymentStatus", "brokerAbsence", "at",
                  "refundStatus", "refundAmountPaise", "settlementStatus", "brokerEntitlementPaise",
                  "commissionPaise", "penaltyVisit", "penaltyVisitOwed", "remainingPenaltyVisits")
        result = {k: visit[k] for k in fields if k in visit}
        if (uid == visit["customerUid"] and visit["status"] == "booked"
                and visit.get("brokerAbsence") != "reported"):
            result["code"] = record(await self.store.read(f"tk2Visits/{ref}/secret/code")).get("code")
        return {**result, "id": ref, "mode": "live", "isBroker": uid == visit["brokerUid"]}

    async def recover_capture(self, ref):
        payment = record(await self.store.read("tk2VisitPayments/" + ref))
        require(payment.get("mode") == "live" and payment.get("id") == ref,
                "Check the booking reference.")
        if payment["state"] == "captured":
            return
        await self._recover_order(payment)
        payment = record(await self.store.read("tk2VisitPayments/" + ref))
        if payment.get("orderId"):
            rows = await self.provider.order_payments(payment["orderId"])
            captured = [p for p in rows if p.get("status") == "captured"]
            require(len(captured) <= 1, "Multiple captures require review.")
            if captured:
                await self._capture(ref, captured[0])
