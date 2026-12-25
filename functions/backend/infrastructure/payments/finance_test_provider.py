"""Bounded native Python Razorpay TEST transport; no Live credential path."""

import base64
import json
import re
from urllib.parse import urlencode

from backend.domain.payments.finance.model import FinanceError, RefundHistoryDenied, RouteAccessDenied, require
from backend.infrastructure.http import fetch


class ProviderError(FinanceError):
    def __init__(self, *, uncertain=True):
        super().__init__("unavailable", "Provider outcome needs reconciliation before another write.")
        self.uncertain = uncertain


class FinanceTestProvider:
    mode = "test"

    def __init__(self, key_id, key_secret, *, fetcher=fetch):
        require(isinstance(key_id, str) and re.fullmatch(r"rzp_test_[A-Za-z0-9]+", key_id)
                and isinstance(key_secret, str) and len(key_secret) >= 20,
                "Only configured Razorpay TEST credentials are accepted.")
        self.key_id, self.key_secret, self.fetcher = key_id, key_secret, fetcher

    async def request(self, path, *, method="GET", body=None, headers=None):
        require(path.startswith(("v1/", "v2/")) and ".." not in path and ":" not in path,
                "Invalid provider route.")
        options = {"method": method, "signal": 20, "headers": {
            "Authorization": "Basic " + base64.b64encode(f"{self.key_id}:{self.key_secret}".encode()).decode(),
            "Content-Type": "application/json", **(headers or {})}}
        if body is not None:
            options["body"] = json.dumps(body, separators=(",", ":"))
        try:
            response = await self.fetcher("https://api.razorpay.com/" + path, options)
            if not response["ok"]:
                # No provider description/body reaches logs, users or audit documents.
                if method == "POST" and path == "v2/accounts" and response.get("status") == 403:
                    raise RouteAccessDenied()
                if method == "GET" and "/refunds" in path and response.get("status") == 403:
                    raise RefundHistoryDenied()
                raise ProviderError(uncertain=response.get("status", 500) >= 500)
            value = response["json"]()
            require(isinstance(value, dict), "Invalid provider response.", "unavailable")
            return value
        except FinanceError:
            raise
        except Exception:
            raise ProviderError() from None

    async def collection(self, path):
        rows = []
        separator = "&" if "?" in path else "?"
        for skip in range(0, 500, 100):
            value = await self.request(path + separator + urlencode({"count": 100, "skip": skip}))
            require(value.get("entity") == "collection" and isinstance(value.get("items"), list),
                    "Provider collection is unavailable.", "unavailable")
            rows.extend(value["items"])
            if len(value["items"]) < 100:
                return rows
        raise FinanceError("failed-precondition", "Provider pagination limit needs finance review.")

    async def create_order(self, invoice):
        return await self.request("v1/orders", method="POST", body={
            "amount": invoice["amountPaise"], "currency": "INR", "receipt": "fi_" + invoice["id"],
            "notes": {"tk2_finance_invoice": invoice["id"]}})

    async def find_orders(self, receipt):
        return await self.collection("v1/orders?" + urlencode({"receipt": receipt}))

    async def payment(self, payment_id):
        return await self.request(f"v1/payments/{payment_id}")

    async def order(self, order_id):
        return await self.request(f"v1/orders/{order_id}")

    async def order_payments(self, order_id):
        return await self.collection(f"v1/orders/{order_id}/payments")

    async def account(self, account_id):
        return await self.request(f"v2/accounts/{account_id}")

    async def product(self, account_id, product_id):
        return await self.request(f"v2/accounts/{account_id}/products/{product_id}")

    async def create_test_account(self, operation_id, role):
        # These are explicitly synthetic sandbox destinations, never a person's KYC.
        return await self.request("v2/accounts", method="POST", headers={"Idempotency-Key": operation_id}, body={
            "type": "route", "tnc_accepted": True, "reference_id": "tk2test_" + operation_id[:24],
            "legal_business_name": f"TrustKeyper Synthetic Test {role.title()}", "business_type": "individual",
            "email": f"tk2.{operation_id[:20]}@example.com", "phone": "9000090000",
            "legal_info": {"pan": "ABCDE1234F"},
            "notes": {"tk2_finance_synthetic": "true", "operation": operation_id},
            "settlement_accounts": [{"method": "bank_account", "bank_account": {
                "account_number": "1234567890123456", "beneficiary_name": "TrustKeyper Test Beneficiary",
                "code_type": "ifsc", "code": "HDFC0000317", "currency": "INR", "is_default": True}}]})

    async def payment_transfers(self, payment_id):
        return await self.collection(f"v1/payments/{payment_id}/transfers")

    async def create_transfer(self, payment_id, part, operation_id):
        return await self.request(f"v1/payments/{payment_id}/transfers", method="POST", body={"transfers": [{
            "account": part["accountId"], "amount": part["amountPaise"], "currency": "INR", "on_hold": True,
            "notes": {"tk2_finance_transfer": operation_id}}]})

    async def transfer(self, transfer_id):
        return await self.request(f"v1/transfers/{transfer_id}")

    async def release(self, transfer_id):
        return await self.request(f"v1/transfers/{transfer_id}", method="PATCH", body={"on_hold": False})

    async def settlement_transfers(self, settlement_id):
        return await self.collection("v1/transfers?" + urlencode({"recipient_settlement_id": settlement_id,
                                                                  "expand[]": "recipient_settlement"}))

    async def reversals(self, transfer_id):
        return await self.collection(f"v1/transfers/{transfer_id}/reversals")

    async def reverse(self, transfer_id, amount, operation_id):
        return await self.request(f"v1/transfers/{transfer_id}/reversals", method="POST", body={
            "amount": amount, "notes": {"tk2_finance_reversal": operation_id}})

    async def refund(self, payment_id, amount, operation_id):
        return await self.request(f"v1/payments/{payment_id}/refund", method="POST",
            headers={"X-Refund-Idempotency": operation_id}, body={
                "amount": amount, "speed": "normal", "receipt": operation_id})

    async def refunds(self, payment_id):
        return await self.collection(f"v1/payments/{payment_id}/refunds")

    async def refund_record(self, refund_id):
        return await self.request(f"v1/refunds/{refund_id}")
