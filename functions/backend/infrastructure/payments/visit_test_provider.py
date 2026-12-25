"""Razorpay TEST transport only. Credentials never leave this adapter."""

import base64
import json
from urllib.parse import urlencode

from backend.domain.payments.visit_payments import RefundAccessDenied, VisitPaymentError
from backend.infrastructure.http import fetch


class RazorpayVisitTestProvider:
    def __init__(self, key_id, key_secret, *, fetcher=fetch):
        if (
            not isinstance(key_id, str)
            or not key_id.startswith("rzp_test_")
            or not isinstance(key_secret, str)
            or len(key_secret) < 20
        ):
            raise VisitPaymentError(
                "failed-precondition", "Only configured Razorpay test mode is enabled."
            )
        self.key_id = key_id
        self.key_secret = key_secret
        self.fetcher = fetcher

    async def request(self, path, *, body=None, headers=None):
        authorization = base64.b64encode(
            f"{self.key_id}:{self.key_secret}".encode()
        ).decode()
        options = {
            "method": "GET" if body is None else "POST",
            "signal": 20,
            "headers": {
                "Authorization": f"Basic {authorization}",
                "Content-Type": "application/json",
                **(headers or {}),
            },
        }
        if body is not None:
            options["body"] = json.dumps(body, separators=(",", ":"))
        try:
            response = await self.fetcher(
                "https://api.razorpay.com/v1/" + path, options
            )
            if not response["ok"]:
                if response.get("status") == 403 and ("/refund" in path or path.startswith("refunds/")):
                    raise RefundAccessDenied()
                raise VisitPaymentError(
                    "unavailable",
                    "The gateway could not confirm this request. Check status before retrying.",
                )
            value = response["json"]()
            if not isinstance(value, dict):
                raise ValueError("Unexpected provider response")
            return value
        except VisitPaymentError:
            raise
        except Exception:
            raise VisitPaymentError(
                "unavailable",
                "Payment status is uncertain. Check status before paying again.",
            ) from None

    async def collection(self, path):
        value = await self.request(path)
        if value.get("entity") != "collection" or not isinstance(
            value.get("items"), list
        ):
            raise VisitPaymentError(
                "unavailable", "Gateway records could not be confirmed."
            )
        if len(value["items"]) >= 100:
            raise VisitPaymentError(
                "failed-precondition", "Gateway records need payment support review."
            )
        return value["items"]

    async def create_order(self, body):
        return await self.request("orders", body=body)

    async def find_orders(self, receipt):
        return await self.collection(
            "orders?" + urlencode({"receipt": receipt, "count": 100})
        )

    async def order(self, order_id):
        return await self.request(f"orders/{order_id}")

    async def order_payments(self, order_id):
        return await self.collection(f"orders/{order_id}/payments?count=100")

    async def payment(self, payment_id):
        return await self.request(f"payments/{payment_id}")

    async def create_refund(self, payment_id, amount, key):
        return await self.request(
            f"payments/{payment_id}/refund",
            body={
                "amount": amount,
                "speed": "normal",
                "receipt": key,
            },
            headers={"X-Refund-Idempotency": key},
        )

    async def payment_refunds(self, payment_id):
        return await self.collection(f"payments/{payment_id}/refunds?count=100")

    async def refund(self, refund_id):
        return await self.request(f"refunds/{refund_id}")
