"""Email OTP request handling and dependency composition only."""

from backend.api.common import execute, request_data
from backend.api.transport import onCall
from backend.domain.accounts.email_otp import createEmailOtpService, OtpError
from backend.domain.accounts.email_identity import createEmailTokenIssuer
from backend.domain.accounts.profile_email import createProfileEmailBinding
from backend.domain.accounts.account_email import createAccountEmailBinding
from backend.infrastructure.email.resend_email import createResendEmailSender
from backend.infrastructure.firebase.auth import getAuth
from backend.infrastructure.firebase.secrets import defineSecret
from backend.infrastructure.repositories.accounts import ProfileRepository
from backend.shared.compat import UNDEFINED, resolve

RESEND_KEY = defineSecret("RESEND_API_KEY")
OTP_SECRET = defineSecret("EMAIL_OTP_SECRET")
SETTINGS = {
    "region": "asia-south1",
    "maxInstances": 3,
    "timeoutSeconds": 60,
    "cpu": "gcf_gen1",
    "concurrency": 1,
    "memory": "256MiB",
    "secrets": [RESEND_KEY, OTP_SECRET],
}
PUBLIC_ERROR = "Email sign-in could not be completed. Request a new code and try again."


def otp_service(binding=None, purpose="sign-in"):
    repository = ProfileRepository()
    return createEmailOtpService(
        {
            "purpose": purpose,
            "subjectUid": binding.get("uid") if binding is not None else None,
            "subjectContext": binding.get("identityContext")
            if binding is not None
            else None,
            "secret": OTP_SECRET.value(),
            "store": repository,
            "sendMail": createResendEmailSender(
                {
                    "apiKey": RESEND_KEY.value(),
                    "from": "TrustKeyper <noreply@trustkeyper.com>",
                }
            ),
            "issueToken": binding["link"]
            if binding is not None
            else createEmailTokenIssuer(
                {"auth": getAuth(), "getProfile": repository.get_profile}
            ),
        }
    )


def binding_options(request):
    repository = ProfileRepository()
    identity = request.get("auth") or {}
    return {
        "auth": getAuth(),
        "uid": identity.get("uid"),
        "authTime": identity.get("token", {}).get("auth_time"),
        "getProfile": repository.get_profile,
        "updateProfile": repository.update_verified_email,
    }


def email_endpoint(action, scope):
    async def handle(request):
        async def operation():
            data = request_data(request)

            def field(name):
                return (
                    data.get(name, UNDEFINED) if isinstance(data, dict) else UNDEFINED
                )

            binding = None
            if scope == "profile-email":
                binding = createProfileEmailBinding(binding_options(request))
                await resolve(binding["check"](field("email")))
            elif scope == "account-email":
                binding = await resolve(
                    createAccountEmailBinding(binding_options(request), field("email"))
                )
            service = otp_service(binding, scope)
            if action == "request":
                payload = {"email": field("email"), "ip": request["rawRequest"]["ip"]}
            else:
                payload = {
                    "email": field("email"),
                    "challengeId": field("challengeId"),
                    "code": field("code"),
                }
            return await resolve(service[action](payload))

        return await execute(
            operation, (OtpError,), PUBLIC_ERROR, label=f"email.{scope}.{action}"
        )

    endpoint = onCall(SETTINGS, handle)
    endpoint.debug.update({"action": action, "scope": scope})
    return endpoint


ENDPOINTS = {
    "requestEmailOtp": email_endpoint("request", "sign-in"),
    "verifyEmailOtp": email_endpoint("verify", "sign-in"),
    "requestProfileEmailOtp": email_endpoint("request", "profile-email"),
    "verifyProfileEmailOtp": email_endpoint("verify", "profile-email"),
    "requestAccountEmailOtp": email_endpoint("request", "account-email"),
    "verifyAccountEmailOtp": email_endpoint("verify", "account-email"),
}
