"""Authorization, transactional records and private projections."""

import time

from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.payments.finance.model import ROUTE_MIN_PAISE, digest, record, reference, require

PREFIX = "tk2Finance"


def path(kind, id):
    return f"{PREFIX}{kind}/{reference(id)}"


class FinanceBase:
    def __init__(self, store, provider, *, now=None):
        require(provider.mode == "test", "Finance must use the Test provider.")
        self.store, self.provider = store, provider
        self.now = now or (lambda: int(time.time() * 1000))

    async def identity(self, auth, *, operator=False):
        auth = record(auth)
        uid = auth.get("uid")
        require(uid, "Sign in first.", "unauthenticated")
        reference(uid)
        require(verifiedPhone(auth), "Verify your own phone first.", "permission-denied")
        profile = record(await self.store.read(f"users/{uid}"))
        require(profile.get("paused") is not True and record(profile.get("accountClosure")).get("status") != "completed",
                "Finance access is paused.", "permission-denied")
        permissions = record(await self.store.read(path("Operators", uid)))
        is_operator = permissions.get("enabled") is True and permissions.get("mode") == "test"
        if operator:
            require(is_operator, "A server-approved Test finance operator is required.", "permission-denied")
        return uid, is_operator

    async def read(self, kind, id):
        return record(await self.store.read(path(kind, id)))

    async def change(self, kind, id, changes):
        async def update(tx):
            value = record(await tx.get(path(kind, id)))
            require(value, "Finance record is unavailable.", "not-found")
            tx.update(path(kind, id), {**changes, "updatedAtMs": self.now()})
        await self.store.transaction(update)

    async def audit(self, subject, operation, data):
        id = digest([subject, operation, data])
        async def write(tx):
            previous = await tx.get(path("Audit", id))
            if not previous:
                tx.set(path("Audit", id), {"subject": subject, "operation": operation,
                    "mode": "test", "data": data, "createdAtMs": self.now()})
        await self.store.transaction(write)

    async def review(self, invoice_id, reason):
        await self.change("Invoices", invoice_id, {"review": reason})
        await self.audit(invoice_id, "review", {"reason": reason})

    async def invoice_access(self, auth, invoice_id, *, operator=False):
        uid, admin = await self.identity(auth, operator=operator)
        invoice = await self.read("Invoices", reference(invoice_id))
        require(invoice and (admin or uid in invoice["participantUids"]), "This invoice is private.", "permission-denied")
        require(invoice.get("mode") == "test", "Only Test invoices are supported.")
        return uid, admin, invoice

    async def publish(self, invoice_id):
        invoice = await self.read("Invoices", invoice_id)
        transfers = [await self.read("Transfers", id) for id in invoice.get("transferIds", [])]
        participants = invoice["participantUids"]
        async def project(tx):
            # Read-before-write and deterministic projection IDs make retries harmless.
            for uid in participants:
                tx.set(f"{PREFIX}Views/{uid}/invoices/{invoice_id}", self.view(invoice, transfers, uid))
        await self.store.transaction(project)

    @staticmethod
    def view(invoice, transfers, uid, *, operator=False):
        payer = uid == invoice["payerUid"]
        result = {key: invoice.get(key) for key in (
            "id", "mode", "title", "purpose", "status", "createdAtMs", "updatedAtMs", "review", "contractId", "revision")}
        result["isPayer"] = payer
        result["refundStatus"] = invoice.get("refundStatus", "not_requested")
        result["transfers"] = [{**{key: row.get(key) for key in (
            "lineId", "recipientUid", "kind", "amountPaise", "reversedPaise", "state", "releaseAtMs", "recipientSettlementId")}
            , "retryCount": len(row.get("retryRequests", []))}
            for row in transfers if operator or row.get("recipientUid") == uid]
        if (operator or uid == invoice.get("brokerUid")) and invoice.get("planCreated") and invoice.get("commissionBps") is not None:
            result.update({"commissionBps": invoice["commissionBps"],
                           "commissionPaise": record(invoice.get("retained")).get("commission")})
        if (operator or uid == invoice.get("brokerUid")) and invoice.get("planCreated") and invoice.get("brokerShareBps") is not None:
            result["brokerShareBps"] = invoice["brokerShareBps"]
            result["brokerSharePaise"] = sum(row["amountPaise"] - row.get("reversedPaise", 0)
                                             for row in transfers if row.get("role") == "broker" and row.get("state") != "cancelled")
        if payer or operator:
            result.update({key: invoice.get(key) for key in (
                "amountPaise", "refundedPaise", "lines", "orderId", "gatewayPaymentId", "gatewayFeePaise", "gatewayTaxPaise")})
        if operator:
            if invoice.get("purpose") == "visit":
                result.update({"brokerUid": invoice.get("brokerUid"), "brokerEntitlementPaise": invoice.get("brokerEntitlementPaise")})
            result.update({key: invoice.get(key) for key in ("payerUid", "retained", "refundsByComponent", "transferIds", "activeRefundId", "participantUids")})
        return result

    async def visit_payout_status(self, auth, visit_id):
        """Broker receipt read. No provider call, account IDs or other parties' data."""
        uid, _ = await self.identity(auth)
        visit_id = reference(visit_id)
        invoice_id = digest(["visit", visit_id])

        async def snapshot(tx):
            visit = record(await tx.get(f"tk2Visits/{visit_id}"))
            require(visit.get("brokerUid") == uid and visit.get("paymentMode") == "test"
                    and visit.get("paymentVersion") == 1 and visit.get("paymentStatus") == "captured",
                    "Only the assigned property agent can check this Test visit.", "permission-denied")
            amount = visit.get("brokerEntitlementPaise", 0)

            def result(state):
                return {"mode": "test", "payoutStatus": state, "amountPaise": amount, "liveEnabled": False}

            if visit.get("refundStatus") == "pending":
                if visit.get("refundIssue") == "provider_access_denied":
                    return result("refund_access_denied")
                if visit.get("refundIssue") == "review":
                    return result("review")
            if visit.get("refundStatus") in ("pending", "failed"):
                return result("refund_" + visit["refundStatus"])
            if visit.get("status") == "booked":
                return result("awaiting_visit")
            if visit.get("settlementStatus") == "fee_pending":
                return result("fee_pending")
            if not amount:
                return result("no_share")
            invoice = record(await tx.get(path("Invoices", invoice_id)))
            if invoice:
                if (invoice.get("mode") != "test" or invoice.get("brokerUid") != uid
                        or invoice.get("sourceVisitId") != visit_id or invoice.get("brokerEntitlementPaise") != amount):
                    return result("review")
                if invoice.get("activeRefundId"):
                    return result("refund_pending")
                if invoice.get("review"):
                    return result("review")
                for line_id in invoice.get("transferIds", []):
                    line = record(await tx.get(path("Transfers", line_id)))
                    if (line.get("recipientUid") != uid or line.get("invoiceId") != invoice_id
                            or line.get("mode") != "test" or line.get("role") != "broker"):
                        return result("review")
                    if line.get("state") != "reserved":
                        return result(line.get("state") or "review")
            if amount < ROUTE_MIN_PAISE:
                return result("below_minimum")
            queue_id = invoice_id if invoice else "visit_" + digest(visit_id)
            queue = record(await tx.get(path("Queue", queue_id)))
            if queue.get("refundAccessDenied"):
                return result("refund_access_denied")
            key = digest([uid, "broker"])
            dest = record(await tx.get(path("Beneficiaries", key)))
            if not dest:
                return result("not_linked")
            if (dest.get("mode") != "test" or dest.get("synthetic") is not True
                    or dest.get("recipientUid") != uid or dest.get("role") != "broker"):
                return result("review")
            if dest.get("state") == "route_access_denied":
                return result("route_access_denied")
            if dest.get("kind") == "legacy_test_fixture" and dest.get("evidenceExpiresAtMs", 0) <= self.now():
                return result("expired")
            if not dest.get("ready") or not dest.get("accountId"):
                return result("onboarding_pending")
            return result("review" if queue.get("lastIssue") or not queue else "queued")

        return await self.store.transaction(snapshot)

    async def status(self, auth, data):
        if "visitId" in record(data):
            return await self.visit_payout_status(auth, data["visitId"])
        uid, admin, invoice = await self.invoice_access(auth, record(data).get("invoiceId"))
        transfers = [await self.read("Transfers", id) for id in invoice.get("transferIds", [])]
        value = self.view(invoice, transfers, uid, operator=admin)
        if admin:
            value["processingIssue"] = (await self.read("Queue", invoice["id"])).get("lastIssue", "")
        return value

    async def list_records(self, auth, data):
        uid, admin = await self.identity(auth)
        async def listing(tx):
            return await tx.list(f"{PREFIX}Invoices" if admin else f"{PREFIX}Views/{uid}/invoices", 50)
        values = await self.store.transaction(listing)
        result = []
        for row in values:
            if admin:
                transfers = [await self.read("Transfers", id) for id in row.get("transferIds", [])]
                value = self.view(row, transfers, uid, operator=True)
                value["processingIssue"] = (await self.read("Queue", row["id"])).get("lastIssue", "")
                result.append(value)
            else:
                result.append(row)
        return {"mode": "test", "operator": admin, "uid": uid, "invoices": result}
