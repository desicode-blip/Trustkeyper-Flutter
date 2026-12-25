"""Private Cloud Run probe, invoked only after both outbound IP checks."""
import base64
import http.client
import json
import os
import ssl
import sys


def check_reads(context):
    key = os.environ.pop("RAZORPAY_LIVE_KEY_ID")
    secret = os.environ.pop("RAZORPAY_LIVE_KEY_SECRET")
    if not key.startswith("rzp_live_") or not secret.strip():
        raise ValueError()
    auth = base64.b64encode(f"{key}:{secret}".encode("ascii")).decode("ascii")
    for resource in ("orders", "transfers"):
        connection = http.client.HTTPSConnection("api.razorpay.com", timeout=12, context=context)
        try:
            # No redirect handling, no write methods, no response data in logs.
            connection.request("GET", f"/v1/{resource}?count=1&skip=0",
                               headers={"Authorization": "Basic " + auth})
            response = connection.getresponse()
            print("Live read", resource, response.status, flush=True)
            if response.status != 200:
                return False
            data = json.loads(response.read(131072))
            if data.get("entity") != "collection" or not isinstance(data.get("items"), list):
                return False
        finally:
            connection.close()
    return True


if __name__ == "__main__":
    try:
        success = check_reads(ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt"))
    except Exception:
        success = False
    sys.exit(0 if success else 4)
