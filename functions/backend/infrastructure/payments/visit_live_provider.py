"""Live visit adapter. Broker onboarding and payment-bound transfers only."""
import asyncio
import re
import time

from backend.domain.payments.finance.live_review import provider_id
from backend.domain.payments.finance.model import FinanceError, require, ROUTE_MIN_PAISE
from backend.domain.payments.visit_payments import VisitPaymentError
from backend.shared.diagnostics import provider_event
from backend.infrastructure.http import fetch
from backend.infrastructure.payments.visit_transport import VisitTransport


# Echo requests carry no authorization or payment data. Cache only successful
# checks briefly within the same Cloud Run revision.
_verified_until = 0.0


async def check_egress(fetcher):
    global _verified_until
    if time.monotonic() < _verified_until:
        return
    try:
        results = await asyncio.gather(*(fetcher(url, {"signal": 5}) for url in (
            "https://checkip.amazonaws.com/", "https://api.ipify.org/")))
        valid = all(row["ok"] and row["text"]().strip() == "34.14.214.239" for row in results)
    except Exception:
        valid = False
    require(valid, "The production payment network could not be verified.", "unavailable")
    _verified_until = time.monotonic() + 300


class LiveVisitProvider(VisitTransport):
    mode = "live"

    def __init__(self, key_id, key_secret, *, fetcher=fetch, penny_from=None, penny_registration=None,
                 reviewed_credit=None, mandatory_from=None):
        require(isinstance(key_id, str) and re.fullmatch(r"rzp_live_[a-zA-Z0-9]+", key_id)
                and isinstance(key_secret, str) and len(key_secret) >= 20,
                "Live visit gateway is unavailable.", "unavailable")
        self.key_id, self.key_secret, self.fetcher = key_id, key_secret, fetcher
        # These gates apply only at first enrollment. Existing beneficiaries
        # keep their original provider binding, including the earlier pilot.
        self.reviewed_credit = (reviewed_credit if isinstance(reviewed_credit, str)
                                and re.fullmatch(r"[a-f0-9]{64}", reviewed_credit) else None)
        self.mandatory_from = (int(mandatory_from) if isinstance(mandatory_from, str)
                               and re.fullmatch(r"[1-9][0-9]{9}", mandatory_from) else None)
        # Set only after merchant-specific confirmation of mandatory penny testing.
        self.penny_from = (int(penny_from) if isinstance(penny_from, str)
                           and re.fullmatch(r"[1-9][0-9]{9}", penny_from) else None)

        # A malformed or mixed deployment must never broaden the pilot.
        self.penny_registration = None
        if penny_registration is not None:
            self.penny_from = None
            if (penny_from is None and isinstance(penny_registration, str)
                    and re.fullmatch(r"[0-9a-f]{64}", penny_registration)):
                self.penny_registration = penny_registration

    async def request(self, path, **options):
        try:
            await check_egress(self.fetcher)
        except FinanceError:
            if options.get("patch"):
                raise VisitPaymentError("not-sent", "Could not verify the payment network. Try again later.") from None
            raise
        return await super().request(path, **options)

    async def create_linked(self, body, operation):
        return await self.request("accounts", version="v2", body=body, headers={"Idempotency-Key": operation})

    async def update_bank(self, account, product, body):
        return await self.request("accounts/" + provider_id(account, "acc")
                                  + "/products/" + provider_id(product, "acc_prd"),
                                  version="v2", body=body, patch=True)

    async def account(self, account):
        return await self.request("accounts/" + provider_id(account, "acc"), version="v2")

    async def bank_observation(self, account, submitted):
        """A pending observation is specific to a managed Live account and bank."""
        data = await self.request("beta/accounts/" + provider_id(account, "acc"))
        if (not isinstance(data, dict) or data.get("id") != account
                or data.get("entity") != "account" or data.get("managed") is not True
                or data.get("live") is not True):
            return "unconfirmed"
        details = data.get("activation_details")
        if not isinstance(details, dict):
            return "unconfirmed"
        state = details.get("status")
        if state in ("verification_failed", "not_activated"):
            return state
        transfer = data.get("fund_transfer")
        bank = transfer.get("destination") if isinstance(transfer, dict) else None
        error = details.get("bank_details_verification_error")
        if (not isinstance(bank, str) or not re.fullmatch(r"ba_[A-Za-z0-9]{1,64}", bank)
                or data.get("tnc_accepted") is not True or error not in (None, "")):
            return "unconfirmed"
        if state == "verification_pending":
            # A pending observation only pins a bank ID. Completion fields
            # must be satisfied on the later activation AND payout reads.
            return {"status": state, "bankId": bank}
        if details.get("fields_pending") != [] or details.get("can_submit") is not True:
            return "unconfirmed"
        activated = details.get("activated_at")
        if (state == "activated" and type(activated) is int and type(submitted) is int
                and 0 < submitted <= activated <= int(time.time())):
            return {"status": state, "bankId": bank, "activatedAt": activated}
        return "unconfirmed"

    async def linked_activation(self, account, *, submitted=None):
        """Return only a status or an internal destination reference and activation time."""
        data = await self.request("beta/accounts/" + provider_id(account, "acc"))
        if (data.get("id") != account or data.get("entity") != "account"
                or data.get("managed") is not True or data.get("live") is not True):
            return "unconfirmed"
        details = data.get("activation_details")
        if not isinstance(details, dict):
            return "unconfirmed"
        state = details.get("status")
        if state in ("verification_pending", "verification_failed", "not_activated"):
            return state
        if state == "activated" and not details.get("bank_details_verification_error"):
            # Even with a destination, activation alone cannot prove penny testing.
            destination = data.get("fund_transfer")
            if (isinstance(destination, dict) and isinstance(destination.get("destination"), str)
                    and re.fullmatch(r"ba_[A-Za-z0-9]{1,64}", destination["destination"])):
                activated = details.get("activated_at")
                # Account lookup may omit the error field or return empty text.
                # Only the reviewed registration with a confirmed penny credit
                # can use these shapes. Do not accept arbitrary falsey values.
                error_key = "bank_details_verification_error"
                pilot_success = (self.penny_registration is not None
                                 and (error_key not in details or details[error_key] == "")
                                 and type(submitted) is int and type(activated) is int
                                 and 0 < activated - submitted <= 60
                                 and details.get("can_submit", True) is True)
                no_error = (error_key in details and details[error_key] is None) or pilot_success
                if (type(submitted) is int and type(activated) is int
                        and (self.penny_registration or (self.penny_from and self.penny_from <= submitted))
                        and submitted <= activated <= int(time.time())
                        and no_error
                        and details.get("fields_pending") == [] and data.get("tnc_accepted") is True):
                    return {"bankId": destination["destination"], "activatedAt": activated}
                if self.penny_registration and submitted is not None:
                    # Report only fixed categories, never provider or account values.
                    if type(activated) is not int or not submitted <= activated <= int(time.time()):
                        provider_event("razorpay.route", error_type="pilot_activation_time")
                    if not no_error:
                        provider_event("razorpay.route", error_type="pilot_bank_result_incomplete")
                    if details.get("fields_pending") != []:
                        provider_event("razorpay.route", error_type="pilot_requirements_incomplete")
                    if data.get("tnc_accepted") is not True:
                        provider_event("razorpay.route", error_type="pilot_terms_incomplete")
                return "activated_with_destination"
        return "unconfirmed"

    async def product(self, account, product):
        return await self.request("accounts/" + provider_id(account, "acc")
                                  + "/products/" + provider_id(product, "acc_prd"), version="v2")

    async def transfers(self, payment):
        return await self.collection("payments/" + provider_id(payment, "pay") + "/transfers?count=100")

    async def send_share(self, payment, account, amount, ref):
        require(type(amount) is int and ROUTE_MIN_PAISE <= amount <= 50000,
                "Review the property agent transfer amount.")
        return await self.request("payments/" + provider_id(payment, "pay") + "/transfers",
                                  body={"transfers": [{"account": provider_id(account, "acc"),
                                        "amount": amount, "currency": "INR", "on_hold": False,
                                        "notes": {"tk_visit": ref}}]})
