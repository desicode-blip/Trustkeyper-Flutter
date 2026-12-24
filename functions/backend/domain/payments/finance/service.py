"""Test finance orchestration: SDK-independent and injectable for failure tests."""

import json
import secrets
from datetime import datetime

from backend.domain.payments.finance.base import FinanceBase, path
from backend.domain.payments.finance.beneficiaries import Beneficiaries
from backend.domain.payments.finance.invoices import Invoices
from backend.domain.payments.finance.model import IST, FinanceError, digest, money, record, reference, require
from backend.domain.payments.finance.refunds import Refunds
from backend.domain.payments.finance.transfers import Transfers
from backend.domain.payments.finance.scenarios import Scenarios
from backend.domain.payments.visit_payments import verify_signature, VisitPaymentError, gateway_cost, completion_fields


class FinanceService(Scenarios, Invoices, Beneficiaries, Transfers, Refunds, FinanceBase):
    async def catalog(self, auth, data):
        uid, admin = await self.identity(auth)
        async def listing(tx):
            return await tx.list("tk2FinanceContracts", 50) if admin else await tx.list(f"tk2FinanceContractViews/{uid}/contracts", 50)
        return {"mode": "test", "uid": uid, "operator": admin,
                "currentPeriod": datetime.fromtimestamp(self.now() / 1000, IST).strftime("%Y-%m"),
                "contracts": await self.store.transaction(listing)}

    async def create_contract(self, auth, data):
        value = await super().create_contract(auth, data)
        async def projections(tx):
            for uid in value["participantUids"]:
                tenant = next((row for row in value["tenants"] if row["uid"] == uid), None)
                tx.set(f"tk2FinanceContractViews/{uid}/contracts/{value['id']}", {
                    "id": value["id"], "title": value["title"], "mode": "test", "revision": value["revision"],
                    "startDate": value["startDate"], "endDate": value["endDate"],
                    "createdAtMs": value["createdAtMs"], "tenant": tenant,
                    "separateFees": [row for row in value["separateFees"] if row["payerUid"] == uid]})
        await self.store.transaction(projections)
        return value

    async def enqueue(self, invoice_id, *, delay=0):
        async def save(tx):
            old = record(await tx.get(path("Queue", invoice_id)))
            tx.set(path("Queue", invoice_id), {**old, "invoiceId": invoice_id, "mode": "test",
                "dueAtMs": self.now() + delay, "createdAtMs": old.get("createdAtMs", self.now())})
        await self.store.transaction(save)

    async def capture(self, invoice_id, payment):
        await super().capture(invoice_id, payment)
        await self.enqueue(invoice_id)

    async def process(self, auth, data):
        _, _, invoice = await self.invoice_access(auth, record(data).get("invoiceId"), operator=True)
        await self.process_invoice(invoice["id"], release=record(data).get("release") is True)
        return await self.status(auth, {"invoiceId": invoice["id"]})

    async def process_invoice(self, invoice_id, *, release=False):
        token = secrets.token_hex(16)
        async def lease(tx):
            value = record(await tx.get(path("Queue", invoice_id)))
            if value.get("leaseUntilMs", 0) > self.now():
                return False
            tx.set(path("Queue", invoice_id), {**value, "mode": "test", "invoiceId": invoice_id,
                "lease": token, "leaseUntilMs": self.now() + 240000, "dueAtMs": self.now() + 300000,
                "createdAtMs": value.get("createdAtMs", self.now())})
            return True
        if not await self.store.transaction(lease):
            return
        issue = ""
        try:
            await self.sync_payment(invoice_id)
            invoice = await self.read("Invoices", invoice_id)
            if invoice.get("activeRefundId"):
                await self.run_refund(invoice["activeRefundId"])
            elif invoice.get("status") == "captured" and not invoice.get("review"):
                await self.dispatch(invoice_id)
                if release:
                    await self.release(invoice_id)
        except FinanceError as error:
            issue = error.message[:180]
        finally:
            latest = await self.read("Invoices", invoice_id)
            final_parts = [await self.read("Transfers", id) for id in latest.get("transferIds", [])]
            final = latest.get("status") == "refunded" or (latest.get("planCreated") and
                all(row.get("state") in ("settled", "reversed", "cancelled") for row in final_parts))
            delay = 86400000 if final or latest.get("review") else 300000
            async def unlock(tx):
                value = record(await tx.get(path("Queue", invoice_id)))
                if value.get("lease") == token:
                    tx.update(path("Queue", invoice_id), {"leaseUntilMs": 0, "dueAtMs": self.now() + delay, "lastIssue": issue})
            await self.store.transaction(unlock)
            await self.publish(invoice_id)

    async def process_due(self):
        count = 0
        for row in await self.store.due(self.now(), 5):
            if row.get("mode") == "test":
                if row.get("kind") == "visit":
                    id = "visit_" + digest(row["visitId"])
                    try:
                        invoice_id = await self._adopt_visit({"visitId": row["visitId"]}, "system")
                        await self.change("Queue", id, {"dueAtMs": 10**15, "lastIssue": ""})
                        await self.process_invoice(invoice_id, release=True)
                    except FinanceError as error:
                        await self.change("Queue", id, {"dueAtMs": self.now() + 300000, "lastIssue": error.message[:180]})
                else:
                    await self.process_invoice(reference(row["invoiceId"]), release=True)
                count += 1
        return {"mode": "test", "processed": count}

    async def adopt_visit(self, auth, data):
        uid, _ = await self.identity(auth, operator=True)
        invoice_id = await self._adopt_visit(data, uid)
        return await self.status(auth, {"invoiceId": invoice_id})

    async def _adopt_visit(self, data, uid):
        data = record(data)
        visit_id = reference(data.get("visitId"))
        visit = record(await self.store.read(f"tk2Visits/{visit_id}"))
        payment = record(await self.store.read(f"tk2VisitPayments/{visit_id}"))
        require(visit.get("paymentMode") == "test" and visit.get("paymentVersion") == 1 and visit.get("status") in ("done", "noShow")
                and (visit.get("brokerEntitlementPaise", 0) > 0 or visit.get("commissionPaise", 0) > 0 or visit.get("settlementStatus") == "fee_pending")
                and visit.get("refundStatus") == "not_required"
                and payment.get("state") == "captured", "Only completed, captured Test visits can create a payout.")
        if data.get("contractId"):
            agreement = await self.read("Contracts", reference(data["contractId"]))
        else:
            config = await self.read("Config", "test")
            require(config.get("mode") == "test" and config.get("enabled") is True, "Configure the server's Test visit expense policy first.")
            policy_id = digest(["visit_policy", visit_id])
            agreement = {"id": policy_id, "mode": "test", "revision": 1, "title": "Earned Test visit fee",
                "purpose": "visit", "brokerUid": visit["brokerUid"], "participantUids": sorted({visit["brokerUid"], visit["customerUid"]}),
                "owners": [], "tenants": [], "separateFees": [], "moveInAtMs": self.now(),
                "repairDeductions": {}, "routeFeeBudgetPaise": money(config.get("visitRouteFeeBudgetPaise")),
                "createdAtMs": self.now(), "updatedAtMs": self.now()}
            async def save_policy(tx):
                old = record(await tx.get(path("Contracts", policy_id)))
                if not old:
                    tx.set(path("Contracts", policy_id), agreement)
            await self.store.transaction(save_policy)
            agreement = await self.read("Contracts", policy_id)
        require(agreement.get("mode") == "test" and agreement["brokerUid"] == visit["brokerUid"] and
                visit["customerUid"] in agreement["participantUids"], "The Test contract must contain the visit parties.")
        actual = await self.provider.payment(visit["gatewayPaymentId"])
        require(actual.get("id") == visit["gatewayPaymentId"] and actual.get("order_id") == payment.get("orderId")
                and actual.get("amount") == visit["amountPaise"] and
                actual.get("status") == "captured" and actual.get("currency") == "INR" and actual.get("captured") is True and
                not actual.get("amount_refunded"), "Visit gateway capture does not match.")
        require(visit.get("commissionBps") == payment.get("commissionBps")
                and visit.get("commissionRevision") == payment.get("commissionRevision"),
                "Visit commission snapshot changed.")
        net = visit.get("allocationPolicy") == "net_gateway_v1"
        cost = gateway_cost(actual, visit["amountPaise"])
        if net:
            require(visit["status"] == "done" and cost, "Visit gateway fee is not verified yet.")
            fields = {**cost, **completion_fields({**visit, **cost})}
            require(visit.get("settlementStatus") == "fee_pending" or
                    all(visit.get(k) == v for k, v in fields.items()), "Visit gateway fee changed; review required.")
        else:
            fields = {}  # Preserve previously earned and no-show allocations.
        id = digest(["visit", visit_id])
        async def save(tx):
            previous = record(await tx.get(path("Invoices", id)))
            claim = record(await tx.get(path("Captures", actual["id"])))
            latest = record(await tx.get(f"tk2Visits/{visit_id}"))
            require(all(latest.get(key) == visit.get(key) for key in
                        ("status", "brokerEntitlementPaise", "commissionBps", "commissionRevision", "brokerUid")),
                    "Visit changed; refresh first.")
            require(not claim or claim.get("invoiceId") == id, "Capture is assigned elsewhere.")
            if previous:
                require(previous["contractId"] == agreement["id"], "Visit already has another finance contract.")
                return
            if fields:
                tx.update(f"tk2Visits/{visit_id}", fields)
            tx.set(path("Invoices", id), {"id": id, "mode": "test", "title": "Test visit payout", "purpose": "visit",
                "allocationPolicy": visit.get("allocationPolicy", "legacy"), "visitOutcome": visit["status"],
                "commissionBps": visit.get("commissionBps"), "commissionRevision": visit.get("commissionRevision"),
                "brokerUid": visit["brokerUid"], "sourceVisitId": visit_id, "contractId": agreement["id"], "revision": agreement["revision"],
                "payerUid": visit["customerUid"], "participantUids": sorted(set(agreement["participantUids"] + [visit["customerUid"]])),
                "currency": "INR", "amountPaise": visit["amountPaise"], "brokerEntitlementPaise": fields.get("brokerEntitlementPaise", visit["brokerEntitlementPaise"]),
                "lines": [{"kind": "visit", "period": "", "amountPaise": visit["amountPaise"]}], "status": "captured",
                "orderId": payment["orderId"], "gatewayPaymentId": actual["id"], "gatewayFeePaise": actual.get("fee", 0),
                "gatewayTaxPaise": actual.get("tax", 0), "refundedPaise": 0, "refundsByComponent": {}, "transferIds": [],
                "review": "", "createdAtMs": self.now(), "updatedAtMs": self.now()})
            tx.set(path("Captures", actual["id"]), {"invoiceId": id, "mode": "test"})
        await self.store.transaction(save)
        await self.audit(id, "visit_adopted", {"operatorUid": uid, "visitId": visit_id})
        await self.enqueue(id)
        await self.publish(id)
        return id

    async def webhook(self, raw, signature, secret):
        require(isinstance(raw, (bytes, bytearray)) and len(raw) <= 512000, "Invalid webhook body.", "invalid-argument")
        try:
            verify_signature(bytes(raw), signature, secret)
        except VisitPaymentError as error:
            raise FinanceError(error.code, error.message) from None
        try:
            event = record(json.loads(raw))
        except (ValueError, TypeError):
            raise FinanceError("invalid-argument", "Invalid webhook body.") from None
        payload, name = record(event.get("payload")), event.get("event", "")
        payment = record(record(payload.get("payment")).get("entity"))
        refund = record(record(payload.get("refund")).get("entity"))
        transfer = record(record(payload.get("transfer")).get("entity"))
        invoice_id = None
        if name in ("payment.captured", "order.paid", "payment.failed") and payment.get("order_id"):
            mapping = await self.read("Orders", reference(payment["order_id"]))
            invoice_id = mapping.get("invoiceId")
            if invoice_id and name != "payment.failed":
                await self.capture(invoice_id, await self.provider.payment(reference(payment.get("id"))))
        elif name in ("refund.created", "refund.processed", "refund.failed") and refund.get("payment_id"):
            mapping = await self.read("Captures", reference(refund["payment_id"]))
            invoice_id = mapping.get("invoiceId")
            if invoice_id:
                invoice = await self.read("Invoices", invoice_id)
                if invoice.get("activeRefundId"):
                    await self.save_refund(invoice["activeRefundId"], await self.provider.refund_record(reference(refund.get("id"))))
                else:
                    await self.sync_payment(invoice_id)
        elif name in ("transfer.processed", "transfer.failed") and transfer.get("id"):
            claim = await self.read("TransferClaims", reference(transfer["id"]))
            invoice_id = claim.get("invoiceId")
            if invoice_id:
                await self.reconcile_transfer(claim["lineId"])
        elif name == "settlement.processed":
            settlement = record(record(payload.get("settlement")).get("entity"))
            if settlement.get("id"):
                for row in await self.provider.settlement_transfers(reference(settlement["id"])):
                    claim = await self.read("TransferClaims", reference(row.get("id")))
                    if claim:
                        await self.enqueue(claim["invoiceId"])
            return {"received": True}
        elif name in ("payment.dispute.created", "payment.dispute.won", "payment.dispute.lost", "payment.dispute.closed"):
            dispute = record(record(payload.get("dispute")).get("entity"))
            if dispute.get("payment_id"):
                mapping = await self.read("Captures", reference(dispute["payment_id"]))
                invoice_id = mapping.get("invoiceId")
                if invoice_id:
                    await self.review(invoice_id, "provider_dispute")
        if invoice_id:
            await self.enqueue(invoice_id)
            await self.publish(invoice_id)
        return {"received": True, "ignored": invoice_id is None}
