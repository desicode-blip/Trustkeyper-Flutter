import asyncio
import json
from types import SimpleNamespace

import pytest

from backend.shared.diagnostics import provider_event, request_scope


@pytest.mark.asyncio
async def test_concurrent_requests_keep_separate_correlation_ids(caplog):
    async def task(name):
        with request_scope(name) as context:
            await asyncio.sleep(0)
            provider_event("razorpay", status=503)
            return context["request_id"]

    with caplog.at_level("WARNING", logger="trustkeyper"):
        ids = await asyncio.gather(task("one"), task("two"))
        provider_event("resend", status=429)
    events = [json.loads(record.message) for record in caplog.records]
    assert len(set(ids)) == 2
    assert [(e["function"], e["request_id"]) for e in events[:2]] == list(
        zip(("one", "two"), ids)
    )
    assert "request_id" not in events[2]


@pytest.mark.asyncio
async def test_provider_transport_logs_status_without_url_headers_or_body(
    monkeypatch, caplog
):
    import httpx
    from backend.infrastructure.http import fetch

    class Client:
        def __init__(self, **options):
            assert options == {"timeout": 20, "follow_redirects": False}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def request(self, *args, **kwargs):
            return SimpleNamespace(
                status_code=503, text="private-provider-body", json=lambda: {}
            )

    monkeypatch.setattr(httpx, "AsyncClient", Client)
    with caplog.at_level("WARNING", logger="trustkeyper"):
        response = await fetch(
            "https://api.razorpay.com/private-path",
            {"headers": {"Authorization": "private-header"}, "body": "private-payload"},
        )
    assert response["status"] == 503 and not response["ok"]
    assert json.loads(caplog.records[-1].message) == {
        "operation": "provider.request",
        "provider": "razorpay",
        "http_status": 503,
    }
    assert "private" not in caplog.text
