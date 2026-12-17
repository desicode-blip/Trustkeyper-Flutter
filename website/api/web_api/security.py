"""Compatible signed contact proofs and constant-time OTP verification."""

import base64
import hashlib
import hmac
import json
import re
import secrets


def clean_target(channel, raw):
    if not isinstance(raw, str):
        return None
    if channel == "phone":
        value = re.sub("[^0-9]", "", raw)
        if len(value) == 12 and value.startswith("91"):
            value = value[2:]
        return value if re.fullmatch("[6-9][0-9]{9}", value) else None
    if channel == "email":
        value = raw.strip().lower()
        return (
            value
            if len(value) <= 254 and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}", value)
            else None
        )
    return None


def code_hash(secret, channel, target, code):
    return hmac.new(
        secret.encode(), f"{channel}|{target}|{code}".encode(), hashlib.sha256
    ).hexdigest()


def target_key(secret, channel, target):
    return hmac.new(
        secret.encode(), f"key|{channel}|{target}".encode(), hashlib.sha256
    ).hexdigest()[:40]


def _b64(value):
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def issue_token(secret, channel, target, expires):
    payload = _b64(
        json.dumps(
            {
                "c": channel,
                "t": target,
                "e": int(expires.timestamp()),
                "n": secrets.randbits(32),
            },
            separators=(",", ":"),
        ).encode()
    )
    signature = _b64(
        hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    )
    return payload + "." + signature


def read_token(secret, token, now):
    if not isinstance(token, str) or len(token) > 2048:
        return None
    parts = token.split(".")
    if len(parts) != 2 or not re.fullmatch("[A-Za-z0-9_-]+", parts[0]):
        return None
    signature = _b64(
        hmac.new(secret.encode(), parts[0].encode(), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(signature, parts[1]):
        return None
    try:
        value = json.loads(
            base64.urlsafe_b64decode(parts[0] + "=" * (-len(parts[0]) % 4))
        )
        if (
            not isinstance(value, dict)
            or type(value.get("e")) is not int
            or now.timestamp() > value["e"]
        ):
            return None
        channel, target = value.get("c"), value.get("t")
        return (
            {"channel": channel, "target": target}
            if clean_target(channel, target) == target
            else None
        )
    except (ValueError, TypeError, UnicodeError):
        return None
