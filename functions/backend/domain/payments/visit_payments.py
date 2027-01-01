"""Server-owned visit checkout. All amounts are integer INR paise.

Payment capture, visit completion, refund and broker settlement are separate
states. Test captures never establish a live payout or a verified beneficiary.
"""

import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

from backend.domain.accounts.broker_access import broker_approved
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.admin.holds import BOOKINGS_STOPPED, bookings_stopped
from backend.domain.payments import visit_policy
from backend.domain.payments.finance.model import cut
from backend.domain.payments.finance.visit_bridge import enqueue_earned_visit
from backend.shared.compat import DomainError
from backend.domain.notifications.reminders import queue_visit


class VisitPaymentError(DomainError):
    pass


class RefundAccessDenied(VisitPaymentError):
    def __init__(self):
        super().__init__("failed-precondition", "Razorpay denied refund access.")


class RefundBalanceLow(VisitPaymentError):
    def __init__(self):
        super().__init__("unavailable", "Refund awaiting merchant funds.")


def fail(code, message):
    raise VisitPaymentError(code, message)


def record(value):
    return value if isinstance(value, dict) else {}


def identifier(value, label="reference"):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        fail("invalid-argument", f"Invalid {label}.")
    return value


def verify_signature(raw, signature, secret):
    if not isinstance(signature, str) or not re.fullmatch(
        r"[a-fA-F0-9]{64}", signature
    ):
        fail("permission-denied", "Payment signature could not be verified.")
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature.lower()):
        fail("permission-denied", "Payment signature could not be verified.")


def gateway_cost(gateway, amount):
    """Razorpay fee already includes tax. Unknown is different from zero."""
    fee, tax = gateway.get("fee"), gateway.get("tax", 0)
    if type(fee) is not int or type(tax) is not int or not 0 <= tax <= fee <= amount:
        return {}
    return {"gatewayFeePaise": fee, "gatewayTaxPaise": tax}


def completion_fields(visit):
    """Called in the same transaction that verifies the private visit code."""
    if visit.get("paymentVersion") != 1:
        return {}  # Historical pilot visits remain explicitly unverified.
    if visit.get("paymentStatus") not in ("captured", "free"):
        fail("failed-precondition", "A verified payment is required for this visit.")
    amount = visit.get("amountPaise", 0)
    if not amount:
        return {"brokerEntitlementPaise": 0, "settlementStatus": "not_required"}
    if visit.get("allocationPolicy") == visit_policy.POLICY:
        _, broker, platform = visit_policy.split(amount, "done", visit.get("penaltyAppliedPaise", 0))
        return {"commissionPaise": platform, "brokerEntitlementPaise": broker,
                "settlementStatus": ("pending" if visit.get("paymentMode") == "live" else "test_only") if broker else "not_required"}
    fee = visit.get("gatewayFeePaise")
    known = type(fee) is int and 0 <= fee <= amount
    earned = amount - fee if known else 0
    commission = cut(earned, visit.get("commissionBps"))
    return {
        "allocationPolicy": "net_gateway_v1",
        **({"commissionPaise": commission} if known and visit.get("commissionBps") is not None else {}),
        "brokerEntitlementPaise": earned - commission,
        "settlementStatus": "fee_pending" if not known else (
            "test_only" if earned > commission else "not_required"
        ),
    }


