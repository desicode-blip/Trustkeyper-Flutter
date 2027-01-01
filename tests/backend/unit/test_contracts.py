"""Independent native checks for API compatibility and deployment boundaries."""

import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "demo-trustkeyper-rules")
os.environ.setdefault("FIREBASE_CONFIG", '{"projectId":"demo-trustkeyper-rules"}')

from backend.shared.compat import (
    BigInt,
    Buffer,
    CHAIN_STOP,
    UNDEFINED,
    Date,
    Regex,
    binary,
    call,
    chain_end,
    get,
    number,
    optional_call,
    strict_equal,
    truth,
)
from backend.shared.crypto import createHash, createHmac, timingSafeEqual
from backend.infrastructure.firebase.storage import Blob, Bucket
from backend.infrastructure.firebase.firestore import (
    Database,
    Document,
    Snapshot,
    Transaction,
)
from backend.api.transport import HttpResponse, _options, bind_export, Endpoint


def test_all_original_endpoint_names_and_trigger_kinds_are_preserved():
    import main

    expected = json.loads(
        (
            Path(__file__).parents[3] / "functions/backend/api/function_catalog.json"
        ).read_text()
    )["functions"]
    actual = {
        name: value.__firebase_endpoint__
        for name, value in vars(main).items()
        if hasattr(value, "__firebase_endpoint__")
    }
    from backend.api.visit_payments import ENDPOINTS as visit_endpoints
    from backend.api.finance import ENDPOINTS as finance_endpoints
    from backend.api.admin_portal import ENDPOINTS as admin_endpoints
    from backend.api.reminders import ENDPOINTS as reminders
    from backend.api.direct_rent import ENDPOINTS as rent_endpoints
    from backend.api.owner_links import ENDPOINTS as owner_link_endpoints
    from backend.api.owner_homes import ENDPOINTS as owner_home_endpoints
    assert set(reminders) == {"tk2RegisterReminders", "tk2SendReminders", "tk2OwnerHouseAlert"}
    assert actual["tk2RegisterReminders"].callableTrigger is not None
    assert actual["tk2SendReminders"].scheduleTrigger is not None
    assert set(actual) == {item["name"] for item in expected} | set(visit_endpoints) | set(finance_endpoints) | set(admin_endpoints) | set(reminders) | set(rent_endpoints) | set(owner_link_endpoints) | set(owner_home_endpoints)
    assert len(actual) == 89 + len(visit_endpoints) + len(finance_endpoints) + len(admin_endpoints) + len(reminders) + len(rent_endpoints) + len(owner_link_endpoints) + len(owner_home_endpoints)
    for item in expected:
        endpoint = actual[item["name"]]
        assert endpoint.entryPoint == item["name"]
        assert endpoint.region == ["asia-south1"]
        if item["trigger"] == "onCall":
            assert endpoint.callableTrigger is not None
        elif item["trigger"] == "onRequest":
            assert endpoint.httpsTrigger is not None
        else:
            assert endpoint.eventTrigger["retry"] is True
            assert (
                endpoint.eventTrigger["eventFilterPathPatterns"]["document"]
                == "users/{brokerUid}/updates/{updateId}"
            )


def test_secrets_remain_bound_and_instance_limits_remain_bounded():
    import main

    endpoint = main.requestEmailOtp.__firebase_endpoint__
    assert {s["key"] for s in endpoint.secretEnvironmentVariables} == {
        "RESEND_API_KEY",
        "EMAIL_OTP_SECRET",
    }
    for name, function in vars(main).items():
        if hasattr(function, "__firebase_endpoint__"):
            assert 0 < function.__firebase_endpoint__.maxInstances <= 5


def test_optional_call_does_not_swallow_invalid_nonoptional_calls():
    assert chain_end(optional_call(UNDEFINED)) is UNDEFINED
    assert chain_end(call(CHAIN_STOP)) is UNDEFINED
    with pytest.raises(TypeError):
        call(UNDEFINED)
    with pytest.raises(TypeError):
        get(None, "uid")


