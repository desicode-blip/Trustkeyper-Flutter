"""Pure rules for direct rent: payee details, rent months, UPI links and states.

TrustKeyper never receives this money. A phone callback, a link that opened or
a reference typed by the tenant is not proof of payment.
"""

import calendar
import re
from datetime import date, datetime
from urllib.parse import parse_qsl, quote

from backend.domain.payments.finance.model import IST, digest, partition, record
from backend.shared.compat import DomainError

MAX_RENT = 100_000_000  # paise, same bound as the finance ledger
UPI_DAILY_PAISE = 10_000_000  # usual ₹1 lakh a day limit, a hint for the screen only
US = "trustkeyper"  # stands in for the phone number where TrustKeyper itself gets a part
OPEN_STATES = ("initiated", "awaiting", "disputed")
METHODS = ("upi_app", "upi_qr", "upi_copy", "bank")
UPI_ID = re.compile(r"[a-z0-9][a-z0-9._-]{1,255}@[a-z][a-z0-9.-]{1,63}")


class DirectRentError(DomainError):
    pass


def require(condition, message, code="failed-precondition"):
    if not condition:
        raise DirectRentError(code, message)


def words(value, low, high, message):
    require(isinstance(value, str) and low <= len(value.strip()) <= high and value.isprintable(),
            message, "invalid-argument")
    return value.strip()


def phone(value):
    value = re.sub(r"[ ()-]", "", value) if isinstance(value, str) else ""
    if re.fullmatch(r"[6-9][0-9]{9}", value):
        value = "+91" + value
    require(re.fullmatch(r"\+[1-9][0-9]{7,14}", value), "Check the phone number.", "invalid-argument")
    return value


def receiver(value):
    return US if value == US else phone(value)


def paise(value, message="Check the amount."):
    require(type(value) is int and 0 < value <= MAX_RENT, message, "invalid-argument")
    return value


def request_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{8,64}", value),
            "Refresh and try again.", "invalid-argument")
    return value


def document_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value),
            "This record is not here.", "invalid-argument")
    return value


def upi_id(value):
    value = value.strip().lower() if isinstance(value, str) else ""
    require(UPI_ID.fullmatch(value), "Check the UPI ID. It looks like name@bank.", "invalid-argument")
    return value


def read_qr(text):
    """UPI ID, name and real merchant code inside a QR. Never adds a code of its own."""
    text = text.strip() if isinstance(text, str) and len(text) <= 2000 else ""
    require(text.lower().startswith("upi://pay?"), "This is not a UPI QR code.", "invalid-argument")
    found = {}
    for key, value in parse_qsl(text.partition("?")[2]):
        found.setdefault(key.lower(), value.strip())
    code = found.get("mc", "")
    return {"upiId": upi_id(found.get("pa")), "qrName": found.get("pn", "")[:100],
            "merchantCode": code if re.fullmatch(r"[0-9]{4}", code) and code != "0000" else ""}


