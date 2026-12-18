"""OTP and enquiry use cases; storage and delivery are injected ports."""

from dataclasses import dataclass, field
from datetime import timedelta
import hmac
import logging
import re
import secrets
from web_api.domain.ports import ContactStore, SmsSender, EmailSender
from web_api.security import (
    clean_target,
    code_hash,
    issue_token,
    read_token,
    target_key,
)

logger = logging.getLogger("trustkeyper.website.contacts")
ROLES = {
    "property_owner": "Property owner",
    "tenant": "Tenant",
    "broker": "Property agent",
    "builder": "Builder",
}
TIMINGS = {
    "immediately",
    "within_1_month",
    "within_3_months",
    "within_6_months",
    "exploring",
}


@dataclass(frozen=True)
class ContactPolicy:
    secret: str = field(repr=False)
    leads_to: tuple
    phone_enabled: bool = True


@dataclass(frozen=True)
class RequestContext:
    ip: str
    user_agent: str = ""


def output(body, status=200):
    return body, status


def bot(value):
    return isinstance(value.get("website"), str) and bool(value["website"])


class WebsiteContacts:
    def __init__(
        self,
        policy: ContactPolicy,
        store: ContactStore,
        sms: SmsSender,
        email: EmailSender,
        clock,
    ):
        self.policy, self.store, self.sms, self.email, self.clock = (
            policy,
            store,
            sms,
            email,
            clock,
        )

    def send(self, value, context: RequestContext):
        config, store, sms, email, clock = (
            self.policy,
            self.store,
            self.sms,
            self.email,
            self.clock,
        )
        if value is None:
            return output({"sent": False, "error": "bad_json"}, 400)
        if bot(value):
            return output({"sent": True})
        channel = value.get("channel")
        if channel not in ("phone", "email"):
            return output({"sent": False, "error": "invalid_channel"}, 400)
        if channel == "phone" and not config.phone_enabled:
            return output({"sent": False, "error": "sms_unavailable"}, 503)
        target = clean_target(channel, value.get("target"))
        if target is None:
            return output({"sent": False, "error": "invalid_target"}, 400)
        if store.hit("send-ip|" + context.ip) > 10:
            return output({"sent": False, "error": "rate_limited"}, 429)
        key = target_key(config.secret, channel, target)
        code = f"{secrets.randbelow(1000000):06d}"
        digest = code_hash(config.secret, channel, target, code)
        now = clock()
        previous = store.get_otp(key)
        if previous is not None and now - previous["sentAt"] < timedelta(seconds=30):
            return output({"sent": False, "error": "too_soon"}, 429)

        def reserve(previous):
            if previous is not None and now - previous["sentAt"] < timedelta(
                seconds=30
            ):
                return previous, "too_soon"
            return {
                "codeHash": digest,
                "expiresAt": now + timedelta(minutes=10),
                "sentAt": now,
                "attempts": 0,
                "status": "pending",
            }, None

        if store.hit("send-target|" + key) > 5:
            return output({"sent": False, "error": "rate_limited"}, 429)
        rejected = store.mutate_otp(key, reserve)
        if rejected:
            return output({"sent": False, "error": rejected}, 429)
        try:
            if channel == "phone":
                sms.send_otp(target, code)
            else:
                email.send(
                    to=[target],
                    subject="Your TrustKeyper verification code",
                    text=f"Your TrustKeyper verification code is {code}.\n\nIt expires in 10 minutes. If you did not ask for this code, ignore this email.",
                    html=f"<p>TrustKeyper verification code: <strong>{code}</strong></p><p>Expires in 10 minutes.</p>",
                )
        except Exception as error:
            store.mutate_otp(
                key,
                lambda current: (
                    None if current and current["codeHash"] == digest else current,
                    None,
                ),
            )
            logger.error("OTP delivery failed: %s", type(error).__name__)
            return output({"sent": False, "error": "delivery_failed"}, 502)

        def delivered(current):
            if current and current["codeHash"] == digest:
                current["status"] = "sent"
            return current, None

        store.mutate_otp(key, delivered)
        return output({"sent": True})

    def verify(self, value, context: RequestContext):
        config, store, sms, email, clock = (
            self.policy,
            self.store,
            self.sms,
            self.email,
            self.clock,
        )
        if value is None:
            return output({"verified": False, "error": "bad_json"}, 400)
        channel = value.get("channel")
        if channel not in ("phone", "email"):
            return output({"verified": False, "error": "invalid_channel"}, 400)
        target, code = clean_target(channel, value.get("target")), value.get("code")
        if (
            target is None
            or not isinstance(code, str)
            or not re.fullmatch("[0-9]{6}", code)
        ):
            return output({"verified": False})
        now = clock()

        def consume(record):
            if (
                not record
                or now > record["expiresAt"]
                or record.get("status", "sent") != "sent"
            ):
                return record, "expired"
            if record["attempts"] >= 5:
                return None, "too_many_attempts"
            if not hmac.compare_digest(
                record["codeHash"], code_hash(config.secret, channel, target, code)
            ):
                record["attempts"] += 1
                return record, "wrong"
            return None, "verified"

        result = store.mutate_otp(target_key(config.secret, channel, target), consume)
        if result == "verified":
            return output(
                {
                    "verified": True,
                    "token": issue_token(
                        config.secret, channel, target, now + timedelta(minutes=30)
                    ),
                }
            )
        if result == "too_many_attempts":
            return output({"verified": False, "error": result}, 429)
        return output(
            {"verified": False, **({"error": "expired"} if result == "expired" else {})}
        )

    def contact(self, value, context: RequestContext):
        config, store, sms, email, clock = (
            self.policy,
            self.store,
            self.sms,
            self.email,
            self.clock,
        )
        if value is None:
            return output({"accepted": False, "error": "bad_json"}, 400)
        if bot(value):
            return output({"accepted": True})
        if store.hit("contact-ip|" + context.ip) > 10:
            return output({"accepted": False}, 429)

        def text(key, maximum=200):
            entry = value.get(key)
            return entry.strip()[:maximum] if isinstance(entry, str) else ""

        first_name, last_name, role = (
            text("firstName", 100),
            text("lastName", 100),
            text("role", 40),
        )
        last_name = "" if last_name == "-" else last_name
        request_id, message = text("requestId", 80), text("message", 5000)
        fields = {}
        if len(first_name) < 2:
            fields["name"] = "Please enter your name"
        if role not in ROLES:
            fields["role"] = "Select your role"
        if not re.fullmatch("[A-Za-z0-9-]{8,80}", request_id):
            fields["requestId"] = "Missing request id"
        verified = read_token(config.secret, value.get("otpToken"), clock())
        phone, mail = (
            clean_target("phone", value.get("phone")),
            clean_target("email", value.get("email")),
        )
        if not verified or verified["target"] != (
            phone if verified["channel"] == "phone" else mail
        ):
            fields["contact"] = "Please verify your phone number or email again"
        if fields:
            return output({"accepted": False, "fields": fields}, 400)
        timing = text("serviceTiming", 40)
        lead = {
            "createdAt": clock(),
            "firstName": first_name,
            "lastName": last_name,
            "role": role,
            "roleLabel": ROLES[role],
            "serviceTiming": timing if timing in TIMINGS else "exploring",
            "verifiedChannel": verified["channel"],
            "phone": phone,
            "email": mail,
            "message": message,
            "ip": context.ip,
            "userAgent": context.user_agent[:2000],
            "status": "new",
        }
        if store.save_lead(request_id, lead):
            try:
                contact = "+91 " + phone if verified["channel"] == "phone" else mail
                email.send(
                    to=list(config.leads_to),
                    subject=f"New {ROLES[role]} enquiry: {first_name} {last_name}".strip(),
                    text=f"Name: {first_name} {last_name}\nVerified {verified['channel']}: {contact}\nRole: {ROLES[role]}\n\n{message}\n\nReceived: {clock().isoformat()} UTC",
                )
            except Exception as error:
                logger.error("Saved enquiry email failed: %s", type(error).__name__)
        return output({"accepted": True})
