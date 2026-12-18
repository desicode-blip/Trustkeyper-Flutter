import httpx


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
