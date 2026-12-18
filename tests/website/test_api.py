"""Website endpoint contracts and security/concurrency regressions."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import hashlib
import hmac
import re
import sys
from pathlib import Path

import pytest

from web_api import create_app
from web_api.config import Config
from web_api.security import clean_target, issue_token, read_token, target_key
from web_api.integrations.development import MemoryEmail, MemorySms
from web_api.persistence.memory import MemoryStore


@pytest.fixture
def flow(monkeypatch):
    monkeypatch.setattr("web_api.domain.contacts.secrets.randbelow", lambda _: 123456)
    clock = [datetime(2026, 11, 1, 10, tzinfo=timezone.utc)]
    config = Config(secret="x" * 40, leads_to=("leads@example.test",))
    store, sms, email = MemoryStore(lambda: clock[0]), MemorySms(), MemoryEmail()
    app = create_app(config, store, sms, email, lambda: clock[0])
    app.testing = True
    return {
        "app": app,
        "client": app.test_client(),
        "config": config,
        "store": store,
        "sms": sms,
        "email": email,
        "clock": clock,
    }


def post(flow, path, body, ip="192.0.2.1"):
    return flow["client"].post(path, json=body, environ_overrides={"REMOTE_ADDR": ip})


def send(flow, target="9876543210", channel="phone", **extra):
    return post(flow, "/api/otp/send", {"channel": channel, "target": target, **extra})


def verify(flow, code, target="9876543210", channel="phone"):
    return post(
        flow, "/api/otp/verify", {"channel": channel, "target": target, "code": code}
    )


def token(flow, target="9876543210"):
    assert send(flow, target).status_code == 200
    return verify(flow, flow["sms"].sent[target], target).json["token"]


def lead(proof, **values):
    return {
        "firstName": "Example",
        "lastName": "Person",
        "role": "property_owner",
        "serviceTiming": "exploring",
        "phone": "9876543210",
        "email": "",
        "message": "Synthetic test enquiry",
        "requestId": "req-12345678",
        "otpToken": proof,
        **values,
    }


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("9876543210", "9876543210"),
        ("+91 98765 43210", "9876543210"),
        ("1234567890", None),
        ("98765", None),
        ("９８７６５４３２１０", None),
    ],
)
def test_phone_normalization(raw, expected):
    assert clean_target("phone", raw) == expected


def test_email_normalization():
    assert clean_target("email", " Owner@Example.COM ") == "owner@example.com"
    assert clean_target("email", "not-an-email") is None


def test_signed_tokens_expiry_tampering_and_wrong_secret(flow):
    now = flow["clock"][0]
    proof = issue_token(
        flow["config"].secret, "phone", "9876543210", now + timedelta(minutes=30)
    )
    assert read_token(flow["config"].secret, proof, now)["target"] == "9876543210"
    assert read_token(flow["config"].secret, proof, now + timedelta(minutes=31)) is None
    assert read_token("y" * 40, proof, now) is None
    assert read_token(flow["config"].secret, proof + "x", now) is None


def test_dart_token_wire_format_is_accepted(flow):
    import base64, json

    payload = (
        base64.urlsafe_b64encode(
            json.dumps(
                {
                    "c": "phone",
                    "t": "9876543210",
                    "e": int((flow["clock"][0] + timedelta(minutes=30)).timestamp()),
                    "n": 42,
                },
                separators=(",", ":"),
            ).encode()
        )
        .decode()
        .rstrip("=")
    )
    signature = (
        base64.urlsafe_b64encode(
            hmac.new(
                flow["config"].secret.encode(), payload.encode(), hashlib.sha256
            ).digest()
        )
        .decode()
        .rstrip("=")
    )
    assert (
        read_token(flow["config"].secret, payload + "." + signature, flow["clock"][0])[
            "target"
        ]
        == "9876543210"
    )


def test_invalid_configuration_fails_without_secret_values():
    with pytest.raises(ValueError):
        Config.from_env({"SMS_PROVIDER": "msg91", "STORE": "firestore"}).validate()


def test_explicitly_disabled_sms_never_creates_or_delivers_a_challenge(flow):
    config = replace(flow["config"], sms_provider="disabled")
    app = create_app(
        config, flow["store"], flow["sms"], flow["email"], lambda: flow["clock"][0]
    )
    response = app.test_client().post(
        "/api/otp/send", json={"channel": "phone", "target": "9876543210"}
    )
    assert response.status_code == 503 and response.json == {
        "sent": False,
        "error": "sms_unavailable",
    }
    assert flow["store"].otps == {} and flow["sms"].sent == {}
    email = app.test_client().post(
        "/api/otp/send", json={"channel": "email", "target": "synthetic@example.test"}
    )
    assert email.status_code == 200 and len(flow["email"].sent) == 1


def test_cloud_runtime_accepts_explicit_disabled_sms_but_never_console_delivery(
    monkeypatch,
):
    monkeypatch.setenv("K_SERVICE", "synthetic-service")
    config = Config(
        secret="x" * 40,
        store="firestore",
        project="demo-test",
        sms_provider="disabled",
        email_provider="resend",
        resend_api_key="synthetic-fixture",
    )
    config.validate()
    for invalid in [
        replace(config, sms_provider="console"),
        replace(config, email_provider="console"),
        replace(config, store="memory"),
    ]:
        with pytest.raises(ValueError):
            invalid.validate()


def test_unavailable_sms_adapter_fails_without_echoing_code():
    from web_api.integrations.unavailable import UnavailableSms

    with pytest.raises(RuntimeError) as result:
        UnavailableSms().send_otp("synthetic-phone", "synthetic-code")
    assert "synthetic" not in str(result.value)


def test_six_digit_sms_and_hash_only_storage(flow):
    assert send(flow).json == {"sent": True}
    code = flow["sms"].sent["9876543210"]
    assert re.fullmatch("[0-9]{6}", code)
    assert code not in repr(flow["store"].otps)


def test_email_delivery(flow):
    assert send(flow, "a@b.com", "email").status_code == 200
    assert "verification code" in flow["email"].sent[0]["subject"]


@pytest.mark.parametrize(
    "body",
    [{"channel": "phone", "target": "123"}, {"channel": "fax", "target": "9876543210"}],
)
def test_bad_send_input(flow, body):
    assert post(flow, "/api/otp/send", body).status_code == 400


def test_resend_cooldown(flow):
    assert send(flow).status_code == 200
    assert send(flow).status_code == 429
    flow["clock"][0] += timedelta(seconds=31)
    assert send(flow).status_code == 200


def test_target_hourly_limit(flow):
    for index in range(5):
        assert (
            post(
                flow,
                "/api/otp/send",
                {"channel": "phone", "target": "9876543210"},
                f"192.0.2.{index}",
            ).status_code
            == 200
        )
        flow["clock"][0] += timedelta(seconds=31)
    assert send(flow).status_code == 429


def test_honeypot_does_not_deliver(flow):
    assert send(flow, website="spam").status_code == 200
    assert flow["sms"].sent == {}


def test_code_is_consumed_once(flow):
    send(flow)
    code = flow["sms"].sent["9876543210"]
    assert verify(flow, code).json["verified"] is True
    assert verify(flow, code).json["verified"] is False


def test_five_wrong_codes_lock_before_correct_code(flow):
    send(flow)
    code = flow["sms"].sent["9876543210"]
    wrong = "111111" if code == "000000" else "000000"
    for _ in range(5):
        assert verify(flow, wrong).json["verified"] is False
    assert verify(flow, code).status_code == 429


def test_code_expiry(flow):
    send(flow)
    flow["clock"][0] += timedelta(minutes=11)
    assert verify(flow, flow["sms"].sent["9876543210"]).json["verified"] is False


def test_verified_phone_enquiry_saves_and_sends_once(flow):
    proof = token(flow)
    assert post(flow, "/api/contact", lead(proof)).json == {"accepted": True}
    assert next(iter(flow["store"].leads.values()))["roleLabel"] == "Property owner"
    assert flow["email"].sent[-1]["to"] == ["leads@example.test"]
    assert "+91 9876543210" in flow["email"].sent[-1]["text"]
    count = len(flow["email"].sent)
    assert post(flow, "/api/contact", lead(proof)).status_code == 200
    assert len(flow["store"].leads) == 1 and len(flow["email"].sent) == count


def test_verified_email_and_builder(flow):
    send(flow, "b@build.in", "email")
    code = re.search("[0-9]{6}", flow["email"].sent[0]["text"])[0]
    proof = verify(flow, code, "b@build.in", "email").json["token"]
    assert (
        post(
            flow,
            "/api/contact",
            lead(proof, phone="", email="b@build.in", role="builder"),
        ).status_code
        == 200
    )


def test_missing_or_wrong_identity_proof(flow):
    assert post(flow, "/api/contact", lead("")).status_code == 400
    proof = token(flow, "9123456789")
    assert "contact" in post(flow, "/api/contact", lead(proof)).json["fields"]


def test_unknown_role(flow):
    assert (
        post(flow, "/api/contact", lead(token(flow), role="hacker")).status_code == 400
    )


def test_concurrent_verification_consumes_once(flow):
    send(flow)
    code = flow["sms"].sent["9876543210"]

    def attempt(_):
        with flow["app"].test_client() as client:
            return client.post(
                "/api/otp/verify",
                json={"channel": "phone", "target": "9876543210", "code": code},
            ).json["verified"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(attempt, range(4))).count(True) == 1


def test_delivery_failure_revokes_only_its_challenge(flow):
    def fail(*_):
        raise RuntimeError("Synthetic provider failure")

    flow["sms"].send_otp = fail
    assert send(flow).status_code == 502
    assert flow["store"].otps == {}


def test_saved_lead_survives_email_failure(flow):
    proof = token(flow)

    def fail(**_):
        raise RuntimeError("Synthetic provider failure")

    flow["email"].send = fail
    assert post(flow, "/api/contact", lead(proof)).json["accepted"] is True
    assert len(flow["store"].leads) == 1


@pytest.mark.parametrize("path", ["/api/otp/send", "/api/otp/verify", "/api/contact"])
def test_invalid_json_and_body_size(flow, path):
    assert (
        flow["client"].post(path, data="x", content_type="application/json").status_code
        == 400
    )
    assert flow["client"].post(path, json=[]).status_code == 400
    assert (
        flow["client"]
        .post(path, data="x" * 20001, content_type="application/json")
        .status_code
        == 400
    )


def test_preflight_health_and_origins(flow):
    response = flow["client"].options(
        "/api/contact", headers={"Origin": "https://trustkeyper.com"}
    )
    assert response.status_code == 204
    assert response.headers["Access-Control-Allow-Origin"] == "https://trustkeyper.com"
    assert (
        "Access-Control-Allow-Origin"
        not in flow["client"]
        .options("/api/contact", headers={"Origin": "https://attacker.invalid"})
        .headers
    )
    assert flow["client"].get("/health").data == b"ok"
    assert flow["client"].get("/healthz").data == b"ok"


def test_untrusted_forwarded_ip_cannot_bypass_limit(flow):
    for index in range(10):
        response = flow["client"].post(
            "/api/otp/send",
            json={"channel": "email", "target": f"test{index}@example.test"},
            headers={"X-Forwarded-For": f"192.0.2.{index}"},
        )
        assert response.status_code == 200
    assert (
        flow["client"]
        .post("/api/otp/send", json={"channel": "phone", "target": "9876543210"})
        .status_code
        == 429
    )


def test_http_request_id_is_generated_and_failures_do_not_leak_inputs(flow, caplog):
    from web_api.http import build_http_app

    class FailedService:
        def send(self, *_):
            raise RuntimeError("synthetic-private-content")

    app = build_http_app(FailedService(), flow["config"])
    with caplog.at_level("ERROR", logger="trustkeyper.website.http"):
        response = app.test_client().post(
            "/api/otp/send",
            json={"target": "private-contact"},
            headers={"X-Request-Id": "caller-private-header"},
        )
    request_id = response.headers["X-Request-Id"]
    assert re.fullmatch(r"[a-f0-9]{32}", request_id)
    assert response.status_code == 500 and response.json == {"error": "server_error"}
    assert "private" not in caplog.text
    event = json.loads(caplog.records[-1].message)
    assert event["request_id"] == request_id
    assert event["error_type"] == "RuntimeError" and event["locations"]
    preflight = app.test_client().options("/api/contact")
    assert preflight.status_code == 204
    assert preflight.headers["X-Request-Id"] != request_id