def test_json_truth_and_strict_equality_preserve_authorization_checks():
    assert truth([]) and truth({})
    assert not strict_equal(True, 1)
    assert not strict_equal(UNDEFINED, None)
    assert not strict_equal({}, {})
    assert not strict_equal(BigInt(1), 1)


@pytest.mark.parametrize("value", ["é", "١", "名", "\u212a"])
def test_ascii_document_identifiers_do_not_widen_under_python_regex(value):
    assert not Regex(r"^[\w-]+$").test(value)
    assert not Regex(r"^\d+$").test(value)


def test_exact_bigint_division_and_number_conversion():
    result = binary("/", BigInt(101), BigInt(2))
    assert type(result) is BigInt and result == 50
    assert binary("%", BigInt(101), BigInt(2)) == 1
    assert type(number(result)) is int


def test_utf16_lengths_and_slices_preserve_existing_validation_limits():
    assert get("😀", "length") == 2
    assert get("x😀z", "slice")(1, 3) == "😀"
    assert get("x😀z", "slice")(-1) == "z"
    assert get("\ufeff Example \u00a0", "trim")() == "Example"
    assert Regex(r"\s").test("\ufeff")
    assert not Regex(r"\s").test("\u001c")


def test_canonical_json_integral_floats_match_javascript_numbers():
    from backend.shared.compat import JSON

    assert (
        JSON["stringify"]({"amountPaise": 100.0, "value": 0.25})
        == '{"amountPaise":100,"value":0.25}'
    )


def test_firestore_timestamp_callable_encoding_matches_existing_sdk_contract():
    from datetime import datetime, timezone
    from backend.infrastructure.firebase.firestore import Timestamp
    from backend.shared.compat import _clean_json

    value = Timestamp(datetime.fromtimestamp(1.2, timezone.utc))
    assert _clean_json({"createdAt": value}) == {
        "createdAt": {"_seconds": 1, "_nanoseconds": 200000000}
    }


@pytest.mark.parametrize(
    "message,expected",
    [
        (
            "The registration token is not a valid FCM registration token.",
            "messaging/invalid-registration-token",
        ),
        ("An invalid data payload was provided.", "messaging/internal-error"),
    ],
)
def test_fcm_only_disables_definitively_invalid_registration_tokens(message, expected):
    from backend.infrastructure.firebase.messaging import _messaging_code

    error = RuntimeError(message)
    error.code = "INVALID_ARGUMENT"
    assert _messaging_code(error) == expected


def test_date_comparison_and_calendar_rollover():
    assert binary(">", Date("2027-01-01"), Date("2026-01-01"))
    assert Date(Date.UTC(2026, 2, 0)).toISOString() == "2026-02-28T00:00:00.000Z"
    assert Date(Date.UTC(2026, 12, 1)).toISOString() == "2027-01-01T00:00:00.000Z"


