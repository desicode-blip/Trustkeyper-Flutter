"""Developer-only bridge from Test smoke tools to native Python providers.

Credentials travel on stdin, never in command arguments, output or logs.
This file is outside the deployed Firebase source.
"""

import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "functions"))
from backend.shared.compat import _clean_json, resolve
from backend.infrastructure.payments.razorpay_test_provider import razorpayTestProvider
from backend.infrastructure.payments.razorpay_route_test_provider import razorpayRouteTestProvider
from backend.domain.payments.rent_payments import validPaymentSignature


async def execute(value):
    family, method = value["family"], value["method"]
    credentials = value["credentials"]
    if not credentials["keyId"].startswith("rzp_test_"):
        raise ValueError("Only Test provider credentials are accepted.")
    if family == "signature":
        return validPaymentSignature(*value["args"])
    allowed = {
        "checkout": {"createOrder", "findOrders", "orderPayments", "payment"},
        "route": {
            "linkedAccount",
            "readiness",
            "createHeldTransfers",
            "transfers",
            "transfer",
            "hold",
            "release",
            "reconcile",
        },
    }
    if method not in allowed.get(family, set()):
        raise ValueError("Unsupported Test provider operation.")
    factory = (
        razorpayTestProvider if family == "checkout" else razorpayRouteTestProvider
    )
    provider = factory(credentials["keyId"], credentials["keySecret"])
    return await resolve(provider[method](*value["args"]))


if __name__ == "__main__":
    try:
        result = asyncio.run(execute(json.load(sys.stdin)))
        json.dump({"result": _clean_json(result)}, sys.stdout, ensure_ascii=False)
    except Exception as error:
        code = getattr(error, "code", "internal")
        if not isinstance(code, str) or len(code) > 80:
            code = "internal"
        json.dump(
            {
                "error": {
                    "code": code,
                    "message": "Python Test provider operation failed.",
                }
            },
            sys.stdout,
        )
        sys.exit(1)
