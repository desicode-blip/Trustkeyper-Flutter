import httpx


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