def test_standard_crypto_vectors_and_constant_time_comparison():
    assert (
        createHash("sha256").update("abc").digest("hex")
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert (
        createHmac("sha256", "key")
        .update("The quick brown fox jumps over the lazy dog")
        .digest("hex")
        == "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8"
    )
    assert timingSafeEqual(Buffer(b"a"), Buffer(b"a"))
    assert not timingSafeEqual(Buffer(b"a"), Buffer(b"b"))


@pytest.mark.asyncio
async def test_storage_copy_preserves_generation_and_atomic_private_metadata():
    calls = []

    class FakeBlob:
        generation = 7

        def rewrite(self, source, **kwargs):
            calls.append(
                (
                    source,
                    kwargs,
                    dict(self.metadata),
                    self.cache_control,
                    self.content_type,
                )
            )
            return None, 10, 10

    class FakeBucket:
        def blob(self, name, generation=None):
            result = FakeBlob()
            if generation:
                result.generation = generation
            return result

    bucket = Bucket(FakeBucket())
    source = Blob(bucket, "staged", {"generation": "42"})
    destination = Blob(bucket, "private")
    await source.copy(
        destination,
        {
            "preconditionOpts": {"ifGenerationMatch": 0},
            "contentType": "application/pdf",
            "cacheControl": "private, no-store",
            "metadata": {
                "sourceUid": "synthetic-uid",
                "firebaseStorageDownloadTokens": None,
            },
        },
    )
    assert calls[0][1]["if_generation_match"] == 0
    assert calls[0][1]["if_source_generation_match"] == 42
    assert calls[0][2] == {"sourceUid": "synthetic-uid"}
    assert calls[0][3:] == ("private, no-store", "application/pdf")


@pytest.mark.asyncio
async def test_storage_download_is_bounded_and_pinned():
    class FakeBlob:
        generation = 42

        def download_as_bytes(self, **kwargs):
            assert kwargs == {"start": 0, "end": 9, "if_generation_match": 42}
            return b"1234567890"

    blob = Blob.__new__(Blob)
    blob.raw = FakeBlob()
    assert await blob.download({"start": 0, "end": 9}) == [Buffer(b"1234567890")]


def test_transaction_writes_use_native_references():
    calls = []
    raw = SimpleNamespace(
        set=lambda *args: calls.append(("set", args)),
        update=lambda *args: calls.append(("update", args)),
    )
    transaction = Transaction(raw)
    reference = Document("native-reference")
    transaction.set(reference, {"amountPaise": 100})
    transaction.update(reference, {"status": "paid"})
    assert calls == [
        ("set", ("native-reference", {"amountPaise": 100})),
        ("update", ("native-reference", {"status": "paid"})),
    ]
    with pytest.raises(ValueError):
        transaction.set(reference, {"unsafe": UNDEFINED})


def test_http_webhook_preserves_raw_bytes():
    from flask import Flask

    app = Flask(__name__)
    seen = []

    async def handler(request, response):
        seen.append(bytes(request["rawBody"]))
        response.status(201).json({"accepted": True})

    function = bind_export("syntheticWebhook", Endpoint("http", {}, handler))
    with app.test_request_context(
        "/hook", method="POST", data=b'{ "x": 1 }', content_type="application/json"
    ):
        from flask import request

        result = function(request)
    assert seen == [b'{ "x": 1 }']
    assert result.status_code == 201 and result.json == {"accepted": True}


def test_production_bucket_cannot_leak_into_staging(monkeypatch):
    import backend.infrastructure.firebase.storage as bridge

    monkeypatch.setattr(
        bridge.firebase_admin,
        "get_app",
        lambda: SimpleNamespace(project_id="demo-staging", options={}),
    )
    with pytest.raises(ValueError, match="active Firebase project"):
        bridge._bucket("trustkeyper.firebasestorage.app")


@pytest.mark.asyncio
@pytest.mark.parametrize("definitive", [True, False])
async def test_order_creation_failures_persist_the_correct_recovery_state(definitive):
    from test_ported.test_rent_payments import fixture
    from backend.shared.compat import resolve
    from backend.domain.payments.rent_payments import PaymentError

    flow = fixture()

    async def failed_order(_):
        error = RuntimeError("Synthetic provider failure")
        error.definitive = definitive
        raise error

    flow["provider"]["createOrder"] = failed_order
    with pytest.raises(PaymentError) as failure:
        await resolve(flow["flow"]["begin"](flow["input"]))
    assert failure.value.code == "unavailable"
    intents = [
        record
        for path, record in flow["all"]()
        if path.startswith("rentPaymentIntents/")
    ]
    assert len(intents) == 1
    assert intents[0]["status"] == (
        "creation_failed" if definitive else "creation_unknown"
    )
    assert not any(path.startswith("payments/") for path, _ in flow["all"]())
