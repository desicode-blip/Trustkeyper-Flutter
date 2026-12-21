"""One declaration per native Firebase parameter, shared by payment APIs."""

from backend.infrastructure.firebase.secrets import defineSecret

KEY_ID = defineSecret("RAZORPAY_TEST_KEY_ID")
KEY_SECRET = defineSecret("RAZORPAY_TEST_KEY_SECRET")
WEBHOOK_SECRET = defineSecret("RAZORPAY_TEST_WEBHOOK_SECRET")