def bank_details(value):
    value = record(value)
    number, ifsc = str(value.get("number", "")).strip(), str(value.get("ifsc", "")).strip().upper()
    require(re.fullmatch(r"[0-9]{9,18}", number) and set(number) != {"0"},
            "Account numbers have 9 to 18 digits.", "invalid-argument")
    require(re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", ifsc), "Check the IFSC code.", "invalid-argument")
    bank = value.get("bank", "")
    return {"number": number, "ifsc": ifsc, "bank": bank.strip()[:80] if isinstance(bank, str) else ""}


def bank_reference(value, method):
    """The bank's own number for a transfer. UPI uses 12 digits."""
    value = re.sub(r"[\s-]", "", value).upper() if isinstance(value, str) else ""
    pattern = r"[A-Z0-9]{10,22}" if method == "bank" else r"[0-9]{12}"
    require(re.fullmatch(pattern, value) and len(set(value)) > 1,
            "Check the reference number." if method == "bank" else "The UPI reference has 12 digits.",
            "invalid-argument")
    return value


def payee_snapshot(payee):
    """What an invoice and a payment keep. Later edits never reach back into it."""
    shown = {key: payee.get(key) for key in ("type", "name", "upiId", "upiKind", "merchantCode", "bank")}
    return {**shown, "payeeId": payee["id"], "mark": digest([payee["id"], shown])}


def upi_link(payee, amount, note, reference):
    fields = [("pa", payee["upiId"]), ("pn", payee["name"]), ("am", f"{amount // 100}.{amount % 100:02d}"),
              ("cu", "INR"), ("tn", note), ("tr", reference)]
    if payee.get("merchantCode"):
        fields.insert(2, ("mc", payee["merchantCode"]))
    return "upi://pay?" + "&".join(f"{key}={quote(value, safe='')}" for key, value in fields)


def opens_prefilled(payee, config):
    """NPCI stopped payment links to personal UPI IDs, so those are copied or scanned."""
    return payee.get("type") == "upi" and (payee.get("upiKind") == "business" or config.get("personalLinks") is True)


def day(value, message):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise DirectRentError("invalid-argument", message) from None


def today(now):
    return datetime.fromtimestamp(now / 1000, IST).date()


def month_name(month):
    return f"{calendar.month_name[int(month[5:])]} {month[:4]}"


def next_month(month):
    year, number = int(month[:4]), int(month[5:])
    return f"{year + number // 12}-{number % 12 + 1:02d}"


def rent_months(lease, now):
    """Months to bill by now. Next month appears a week before it starts."""
    current = today(now)
    last = f"{current:%Y-%m}"
    if calendar.monthrange(current.year, current.month)[1] - current.day < 7:
        last = next_month(last)
    last = min(last, lease["endDate"][:7])
    month, result = max(lease["firstMonth"], lease["startDate"][:7]), []
    while month <= last and len(result) < 120:
        result.append(month)
        month = next_month(month)
    return result


def month_bill(lease, month):
    """Each owner's exact amount for one month; part months are charged by the day."""
    year, number = int(month[:4]), int(month[5:])
    days = calendar.monthrange(year, number)[1]
    begin = max(date(year, number, 1), date.fromisoformat(lease["startDate"]))
    end = min(date(year, number, days), date.fromisoformat(lease["endDate"]))
    active = (end - begin).days + 1
    weights = {row["shareId"]: row["amountPaise"] for row in lease["shares"]}
    total = (sum(weights.values()) * active * 2 + days) // (2 * days)
    return {"from": begin.isoformat(), "to": end.isoformat(),
            "dueDate": max(begin, date(year, number, min(lease["dueDay"], days))).isoformat(),
            "amounts": partition(total, weights) if total else {}}


def held(invoice):
    """Money the owner has, or may have. It is never asked for twice."""
    return invoice["confirmedPaise"] + invoice["awaitingPaise"] + invoice["disputedPaise"]


def left_to_pay(invoice):
    return max(0, invoice["amountPaise"] - held(invoice))


def invoice_state(invoice):
    if invoice["confirmedPaise"] >= invoice["amountPaise"]:
        return "paid"
    if invoice["disputedPaise"]:
        return "disputed"
    if invoice["awaitingPaise"]:
        return "awaiting_confirmation"
    if invoice.get("openAttemptId"):
        return "payment_initiated"
    return "partly_paid" if invoice["confirmedPaise"] else "due"


def move(invoice, attempt, state, *, received=0, source="", now=0):
    """Take a payment out of its old total and put it in the new one."""
    totals = {"awaiting": "awaitingPaise", "disputed": "disputedPaise", "confirmed": "confirmedPaise"}
    invoice, attempt = {**invoice}, {**attempt}

    def amount():
        return attempt.get("receivedPaise", 0) if attempt["state"] == "confirmed" else attempt["amountPaise"]

    if attempt["state"] in totals:
        invoice[totals[attempt["state"]]] -= amount()
    attempt.update({"state": state, "updatedAtMs": now, "receivedPaise": received, "confirmedSource": source,
                    "confirmedAtMs": now if state == "confirmed" else 0})
    if state in totals:
        invoice[totals[state]] += amount()
    if invoice.get("openAttemptId") == attempt["id"] and state != "initiated":
        invoice["openAttemptId"] = ""
    sources = {key: value for key, value in record(invoice.get("sources")).items() if key != attempt["id"]}
    if source:
        sources[attempt["id"]] = source
    invoice.update({"sources": sources, "updatedAtMs": now, "state": invoice_state(invoice),
                    "lastResult": state if state in ("failed", "cancelled") else ""})
    invoice["paidAtMs"] = (invoice.get("paidAtMs") or now) if invoice["state"] == "paid" else 0
    invoice["verification"] = ("" if invoice["state"] != "paid" else
                               "owner_told_office" if "owner_told_office" in sources.values() else
                               "office_confirmed" if "office_confirmed" in sources.values() else "owner_confirmed")
    return invoice, attempt
