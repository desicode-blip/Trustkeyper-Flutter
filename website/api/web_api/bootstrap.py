"""Composition root for website configuration, ports and HTTP app."""

from datetime import datetime, timezone
from web_api.config import Config
from web_api.domain.contacts import ContactPolicy, WebsiteContacts
from web_api.http import build_http_app
from web_api.integrations.development import MemoryEmail, MemorySms
from web_api.integrations.msg91 import Msg91Sms
from web_api.integrations.resend import ResendEmail
from web_api.integrations.unavailable import UnavailableSms
from web_api.persistence.memory import MemoryStore
from web_api.persistence.firestore import FirestoreStore


def create_app(config=None, store=None, sms=None, email=None, clock=None):
    config = config or Config.from_env()
    config.validate()
    clock = clock or (lambda: datetime.now(timezone.utc))
    store = store or (
        FirestoreStore(config.project, clock)
        if config.store == "firestore"
        else MemoryStore(clock)
    )
    if sms is None:
        sms = {
            "msg91": lambda: Msg91Sms(config),
            "console": MemorySms,
            "disabled": UnavailableSms,
        }[config.sms_provider]()
    email = email or (
        ResendEmail(config) if config.email_provider == "resend" else MemoryEmail()
    )
    policy = ContactPolicy(
        config.secret, config.leads_to, config.sms_provider != "disabled"
    )
    service = WebsiteContacts(policy, store, sms, email, clock)
    return build_http_app(service, config)
