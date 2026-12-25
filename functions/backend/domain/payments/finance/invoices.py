"""Immutable Test contracts/invoices and captured-payment ownership."""

from datetime import datetime

from backend.domain.payments.commissions import snapshot
from backend.domain.payments.finance.base import path
from backend.domain.payments.finance.model import (
    IST, FinanceError, allocations, contract, digest, invoice_lines, money, record, reference, require,
)
from backend.domain.payments import visit_policy
from backend.domain.payments.visit_payments import verify_signature, VisitPaymentError


class Invoices:
    async def create_contract(self, auth, data):
        uid, _ = await self.identity(auth, operator=True)
        data = record(data)
        value = contract(data.get("contract"))
        id = digest([uid, "contract", reference(data.get("requestId"))])
        value.update({"id": id, "createdAtMs": self.now(), "updatedAtMs": self.now(), "createdBy": uid})
        async def save(tx):
            old = record(await tx.get(path("Contracts", id)))
            if old:
                require(digest({k: old[k] for k in value if k not in ("createdAtMs", "updatedAtMs")}) ==
                        digest({k: v for k, v in value.items() if k not in ("createdAtMs", "updatedAtMs")}),
                        "This contract request already has different terms.")
                return old
            tx.set(path("Contracts", id), value)
            return value
        result = await self.store.transaction(save)
        await self.audit(id, "contract_created", {"operatorUid": uid, "revision": value["revision"]})
        return result

    async def create_invoice(self, auth, data):
        uid, admin = await self.identity(auth)
        data = record(data)
        agreement = await self.read("Contracts", reference(data.get("contractId")))
        require(agreement and agreement.get("mode") == "test", "Choose an approved Test contract.")
        payer = reference(data.get("payerUid", uid))
        require((admin or payer == uid) and payer in agreement["participantUids"], "This payer is not authorized.", "permission-denied")
        purpose = data.get("purpose")
        request_id = reference(data.get("requestId"))
        id = digest([payer, "invoice", request_id])
        first_id = digest([agreement["id"], payer])
        periods = data.get("periods", [])
        async def reserve(tx):
            existing = record(await tx.get(path("Invoices", id)))
            if existing:
                require(existing.get("requestHash") == digest([agreement["id"], payer, purpose, periods]), "Invoice request already has different terms.")
                return existing
            first = record(await tx.get(path("FirstPayments", first_id)))
            is_first = purpose == "rent" and not first
            if purpose == "rent" and first:
                first_invoice = record(await tx.get(path("Invoices", first["invoiceId"])))
                require(first_invoice.get("status") == "captured" and not first_invoice.get("review") and not first_invoice.get("refundedPaise"),
                        "Complete or resolve the first invoice before paying ahead.")
            if is_first:
                current = datetime.fromtimestamp(self.now() / 1000, IST).strftime("%Y-%m")
                require(periods == [current], "First rent is for the current rental month, deposit and maintenance only.")
            lines = invoice_lines(agreement, payer, purpose, periods, is_first)
            amount = money(sum(row["amountPaise"] for row in lines), positive=True)
            keys = [digest([agreement["id"], payer, purpose, period]) for period in periods] if purpose == "rent" else [digest([agreement["id"], payer, purpose])]
            previous = [await tx.get(path("Charges", key)) for key in keys]
            require(not any(previous), "This charge already has an invoice. Resume that invoice instead.")
            pricing = await snapshot(tx, agreement["brokerUid"], purpose)
            value = {**pricing, "brokerUid": agreement["brokerUid"], "id": id, "mode": "test", "contractId": agreement["id"], "revision": agreement["revision"],
                "title": agreement["title"], "payerUid": payer, "participantUids": agreement["participantUids"],
                "purpose": purpose, "lines": lines, "amountPaise": amount, "currency": "INR", "status": "draft",
                "firstPayment": is_first, "requestHash": digest([agreement["id"], payer, purpose, periods]),
                "createdBy": uid,
                "refundedPaise": 0, "refundsByComponent": {}, "transferIds": [], "review": "",
                "createdAtMs": self.now(), "updatedAtMs": self.now()}
            # Reject an impossible owner/repair split before reserving or collecting.
            allocations(value, agreement)
            tx.set(path("Invoices", id), value)
            for key in keys:
                tx.set(path("Charges", key), {"invoiceId": id, "mode": "test"})
            if is_first:
                tx.set(path("FirstPayments", first_id), {"invoiceId": id, "mode": "test"})
            return value
        value = await self.store.transaction(reserve)
        await self.publish(id)
        return await self.status(auth, {"invoiceId": value["id"]})

    async def begin(self, auth, data):
        uid, _, invoice = await self.invoice_access(auth, record(data).get("invoiceId"))
        require(uid == invoice["payerUid"], "Only the invoice payer can open checkout.", "permission-denied")
        async def claim(tx):
            current = record(await tx.get(path("Invoices", invoice["id"])))
            require(not current.get("review"), "This invoice needs finance review.")
            if current["status"] == "draft":
                tx.update(path("Invoices", invoice["id"]), {"status": "creating_order", "updatedAtMs": self.now()})
                return True
            return False
        claimed = await self.store.transaction(claim)
        if claimed:
            try:
                order = await self.provider.create_order(invoice)
                await self.save_order(invoice, order)
            except Exception:
                async def uncertain(tx):
                    latest = record(await tx.get(path("Invoices", invoice["id"])))
                    if latest.get("status") == "creating_order":
                        tx.update(path("Invoices", invoice["id"]), {"status": "order_unknown", "updatedAtMs": self.now()})
                await self.store.transaction(uncertain)
        else:
            current = await self.read("Invoices", invoice["id"])
            if current["status"] in ("creating_order", "order_unknown"):
                orders = await self.provider.find_orders("fi_" + invoice["id"])
                require(len(orders) <= 1, "Multiple provider orders need review.")
                if orders:
                    await self.save_order(invoice, orders[0])
        result = await self.status(auth, {"invoiceId": invoice["id"]})
        current = await self.read("Invoices", invoice["id"])
        if current.get("orderId") and current["status"] == "pending":
            result["checkout"] = {"key": self.provider.key_id, "order_id": current["orderId"],
                "amount": current["amountPaise"], "currency": "INR", "name": "TrustKeyper",
                "description": "Test invoice · no real money", "prefill": {"name": "TrustKeyper Test Customer",
                "contact": "9000090000", "email": "test@example.invalid"},
                "readonly": {"name": True, "contact": True, "email": True}}
        return result

    async def save_order(self, invoice, order):
        reference(order.get("id"))
        require(order.get("amount") == invoice["amountPaise"] and order.get("currency") == "INR" and
                order.get("receipt") == "fi_" + invoice["id"] and
                record(order.get("notes")).get("tk2_finance_invoice") == invoice["id"], "Order does not match the invoice.")
        async def save(tx):
            current = record(await tx.get(path("Invoices", invoice["id"])))
            previous = record(await tx.get(path("Orders", order["id"])))
            require(not previous or previous.get("invoiceId") == invoice["id"], "Order is assigned elsewhere.")
            require(not current.get("orderId") or current["orderId"] == order["id"], "Different order already assigned.")
            tx.update(path("Invoices", invoice["id"]), {"orderId": order["id"],
                "status": current["status"] if current["status"] in ("captured", "refunded") else "pending", "updatedAtMs": self.now()})
            tx.set(path("Orders", order["id"]), {"invoiceId": invoice["id"], "mode": "test"})
        await self.store.transaction(save)
        await self.publish(invoice["id"])

    async def confirm(self, auth, data):
        data = record(data)
        uid, _, invoice = await self.invoice_access(auth, data.get("invoiceId"))
        require(uid == invoice["payerUid"] and invoice.get("orderId"), "Only the payer can confirm this checkout.", "permission-denied")
        payment_id = reference(data.get("paymentId"))
        try:
            verify_signature(f"{invoice['orderId']}|{payment_id}".encode(), data.get("signature"), self.provider.key_secret)
        except VisitPaymentError as error:
            raise FinanceError(error.code, error.message) from None
        await self.capture(invoice["id"], await self.provider.payment(payment_id))
        return await self.status(auth, {"invoiceId": invoice["id"]})

    async def capture(self, invoice_id, payment):
        invoice = await self.read("Invoices", invoice_id)
        require(payment.get("order_id") == invoice.get("orderId") and payment.get("amount") == invoice["amountPaise"]
                and payment.get("currency") == "INR" and payment.get("status") in ("captured", "refunded") and payment.get("captured") is True,
                "Captured payment does not match the invoice.")
        payment_id = reference(payment.get("id"))
        if invoice.get("gatewayPaymentId") and invoice["gatewayPaymentId"] != payment_id:
            await self.review(invoice_id, "multiple_captures")
            await self.audit(invoice_id, "extra_capture", {"paymentId": payment_id})
            return
        if invoice.get("allocationPolicy") in ("net_gateway_v1", visit_policy.POLICY) and (
            type(payment.get("fee")) is not int or payment["fee"] != invoice["gatewayFeePaise"]
        ):
            await self.review(invoice_id, "visit_fee_changed")
            return
        fee, tax = money(payment.get("fee", 0)), money(payment.get("tax", 0))
        require(tax <= fee, "Provider fee/tax totals need review.")
        async def save(tx):
            current = record(await tx.get(path("Invoices", invoice_id)))
            claim = record(await tx.get(path("Captures", payment_id)))
            active = record(await tx.get(path("Refunds", current["activeRefundId"]))) if current.get("activeRefundId") else {}
            maximum_refunded = current.get("refundedPaise", 0) + active.get("amountPaise", 0)
            require(money(payment.get("amount_refunded", 0)) <= maximum_refunded,
                    "An externally refunded payment needs review.")
            require(payment.get("status") != "refunded" or (current.get("gatewayPaymentId") == payment_id and
                    maximum_refunded == current["amountPaise"]), "Refunded captures cannot create a new payable invoice.")
            require(not claim or claim.get("invoiceId") == invoice_id, "Payment is assigned to another invoice.")
            require(not current.get("gatewayPaymentId") or current["gatewayPaymentId"] == payment_id, "A second capture needs review.")
            tx.update(path("Invoices", invoice_id), {"gatewayPaymentId": payment_id, "status": "refunded" if current["status"] == "refunded" else "captured",
                "gatewayFeePaise": fee, "gatewayTaxPaise": tax, "updatedAtMs": self.now()})
            tx.set(path("Captures", payment_id), {"invoiceId": invoice_id, "mode": "test"})
        await self.store.transaction(save)
        await self.audit(invoice_id, "capture_confirmed", {"paymentId": payment_id, "amountPaise": invoice["amountPaise"], "feePaise": fee, "taxPaise": tax})
        await self.publish(invoice_id)

    async def sync_payment(self, invoice_id):
        invoice = await self.read("Invoices", invoice_id)
        if not invoice.get("orderId"):
            return
        if not invoice.get("gatewayPaymentId"):
            captures = [row for row in await self.provider.order_payments(invoice["orderId"]) if row.get("status") in ("captured", "refunded") and row.get("captured") is True]
            if len(captures) > 1:
                await self.review(invoice_id, "multiple_captures")
            elif captures:
                await self.capture(invoice_id, captures[0])
        else:
            captures = [row for row in await self.provider.order_payments(invoice["orderId"])
                        if row.get("status") in ("captured", "refunded") and row.get("captured") is True]
            if len(captures) != 1 or captures[0].get("id") != invoice["gatewayPaymentId"]:
                await self.review(invoice_id, "multiple_captures" if len(captures) > 1 else "capture_changed")
                return
            actual = await self.provider.payment(invoice["gatewayPaymentId"])
            if invoice.get("allocationPolicy") in ("net_gateway_v1", visit_policy.POLICY) and (
                type(actual.get("fee")) is not int or actual["fee"] != invoice["gatewayFeePaise"]
            ):
                await self.review(invoice_id, "visit_fee_changed")
                return
            for provider_refund in await self.provider.refunds(invoice["gatewayPaymentId"]):
                if provider_refund.get("status") == "failed":
                    continue
                if (invoice.get("visitRefundId") and provider_refund.get("id") == invoice["visitRefundId"]
                        and provider_refund.get("amount") == invoice["visitRefundPaise"]
                        and provider_refund.get("payment_id") == invoice["gatewayPaymentId"]
                        and provider_refund.get("status") == "processed" and provider_refund.get("currency") == "INR"):
                    continue
                receipt = provider_refund.get("receipt", "")
                owned = await self.read("Refunds", receipt[3:]) if isinstance(receipt, str) and receipt.startswith("fr_") and len(receipt) == 35 and all(ch in "0123456789abcdef" for ch in receipt[3:]) else {}
                if (not owned or owned.get("invoiceId") != invoice_id or owned.get("amountPaise") != provider_refund.get("amount")
                        or (owned.get("providerId") and owned["providerId"] != provider_refund.get("id"))):
                    await self.review(invoice_id, "external_refund")
                    return
            async def refund_snapshot(tx):
                latest = record(await tx.get(path("Invoices", invoice_id)))
                active = record(await tx.get(path("Refunds", latest["activeRefundId"]))) if latest.get("activeRefundId") else {}
                return latest.get("refundedPaise", 0) + active.get("amountPaise", 0)
            possible = await self.store.transaction(refund_snapshot)
            # A provider GET can lag a concurrently finalized refund. Lower values
            # cannot increase an entitlement; unexplained higher values freeze it.
            if money(actual.get("amount_refunded", 0)) > possible:
                await self.review(invoice_id, "external_refund")
            if actual.get("id") != invoice["gatewayPaymentId"] or actual.get("status") not in ("captured", "refunded") or actual.get("captured") is not True or actual.get("currency") != "INR" or actual.get("order_id") != invoice["orderId"] or actual.get("amount") != invoice["amountPaise"]:
                await self.review(invoice_id, "capture_changed")
