"""Compare API settings/action routes with the original staging JS manifest."""

import json
from pathlib import Path

import pytest
from firebase_functions.private.util import Sentinel

from backend.api.common import execute, request_data, service_endpoint
from backend.api.registry import endpoints
from backend.shared.compat import UNDEFINED


@pytest.fixture(autouse=True)
def _demo_discovery(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-trustkeyper-rules")
    monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
    monkeypatch.setenv("FIREBASE_CONFIG", '{"projectId":"demo-trustkeyper-rules"}')


def test_original_manifest_resource_settings_and_action_routes():
    import main

    baseline = json.loads(
        (Path(__file__).parent / "fixtures/staging-manifest.json").read_text()
    )["functions"]
    registered = endpoints()
    from backend.api.visit_payments import ENDPOINTS as visit_endpoints
    from backend.api.finance import ENDPOINTS as finance_endpoints
    from backend.api.admin_portal import ENDPOINTS as admin_endpoints
    from backend.api.owner_links import ENDPOINTS as owner_link_endpoints
    from backend.api.owner_homes import ENDPOINTS as owner_home_endpoints
    from backend.api.direct_rent import ENDPOINTS as rent_endpoints
    assert set(registered) == (set(baseline) | set(visit_endpoints) | set(finance_endpoints) |
                               set(admin_endpoints) | set(rent_endpoints) | set(owner_link_endpoints) | set(owner_home_endpoints) | {"tk2RegisterReminders", "tk2SendReminders", "tk2OwnerHouseAlert"})
    assert registered["tk2SendReminders"].settings["schedule"] == "every 1 minutes"
    assert "invoker" not in registered["tk2SendReminders"].settings
    for name, expected in baseline.items():
        actual = getattr(main, name).__firebase_endpoint__
        for key in (
            "availableMemoryMb",
            "timeoutSeconds",
            "minInstances",
            "maxInstances",
            "concurrency",
            "cpu",
            "region",
        ):
            value = getattr(actual, key, None)
            assert (None if isinstance(value, Sentinel) else value) == expected.get(
                key
            ), (name, key)
        assert sorted(
            s["key"] for s in actual.secretEnvironmentVariables or []
        ) == sorted(s["key"] for s in expected.get("secretEnvironmentVariables", [])), (
            name
        )
        if "action" in expected:
            assert registered[name].debug["action"] == expected["action"], name


@pytest.mark.parametrize("value", [None, UNDEFINED, {}, [], "bad", 0, False])
def test_request_data_does_not_hide_malformed_non_null_payloads(value):
    actual = request_data({"data": value})
    if value is None or value is UNDEFINED:
        assert actual == {}
    else:
        assert actual is value


@pytest.mark.asyncio
async def test_service_endpoint_forwards_identity_and_exact_action():
    seen = []
    payload = {"synthetic": True}
    request = {"data": payload, "auth": {"uid": "synthetic"}}

    def factory(value):
        seen.append(value)
        return {"save": lambda data: {"value": data}}

    endpoint = service_endpoint({}, factory, "save", (), "Public fallback")
    assert await endpoint.handler(request) == {"value": payload}
    assert seen == [request]


@pytest.mark.asyncio
async def test_expected_domain_error_keeps_code_and_message():
    class DomainError(Exception):
        code = "permission-denied"
        message = "Synthetic access denied"

    def failure():
        raise DomainError()

    with pytest.raises(Exception) as result:
        await execute(failure, (DomainError,), "Public fallback")
    assert result.value.code.value == "permission-denied"
    assert result.value.message == "Synthetic access denied"


@pytest.mark.asyncio
async def test_unexpected_error_has_public_fallback_and_redacted_diagnostics(caplog):
    def failure():
        raise RuntimeError("synthetic-secret-payload")

    with caplog.at_level("ERROR", logger="trustkeyper"):
        with pytest.raises(Exception) as result:
            await execute(failure, (), "Public fallback", label="save")
    assert result.value.message == "Public fallback"
    assert "synthetic-secret-payload" not in caplog.text
    event = json.loads(caplog.records[-1].message)
    assert event["error_type"] == "RuntimeError" and event["locations"]


@pytest.fixture
def native_secret_values(monkeypatch):
    # Real SecretParam objects read environment values through a property.
    for name, value in {
        "RESEND_API_KEY": "re_synthetic_fixture_key",
        "EMAIL_OTP_SECRET": "synthetic-signing-key-" * 3,
        "RAZORPAY_TEST_KEY_ID": "rzp_test_SyntheticFixture01",
        "RAZORPAY_TEST_KEY_SECRET": "synthetic-provider-key-material-123",
        "RAZORPAY_TEST_WEBHOOK_SECRET": "synthetic-webhook-key-" * 2,
    }.items():
        monkeypatch.setenv(name, value)
    # Exercise the real API factory/SecretParam without opening native Firestore
    # transactions. Empty input must fail domain validation before any record I/O.
    from types import SimpleNamespace
    from backend.api import payments
    from backend.shared.compat import async_function, resolve

    @async_function
    async def transaction(handler):
        return await resolve(handler({}))

    monkeypatch.setattr(
        payments, "RecordRepository", lambda: SimpleNamespace(transaction=transaction)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name",
    [
        "requestEmailOtp",
        "verifyEmailOtp",
        "requestProfileEmailOtp",
        "verifyProfileEmailOtp",
        "requestAccountEmailOtp",
        "verifyAccountEmailOtp",
        "quoteRentPayment",
        "beginRentPayment",
        "confirmRentPayment",
        "reconcileRentPayment",
    ],
)
async def test_secret_bound_handlers_reject_empty_input_without_internal_errors(
    name, native_secret_values
):
    from firebase_functions import https_fn

    with pytest.raises(https_fn.HttpsError) as result:
        await endpoints()[name].handler(
            {"data": {}, "auth": None, "rawRequest": {"ip": "192.0.2.1"}}
        )
    assert result.value.code.value in {
        "invalid-argument",
        "unauthenticated",
        "permission-denied",
    }


@pytest.mark.asyncio
async def test_webhook_uses_native_secret_values_and_rejects_unsigned_body(
    native_secret_values,
):
    from backend.api.transport import HttpResponse
    from backend.shared.compat import Buffer

    response = HttpResponse()
    await endpoints()["razorpayTestWebhook"].handler(
        {"method": "POST", "rawBody": Buffer(b"{}"), "get": lambda *_: None}, response
    )
    assert response.status_code == 400
