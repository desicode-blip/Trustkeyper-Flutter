"""Bounded provider requests; credentials, codes and bodies are never logged."""

import httpx


class MemorySms:
    def __init__(self):
        self.sent = {}

    def send_otp(self, phone, code):
        self.sent[phone] = code


class MemoryEmail:
    def __init__(self):
        self.sent = []

    def send(self, **message):
        self.sent.append(message)


class Msg91Sms:
    def __init__(self, config, client=None):
        self.config = config
        self.client = client or httpx.Client(timeout=10, follow_redirects=False)

    def send_otp(self, phone, code):
        response = self.client.post(
            "https://control.msg91.com/api/v5/flow",
            headers={
                "authkey": self.config.msg91_auth_key,
                "accept": "application/json",
            },
            json={
                "template_id": self.config.msg91_template_id,
                "short_url": "0",
                "recipients": [{"mobiles": "91" + phone, "otp": code}],
            },
        )
        if response.status_code != 200 or response.json().get("type") != "success":
            raise RuntimeError("SMS delivery was not confirmed.")


class ResendEmail:
    def __init__(self, config, client=None):
        self.config = config
        self.client = client or httpx.Client(timeout=10, follow_redirects=False)

    def send(self, **message):
        response = self.client.post(
            "https://api.resend.com/emails",
            headers={"authorization": "Bearer " + self.config.resend_api_key},
            json={"from": self.config.email_from, **message},
        )
        if not 200 <= response.status_code < 300:
            raise RuntimeError("Email delivery was not confirmed.")
