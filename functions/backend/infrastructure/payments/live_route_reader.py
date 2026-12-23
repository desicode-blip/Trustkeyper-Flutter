"""Read-only Route lookups. No shared Test transport, payment or account writes."""

import base64
import hashlib
import hmac
import re

from backend.domain.payments.finance.live_review import provider_id
from backend.domain.payments.finance.model import FinanceError, require
from backend.infrastructure.http import fetch


class LiveRouteReader:
    mode = "live"

    def __init__(self, key_id, secret, expected_key_sha256, *, fetcher=fetch):
        require(isinstance(key_id, str) and re.fullmatch(r"rzp_live_[A-Za-z0-9]{8,64}", key_id)
                and isinstance(secret, str) and 20 <= len(secret) <= 256 and re.fullmatch(r"[!-~]+", secret)
                and isinstance(expected_key_sha256, str) and re.fullmatch("[a-f0-9]{64}", expected_key_sha256)
                and hmac.compare_digest(hashlib.sha256(key_id.encode()).hexdigest(), expected_key_sha256),
                "Live credentials must match the independently approved TrustKeyper key ID.")
        self._auth = "Basic " + base64.b64encode(f"{key_id}:{secret}".encode()).decode()
        self._fetch = fetcher

    async def _get(self, path):
        try:
            response = await self._fetch("https://api.razorpay.com/" + path, {
                "method": "GET", "signal": 15,
                "headers": {"Authorization": self._auth, "Accept": "application/json"},
            })
            status = response.get("status")
            if status in (401, 403):
                raise FinanceError("permission-denied", "Merchant access denied. Check the Live key and Route access.")
            if status == 404:
                raise FinanceError("not-found", "The provider reference is unavailable for this merchant.")
            require(status == 200 and response.get("ok") is True, "Provider lookup failed.", "unavailable")
            value = response["json"]()
            require(isinstance(value, dict), "Unrecognized response.", "unavailable")
            return value
        except FinanceError:
            raise
        except Exception:
            raise FinanceError("unavailable", "Provider lookup could not be verified.") from None

    async def account(self, account_id):
        return await self._get("v2/accounts/" + provider_id(account_id, "acc"))

    async def product(self, account_id, product_id):
        return await self._get("v2/accounts/" + provider_id(account_id, "acc")
                               + "/products/" + provider_id(product_id, "acc_prd"))

    async def order(self, order_id):
        return await self._get("v1/orders/" + provider_id(order_id, "order"))

    async def payment(self, payment_id):
        return await self._get("v1/payments/" + provider_id(payment_id, "pay"))

    async def transfers(self, payment_id):
        path = "v1/payments/" + provider_id(payment_id, "pay") + "/transfers"
        # Never silently truncate a payment with a larger transfer history.
        response = await self._get(path + "?count=100")
        rows = response.get("items")
        require(response.get("entity") == "collection" and isinstance(rows, list)
                and len(rows) < 100 and response.get("count") == len(rows)
                and all(isinstance(row, dict) for row in rows),
                "Transfer history incomplete. Review before proceeding.")
        return rows

    async def settlement(self, settlement_id, transfer):
        path = "v1/transfers?recipient_settlement_id=" + provider_id(settlement_id, "setl")
        path += "&expand%5B%5D=recipient_settlement&count=100"
        for skip in range(0, 500, 100):
            result = await self._get(path + "&skip=" + str(skip))
            items = result.get("items")
            require(result.get("entity") == "collection" and isinstance(items, list)
                    and len(items) <= 100 and result.get("count") == len(items)
                    and all(isinstance(item, dict) for item in items),
                    "Settlement history incomplete.")
            for item in items:
                if item.get("id") == transfer["id"]:
                    fields = ("entity", "source", "recipient", "amount", "currency", "amount_reversed",
                              "on_hold", "recipient_settlement_id", "settlement_status", "status", "fees", "tax")
                    require(all(item.get(k) == transfer.get(k) for k in fields),
                            "Transfer changed during settlement lookup.")
                    return item.get("recipient_settlement")
            if len(items) < 100:
                break
        return None
