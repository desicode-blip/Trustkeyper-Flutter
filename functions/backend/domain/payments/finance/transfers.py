"""Reserved payment-linked transfers; unknown POSTs are reconciled, never retried."""

from backend.domain.admin.holds import MONEY_PAUSED, money_paused
from backend.domain.payments.finance.base import path
from backend.domain.payments.finance.model import ROUTE_MIN_PAISE, FinanceError, allocations, digest, money, record, reference, require


class Transfers:
    async def verify_transfer_inventory(self, invoice):
        """An external transfer or changed failed attempt freezes all new payouts."""
        lines = [await self.read("Transfers", id) for id in invoice.get("transferIds", [])]
        attempts = {line.get("attemptId", line["lineId"]): line for line in lines}
        archived = {id for line in lines for id in line.get("previousProviderIds", [])}
        for row in await self.provider.payment_transfers(invoice["gatewayPaymentId"]):
            if row.get("id") in archived:
                valid = row.get("status") == "failed"
            else:
                line = attempts.get(record(row.get("notes")).get("tk2_finance_transfer"))
                valid = bool(line and row.get("recipient") == line["accountId"] and
                    row.get("source") == invoice["gatewayPaymentId"] and row.get("amount") == line["amountPaise"] and
                    row.get("currency") == "INR" and (not line.get("providerId") or line["providerId"] == row.get("id")))
            if not valid:
                await self.review(invoice["id"], "external_or_changed_transfer")
                raise FinanceError(
                    "failed-precondition", "An unexpected provider transfer needs finance review.")

    async def credit_test_reserve(self, auth, data):
        uid, _ = await self.identity(auth, operator=True)
        data = record(data)
        require(data.get("acknowledgeSyntheticBudget") is True,
                "This records a Test expense budget, not a Razorpay balance top-up.")
        amount = money(data.get("amountPaise"), positive=True)
        id = digest([uid, "reserve", reference(data.get("requestId"))])
        async def credit(tx):
            previous = record(await tx.get(path("Audit", id)))
            treasury = record(await tx.get(path("Treasury", "test")))
            if previous:
                require(previous.get("amountPaise") == amount, "Reserve request amount changed.")
                return
            balance = money(treasury.get("availablePaise", 0) + amount)
            tx.set(path("Treasury", "test"), {"mode": "test", "availablePaise": balance, "updatedAtMs": self.now()})
            tx.set(path("Audit", id), {"operation": "synthetic_expense_budget", "mode": "test", "operatorUid": uid,
                "amountPaise": amount, "createdAtMs": self.now()})
        await self.store.transaction(credit)
        return {**await self.read("Treasury", "test"), "fundsDepositedWithProvider": False}

    async def prepare_plan(self, invoice_id):
        invoice = await self.read("Invoices", invoice_id)
        require(invoice.get("status") == "captured" and not invoice.get("review") and not invoice.get("activeRefundId"),
                "A clean captured Test invoice is required.")
        agreement = await self.read("Contracts", invoice["contractId"])
        require(agreement.get("revision") == invoice["revision"], "Contract revision changed.")
        parts, retained, retained_by_component = allocations(invoice, agreement)
        destinations = []
        for part in parts:
            id = digest([part["recipientUid"], part["role"]])
            beneficiary = await self.read("Beneficiaries", id)
            destinations.append({**part, "beneficiaryId": id, "accountId": beneficiary.get("accountId", ""),
                "attemptId": part["lineId"],
                "productId": beneficiary.get("productId", ""), "invoiceId": invoice_id, "mode": "test", "state": "reserved",
                "originalAmountPaise": part["amountPaise"], "withheldByRefundPaise": 0,
                "reversedPaise": 0, "refundReversedPaise": 0, "createdAtMs": self.now(), "updatedAtMs": self.now()})
        async def save(tx):
            current = record(await tx.get(path("Invoices", invoice_id)))
            treasury = record(await tx.get(path("Treasury", "test")))
            require(current["status"] == "captured" and not current.get("activeRefundId") and not current.get("review"), "Invoice is locked.")
            if current.get("planCreated"):
                return
            cost_budget = current.get("gatewayFeePaise", 0) + len(destinations) * agreement["routeFeeBudgetPaise"]
            # Reserve all expenses independently: a later full refund also returns
            # the platform's commission, while provider charges may be retained.
            required_reserve = cost_budget
            require(treasury.get("availablePaise", 0) >= required_reserve,
                    "Add an explicit synthetic platform expense budget; deposits cannot fund fees.")
            tx.set(path("Treasury", "test"), {"mode": "test", "availablePaise": treasury.get("availablePaise", 0) - required_reserve,
                "updatedAtMs": self.now()})
            tx.update(path("Invoices", invoice_id), {"planCreated": True, "retained": retained,
                "retainedByComponent": retained_by_component,
                "transferIds": [part["lineId"] for part in destinations], "reservedExpensePaise": required_reserve,
                "costBudgetPaise": cost_budget, "updatedAtMs": self.now()})
            for part in destinations:
                tx.set(path("Transfers", part["lineId"]), part)
        await self.store.transaction(save)
        await self.publish(invoice_id)

    async def reconcile_transfer(self, line_id, actual=None):
        line = await self.read("Transfers", line_id)
        invoice = await self.read("Invoices", line["invoiceId"])
        if actual is None:
            candidates = [row for row in await self.provider.payment_transfers(invoice["gatewayPaymentId"])
                if record(row.get("notes")).get("tk2_finance_transfer") == line.get("attemptId", line_id)]
            if len(candidates) > 1:
                await self.review(invoice["id"], "duplicate_transfer")
                return
            if not candidates:
                return  # Unknown stays unknown: absence is not proof a POST failed.
            actual = await self.provider.transfer(candidates[0]["id"])
        require(actual.get("entity") == "transfer" and actual.get("recipient") == line["accountId"] and
                actual.get("source") == invoice["gatewayPaymentId"] and actual.get("amount") == line["amountPaise"]
                and actual.get("currency") == "INR" and record(actual.get("notes")).get("tk2_finance_transfer") == line.get("attemptId", line_id),
                "Transfer ownership or amount does not match.")
        transfer_id = reference(actual.get("id"))
        require(not line.get("providerId") or line["providerId"] == transfer_id, "Another transfer is already assigned.")
        reversed_amount = money(actual.get("amount_reversed", 0))
        require(reversed_amount <= line["amountPaise"], "Reversal exceeds the transfer.")
        if reversed_amount > line.get("refundReversedPaise", 0) and not invoice.get("activeRefundId"):
            await self.review(invoice["id"], "external_reversal")
        state = "held" if actual.get("on_hold") in (True, 1) else "awaiting_settlement"
        if actual.get("status") == "failed":
            state = "failed"
        elif actual.get("status") != "processed":
            state = "processing"
        if reversed_amount == line["amountPaise"]:
            state = "reversed"
        settlement_id = actual.get("recipient_settlement_id")
        if settlement_id and state == "awaiting_settlement":
            settlement_rows = await self.provider.settlement_transfers(reference(settlement_id))
            matching = next((row for row in settlement_rows if row.get("id") == transfer_id and row.get("recipient") == line["accountId"]), {})
            settlement = record(matching.get("recipient_settlement"))
            if settlement.get("id") == settlement_id and settlement.get("entity") == "settlement" and settlement.get("status") == "processed":
                state = "settled"
        if line.get("state") == "settled" and state == "awaiting_settlement":
            state = "settled"  # A missing expansion cannot regress confirmed settlement.
        changes = {"providerId": transfer_id, "state": state, "reversedPaise": reversed_amount,
                   "recipientSettlementId": settlement_id or "", "updatedAtMs": self.now()}
        if type(actual.get("fees")) is int:
            changes["providerFeePaise"] = money(actual["fees"])
        async def save(tx):
            current = record(await tx.get(path("Transfers", line_id)))
            claim = record(await tx.get(path("TransferClaims", transfer_id)))
            require(not claim or claim.get("lineId") == line_id, "Transfer is claimed by another line.")
            require(not current.get("providerId") or current["providerId"] == transfer_id, "Transfer identity changed.")
            # Preserve monotonic reversals when webhooks arrive out of order.
            changes["reversedPaise"] = max(current.get("reversedPaise", 0), reversed_amount)
            if changes["reversedPaise"] == current["amountPaise"]:
                changes["state"] = "reversed"
            tx.update(path("Transfers", line_id), changes)
            tx.set(path("TransferClaims", transfer_id), {"invoiceId": invoice["id"], "lineId": line_id, "mode": "test"})
        await self.store.transaction(save)
        await self.publish(invoice["id"])

    async def dispatch(self, invoice_id):
        await self.sync_payment(invoice_id)
        invoice = await self.read("Invoices", invoice_id)
        require(not invoice.get("review") and not invoice.get("activeRefundId"), "Invoice is locked for review/refund.")
        if not invoice.get("planCreated"):
            await self.prepare_plan(invoice_id)
        invoice = await self.read("Invoices", invoice_id)
        await self.verify_transfer_inventory(invoice)
        paused = False
        for id in invoice["transferIds"]:
            line = await self.read("Transfers", id)
            if line["state"] == "cancelled":
                continue
            if line["state"] != "reserved":
                await self.reconcile_transfer(id)
                line = await self.read("Transfers", id)
                if line["state"] in ("posting", "unknown", "failed", "review"):
                    break
                continue
            # Keep the allocation refundable, including after partial refunds.
            # Do not round up, mark paid, or post an invalid transfer.
            require(line["amountPaise"] >= ROUTE_MIN_PAISE,
                    "Route requires at least 100 paise per transfer.", "below-route-minimum")
            beneficiary = await self.verify_beneficiary(line["beneficiaryId"])
            require(beneficiary["ready"] and (not line["accountId"] or beneficiary["accountId"] == line["accountId"]), "Destination changed; review before dispatch.")
            line["accountId"] = beneficiary["accountId"]
            async def claim(tx):
                current = record(await tx.get(path("Transfers", id)))
                parent = record(await tx.get(path("Invoices", invoice_id)))
                require(not parent.get("review") and not parent.get("activeRefundId"), "Invoice is locked.")
                if current["state"] != "reserved":
                    return False
                require(current["amountPaise"] == line["amountPaise"]
                        and current.get("attemptId") == line.get("attemptId"),
                        "Transfer changed. Reconcile before posting.")
                if await money_paused(tx, current["recipientUid"]):
                    return None
                tx.update(path("Transfers", id), {"accountId": line["accountId"], "state": "posting", "postedAtMs": self.now(), "updatedAtMs": self.now()})
                return True
            claimed = await self.store.transaction(claim)
            if not claimed:
                paused = paused or claimed is None
                continue
            try:
                reply = await self.provider.create_transfer(invoice["gatewayPaymentId"], line, line.get("attemptId", id))
                rows = reply.get("items", [])
                require(reply.get("entity") == "collection" and len(rows) == 1, "Transfer response needs reconciliation.")
                await self.reconcile_transfer(id, rows[0])
            except Exception:
                await self.change("Transfers", id, {"state": "unknown"})
                break
        await self.publish(invoice_id)
        require(not paused, MONEY_PAUSED)

    async def release(self, invoice_id):
        await self.sync_payment(invoice_id)
        invoice = await self.read("Invoices", invoice_id)
        require(not invoice.get("review") and not invoice.get("activeRefundId"), "Refund/review blocks release.")
        await self.verify_transfer_inventory(invoice)
        agreement = await self.read("Contracts", invoice["contractId"])
        lines = [await self.read("Transfers", id) for id in invoice.get("transferIds", [])]
        require(all(row["state"] not in ("reserved", "posting", "unknown", "failed", "processing", "releasing") for row in lines),
                "Resolve every transfer before releasing a partial payout plan.")
        # Budget excludes all refundable deposits and held maintenance/repair liabilities.
        actual_fees = invoice.get("gatewayFeePaise", 0) + sum(row.get("providerFeePaise", agreement["routeFeeBudgetPaise"]) + row.get("previousFeesPaise", 0) for row in lines)
        if actual_fees > invoice.get("costBudgetPaise", 0):
            await self.review(invoice_id, "provider_cost_exceeds_budget")
            return
        paused = False
        for line in lines:
            if line["state"] != "held" or line["releaseAtMs"] > self.now():
                continue
            if line["kind"] != "visit":
                require(agreement["signedTestEvidence"] and agreement["moveInAtMs"] <= self.now(), "Signing/move-in gates are not met.")
                for tenant in agreement["tenants"]:
                    first = await self.read("FirstPayments", digest([agreement["id"], tenant["uid"]]))
                    paid = await self.read("Invoices", first.get("invoiceId", "missing"))
                    require(paid.get("status") == "captured" and not paid.get("refundedPaise") and
                            not paid.get("activeRefundId") and not paid.get("review"), "Every tenant's first invoice must be captured.")
            beneficiary = await self.verify_beneficiary(line["beneficiaryId"])
            require(beneficiary["ready"] and beneficiary["accountId"] == line["accountId"], "Re-verify the beneficiary before release.")
            # Re-fetch the transfer first. PATCH is a state setter, not another transfer POST.
            await self.reconcile_transfer(line["lineId"])
            current = await self.read("Transfers", line["lineId"])
            if current["state"] != "held":
                continue
            async def claim_release(tx):
                parent = record(await tx.get(path("Invoices", invoice_id)))
                latest = record(await tx.get(path("Transfers", line["lineId"])))
                require(not parent.get("activeRefundId") and not parent.get("review"), "Invoice became locked.")
                if latest["state"] != "held":
                    return False
                if await money_paused(tx, latest["recipientUid"]):
                    return None
                tx.update(path("Transfers", line["lineId"]), {"state": "releasing", "releasedAtMs": self.now(), "updatedAtMs": self.now()})
                return True
            claimed = await self.store.transaction(claim_release)
            if not claimed:
                paused = paused or claimed is None
                continue
            await self.provider.release(current["providerId"])
            await self.reconcile_transfer(line["lineId"])
        await self.publish(invoice_id)
        require(not paused, MONEY_PAUSED)

    async def retry_transfer(self, auth, data):
        data = record(data)
        uid, _, invoice = await self.invoice_access(auth, data.get("invoiceId"), operator=True)
        line_id, request_id = reference(data.get("lineId")), reference(data.get("requestId"))
        line = await self.read("Transfers", line_id)
        require(line.get("invoiceId") == invoice["id"], "This transfer is not on that invoice.")
        if request_id in line.get("retryRequests", []):
            return await self.status(auth, {"invoiceId": invoice["id"]})
        require(line.get("state") == "failed" and line.get("providerId"), "Only a conclusively failed transfer may be replaced.")
        actual = await self.provider.transfer(line["providerId"])
        require(actual.get("status") == "failed" and not actual.get("amount_reversed") and
                actual.get("source") == invoice["gatewayPaymentId"] and actual.get("recipient") == line["accountId"], "Provider has not confirmed failure.")
        beneficiary = await self.verify_beneficiary(line["beneficiaryId"])
        require(beneficiary["ready"] and beneficiary["accountId"] == line["accountId"],
                "Re-verify the beneficiary before retrying.")
        async def reset(tx):
            current = record(await tx.get(path("Transfers", line_id)))
            parent = record(await tx.get(path("Invoices", invoice["id"])))
            require(not parent.get("activeRefundId") and not parent.get("review"), "The invoice is locked.")
            require(current["state"] == "failed" and current.get("providerId") == actual["id"], "Transfer changed; refresh first.")
            requests = current.get("retryRequests", [])
            require(len(requests) < 3, "Repeated payout failure needs provider support.")
            tx.update(path("Transfers", line_id), {"state": "reserved", "providerId": "", "attemptId": digest([line_id, request_id]),
                "retryRequests": [*requests, request_id], "previousProviderIds": [*current.get("previousProviderIds", []), actual["id"]],
                "previousFeesPaise": current.get("previousFeesPaise", 0) + money(actual.get("fees", 0)), "updatedAtMs": self.now()})
        await self.store.transaction(reset)
        await self.audit(line_id, "failed_transfer_retry", {"operatorUid": uid, "requestId": request_id})
        await self.enqueue(invoice["id"])
        return await self.status(auth, {"invoiceId": invoice["id"]})
