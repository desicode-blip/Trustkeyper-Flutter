"""Razorpay TEST transport only. Credentials never leave this adapter."""

from backend.domain.payments.visit_payments import VisitPaymentError
from backend.infrastructure.http import fetch
from backend.infrastructure.payments.visit_transport import VisitTransport


class RazorpayVisitTestProvider(VisitTransport):
    def __init__(self, key_id, key_secret, *, fetcher=fetch):
        if (
            not isinstance(key_id, str)
            or not key_id.startswith("rzp_test_")
            or not isinstance(key_secret, str)
            or len(key_secret) < 20
        ):
            raise VisitPaymentError(
                "failed-precondition", "Only configured Razorpay test mode is enabled."
            )
        self.key_id = key_id
        self.key_secret = key_secret
        self.fetcher = fetcher
