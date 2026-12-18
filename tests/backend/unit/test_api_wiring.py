"""Compare API settings/action routes with the original staging JS manifest."""

import json
from pathlib import Path

import pytest
from firebase_functions.private.util import Sentinel

from backend.api.common import execute, request_data, service_endpoint
from backend.api.registry import endpoints
from backend.shared.compat import UNDEFINED


def test_original_manifest_resource_settings_and_action_routes():
    import main

    baseline = json.loads(
        (Path(__file__).parent / "fixtures/staging-manifest.json").read_text()
    )["functions"]
    registered = endpoints()
    assert set(registered) == set(baseline)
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
