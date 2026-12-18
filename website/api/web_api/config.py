from dataclasses import dataclass, field
import os


@dataclass(frozen=True)
class Config:
    secret: str = field(repr=False)
    sms_provider: str = "console"
    msg91_auth_key: str = field(default="", repr=False)
    msg91_template_id: str = field(default="", repr=False)
    email_provider: str = "console"
    resend_api_key: str = field(default="", repr=False)
    email_from: str = "TrustKeyper <noreply@trustkeyper.com>"
    leads_to: tuple = ("info@trustkeyper.com",)
    store: str = "memory"
    project: str = ""
    allowed_origins: tuple = ("https://trustkeyper.com", "https://www.trustkeyper.com")
    proxy_hops: int = 0

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env

        def value(key, default=""):
            return env.get(key, default).strip()

        def items(key, default):
            return tuple(
                item.strip() for item in value(key, default).split(",") if item.strip()
            )

        return cls(
            secret=value("TK_SECRET"),
            sms_provider=value("SMS_PROVIDER", "console"),
            msg91_auth_key=value("MSG91_AUTH_KEY"),
            msg91_template_id=value("MSG91_TEMPLATE_ID"),
            email_provider=value("EMAIL_PROVIDER", "console"),
            resend_api_key=value("RESEND_API_KEY"),
            email_from=value("EMAIL_FROM", "TrustKeyper <noreply@trustkeyper.com>"),
            leads_to=items("LEADS_TO", "info@trustkeyper.com"),
            store=value("STORE", "memory"),
            project=value("GCP_PROJECT", value("GOOGLE_CLOUD_PROJECT")),
            allowed_origins=items(
                "ALLOWED_ORIGINS", "https://trustkeyper.com,https://www.trustkeyper.com"
            ),
            proxy_hops=int(
                value("TRUST_PROXY_HOPS", "1" if env.get("K_SERVICE") else "0")
            ),
        )

    def validate(self):
        problems = []
        if len(self.secret) < 32:
            problems.append("TK_SECRET must contain at least 32 characters.")
        if self.sms_provider not in ("console", "msg91", "disabled"):
            problems.append("Unknown SMS_PROVIDER.")
        if self.email_provider not in ("console", "resend"):
            problems.append("Unknown EMAIL_PROVIDER.")
        if self.sms_provider == "msg91" and not (
            self.msg91_auth_key and self.msg91_template_id
        ):
            problems.append("MSG91 settings are required.")
        if self.email_provider == "resend" and not self.resend_api_key:
            problems.append("Resend settings are required.")
        if self.store not in ("memory", "firestore") or (
            self.store == "firestore" and not self.project
        ):
            problems.append("A valid STORE and Firestore project are required.")
        if not 0 <= self.proxy_hops <= 3:
            problems.append("TRUST_PROXY_HOPS must be between zero and three.")
        if os.environ.get("K_SERVICE") and (
            self.store != "firestore"
            or self.sms_provider not in ("msg91", "disabled")
            or self.email_provider != "resend"
        ):
            problems.append(
                "Cloud Run requires persistent storage, actual email delivery and MSG91 or explicitly disabled SMS."
            )
        if problems:
            raise ValueError(" ".join(problems))
