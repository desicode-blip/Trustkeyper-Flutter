"""Shared Razorpay transport. Concrete adapters enforce separate credential modes."""

import base64
import json
import logging
from urllib.parse import urlencode

from backend.domain.payments.visit_payments import RefundAccessDenied, RefundBalanceLow, VisitPaymentError
from backend.shared.diagnostics import provider_event


def registration_error(response):
    """Map provider errors to fixed messages. Never expose the provider's raw values."""
    if response.get("status") == 409:
        return VisitPaymentError("already-exists",
            "Razorpay reported a registration conflict. Contact TrustKeyper before trying again.")
    if response.get("status") in (401, 403):
        return VisitPaymentError("failed-precondition",
            "Razorpay did not authorize TrustKeyper to register this account. Contact support.")
    if response.get("status") not in (400, 422):
        return VisitPaymentError("unavailable",
            "Razorpay did not confirm registration. Check payout status before retrying.")
    try:
        error = response["json"]()["error"]
        field = str(error.get("field", "")).split(".")[-1]
        reason = str(error.get("reason", ""))
        description = str(error.get("description", "")).lower()
    except (LookupError, TypeError, AttributeError, ValueError):
        field = reason = description = ""
    if reason in ("feature_not_enabled", "access_denied") or "not enabled" in description:
        return VisitPaymentError("failed-precondition",
            "Razorpay has restricted this registration. TrustKeyper support needs to check Route access.")
    if "already" in description and any(word in description for word in ("linked", "registered", "exists", "in use")):
        return VisitPaymentError("already-exists",
            "Razorpay reports an existing registration. Contact TrustKeyper to check your payout profile.")
    fields = {
        "legal_business_name": "Check your full legal name against your bank records.",
        "beneficiary_name": "Use the exact account holder name on your bank records.",
        "email": "Check the email address for this payout profile.",
        "phone": "Check your verified mobile number with TrustKeyper support.",
        "account_number": "Check your bank account number and enter it twice.",
        "code": "Check the IFSC with your bank.",
        "ifsc": "Check the IFSC with your bank.",
        "pan": "Ask TrustKeyper support to review the individual registration requirements.",
        "business_type": "Ask TrustKeyper support to check individual property agent registration.",
    }
    if not field and "ifsc" in description:
        field = "ifsc"
    if not field and "pan" in description.split():
        field = "pan"
    # Only log labels defined above. Provider descriptions, IDs and metadata
    # can contain the applicant's identity or bank details.
    logging.getLogger("trustkeyper").warning("route.registration.invalid.%s",
                                          field if field in fields else "unclassified")
    tip = fields.get(field, "Contact TrustKeyper support before trying again.")
    return VisitPaymentError("invalid-argument", "Razorpay declined registration. " + tip)


class VisitTransport:
    async def request(self, path, *, body=None, headers=None, version="v1", patch=False):
        authorization = base64.b64encode(
            f"{self.key_id}:{self.key_secret}".encode()
        ).decode()
        options = {
            "method": "PATCH" if patch else "GET" if body is None else "POST",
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
                f"https://api.razorpay.com/{version}/" + path, options
            )
            if not response["ok"]:
                if path.endswith("/refund"):
                    try:
                        error = response["json"]()["error"]
                        description = str(error.get("description", "")).lower()
                    except (LookupError, TypeError, AttributeError, ValueError):
                        description = ""
                    insufficient = response.get("status") == 400 and any(
                        hint in description for hint in (
                            "insufficient balance", "not enough balance", "low balance",
                            "does not have enough balance", "does not have sufficient balance",
                            "balance is insufficient", "balance is low",
                        ))
                    provider_event("razorpay.visit.refund", status=response.get("status"),
                                   error_type="insufficient_balance" if insufficient else "declined")
                    if insufficient:
                        raise RefundBalanceLow()
                if patch and response.get("status") in (400, 422):
                    raise VisitPaymentError("invalid-argument",
                        "Razorpay declined the change. Check payout status and your bank details.")
                if path == "accounts" and version == "v2" and body is not None:
                    raise registration_error(response)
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
