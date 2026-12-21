"""Component refunds, durable transfer reversals, and once-only customer credits."""

from backend.domain.payments.finance.base import path
from backend.domain.payments.finance.model import digest, money, partition, record, reference, require


class Refunds:
    async def request_refund(self, auth, data):
        uid, _, invoice = await self.invoice_access(auth, record(data).get("invoiceId"), operator=True)
        data = record(data)
        request_id = reference(data.get("requestId"))
        reason = str(data.get("reason", "")).strip()
        require(5 <= len(reason) <= 300, "Record the refund reason.")
        components = record(data.get("components"))
        require(components and len(components) <= len(invoice["lines"]), "Select exact invoice components to refund.")
        components = {str(key): money(value, positive=True) for key, value in components.items()}
        require(all(key.isdigit() and str(int(key)) == key and int(key) < len(invoice["lines"]) for key in components), "Invalid invoice component.")
        await self.sync_payment(invoice["id"])
        if not invoice.get("planCreated"):
            await self.prepare_plan(invoice["id"])
        await self.verify_transfer_inventory(await self.read("Invoices", invoice["id"]))
        id = digest([uid, "refund", request_id])
        async def reserve(tx):
            current = record(await tx.get(path("Invoices", invoice["id"])))
            previous = record(await tx.get(path("Refunds", id)))
            lines = [record(await tx.get(path("Transfers", key))) for key in current.get("transferIds", [])]
            if previous:
                require(previous["invoiceId"] == invoice["id"] and previous["components"] == components and previous["reason"] == reason,
                        "Refund request already has different terms.")
                return previous
            require(current.get("status") == "captured" and not current.get("activeRefundId"), "Resolve the active refund first.")
            require(not current.get("review"),
                    "Reconcile the external payment incident before another refund.")
            require(all(line.get("state") not in ("posting", "unknown", "releasing", "processing") for line in lines),
                    "Reconcile every in-flight transfer before refunding.")
            target = dict(current.get("refundsByComponent", {}))
            retained_components = [dict(value) for value in current["retainedByComponent"]]
            target_lines = {line["lineId"]: line.get("refundReversedPaise", 0) + line.get("withheldByRefundPaise", 0) for line in lines}
            for key, value in components.items():
                target[key] = target.get(key, 0) + value
                require(target[key] <= current["lines"][int(key)]["amountPaise"], "Refund exceeds the remaining component amount.")
                weights = {"p_" + line["lineId"]: line["originalAmountPaise"] - target_lines[line["lineId"]]
                           for line in lines if line["component"] == int(key)}
                weights.update({"r_" + kind: amount for kind, amount in retained_components[int(key)].items()})
                portions = partition(value, weights)
                for bucket, amount in portions.items():
                    if bucket.startswith("p_"):
                        target_lines[bucket[2:]] += amount
                    else:
                        retained_components[int(key)][bucket[2:]] -= amount
            value = {"id": id, "invoiceId": invoice["id"], "mode": "test", "state": "reserved", "reason": reason,
                "components": components, "targetComponents": target, "amountPaise": sum(components.values()),
                "targetLineReversals": target_lines, "targetRetainedByComponent": retained_components,
                "requestedBy": uid, "createdAtMs": self.now(), "updatedAtMs": self.now()}
            tx.set(path("Refunds", id), value)
            tx.update(path("Invoices", invoice["id"]), {"activeRefundId": id, "refundStatus": "reversing", "updatedAtMs": self.now()})
            return value
        await self.store.transaction(reserve)
        await self.run_refund(id)
        await self.publish(invoice["id"])
        return await self.status(auth, {"invoiceId": invoice["id"]})

    async def run_refund(self, refund_id):
        refund = await self.read("Refunds", refund_id)
        if refund.get("state") == "processed":
            return
        invoice = await self.read("Invoices", refund["invoiceId"])
        require(invoice.get("activeRefundId") == refund_id, "Refund lock does not match.")
        if invoice.get("review") and refund.get("providerId"):
            await self.save_refund(refund_id, await self.provider.refund_record(refund["providerId"]))
            return  # Finish an existing provider credit, but create no new money movement.
        require(not invoice.get("review"), "Finance review blocks new refund or reversal writes.")
        for line_id in invoice.get("transferIds", []):
            line = await self.read("Transfers", line_id)
            desired_reversed = refund["targetLineReversals"].get(line_id, 0)
            need = desired_reversed - line.get("refundReversedPaise", 0) - line.get("withheldByRefundPaise", 0)
            require(need >= 0, "Refund reversal history needs review.")
            if not need:
                continue
            if not line.get("providerId"):
                require(line["state"] in ("reserved", "cancelled"), "Resolve the unacknowledged transfer first.")
                # An unposted plan is cancelled atomically rather than sent after refund.
                remaining = line.get("originalAmountPaise", line["amountPaise"]) - desired_reversed
                await self.change("Transfers", line_id, {"withheldByRefundPaise": desired_reversed,
                    "amountPaise": remaining, "state": "cancelled" if remaining == 0 else "reserved"})
                continue
            actual = await self.provider.transfer(line["providerId"])
            operation = digest([refund_id, line_id])
            saved = await self.read("Reversals", operation)
            if not saved:
                require(actual.get("amount_reversed", 0) == line.get("refundReversedPaise", 0),
                        "An external reversal needs review before another reversal.")
                async def claim(tx):
                    existing = await tx.get(path("Reversals", operation))
                    if existing:
                        return False
                    tx.set(path("Reversals", operation), {"id": operation, "mode": "test", "state": "posting",
                        "invoiceId": invoice["id"], "refundId": refund_id, "lineId": line_id,
                        "amountPaise": need, "targetReversedPaise": desired_reversed - line.get("withheldByRefundPaise", 0), "createdAtMs": self.now()})
                    return True
                if await self.store.transaction(claim):
                    try:
                        reversal = await self.provider.reverse(line["providerId"], need, operation)
                        await self.save_reversal(operation, reversal)
                    except Exception:
                        await self.change("Reversals", operation, {"state": "unknown"})
            saved = await self.read("Reversals", operation)
            if saved["state"] != "processed":
                candidates = [row for row in await self.provider.reversals(line["providerId"])
                    if record(row.get("notes")).get("tk2_finance_reversal") == operation]
                require(len(candidates) <= 1, "Duplicate reversals need finance review.")
                if candidates:
                    await self.save_reversal(operation, candidates[0])
            saved = await self.read("Reversals", operation)
            if saved["state"] != "processed":
                await self.change("Refunds", refund_id, {"state": "reversal_unknown"})
                await self.change("Invoices", invoice["id"], {"refundStatus": "reversal_review"})
                return  # Never issue a second reversal POST after an uncertain result.
            await self.change("Transfers", line_id, {"refundReversedPaise": saved["targetReversedPaise"]})
            await self.reconcile_transfer(line_id)
        refund = await self.read("Refunds", refund_id)
        if refund.get("providerId"):
            actual = await self.provider.refund_record(refund["providerId"])
        else:
            matches = [row for row in await self.provider.refunds(invoice["gatewayPaymentId"])
                       if row.get("receipt") == "fr_" + refund_id]
            require(len(matches) <= 1, "Duplicate customer refunds need review.")
            if matches:
                actual = matches[0]
            else:
                # Supported refund idempotency is deliberately distinct from transfer/reversal POSTs.
                await self.change("Refunds", refund_id, {"state": "posting_refund"})
                try:
                    actual = await self.provider.refund(invoice["gatewayPaymentId"], refund["amountPaise"], "fr_" + refund_id)
                except Exception:
                    await self.change("Refunds", refund_id, {"state": "refund_unknown"})
                    await self.change("Invoices", invoice["id"], {"refundStatus": "pending"})
                    return
        await self.save_refund(refund_id, actual)

    async def save_reversal(self, operation, actual):
        saved = await self.read("Reversals", operation)
        line = await self.read("Transfers", saved["lineId"])
        require(actual.get("entity") == "reversal" and actual.get("transfer_id") == line["providerId"] and
                actual.get("amount") == saved["amountPaise"] and actual.get("currency", "INR") == "INR",
                "Reversal does not match the saved operation.")
        await self.change("Reversals", operation, {"providerId": reference(actual.get("id")), "state": "processed"})

    async def save_refund(self, refund_id, actual):
        refund = await self.read("Refunds", refund_id)
        invoice = await self.read("Invoices", refund["invoiceId"])
        require(actual.get("payment_id") == invoice["gatewayPaymentId"] and actual.get("amount") == refund["amountPaise"]
                and actual.get("currency") == "INR" and actual.get("receipt") == "fr_" + refund_id,
                "Refund does not match its saved customer payment.")
        id = reference(actual.get("id"))
        state = actual.get("status")
        require(state in ("pending", "processed", "failed"), "Refund status is unavailable.")
        async def save(tx):
            latest = record(await tx.get(path("Refunds", refund_id)))
            current = record(await tx.get(path("Invoices", invoice["id"])))
            claim = record(await tx.get(path("RefundClaims", id)))
            require(not claim or claim.get("refundId") == refund_id, "Refund is assigned elsewhere.")
            require(not latest.get("providerId") or latest["providerId"] == id, "Another provider refund is already assigned.")
            if latest["state"] in ("processed", "failed_final"):
                return
            tx.update(path("Refunds", refund_id), {"providerId": id, "state": state, "updatedAtMs": self.now()})
            tx.set(path("RefundClaims", id), {"invoiceId": invoice["id"], "refundId": refund_id, "mode": "test"})
            changes = {"refundStatus": state, "updatedAtMs": self.now()}
            if state == "processed":
                require(current.get("activeRefundId") == refund_id, "Another refund owns the invoice lock.")
                total = current.get("refundedPaise", 0) + refund["amountPaise"]
                changes.update({"refundedPaise": total, "refundsByComponent": refund["targetComponents"], "activeRefundId": "",
                                "retainedByComponent": refund["targetRetainedByComponent"],
                                "retained": {kind: sum(row.get(kind, 0) for row in refund["targetRetainedByComponent"]) for kind in current["retained"]},
                                "status": "refunded" if total == current["amountPaise"] else "captured"})
            tx.update(path("Invoices", invoice["id"]), changes)
        await self.store.transaction(save)
        saved_state = (await self.read("Refunds", refund_id))["state"]
        await self.audit(invoice["id"], "customer_refund", {"refundId": refund_id, "providerId": id, "state": saved_state, "amountPaise": refund["amountPaise"]})
        await self.publish(invoice["id"])

    async def retry_refund(self, auth, data):
        uid, _, invoice = await self.invoice_access(auth, record(data).get("invoiceId"), operator=True)
        id = digest([uid, "refund", reference(record(data).get("requestId"))])
        existing = await self.read("Refunds", id)
        if existing:
            require(existing.get("invoiceId") == invoice["id"], "Retry reference belongs to another invoice.")
            return await self.status(auth, {"invoiceId": invoice["id"]})
        refund = await self.read("Refunds", invoice.get("activeRefundId", "missing"))
        require(refund.get("state") == "failed" and refund.get("providerId"), "Only a confirmed failed refund may be replaced.")
        actual = await self.provider.refund_record(refund["providerId"])
        payment = await self.provider.payment(invoice["gatewayPaymentId"])
        require(actual.get("status") == "failed" and payment.get("amount_refunded", 0) == invoice.get("refundedPaise", 0),
                "Provider refund outcome is not conclusively failed.")
        require(id != refund["id"], "Use a new reviewed refund request.")
        async def clear(tx):
            current = record(await tx.get(path("Invoices", invoice["id"])))
            prior = record(await tx.get(path("Refunds", refund["id"])))
            existing = await tx.get(path("Refunds", id))
            require(not existing, "That refund retry already exists; refresh its status.")
            require(current.get("activeRefundId") == refund["id"] and prior.get("state") == "failed", "Refund changed; refresh first.")
            tx.update(path("Refunds", refund["id"]), {"state": "failed_final"})
            tx.set(path("Refunds", id), {**prior, "id": id, "providerId": "", "state": "reserved", "requestedBy": uid,
                "replacesRefundId": refund["id"], "createdAtMs": self.now(), "reason": str(record(data).get("reason", "Reviewed retry"))[:300]})
            tx.update(path("Invoices", invoice["id"]), {"activeRefundId": id, "refundStatus": "reversing"})
        await self.store.transaction(clear)
        await self.run_refund(id)
        return await self.status(auth, {"invoiceId": invoice["id"]})
