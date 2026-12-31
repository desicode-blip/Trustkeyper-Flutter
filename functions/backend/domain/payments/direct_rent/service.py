"""Direct rent for the tenant and the owner. Office actions are in office.py.

People are matched by their verified phone number, never by what a client sends.
Every change is one transaction: read, check, write, and leave an audit line.
"""

import time

from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.payments.direct_rent import model
from backend.domain.payments.direct_rent.model import document_id, left_to_pay, move, paise, phone, request_id, require, words
from backend.domain.payments.finance.model import digest, record

CONFIG = "tkRentConfig/direct"
PAYEES, LEASES, INVOICES, ATTEMPTS = "tkRentPayees", "tkRentLeases", "tkRentInvoices", "tkRentAttempts"
REFERENCES, AUDIT = "tkRentReferences", "tkRentAudit"
MAX_PAYEES = 12
DUPLICATE = "This reference number was already used for another payment. Check it, or ask TrustKeyper for help."


def rupees(value):
    whole, rest = str(value // 100), value % 100
    head, tail = whole[:-3], whole[-3:]
    while head:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return f"₹{tail}" + (f".{rest:02d}" if rest else "")


def new_payee(data, owner_phone, by, now):
    """A payment destination waiting for approval. The format alone proves nothing."""
    data = record(data)
    kind = data.get("type")
    require(kind in ("upi", "bank"), "Choose UPI or a bank account.", "invalid-argument")
    name = words(data.get("name"), 3, 100, "Write the name on the bank account.")
    result = {"type": kind, "name": name, "upiId": "", "upiKind": "", "merchantCode": "", "bank": {}, "qrName": "", "fromQr": False}
    if kind == "bank":
        result["bank"] = model.bank_details(data.get("bank"))
    else:
        if data.get("qrText"):
            result.update({**model.read_qr(data["qrText"]), "fromQr": True})
            require(not data.get("upiId") or model.upi_id(data["upiId"]) == result["upiId"],
                    "The UPI ID and the QR code are different.", "invalid-argument")
        else:
            result["upiId"] = model.upi_id(data.get("upiId"))
        require(data.get("upiKind") in ("personal", "business"), "Say if this UPI ID is personal or business.", "invalid-argument")
        result["upiKind"] = data["upiKind"]
    require(data.get("accountKind") in ("resident", "nro", "nre"), "Say if this is an NRI account.", "invalid-argument")
    return {**result, "accountKind": data["accountKind"], "ownerPhone": owner_phone, "state": "pending",
            "createdAtMs": now, "createdBy": by, "ownerAnswer": "yes" if by == "owner" else "", "check": {}}


def destination(payee):
    return payee["upiId"] if payee["type"] == "upi" else f"{payee['bank']['number']}|{payee['bank']['ifsc']}"


def masked(payee):
    """Enough to recognise the account, for lists and history."""
    if payee["type"] == "bank":
        return f"{payee['bank'].get('bank') or 'Bank'} · ending {payee['bank']['number'][-4:]}"
    name, _, bank = payee["upiId"].partition("@")
    return f"{name[:2]}••••@{bank}"


def new_invoices(lease, month, payees, now):
    """One bill for each owner who gets a part of this month."""
    bill = model.month_bill(lease, month)
    for share in lease["shares"]:
        amount, payee = bill["amounts"].get(share["shareId"], 0), payees.get(share["shareId"])
        if amount:
            yield {"id": digest([lease["id"], month, share["shareId"]]), "leaseId": lease["id"], "shareId": share["shareId"],
                   "month": month, "from": bill["from"], "to": bill["to"], "dueDate": bill["dueDate"], "title": lease["title"],
                   "amountPaise": amount, "ownerPhone": share["ownerPhone"], "ownerName": share["ownerName"],
                   "kind": "fee" if share["ownerPhone"] == model.US else "rent",
                   "tenantPhones": lease["tenantPhones"], "payee": model.payee_snapshot(payee) if payee else {},
                   "payeeChangedAtMs": 0, "confirmedPaise": 0, "awaitingPaise": 0, "disputedPaise": 0, "openAttemptId": "",
                   "state": "due", "lastResult": "", "verification": "", "sources": {}, "paidAtMs": 0,
                   "createdAtMs": now, "updatedAtMs": now}


def month_note(invoice):
    return f"{'TrustKeyper fee' if invoice['ownerPhone'] == model.US else 'Rent'} {model.month_name(invoice['month'])}"


class RentRecords:
    """Shared by the people's service and the office service."""

    def __init__(self, store, *, now=None):
        self.store = store
        self.now = now or (lambda: int(time.time() * 1000))

    async def config(self, tx=None):
        saved = record(await (tx.get(CONFIG) if tx else self.store.read(CONFIG)))
        return {"enabled": saved.get("enabled") is True, "personalLinks": saved.get("personalLinks") is True}

    def audit(self, tx, actor, action, *, lease="", invoice=None, attempt=None, payee=None, detail="", amount=0):
        invoice, attempt, payee = invoice or {}, attempt or {}, payee or {}
        row = {"action": action, "byUid": actor["uid"], "byRole": actor["role"], "byName": actor.get("name", ""),
               "leaseId": lease or invoice.get("leaseId", ""), "invoiceId": invoice.get("id", ""),
               "month": invoice.get("month", ""), "title": invoice.get("title", ""), "attemptId": attempt.get("id", ""),
               "payeeId": payee.get("id", ""), "ownerPhone": payee.get("ownerPhone") or invoice.get("ownerPhone", ""),
               "amountPaise": amount or attempt.get("amountPaise", 0), "detail": detail, "atMs": self.now()}
        tx.set(f"{AUDIT}/{digest(row)}", row)

    async def add_months(self, lease):
        """Creates each missing rent month once, however many screens open together."""
        now = self.now()
        months = model.rent_months(lease, now)
        if lease["state"] != "active" or not months or lease.get("billedThrough", "") >= months[-1]:
            return

        async def save(tx):
            current = record(await tx.get(f"{LEASES}/{lease['id']}"))
            if current.get("state") != "active":
                return
            missing = [month for month in model.rent_months(current, now) if month > current.get("billedThrough", "")]
            if not missing:
                return
            payees = {}
            for share in current["shares"]:
                if share.get("payeeId"):
                    payees[share["shareId"]] = record(await tx.get(f"{PAYEES}/{share['payeeId']}"))
            for month in missing:
                for row in new_invoices(current, month, payees, now):
                    tx.set(f"{INVOICES}/{row['id']}", row)
            tx.set(f"{LEASES}/{current['id']}", {**current, "billedThrough": missing[-1]})

        await self.store.transaction(save)

    async def claim_reference(self, tx, value, attempt):
        """Read part: True when free or already ours. The caller writes it after its reads."""
        used = record(await tx.get(f"{REFERENCES}/{value}"))
        return not used or used.get("attemptId") == attempt["id"]


class DirectRent(RentRecords):
    async def person(self, auth):
        auth = record(auth)
        require(auth.get("uid"), "Sign in first.", "unauthenticated")
        number = verifiedPhone(auth)
        require(number, "Verify your phone number first.", "permission-denied")
        profile = record(await self.store.read(f"users/{auth['uid']}"))
        require(profile.get("paused") is not True and record(profile.get("accountClosure")).get("status") != "completed",
                "This account is paused.", "permission-denied")
        return {"uid": auth["uid"], "phone": number}

    @staticmethod
    def attempt_view(row):
        return {key: row.get(key) for key in (
            "id", "invoiceId", "reference", "amountPaise", "receivedPaise", "state", "method", "app", "bankReference",
            "payerName", "createdAtMs", "updatedAtMs", "reportedAtMs", "confirmedAtMs", "confirmedSource", "issue")} | {
                "payTo": record(row.get("payee")).get("name", "")}

    def invoice_view(self, row, attempts, payees, config, role):
        result = {key: row.get(key) for key in (
            "id", "leaseId", "month", "from", "to", "dueDate", "title", "amountPaise", "confirmedPaise", "awaitingPaise",
            "disputedPaise", "state", "lastResult", "verification", "paidAtMs", "payeeChangedAtMs", "openAttemptId", "ownerName", "kind")}
        payee = record(row.get("payee"))
        active = record(payees.get(payee.get("payeeId"))).get("state") == "active"
        result.update({"role": role, "leftPaise": left_to_pay(row), "payeeReady": bool(payee) and active,
                       "overdue": row["state"] != "paid" and row["dueDate"] < model.today(self.now()).isoformat(),
                       "attempts": [self.attempt_view(item) for item in sorted(attempts, key=lambda item: -item["createdAtMs"])]})
        if payee:
            result["payTo"] = {"name": payee["name"], "summary": masked(payee), "type": payee["type"], "mark": payee["mark"]}
            # Full details only for the tenant who has to pay, and only while there is something to pay.
            if role == "tenant" and active and result["leftPaise"] and config["enabled"]:
                result["payTo"].update({"upiId": payee["upiId"], "bank": payee["bank"], "upiKind": payee["upiKind"],
                                        "prefilled": model.opens_prefilled(payee, config)})
        return result

    @staticmethod
    def payee_view(row):
        return {key: row.get(key) for key in ("id", "type", "name", "upiId", "upiKind", "accountKind", "state", "createdAtMs",
                                              "ownerAnswer", "fromQr", "answerNote")} | {"summary": masked(row)}

    async def home(self, auth, data):
        """Everything one person may see about rent, as a tenant and as an owner."""
        person = await self.person(auth)
        config = await self.config()
        as_tenant = await self.store.find(LEASES, "tenantPhones", "array_contains", person["phone"])
        as_owner = await self.store.find(LEASES, "ownerPhones", "array_contains", person["phone"])
        leases = {row["id"]: row for row in [*as_tenant, *as_owner]}
        if config["enabled"]:
            for lease in leases.values():
                await self.add_months(lease)
        invoices, attempts, events, payees = [], {}, [], {}
        for id in leases:
            invoices += [row for row in await self.store.find(INVOICES, "leaseId", "==", id) if row["state"] != "void"]
            for row in await self.store.find(ATTEMPTS, "leaseId", "==", id):
                attempts.setdefault(row["invoiceId"], []).append(row)
            events += await self.store.find(AUDIT, "leaseId", "==", id)
        for id in {record(row.get("payee")).get("payeeId") for row in invoices} - {None}:
            payees[id] = record(await self.store.read(f"{PAYEES}/{id}"))
        own = await self.store.find(PAYEES, "ownerPhone", "==", person["phone"])
        views = []
        for row in sorted(invoices, key=lambda row: (row["month"], row["title"]), reverse=True):
            rows = attempts.get(row["id"], [])
            if person["phone"] in row["tenantPhones"]:
                views.append(self.invoice_view(row, rows, payees, config, "tenant"))
            if person["phone"] == row["ownerPhone"]:
                views.append(self.invoice_view(row, rows, payees, config, "owner"))
        visible = {row["id"] for row in views}
        news = [{key: row.get(key) for key in ("action", "invoiceId", "month", "title", "amountPaise", "atMs", "byRole")}
                for row in events if row["invoiceId"] in visible]
        return {"enabled": config["enabled"], "nowMs": self.now(), "dailyLimitPaise": model.UPI_DAILY_PAISE,
                "isTenant": bool(as_tenant), "isOwner": bool(as_owner or own), "invoices": views,
                "homes": [{"id": row["id"], "title": row["title"], "state": row["state"], "dueDay": row["dueDay"],
                           "payees": [share.get("payeeId", "") for share in row["shares"] if share["ownerPhone"] == person["phone"]]}
                          for row in as_owner],
                "payees": [self.payee_view(row) for row in sorted(own, key=lambda row: -row["createdAtMs"])],
                "news": sorted(news, key=lambda row: -row["atMs"])[:20]}

    # ------------------------------------------------------------ owner's details

    async def propose_payee(self, auth, data):
        """An owner sends new details. Nothing changes until the office checks them."""
        person = await self.person(auth)
        data = record(data)
        require((await self.config())["enabled"], "Direct rent payment is not switched on yet.")
        homes = await self.store.find(LEASES, "ownerPhones", "array_contains", person["phone"])
        require(homes, "TrustKeyper has not added your house yet.", "permission-denied")
        name = next((row["name"] for home in homes for row in home["owners"] if row["phone"] == person["phone"]), "")
        return await self.save_payee({"uid": person["uid"], "role": "owner", "name": name}, person["phone"], name, data)

    async def save_payee(self, actor, owner_phone, owner_name, data):
        now, id = self.now(), digest(["payee", owner_phone, request_id(data.get("requestId"))])
        payee = {**new_payee(data, owner_phone, actor["role"], now), "id": id, "ownerName": owner_name}
        existing = await self.store.find(PAYEES, "ownerPhone", "==", owner_phone)
        if not any(row["id"] == id for row in existing):
            same = next((row for row in existing if row["state"] in ("pending", "active") and destination(row) == destination(payee)), None)
            require(not same, "These details are already saved.", "already-exists")
            require(len(existing) < MAX_PAYEES, "Too many saved details. Ask TrustKeyper for help.", "resource-exhausted")

        async def save(tx):
            saved = record(await tx.get(f"{PAYEES}/{id}"))
            if saved:
                return saved
            tx.set(f"{PAYEES}/{id}", payee)
            self.audit(tx, actor, "payee_added", payee=payee, detail=masked(payee))
            return payee

        return self.payee_view(await self.store.transaction(save))

    async def answer_payee(self, auth, data):
        """The owner agrees with details the office typed, or stops them at once."""
        person = await self.person(auth)
        data = record(data)
        id, correct = document_id(data.get("payeeId")), data.get("correct")
        require(isinstance(correct, bool), "Choose yes or no.", "invalid-argument")
        note = "" if correct else words(data.get("note"), 3, 300, "Tell us what is wrong.")

        async def save(tx):
            payee = record(await tx.get(f"{PAYEES}/{id}"))
            require(payee.get("ownerPhone") == person["phone"], "These details are private.", "permission-denied")
            require(payee["state"] in ("pending", "active", "stopped"), "These details are no longer used.")
            require(payee["state"] != "stopped" or not correct, "TrustKeyper has to check these details again first.")
            payee.update({"ownerAnswer": "yes" if correct else "no", "answerNote": note, "answeredAtMs": self.now(),
                          "state": payee["state"] if correct else "stopped"})
            tx.set(f"{PAYEES}/{id}", payee)
            self.audit(tx, {**person, "role": "owner"}, "payee_agreed" if correct else "payee_stopped", payee=payee, detail=note)
            return payee

        return self.payee_view(await self.store.transaction(save))

    # ------------------------------------------------------------------ paying

    async def begin(self, auth, data):
        """Records the payment before any UPI app opens. Same request, same payment."""
        person = await self.person(auth)
        data = record(data)
        invoice_id, amount = document_id(data.get("invoiceId")), paise(data.get("amountPaise"))
        method = data.get("method")
        require(method in model.METHODS, "Choose how to pay.", "invalid-argument")
        app = data.get("app", "")
        require(isinstance(app, str) and len(app) <= 30, "Choose a UPI app.", "invalid-argument")
        id = digest(["attempt", invoice_id, person["uid"], request_id(data.get("requestId"))])

        async def save(tx):
            config = await self.config(tx)
            invoice = record(await tx.get(f"{INVOICES}/{invoice_id}"))
            require(person["phone"] in invoice.get("tenantPhones", []), "This rent is private.", "permission-denied")
            saved = record(await tx.get(f"{ATTEMPTS}/{id}"))
            if saved and saved["state"] != "initiated":
                return saved, config
            require(config["enabled"], "Direct rent payment is not switched on yet.")
            require(invoice["state"] != "void", "This rent month was removed. Refresh the page.")
            lease = record(await tx.get(f"{LEASES}/{invoice['leaseId']}"))
            payee = record(invoice.get("payee"))
            require(payee, "The owner's payment details are not added yet.")
            source = record(await tx.get(f"{PAYEES}/{payee['payeeId']}"))
            require(source.get("state") == "active", "The owner's payment details are being checked. Please wait before paying.")
            if saved:
                return saved, config
            require(data.get("payeeMark") == payee["mark"],
                    "The owner's payment details changed. Check the new name before you pay.", "aborted")
            require((method == "bank") == (payee["type"] == "bank"), "Choose how to pay again.", "invalid-argument")
            if invoice.get("openAttemptId"):
                current = record(await tx.get(f"{ATTEMPTS}/{invoice['openAttemptId']}"))
                # A second tap or a second phone joins the payment already started.
                if current["payerUid"] == person["uid"] and current["amountPaise"] == amount and current["payee"]["mark"] == payee["mark"]:
                    current.update({"method": method, "app": app, "updatedAtMs": self.now()})
                    tx.set(f"{ATTEMPTS}/{current['id']}", current)
                    return current, config
                raise model.DirectRentError("failed-precondition",
                    f"A payment of {rupees(current['amountPaise'])} was already started. First tell us if it went through.")
            left = left_to_pay(invoice)
            require(left, "This rent is already paid or waiting for the owner. Do not pay again.")
            require(amount <= left, f"Only {rupees(left)} is left to pay.")
            now = self.now()
            attempt = {"id": id, "invoiceId": invoice_id, "leaseId": invoice["leaseId"], "month": invoice["month"],
                       "ownerPhone": invoice["ownerPhone"], "payerUid": person["uid"], "payerPhone": person["phone"],
                       "payerName": next((row["name"] for row in lease.get("tenants", []) if row["phone"] == person["phone"]), ""),
                       "reference": "TK" + digest(["reference", id])[:16].upper(), "amountPaise": amount, "receivedPaise": 0,
                       "currency": "INR", "payee": payee, "method": method, "app": app, "state": "initiated",
                       "bankReference": "", "issue": "", "confirmedSource": "", "createdAtMs": now, "updatedAtMs": now,
                       "reportedAtMs": 0, "confirmedAtMs": 0}
            invoice["openAttemptId"] = id
            invoice.update({"state": model.invoice_state(invoice), "lastResult": "", "updatedAtMs": now})
            tx.set(f"{ATTEMPTS}/{id}", attempt)
            tx.set(f"{INVOICES}/{invoice_id}", invoice)
            self.audit(tx, {**person, "role": "tenant", "name": attempt["payerName"]}, "payment_started", invoice=invoice, attempt=attempt)
            return attempt, config

        attempt, config = await self.store.transaction(save)
        result = {**self.attempt_view(attempt), "payTo": attempt["payee"]}
        if attempt["payee"]["type"] == "upi" and attempt["state"] == "initiated":
            result.update({"link": model.upi_link(attempt["payee"], attempt["amountPaise"], month_note(attempt), attempt["reference"]),
                           "prefilled": model.opens_prefilled(attempt["payee"], config)})
        return result

    async def report(self, auth, data):
        """What the tenant says happened. This never marks rent as paid."""
        person = await self.person(auth)
        data = record(data)
        id, outcome = document_id(data.get("attemptId")), data.get("outcome")
        require(outcome in ("paid", "failed", "cancelled"), "Tell us what happened.", "invalid-argument")

        async def save(tx):
            attempt = record(await tx.get(f"{ATTEMPTS}/{id}"))
            invoice = record(await tx.get(f"{INVOICES}/{attempt.get('invoiceId', 'none')}"))
            require(person["phone"] in invoice.get("tenantPhones", []), "This payment is private.", "permission-denied")
            actor, now = {**person, "role": "tenant"}, self.now()
            if outcome != "paid":
                if attempt["state"] == outcome:
                    return attempt
                require(attempt["state"] == "initiated", "The owner is already checking this payment.")
                invoice, attempt = move(invoice, attempt, outcome, now=now)
            else:
                require(attempt["state"] != "confirmed", "The owner already confirmed this payment.")
                value = model.bank_reference(data["bankReference"], attempt["method"]) if data.get("bankReference") else ""
                if value and not await self.claim_reference(tx, value, attempt):
                    attempt.update({"issue": "duplicate_reference", "updatedAtMs": now})
                    tx.set(f"{ATTEMPTS}/{id}", attempt)
                    self.audit(tx, actor, "reference_reused", invoice=invoice, attempt=attempt, detail=value)
                    return None
                if attempt["state"] in ("awaiting", "disputed") and value in ("", attempt["bankReference"]):
                    return attempt
                if value:
                    tx.set(f"{REFERENCES}/{value}", {"attemptId": id, "invoiceId": invoice["id"], "atMs": now})
                    attempt["bankReference"] = value
                attempt["issue"] = ""
                # A payment marked failed can still arrive later, so the tenant may correct it.
                if attempt["state"] not in ("awaiting", "disputed"):
                    if attempt["amountPaise"] > left_to_pay(invoice):
                        attempt["issue"] = "more_than_due"
                    invoice, attempt = move(invoice, attempt, "awaiting", now=now)
                    attempt["reportedAtMs"] = now
            tx.set(f"{ATTEMPTS}/{id}", attempt)
            tx.set(f"{INVOICES}/{invoice['id']}", invoice)
            self.audit(tx, actor, {"paid": "payment_reported", "failed": "payment_failed", "cancelled": "payment_cancelled"}[outcome],
                       invoice=invoice, attempt=attempt, detail=attempt["bankReference"])
            return attempt

        attempt = await self.store.transaction(save)
        require(attempt, DUPLICATE, "already-exists")
        return self.attempt_view(attempt)

    async def confirm(self, auth, data):
        """Only the owner who receives this share can say the money came."""
        person = await self.person(auth)
        data = record(data)
        id, received = document_id(data.get("attemptId")), data.get("received")
        require(isinstance(received, bool), "Choose yes or no.", "invalid-argument")
        amount = paise(data["amountPaise"]) if received and data.get("amountPaise") is not None else None

        async def save(tx):
            attempt = record(await tx.get(f"{ATTEMPTS}/{id}"))
            invoice = record(await tx.get(f"{INVOICES}/{attempt.get('invoiceId', 'none')}"))
            require(invoice.get("ownerPhone") == person["phone"], "Only the owner who gets this money can answer.", "permission-denied")
            require(person["phone"] not in invoice["tenantPhones"], "The payer cannot confirm the payment.", "permission-denied")
            actual = amount or attempt["amountPaise"]
            if attempt["state"] == "confirmed":
                require(received and attempt["receivedPaise"] == actual, "Already confirmed. Ask TrustKeyper to correct it.")
                return attempt
            actor = {**person, "role": "owner", "name": invoice["ownerName"]}
            invoice, attempt, action = settle(invoice, attempt, received, actual, "owner_confirmed", self.now())
            tx.set(f"{ATTEMPTS}/{id}", attempt)
            tx.set(f"{INVOICES}/{invoice['id']}", invoice)
            self.audit(tx, actor, action, invoice=invoice, attempt=attempt, amount=actual if received else 0)
            return attempt

        return self.attempt_view(await self.store.transaction(save))


def settle(invoice, attempt, received, amount, source, now):
    if not received:
        require(attempt["state"] in ("awaiting", "disputed"), "The tenant has not said that this was paid.")
        invoice, attempt = move(invoice, attempt, "disputed", now=now)
        return invoice, attempt, "payment_not_received"
    invoice, attempt = move(invoice, attempt, "confirmed", received=amount, source=source, now=now)
    attempt["issue"] = ("more_than_due" if invoice["confirmedPaise"] > invoice["amountPaise"] else
                        "different_amount" if amount != attempt["amountPaise"] else "")
    return invoice, attempt, "payment_confirmed"
