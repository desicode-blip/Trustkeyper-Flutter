"""Explicitly unavailable delivery; never simulate a successful cloud send."""


class UnavailableSms:
    def send_otp(self, phone, code):
        raise RuntimeError("SMS delivery is disabled in this environment")