class VisitPaymentService:
    mode = "test"

    async def reservation_fields(self, tx, listing, data, payment_id):
        return {}

    def __init__(self, store, provider, *, now=None, code=None):
        self.store = store
        self.provider = provider
        self.now = now or (lambda: int(time.time() * 1000))
        self.code = code or (lambda: f"{secrets.randbelow(10000):04d}")

    @staticmethod
    def identity(auth):
        auth = record(auth)
        if not auth.get("uid"):
            fail("unauthenticated", "Sign in with your phone to book a visit.")
        phone = verifiedPhone(auth)
        if not phone:
            fail("permission-denied", "Verify your own phone before booking.")
        return auth["uid"], phone

    def owned(self, payment, uid):
        if not payment or payment.get("customerUid") != uid or payment.get("mode") != self.mode:
            fail("permission-denied", "This payment does not belong to your account.")

    async def begin(self, auth, data):
        uid, phone = self.identity(auth)
        data = record(data)
        request_id = identifier(data.get("requestId"), "booking reference")
        listing_id = identifier(data.get("listingId"), "property")
        at = data.get("at")
        name = data.get("name")
        if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
            fail("invalid-argument", "Enter your name (2–100 characters).")
        if type(at) is not int or not 0 < at < 10**14:
            fail("invalid-argument", "Choose a valid visit time.")
        payment_id = hashlib.sha256(f"{uid}:{request_id}".encode()).hexdigest()[:32]
        path = f"tk2VisitPayments/{payment_id}"
        now = self.now()
        code = self.code()

        async def reserve(tx):
            existing = record(await tx.get(path))
            if existing:
                self.owned(existing, uid)
                if self.mode == "live" and (existing.get("mode") != self.mode
                        or existing.get("amountPaise") != data.get("expectedAmountPaise")):
                    fail("failed-precondition", "Check your earlier payment before changing the fee.")
                if existing["state"] == "abandoned":
                    fail(
                        "failed-precondition",
                        "This checkout was cancelled. Start a new booking.",
                    )
                if existing["listingId"] != listing_id or existing["at"] != at:
                    fail(
                        "failed-precondition",
                        "Check your earlier payment before changing the visit.",
                    )
                return existing, False
            listing = record(await tx.get(f"tk2Listings/{listing_id}"))
            limits_path = f"tk2VisitPaymentLimits/{uid}"
            limits = record(await tx.get(limits_path))
            if not listing or listing.get("active", True) is not True:
                fail("failed-precondition", "This home is no longer accepting visits.")
            broker = listing.get("brokerUid")
            if await bookings_stopped(tx, broker):
                fail("failed-precondition", BOOKINGS_STOPPED)
            fee = listing.get("fee")
            if (
                not broker
                or broker == uid
                or type(fee) is not int
                or not 0 <= fee <= 500
            ):
                fail(
                    "failed-precondition", "The property's visit fee must be reviewed."
                )
            self._validate_time(listing, at, now)
            window = limits.get("windowAtMs", 0)
            count = limits.get("count", 0) if now - window < 600_000 else 0
            if count >= 10:
                fail(
                    "resource-exhausted",
                    "Too many booking attempts. Try again in ten minutes.",
                )
            extra = await self.reservation_fields(tx, listing, data, payment_id)
            payment = {
                **extra,
                **({"allocationPolicy": visit_policy.POLICY, "commissionBps": visit_policy.BPS} if fee else {}),
                "id": payment_id,
                "version": 1,
                "mode": self.mode,
                "currency": "INR",
                "listingId": listing_id,
                "brokerUid": broker,
                "customerUid": uid,
                "customerPhone": phone,
                "customerName": name.strip(),
                "at": at,
                "amountPaise": fee * 100,
                "fee": fee,
                "receipt": f"v_{payment_id}",
                "state": "creating" if fee else "free",
                "createdAtMs": now,
            }
            tx.set(
                limits_path,
                {"windowAtMs": window if count else now, "count": count + 1},
            )
            tx.set(path, payment)
            if not fee:
                self._write_visit(tx, payment, code, now)
            return payment, True

        payment, created = await self.store.transaction(reserve)
        if created and payment["amountPaise"]:
            # Persist the operation first. Never repeat this POST after ambiguity.
            order = await self.provider.create_order(
                {
                    "amount": payment["amountPaise"],
                    "currency": "INR",
                    "partial_payment": False,
                    "receipt": payment["receipt"],
                    "notes": {
                        "tk2_payment_id": payment_id,
                        "purpose": "visit_fee_" + self.mode,
                    },
                }
            )
            await self._bind_order(payment_id, order)
        return await self.status(auth, {"paymentId": payment_id})

    @staticmethod
    def _validate_time(listing, at, now):
        if not now + 3_600_000 <= at <= now + 366 * 86_400_000:
            fail(
                "invalid-argument", "Book at least one hour ahead and within one year."
            )
        local = datetime.fromtimestamp(
            at / 1000, timezone(timedelta(hours=5, minutes=30))
        )
        saved = listing.get("vd", "all")
        days = {
            "all": set(range(1, 8)),
            "weekdays": set(range(1, 6)),
            "weekends": {6, 7},
        }
        allowed = days.get(saved)
        if allowed is None:
            allowed = {
                int(day)
                for day in str(saved).split(",")
                if day in "1234567" and len(day) == 1
            }
        minute = local.hour * 60 + local.minute
        if (
            local.isoweekday() not in allowed
            or not listing.get("vf", 7) * 60 <= minute <= listing.get("vt", 23) * 60
        ):
            fail(
                "invalid-argument",
                "Choose a time within the property's visiting hours (India time).",
            )

    async def _bind_order(self, payment_id, order):
        async def bind(tx):
            path = f"tk2VisitPayments/{payment_id}"
            payment = record(await tx.get(path))
            if not payment:
                fail("not-found", "Booking reference not found.")
            if (
                not re.fullmatch(r"order_[A-Za-z0-9]+", str(order.get("id", "")))
                or order.get("receipt") != payment["receipt"]
                or order.get("amount") != payment["amountPaise"]
                or order.get("currency") != "INR"
            ):
                fail(
                    "failed-precondition",
                    "The gateway order does not match this booking.",
                )
            if payment.get("orderId") and payment["orderId"] != order["id"]:
                fail("failed-precondition", "More than one order needs manual review.")
            tx.update(
                path,
                {
                    "orderId": order["id"],
                    "state": payment["state"]
                    if payment["state"] in ("captured", "free", "abandoned")
                    else "ready",
                },
            )
            tx.set(f"tk2VisitOrders/{order['id']}", {"paymentId": payment_id})

        await self.store.transaction(bind)

    async def _recover_order(self, payment):
        if payment.get("orderId") or not payment.get("amountPaise"):
            return
        orders = await self.provider.find_orders(payment["receipt"])
        if len(orders) > 1:
            fail("failed-precondition", "Multiple gateway orders need manual review.")
        if orders:
            await self._bind_order(payment["id"], orders[0])

    async def status(self, auth, data):
        uid, _ = self.identity(auth)
        data = record(data)
        payment_id = data.get("paymentId")
        if payment_id is None:
            request_id = identifier(data.get("requestId"), "booking reference")
            payment_id = hashlib.sha256(f"{uid}:{request_id}".encode()).hexdigest()[:32]
        identifier(payment_id, "payment")
        payment = record(await self.store.read(f"tk2VisitPayments/{payment_id}"))
        self.owned(payment, uid)
        await self._recover_order(payment)
        payment = record(await self.store.read(f"tk2VisitPayments/{payment_id}"))
        if payment.get("orderId") and payment["state"] != "captured":
            payments = await self.provider.order_payments(payment["orderId"])
            captured = [p for p in payments if p.get("status") == "captured"]
            if len(captured) > 1:
                fail(
                    "failed-precondition",
                    "Multiple captures need payment support review.",
                )
            if captured:
                await self._capture(payment_id, captured[0])
        visit = record(await self.store.read(f"tk2Visits/{payment_id}"))
        if visit.get("refundStatus") == "pending":
            await self._refund(payment_id, visit)
        return await self._view(payment_id, include_code=True)

    async def confirm(self, auth, data):
        uid, _ = self.identity(auth)
        data = record(data)
        payment_id = identifier(data.get("paymentId"), "payment")
        path = f"tk2VisitPayments/{payment_id}"
        payment = record(await self.store.read(path))
        self.owned(payment, uid)
        gateway_id = identifier(data.get("gatewayPaymentId"), "gateway payment")
        if not payment.get("orderId"):
            fail("failed-precondition", "Check payment status before continuing.")
        verify_signature(
            f"{payment['orderId']}|{gateway_id}".encode(),
            data.get("signature"),
            self.provider.key_secret,
        )
        gateway = await self.provider.payment(gateway_id)
        if gateway.get("status") == "captured":
            await self._capture(payment_id, gateway)
        return await self.status(auth, {"paymentId": payment_id})

    def _write_visit(self, tx, payment, code, now, gateway_id="", cost=None):
        visit = {
            key: payment[key]
            for key in (
                "listingId",
                "brokerUid",
                "customerUid",
                "customerName",
                "customerPhone",
                "at",
                "fee",
                "amountPaise",
            )
        }
        visit.update(
            {
                **({"listingTitle": payment["listingTitle"]} if "listingTitle" in payment else {}),
                "status": "booked",
                "createdAt": self.store.timestamp(),
                "createdAtMs": now,
                **{key: payment[key] for key in ("commissionBps", "commissionRevision", "allocationPolicy") if key in payment},
                "paymentVersion": 1,
                "paymentReference": payment["id"],
                "paymentMode": self.mode if payment["amountPaise"] else "free",
                "paymentStatus": "captured" if payment["amountPaise"] else "free",
                "gatewayPaymentId": gateway_id,
                **(cost or {}),
                "brokerEntitlementPaise": 0,
                "settlementStatus": "not_due",
                "refundStatus": "not_required",
            }
        )
        if payment["state"] == "abandoned":
            visit.update(
                {
                    "status": "cancelled",
                    "refundStatus": "pending",
                    "refundAmountPaise": payment["amountPaise"],
                    "refundCheckAtMs": now + 300_000,
                    "changedAtMs": now,
                }
            )
        if self.mode == "live" and visit["refundStatus"] == "pending":
            tx.set("tkLiveVisitQueue/" + payment["id"], {"kind": "refund", "dueAtMs": now + 300000})
        queue_visit(tx, payment["id"], visit, now)
        tx.set(f"tk2Visits/{payment['id']}", visit)
        if visit["status"] == "booked":
            tx.set(f"tk2Visits/{payment['id']}/secret/code", {"code": code})

    async def _capture(self, payment_id, gateway):
        gateway_id = identifier(gateway.get("id"), "gateway payment")
        code = self.code()

        async def capture(tx):
            path = f"tk2VisitPayments/{payment_id}"
            payment = record(await tx.get(path))
            used = record(await tx.get(f"tk2VisitCaptures/{gateway_id}"))
            listing = record(
                await tx.get(f"tk2Listings/{payment.get('listingId', 'missing')}")
            )
            if not payment or payment.get("mode") != self.mode or (
                gateway.get("order_id") != payment.get("orderId")
                or gateway.get("amount") != payment["amountPaise"]
                or gateway.get("currency") != "INR"
                or gateway.get("status") != "captured"
                or gateway.get("captured") is not True
            ):
                fail(
                    "failed-precondition", "Payment capture does not match this visit."
                )
            if used and used.get("paymentId") != payment_id:
                fail(
                    "failed-precondition",
                    "This capture is already assigned to another visit.",
                )
            if payment["state"] == "captured":
                if payment.get("gatewayPaymentId") != gateway_id:
                    fail(
                        "failed-precondition",
                        "An additional payment needs manual review.",
                    )
                return
            if gateway.get("amount_refunded", 0) != 0:
                fail(
                    "failed-precondition", "A refunded capture cannot book a new visit."
                )
            if (
                not listing
                or listing.get("active", True) is not True
                or listing.get("brokerUid") != payment["brokerUid"]
                or payment["at"] <= self.now()
            ):
                payment = {**payment, "state": "abandoned"}
            tx.update(
                path,
                {
                    "state": "captured",
                    "gatewayPaymentId": gateway_id,
                    "capturedAtMs": self.now(),
                },
            )
            tx.set(f"tk2VisitCaptures/{gateway_id}", {"paymentId": payment_id})
            self._write_visit(
                tx, payment, code, self.now(), gateway_id,
                gateway_cost(gateway, payment["amountPaise"]),
            )

        await self.store.transaction(capture)
        visit = record(await self.store.read(f"tk2Visits/{payment_id}"))
        if visit.get("refundStatus") == "pending":
            await self._refund(payment_id, visit)

    async def _view(self, payment_id, *, include_code=False):
        payment = record(await self.store.read(f"tk2VisitPayments/{payment_id}"))
        result = {
            key: payment.get(key)
            for key in ("id", "state", "mode", "amountPaise", "currency")
        }
        if payment.get("state") in ("captured", "free"):
            visit = record(await self.store.read(f"tk2Visits/{payment_id}"))
            result["visit"] = {
                **visit,
                "id": payment_id,
                "createdAt": visit.get("createdAtMs", 0),
            }
            if include_code and visit.get("status") == "booked" and visit.get("brokerAbsence") != "reported":
                result["visit"]["code"] = record(
                    await self.store.read(f"tk2Visits/{payment_id}/secret/code")
                ).get("code", "")
        elif payment.get("orderId") and payment["state"] != "abandoned":
            result["checkout"] = {
                "key": self.provider.key_id,
                "order_id": payment["orderId"],
                "amount": payment["amountPaise"],
                "currency": "INR",
                "name": "TrustKeyper",
                "description": "Visit fee · TEST MODE",
                # Sandbox contact data must not expose customer identities to
                # other test integrations on the shared merchant account.
                "prefill": {
                    "name": "TrustKeyper Test Customer",
                    "contact": "9000090000",
                    "email": "test@example.invalid",
                },
                "readonly": {"name": True, "contact": True, "email": True},
            }
            if self.mode == "live":
                result["checkout"].pop("prefill")
                result["checkout"].pop("readonly")
                result["checkout"]["description"] = "TrustKeyper property visit"
        return result

    async def abandon(self, auth, data):
        uid, _ = self.identity(auth)
        request_id = identifier(record(data).get("requestId"), "booking reference")
        payment_id = hashlib.sha256(f"{uid}:{request_id}".encode()).hexdigest()[:32]

        async def abandon(tx):
            path = f"tk2VisitPayments/{payment_id}"
            payment = record(await tx.get(path))
            if payment:
                self.owned(payment, uid)
                if payment["state"] in ("captured", "free"):
                    fail(
                        "failed-precondition",
                        "This visit is already booked. Open it to cancel under the visit policy.",
                    )
                tx.update(path, {"state": "abandoned"})
            else:
                # A tombstone blocks a delayed begin request after its client timed out.
                tx.set(
                    path,
                    {
                        "id": payment_id,
                        "customerUid": uid,
                        "state": "abandoned",
                        "mode": self.mode,
                    },
                )

        await self.store.transaction(abandon)
        return {"state": "abandoned"}

    async def cancel(self, auth, data):
        data = record(data)
        action = data.get("status")
        reviewing = action in ("confirmBrokerAbsent", "rejectBrokerAbsent")
        if reviewing:
            from backend.domain.admin.portal import AdminError, AdminPortal
            try:
                uid = (await AdminPortal(self.store).admin(auth))["uid"]
            except AdminError as error:
                fail(error.code, error.message)
        else:
            uid, _ = self.identity(auth)
        visit_id = identifier(data.get("visitId"), "visit")
        now = self.now()

        async def cancel(tx):
            path = f"tk2Visits/{visit_id}"
            visit = record(await tx.get(path))
            if reviewing:
                if not visit or uid in (visit.get("customerUid"), visit.get("brokerUid")):
                    fail("permission-denied", "An independent admin must review this visit.")
            elif uid not in (visit.get("customerUid"), visit.get("brokerUid")):
                fail("permission-denied", "This is not your visit.")
            if visit.get("paymentMode") not in (self.mode, "free"):
                fail("failed-precondition", "Payment environment mismatch.")
            if uid == visit.get("brokerUid") and getattr(tx, "requires_live_bank", False) is True:
                if not await broker_approved(tx, uid, await tx.get("users/" + uid)):
                    fail("permission-denied", "Complete property agent and bank verification in Payments.")
            if visit.get("paymentVersion") != 1:
                fail(
                    "failed-precondition",
                    "This historical pilot visit has no gateway payment.",
                )
            if reviewing and visit.get("brokerAbsence") != "reported":
                if visit.get("brokerAbsence") == "confirmed" and action == "confirmBrokerAbsent":
                    return visit
                fail("failed-precondition", "No open report for this visit.")
            if visit["status"] != "booked":
                if visit["status"] in (
                    "cancelled",
                    "customerCancelled",
                    "customerCancelledLate",
                    "noShow",
                ):
                    return visit
                fail("failed-precondition", "The completed visit cannot be cancelled.")
            amount = visit["amountPaise"]
            gross = visit.get("allocationPolicy") == visit_policy.POLICY
            report = {}
            if action == "reportBrokerAbsent":
                if not gross or uid != visit["customerUid"] or now < visit["at"] + 900_000:
                    fail("failed-precondition", "Only the tenant can report a missing property agent after 15 minutes.")
                if visit.get("brokerAbsence") == "reported":
                    return visit
                if visit.get("brokerAbsence"):
                    fail("failed-precondition", "This visit was already reviewed.")
                report = {"brokerAbsence": "reported", "brokerReportedAtMs": now}
                tx.update(path, report)
                queue_visit(tx, visit_id, {**visit, **report}, now)
                return {**visit, **report}
            if reviewing:
                if not gross or now < visit["at"] + 900_000:
                    fail("failed-precondition", "This visit cannot be reviewed.")
                decision = "confirmed" if action == "confirmBrokerAbsent" else "rejected"
                report = {"brokerAbsence": decision, "brokerReviewedAtMs": now}
                if decision == "rejected":
                    tx.set(f"tk2VisitAbsenceReviews/{visit_id}", {**report, "adminUid": uid})
                    tx.update(path, report)
                    queue_visit(tx, visit_id, {**visit, **report}, now)
                    return {**visit, **report}
                status = "cancelled"
            elif visit.get("brokerAbsence") == "reported" and not (
                uid == visit["brokerUid"] and action == "cancelled"
            ):
                fail("failed-precondition", "A property agent absence report is under review.")
            elif uid == visit["brokerUid"]:
                status = data.get("status")
                if visit.get("brokerAbsence") == "reported":
                    report = {"brokerAbsence": "acknowledged"}
                if status not in ("cancelled", "noShow"):
                    fail("invalid-argument", "Choose cancel or did not come.")
                if status == "noShow" and now < visit["at"] + 900_000:
                    fail(
                        "failed-precondition",
                        "Wait until fifteen minutes after the visit.",
                    )
            else:
                if action not in ("cancelled", "customerCancelled", "customerCancelledLate"):
                    fail("invalid-argument", "Choose a tenant cancellation.")
                status = ("customerCancelled" if gross or now < visit["createdAtMs"] + 300_000
                          else "customerCancelledLate")
            penalty = {}
            if gross:
                refund, entitlement, commission = visit_policy.split(amount, status)
                penalty = await visit_policy.penalty(tx, visit, status, now)
            else:
                # Honor the terms attached to already booked legacy visits.
                refund = amount if status == "cancelled" else 0
                if status == "customerCancelled":
                    refund = amount - (amount * 2 + 50) // 100
                entitlement = amount // 2 if status == "noShow" else 0
                commission = cut(entitlement, visit.get("commissionBps"))
                entitlement -= commission
            if reviewing:
                tx.set(f"tk2VisitAbsenceReviews/{visit_id}", {**report, "adminUid": uid})
            fields = {
                **report, **penalty,
                **({"commissionPaise": commission} if visit.get("commissionBps") is not None else {}),
                "status": status,
                "updatedAt": self.store.timestamp(),
                "changedAtMs": now,
                "refundAmountPaise": refund,
                "refundStatus": "pending" if refund else "not_required",
                **({"refundCheckAtMs": now + 300_000} if refund else {}),
                "brokerEntitlementPaise": entitlement,
                "settlementStatus": ("pending" if self.mode == "live" else "test_only") if entitlement else "not_due",
            }
            if self.mode == "live" and refund:
                tx.set("tkLiveVisitQueue/" + visit_id, {"kind": "refund", "dueAtMs": now + 300000})
            tx.update(path, fields)
            queue_visit(tx, visit_id, {**visit, **fields}, now)
            enqueue_earned_visit(tx, visit_id, {**visit, **fields}, now)
            return {**visit, **fields}

        visit = await self.store.transaction(cancel)
        if visit.get("refundAmountPaise", 0):
            await self._refund(visit_id, visit)
        if reviewing:
            return {"reviewed": True}
        return await self._view(visit_id)

    async def _refund(self, visit_id, visit, *, recovery=False):
        if visit.get("refundStatus") == "processed":
            return
        if not recovery and not visit.get("refundId") and visit.get("refundIssue") and visit.get("refundCheckAtMs", 0) > self.now():
            return
        try:
            await self._confirm_refund(visit_id, visit, recovery=recovery)
        except RefundBalanceLow:
            # No refund was accepted. Keep the original amount and receipt for recovery.
            await self._defer_refund(visit_id, "insufficient_balance")
        except RefundAccessDenied:
            # Cancellation is already committed. Report the refund separately.
            await self._defer_refund(visit_id, "provider_access_denied")
        except VisitPaymentError as exc:
            if recovery or exc.code != "unavailable":
                raise
            await self._defer_refund(visit_id, "retry")

    async def _defer_refund(self, visit_id, issue):
        async def update(tx):
            path = "tk2Visits/" + visit_id
            latest = record(await tx.get(path))
            if latest.get("refundStatus") != "pending" or latest.get("refundId"):
                return
            attempts = min(5, latest.get("refundChecks", 0) + 1)
            delay = min(3600_000, 300_000 * 2 ** (attempts - 1))
            if issue == "review":
                delay = 86400_000
            tx.update(path, {"refundCheckAtMs": self.now() + delay,
                             "refundChecks": attempts, "refundIssue": issue})
        await self.store.transaction(update)

    async def recover_refund(self, visit_id):
        """Claim a due refund without relying on a customer reopening the app."""
        identifier(visit_id)
        async def claim(tx):
            path = "tk2Visits/" + visit_id
            visit = record(await tx.get(path))
            states = ("pending", "failed") if self.mode == "live" else ("pending",)
            if visit.get("refundCheckAtMs", 10**15) > self.now() or visit.get("refundStatus") not in states:
                return
            payment = record(await tx.get("tk2VisitPayments/" + visit_id))
            amount = visit.get("amountPaise")
            refund = visit.get("refundAmountPaise")
            outcome = visit.get("status")
            valid = (visit.get("paymentVersion") == 1 and visit.get("paymentMode") == payment.get("mode") == self.mode
                     and visit.get("paymentReference") == visit_id and payment.get("id") == visit_id
                     and visit.get("paymentStatus") == payment.get("state") == "captured"
                     and payment.get("currency") == "INR" and visit.get("gatewayPaymentId")
                     and type(amount) is int and type(refund) is int and 0 < refund <= amount <= 50000
                     and all(visit.get(k) == payment.get(k) for k in
                             ("gatewayPaymentId", "amountPaise", "customerUid", "brokerUid", "allocationPolicy")))
            if valid and visit.get("allocationPolicy") == visit_policy.POLICY:
                valid = (outcome in ("cancelled", *visit_policy.TENANT_CANCEL)
                         and visit_policy.split(amount, outcome)[0] == refund)
            elif valid:
                valid = ((outcome == "cancelled" and refund == amount) or
                         (outcome == "customerCancelled" and refund == amount - (amount * 2 + 50) // 100))
            if not valid:
                tx.update(path, {"refundCheckAtMs": 10**15, "refundIssue": "review"})
                return
            tx.update(path, {"refundCheckAtMs": self.now() + 300_000})
            return visit

        visit = await self.store.transaction(claim)
        if visit:
            try:
                await self._refund(visit_id, visit, recovery=True)
            except VisitPaymentError as exc:
                await self._defer_refund(visit_id, "retry" if exc.code == "unavailable" else "review")

    async def _confirm_refund(self, visit_id, visit, *, recovery=False):
        # Persisted visit ID and cancellation amount identify this one refund.
        key = f"vr_{visit_id}"
        refund_id = visit.get("refundId")
        if not refund_id and (self.mode == "live" or recovery or visit.get("refundIssue")):
            if self.mode == "live":
                if await self.provider.transfers(visit["gatewayPaymentId"]):
                    fail("failed-precondition", "Review existing transfers before refunding.")
            # A response may have been lost. Never post over an unrelated refund.
            rows = await self.provider.payment_refunds(visit["gatewayPaymentId"])
            if rows:
                if len(rows) != 1 or record(rows[0]).get("receipt") != key:
                    fail("failed-precondition", "Review refund history before retrying.")
                refund_id = identifier(rows[0].get("id"), "refund")
            else:
                capture = await self.provider.payment(visit["gatewayPaymentId"])
                if (capture.get("id") != visit["gatewayPaymentId"] or capture.get("amount") != visit["amountPaise"]
                        or capture.get("amount_refunded") != 0 or capture.get("status") != "captured"
                        or capture.get("captured") is not True or capture.get("currency") != "INR"):
                    fail("failed-precondition", "Review the original payment before retrying.")
        if refund_id:
            refund = await self.provider.refund(refund_id)
        else:
            refund = await self.provider.create_refund(
                visit["gatewayPaymentId"], visit["refundAmountPaise"], key
            )
        if (
            (refund_id and refund.get("id") != refund_id)
            or refund.get("payment_id") != visit["gatewayPaymentId"]
            or refund.get("amount") != visit["refundAmountPaise"]
            or refund.get("currency") != "INR"
            or refund.get("status") not in ("pending", "processed", "failed")
            or not re.fullmatch(r"rfnd_[A-Za-z0-9]+", str(refund.get("id", "")))
        ):
            fail("failed-precondition", "Refund needs payment support review.")

        async def save(tx):
            path = f"tk2Visits/{visit_id}"
            latest = record(await tx.get(path))
            if latest.get("refundId") and latest["refundId"] != refund["id"]:
                fail("failed-precondition", "Refund identity changed.")
            if latest.get("refundStatus") != "processed":
                if latest.get("refundStatus") == "failed" and refund["status"] == "pending":
                    return
                tx.update(path, {"refundId": refund["id"], "refundStatus": refund["status"],
                                 "refundIssue": "", "refundChecks": 0,
                                 "refundCheckAtMs": self.now() + 300_000 if (
                                     refund["status"] == "pending" or
                                     (self.mode == "live" and refund["status"] == "failed")
                                 ) else 10**15})
                tx.set(f"tk2VisitRefunds/{refund['id']}", {"visitId": visit_id})
                if refund["status"] == "processed" and latest.get("allocationPolicy") == visit_policy.POLICY:
                    enqueue_earned_visit(tx, visit_id, {**latest, "refundStatus": "processed"}, self.now())

        await self.store.transaction(save)

    async def webhook(self, raw, signature, secret):
        if not isinstance(raw, (bytes, bytearray)) or len(raw) > 262_144:
            fail("invalid-argument", "Invalid webhook body.")
        raw = bytes(raw)
        verify_signature(raw, signature, secret)
        try:
            event = json.loads(raw)
            payment = event.get("payload", {}).get("payment", {}).get("entity", {})
        except (ValueError, AttributeError):
            fail("invalid-argument", "Invalid webhook body.")
        if event.get("event") in (
            "refund.created",
            "refund.processed",
            "refund.failed",
        ):
            entity = record(
                record(record(event.get("payload")).get("refund")).get("entity")
            )
            refund_id = identifier(entity.get("id"), "refund")
            mapped = record(await self.store.read(f"tk2VisitRefunds/{refund_id}"))
            refund = await self.provider.refund(refund_id)
            receipt = refund.get("receipt", "")
            visit_id = mapped.get("visitId")
            if (
                not visit_id
                and isinstance(receipt, str)
                and re.fullmatch(r"vr_[a-f0-9]{32}", receipt)
            ):
                visit_id = receipt[3:]
            if not visit_id:
                return {"received": True, "ignored": True}
            identifier(visit_id, "visit")
            visit = record(await self.store.read(f"tk2Visits/{visit_id}"))
            if not visit or not visit.get("refundAmountPaise"):
                fail("failed-precondition", "Refund does not match a cancellation.")
            await self._refund(visit_id, {**visit, "refundId": refund_id})
            return {"received": True}
        if event.get("event") not in ("payment.captured", "order.paid"):
            return {"received": True, "ignored": True}
        order_id = identifier(payment.get("order_id"), "gateway order")
        mapped = record(await self.store.read(f"tk2VisitOrders/{order_id}"))
        if not mapped:
            order = await self.provider.order(order_id)
            payment_id = record(order.get("notes")).get("tk2_payment_id")
            if not payment_id:
                return {"received": True, "ignored": True}  # Other rent integration.
            identifier(payment_id, "payment")
            if not record(await self.store.read(f"tk2VisitPayments/{payment_id}")):
                return {"received": True, "ignored": True}
            await self._bind_order(payment_id, order)
        else:
            payment_id = mapped["paymentId"]
        # Independently fetch current provider state; stale deliveries never regress it.
        gateway = await self.provider.payment(
            identifier(payment.get("id"), "gateway payment")
        )
        await self._capture(payment_id, gateway)
        return {"received": True}
