"""Provider contracts without live credentials or network."""
from types import SimpleNamespace
import httpx
import pytest

from backend.infrastructure import bank_messages as messages
from backend.api import reminders


async def test_only_verified_and_matching_recipients(monkeypatch):
    person = SimpleNamespace(uid="broker", email="broker@example.org", email_verified=True,
                             disabled=False, phone_number="+919000000001")
    monkeypatch.setattr(messages.auth, "get_user", lambda uid: person)
    profile = {"phone": person.phone_number, "email": person.email}
    assert await messages.verified_contact("broker", profile, "sms") == person.phone_number[1:]
    assert await messages.verified_contact("broker", profile, "email") == person.email
    person.email_verified = False
    profile["phone"] = "+919000000002"
    for channel in ("email", "sms"):
        assert not await messages.verified_contact("broker", profile, channel)


@pytest.mark.parametrize("channel", ["sms", "email"])
async def test_providers_use_only_dedicated_settings(monkeypatch, channel):
    calls = []

    async def post(self, url, **kwargs):
        calls.append(kwargs)
        return httpx.Response(200, json={"id": "receipt", "type": "success"})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    for name in ("RESEND_API_KEY", "MSG91_AUTH_KEY", "MSG91_BANK_VERIFIED_TEMPLATE_ID"):
        monkeypatch.delenv(name, raising=False)
    assert await messages.deliver(channel, "recipient", "event") == "unconfigured"
    assert not calls
    monkeypatch.setenv("MSG91_AUTH_KEY", "fake")
    monkeypatch.setenv("RESEND_API_KEY", "fake")
    monkeypatch.setenv("MSG91_BANK_VERIFIED_TEMPLATE_ID", "bank")
    assert await messages.deliver(channel, "recipient", "event") == "accepted"
    if channel == "email":
        assert calls[0]["headers"]["Idempotency-Key"] == "bank-verified/event"
        assert calls[0]["json"]["to"] == ["recipient"]
    else:
        assert calls[0]["json"] == {"template_id": "bank", "short_url": "0",
                                    "recipients": [{"mobiles": "recipient"}]}


def test_bank_dispatch_disabled_outside_production(monkeypatch):
    monkeypatch.setenv("TK_BANK_ALERTS", "email,sms")
    monkeypatch.setenv("TK2_PRODUCTION_REMINDERS", "enabled")
    assert reminders.bank_channels() == set()
    assert "secrets" not in reminders.worker_settings()
    monkeypatch.setattr(reminders, "target", lambda env: reminders.PRODUCTION)
    monkeypatch.setattr(reminders, "reminders_enabled", lambda env: True)
    assert set(reminders.worker_settings()["secrets"]) == {
        "RESEND_API_KEY", "MSG91_AUTH_KEY", "MSG91_BANK_VERIFIED_TEMPLATE_ID"}
    assert reminders.worker_settings()["serviceAccount"].startswith("tk2-private-alerts@")
    monkeypatch.setenv("TK_BANK_ALERTS", "email")
    assert reminders.worker_settings()["secrets"] == ["RESEND_API_KEY"]
    assert "secrets" not in reminders.ENDPOINTS["tk2RegisterReminders"].settings
