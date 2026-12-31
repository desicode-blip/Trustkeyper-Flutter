"""The TrustKeyper office: owner details, homes, exceptions and the on/off switch.

The office can never mark an owner's rent as paid by itself. It can write down
what the owner said, with the bank reference, and that is labelled differently.
Only TrustKeyper's own part is confirmed here, because it came to our account.
"""

from backend.domain.payments.direct_rent import model
from backend.domain.payments.direct_rent.model import document_id, move, paise, phone, receiver, request_id, require, words
from backend.domain.payments.direct_rent.service import (
    ATTEMPTS, AUDIT, CONFIG, DUPLICATE, INVOICES, LEASES, PAYEES, REFERENCES, DirectRent, RentRecords, masked, new_invoices, settle)
from backend.domain.payments.finance.model import digest, record

CHECKS = {"upi_name": "Name seen in a UPI app", "bank_proof": "Cheque or bank statement", "owner_call": "Owner confirmed on a call"}


def people(value, message):
    require(isinstance(value, list) and 1 <= len(value) <= 5 and all(isinstance(row, dict) for row in value), message, "invalid-argument")
    rows = [{"name": words(row.get("name"), 2, 100, "Write each person's name."), "phone": phone(row.get("phone"))} for row in value]
    require(len({row["phone"] for row in rows}) == len(rows), "Each person needs their own phone number.", "invalid-argument")
    return rows


class RentOffice(RentRecords):
    def __init__(self, store, admin, *, now=None):
        super().__init__(store, now=now)
        self.check_admin = admin

    async def admin(self, auth):
        return {**await self.check_admin(auth), "role": "office"}

    def log(self, tx, admin, action, target, **details):
        """The rent audit, and the same line in the portal's existing audit log."""
        self.audit(tx, admin, action, **details)
        tx.set(f"adminAuditLogs/{digest([target, action, admin['uid'], self.now(), details.get('detail', '')])}", {
            "action": f"rent.{action}", "targetPath": target, "adminUid": admin["uid"], "adminEmail": admin["email"],
            "adminName": admin["name"], "brokerUid": "", "metadata": {"text": details.get("detail", "")},
            "atMs": self.now(), "createdAt": self.store.timestamp()})

    # ------------------------------------------------------------------- read

    async def overview(self, auth, data):
        await self.admin(auth)
        leases = await self.store.newest(LEASES, "createdAtMs", 500)
        for lease in leases:
            await self.add_months(lease)
        invoices = [row for row in await self.store.newest(INVOICES, "createdAtMs", 3000) if row["state"] != "void"]
        attempts = await self.store.newest(ATTEMPTS, "createdAtMs", 3000)
        payees = await self.store.newest(PAYEES, "createdAtMs", 1000)
        used, today = {row["id"]: row for row in payees}, model.today(self.now()).isoformat()
        by_invoice = {}
        for row in attempts:
            by_invoice.setdefault(row["invoiceId"], []).append(row)
        rows = []
        for row in invoices:
            payee = record(row.get("payee"))
            rows.append({key: row.get(key) for key in (
                "id", "leaseId", "shareId", "month", "dueDate", "title", "amountPaise", "confirmedPaise", "awaitingPaise",
                "disputedPaise", "state", "verification", "ownerName", "ownerPhone", "kind", "paidAtMs", "payeeChangedAtMs")} | {
                "overdue": row["state"] != "paid" and row["dueDate"] < today, "leftPaise": model.left_to_pay(row),
                "payeeId": payee.get("payeeId", ""), "payTo": f"{payee['name']} · {masked(payee)}" if payee else "",
                "attempts": [DirectRent.attempt_view(item) for item in by_invoice.get(row["id"], [])],
                "problems": self.problems(row, by_invoice.get(row["id"], []), used, today)})
        return {"config": await self.config(), "nowMs": self.now(), "invoices": rows,
                "leases": [{key: row.get(key) for key in ("id", "title", "listingId", "source", "owners", "tenants", "shares", "dueDay",
                                                          "startDate", "endDate", "firstMonth", "state")} for row in leases],
                "payees": [{key: row.get(key) for key in (
                    "id", "type", "name", "upiId", "upiKind", "merchantCode", "bank", "accountKind", "ownerPhone", "ownerName", "state",
                    "createdBy", "createdAtMs", "fromQr", "qrName", "ownerAnswer", "answerNote", "check")} | {"summary": masked(row)}
                    for row in payees],
                "homesToAdd": await self.suggestions(leases),
                "history": await self.store.newest(AUDIT, "atMs", 100)}

    @staticmethod
    def problems(invoice, attempts, payees, today):
        found = []
        payee = record(invoice.get("payee"))
        if invoice["state"] != "paid":
            if not payee:
                found.append("no_payee")
            elif record(payees.get(payee["payeeId"])).get("state") != "active":
                found.append("payee_stopped")
        if invoice["disputedPaise"]:
            found.append("not_received")
        if invoice["confirmedPaise"] > invoice["amountPaise"]:
            found.append("paid_too_much")
        found += sorted({row["issue"] for row in attempts if row.get("issue") in ("duplicate_reference", "different_amount")})
        if invoice["state"] == "awaiting_confirmation" and invoice["dueDate"] < today:
            found.append("owner_slow")
        return found

    async def suggestions(self, leases):
        """Finalised homes that already exist, so nothing is typed twice."""
        used = {record(row.get("source")).get("id") for row in leases}
        rows = []
        for row in await self.store.sample("tk2Deals", 300):
            if row["id"] in used or record(row.get("b")).get("ended"):
                continue
            terms = record(record(row.get("b")).get("terms"))
            rows.append({"source": {"kind": "deal", "id": row["id"]}, "listingId": row.get("listingId", ""), "title": row.get("title", ""),
                         "owners": [{"name": row.get("ownerName", ""), "phone": row.get("ownerPhone", "")}],
                         "tenants": [{"name": row.get("tenantName", ""), "phone": row.get("tenantPhone", "")}],
                         "rentPaise": round(((terms.get("rent") or row.get("rent") or 0) + (row.get("maintenance") or 0)) * 100),
                         "dueDay": terms.get("dueDay", 5), "startDate": terms.get("start", ""), "months": terms.get("months", 11)})
        for row in await self.store.sample("agreements", 300):
            if row["id"] in used or row.get("status") not in ("reviewed", "signed_copy_received", "active"):
                continue
            rows.append({"source": {"kind": "agreement", "id": row["id"]}, "listingId": "", "title": str(row.get("propertyAddress", ""))[:120],
                         "owners": [{"name": item.get("name", ""), "phone": item.get("phone", "")} for item in row.get("owners") or []],
                         "tenants": [{"name": item.get("name", ""), "phone": item.get("phone", "")} for item in row.get("tenants") or []],
                         "rentPaise": (row.get("monthlyRentPaise") or 0) + (row.get("monthlyMaintenancePaise") or 0), "dueDay": 5,
                         "startDate": str(row.get("startDateISO", ""))[:10], "endDate": str(row.get("endDateISO", ""))[:10]})
        return rows

    # ----------------------------------------------------------------- change

    async def save_settings(self, auth, data):
        admin, data = await self.admin(auth), record(data)
        enabled, links = data.get("enabled"), data.get("personalLinks")
        require(isinstance(enabled, bool) and isinstance(links, bool), "Choose on or off.", "invalid-argument")
        note = words(data.get("note"), 3, 300, "Write a short reason.")

        async def save(tx):
            saved = record(await tx.get(CONFIG))
            tx.set(CONFIG, {**saved, "enabled": enabled, "personalLinks": links, "updatedAtMs": self.now(), "updatedBy": admin["uid"]})
            self.log(tx, admin, "settings", CONFIG, detail=f"{'On' if enabled else 'Off'}, personal links {'on' if links else 'off'}. {note}")

        await self.store.transaction(save)
        return {"saved": True}

    async def save_home(self, auth, data):
        """Adds a rented home, or changes who and how much. Months with a payment stay as they are."""
        admin, data = await self.admin(auth), record(data)
        title = words(data.get("title"), 3, 160, "Write the house name.")
        owners, tenants = people(data.get("owners"), "Add the owner."), people(data.get("tenants"), "Add the tenant.")
        require(not {row["phone"] for row in owners} & {row["phone"] for row in tenants},
                "The owner and the tenant need different phone numbers.", "invalid-argument")
        start = model.day(data.get("startDate"), "Choose the start date.")
        end = model.day(data.get("endDate"), "Choose the end date.")
        require(start <= end and (end - start).days <= 3660, "Check the start and end dates.", "invalid-argument")
        due = data.get("dueDay")
        require(type(due) is int and 1 <= due <= 28, "Choose a due day from 1 to 28.", "invalid-argument")
        rows = data.get("shares")
        require(isinstance(rows, list) and 1 <= len(rows) <= 6, "Say how much each owner gets.", "invalid-argument")
        amounts = {receiver(record(row).get("ownerPhone")): paise(record(row).get("amountPaise")) for row in rows}
        names = {row["phone"]: row["name"] for row in owners}
        require(len(amounts) == len(rows) and set(amounts) - {model.US} and set(amounts) <= {*names, model.US}, "Each amount needs one owner of this house.", "invalid-argument")
        require(sum(amounts.values()) == paise(data.get("rentPaise")), "The amounts must add up to what the tenant pays.", "invalid-argument")
        source = record(data.get("source"))
        source = {"kind": source["kind"], "id": document_id(source.get("id"))} if source.get("kind") in ("deal", "agreement") else {}
        id = document_id(data["leaseId"]) if data.get("leaseId") else digest(["lease", source or request_id(data.get("requestId"))])
        listing = document_id(data["listingId"]) if data.get("listingId") else ""
        month = f"{model.today(self.now()):%Y-%m}"
        first = data.get("firstMonth") or max(month, start.isoformat()[:7])
        require(isinstance(first, str) and model.re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", first) and
                start.isoformat()[:7] <= first <= end.isoformat()[:7], "Choose the first month inside the rent dates.", "invalid-argument")
        if listing:
            others = await self.store.find(LEASES, "listingId", "==", listing)
            require(not any(row["id"] != id and row["state"] == "active" and row["startDate"] <= end.isoformat()
                            and start.isoformat() <= row["endDate"] for row in others), "This house already has rent set up.", "already-exists")
        ready = {}
        for number in amounts:
            active = [row for row in await self.store.find(PAYEES, "ownerPhone", "==", number) if row["state"] == "active"]
            # One checked account is used for every home of that owner. With several, the office chooses.
            ready[number] = active[0]["id"] if len(active) == 1 else ""
        billed = [row["id"] for row in await self.store.find(INVOICES, "leaseId", "==", id)]

        async def save(tx):
            saved = record(await tx.get(f"{LEASES}/{id}"))
            require(saved or not data.get("leaseId"), "This house is not here.", "not-found")
            if saved and not data.get("leaseId"):
                return saved
            require(not saved or saved["state"] == "active", "This rent has ended.")
            old = {row["shareId"]: row.get("payeeId", "") for row in saved.get("shares", [])}
            shares = [{"shareId": digest(["share", number]), "ownerPhone": number, "ownerName": names.get(number, "TrustKeyper"), "amountPaise": amount,
                       "payeeId": old.get(digest(["share", number])) or ready[number]} for number, amount in amounts.items()]
            lease = {**saved, "id": id, "title": title, "listingId": listing or saved.get("listingId", ""), "source": source or saved.get("source", {}),
                     "owners": owners, "tenants": tenants, "ownerPhones": list(names), "tenantPhones": [row["phone"] for row in tenants],
                     "receivers": list(amounts), "shares": shares, "dueDay": due, "startDate": start.isoformat(), "endDate": end.isoformat(),
                     "firstMonth": saved.get("firstMonth") or first, "state": "active", "billedThrough": saved.get("billedThrough", ""),
                     "createdAtMs": saved.get("createdAtMs", self.now()), "updatedAtMs": self.now()}
            existing = {value: record(await tx.get(f"{INVOICES}/{value}")) for value in billed}
            payees = {row["shareId"]: record(await tx.get(f"{PAYEES}/{row['payeeId']}")) for row in shares if row["payeeId"]}
            kept = self.correct_months(tx, lease, existing, payees)
            tx.set(f"{LEASES}/{id}", lease)
            self.log(tx, admin, "home_changed" if saved else "home_added", f"{LEASES}/{id}", lease=id, detail=title)
            return {**lease, "kept": kept}

        lease = await self.store.transaction(save)
        await self.add_months(lease)
        return {"id": id, "keptMonths": lease.get("kept", 0), "ownersWithoutDetails": [row["ownerName"] for row in lease["shares"] if not row["payeeId"]]}

    def correct_months(self, tx, lease, existing, payees):
        """Fixes months nobody has paid for. A month with any payment keeps its amount and payee."""
        now, wanted, kept = self.now(), {}, 0
        month = lease["firstMonth"]
        while lease["billedThrough"] and month <= min(lease["billedThrough"], lease["endDate"][:7]):
            if month >= lease["startDate"][:7]:
                wanted.update({row["id"]: row for row in new_invoices(lease, month, payees, now)})
            month = model.next_month(month)
        for id, old in existing.items():
            new = wanted.pop(id, None)
            if old["confirmedPaise"] or old["openAttemptId"] or model.held(old):
                kept += 1
                tx.set(f"{INVOICES}/{id}", {**old, "tenantPhones": lease["tenantPhones"], "title": lease["title"]})
            elif new:
                tx.set(f"{INVOICES}/{id}", {**new, "payee": old["payee"] or new["payee"], "payeeChangedAtMs": old["payeeChangedAtMs"],
                                            "createdAtMs": old["createdAtMs"]})
            else:
                tx.set(f"{INVOICES}/{id}", {**old, "state": "void", "tenantPhones": lease["tenantPhones"], "updatedAtMs": now})
        for id, new in wanted.items():
            tx.set(f"{INVOICES}/{id}", new)
        return kept

    async def end_home(self, auth, data):
        admin, data = await self.admin(auth), record(data)
        id, note = document_id(data.get("leaseId")), words(data.get("note"), 3, 300, "Write a short reason.")

        async def save(tx):
            lease = record(await tx.get(f"{LEASES}/{id}"))
            require(lease, "This house is not here.", "not-found")
            tx.set(f"{LEASES}/{id}", {**lease, "state": "ended", "updatedAtMs": self.now()})
            self.log(tx, admin, "home_ended", f"{LEASES}/{id}", lease=id, detail=note)

        await self.store.transaction(save)
        return {"saved": True}

    async def add_payee(self, auth, data):
        admin, data = await self.admin(auth), record(data)
        number = receiver(data.get("ownerPhone"))
        homes = await self.store.find(LEASES, "ownerPhones", "array_contains", number)
        name = "TrustKeyper" if number == model.US else next(
            (row["name"] for home in homes for row in home["owners"] if row["phone"] == number), "")
        name = name or words(data.get("ownerName"), 2, 100, "Write the owner's name.")
        # The same rules as when the owner sends it. It still needs the check below.
        return await DirectRent(self.store, now=self.now).save_payee(admin, number, name, data)

    async def check_payee(self, auth, data):
        """The office says how it knows these details belong to the owner."""
        admin, data = await self.admin(auth), record(data)
        id, approve = document_id(data.get("payeeId")), data.get("approve")
        require(isinstance(approve, bool), "Choose what to do.", "invalid-argument")
        note = words(data.get("note"), 3, 300, "Write a short note.")
        saved = record(await self.store.read(f"{PAYEES}/{id}"))
        require(saved, "These details are not here.", "not-found")
        homes = await self.store.find(LEASES, "receivers", "array_contains", saved["ownerPhone"]) if approve else []

        async def save(tx):
            payee = record(await tx.get(f"{PAYEES}/{id}"))
            require(payee["state"] in (("pending", "stopped") if approve else ("pending", "active", "stopped")),
                    "These details were already checked.")
            target = f"{PAYEES}/{id}"
            if not approve:
                payee.update({"state": "refused" if payee["state"] == "pending" else "stopped", "updatedAtMs": self.now()})
                tx.set(target, payee)
                self.log(tx, admin, "payee_refused", target, payee=payee, detail=note)
                return payee, 0
            how = data.get("how")
            require(how in CHECKS, "Say how you checked the owner's account.", "invalid-argument")
            require(words(data.get("confirmName"), 3, 100, "Type the account name again.").casefold() == payee["name"].casefold(),
                    "The name you typed is different. Check it again.", "invalid-argument")
            other = payee["name"].casefold() != payee["ownerName"].casefold()
            require(not other or data.get("otherNameOk") is True,
                    "This account is not in the owner's name. Confirm that the owner asked for it.")
            require(payee["accountKind"] == "resident" or data.get("nriOk") is True,
                    "NRI account: confirm the bank rules and tax deduction with the owner's CA first.")
            leases = [record(await tx.get(f"{LEASES}/{row['id']}")) for row in homes]
            invoices = await self.unpaid(tx, homes)
            payee.update({"state": "active", "ownerAnswer": "" if payee["ownerAnswer"] == "no" else payee["ownerAnswer"], "updatedAtMs": self.now(),
                          "check": {"how": how, "note": note, "byName": admin["name"], "byUid": admin["uid"], "atMs": self.now(),
                                    "otherName": other, "bankVerified": False}})
            tx.set(target, payee)
            self.log(tx, admin, "payee_approved", target, payee=payee, detail=f"{CHECKS[how]}. {note}")
            # First details for this owner: nothing was payable before, so nothing is redirected.
            used = 0
            for lease in leases:
                shares = [{**row, "payeeId": id} if row["ownerPhone"] == payee["ownerPhone"] and not row.get("payeeId") else row for row in lease["shares"]]
                if shares != lease["shares"]:
                    tx.set(f"{LEASES}/{lease['id']}", {**lease, "shares": shares})
                    used += 1
            for row in invoices:
                if row["ownerPhone"] == payee["ownerPhone"] and not row.get("payee"):
                    tx.set(f"{INVOICES}/{row['id']}", {**row, "payee": model.payee_snapshot(payee), "updatedAtMs": self.now()})
            return payee, used

        payee, used = await self.store.transaction(save)
        return {"state": payee["state"], "homes": used}

    async def unpaid(self, tx, leases):
        ids = [row["id"] for lease in leases for row in await self.store.find(INVOICES, "leaseId", "==", lease["id"]) if row["state"] not in ("paid", "void")]
        return [record(await tx.get(f"{INVOICES}/{id}")) for id in ids]

    async def use_payee(self, auth, data):
        """Sends future rent to other approved details. Unpaid months move only when chosen."""
        admin, data = await self.admin(auth), record(data)
        id, ids, move_unpaid = document_id(data.get("payeeId")), data.get("leaseIds"), data.get("moveUnpaid")
        require(isinstance(ids, list) and 1 <= len(ids) <= 20 and isinstance(move_unpaid, bool) and data.get("confirm") is True,
                "Choose the houses and confirm.", "invalid-argument")
        ids = sorted({document_id(value) for value in ids})

        async def save(tx):
            payee = record(await tx.get(f"{PAYEES}/{id}"))
            require(payee.get("state") == "active", "Check these details first.")
            leases = [record(await tx.get(f"{LEASES}/{value}")) for value in ids]
            invoices = await self.unpaid(tx, leases) if move_unpaid else []
            for lease in leases:
                require(any(row["ownerPhone"] == payee["ownerPhone"] for row in lease.get("shares", [])), "This owner does not get rent from that house.")
            for lease in leases:
                shares = [{**row, "payeeId": id} if row["ownerPhone"] == payee["ownerPhone"] else row for row in lease["shares"]]
                tx.set(f"{LEASES}/{lease['id']}", {**lease, "shares": shares, "updatedAtMs": self.now()})
                self.log(tx, admin, "payee_used", f"{LEASES}/{lease['id']}", lease=lease["id"], payee=payee, detail=masked(payee))
            moved, kept = 0, 0
            for row in invoices:
                snapshot = model.payee_snapshot(payee)
                if row["ownerPhone"] != payee["ownerPhone"] or record(row.get("payee")).get("mark") == snapshot["mark"]:
                    continue
                if row["openAttemptId"] or row["awaitingPaise"] or row["disputedPaise"]:
                    kept += 1  # A payment is on its way to the old account.
                    continue
                changed = {**row, "payee": snapshot, "payeeChangedAtMs": self.now() if row.get("payee") else 0, "updatedAtMs": self.now()}
                tx.set(f"{INVOICES}/{row['id']}", changed)
                self.audit(tx, admin, "payee_changed", invoice=changed, payee=payee, detail=masked(payee))
                moved += 1
            return {"houses": len(leases), "movedMonths": moved, "keptMonths": kept}

        return await self.store.transaction(save)

    async def sort_payment(self, auth, data):
        """Exceptions. "owner_said" needs the bank reference and stays labelled as the office's word.
        "received" and "not_received" are only for TrustKeyper's own part."""
        admin, data = await self.admin(auth), record(data)
        id, action = document_id(data.get("attemptId")), data.get("action")
        require(action in ("ask_again", "not_paid", "owner_said", "undo", "received", "not_received"), "Choose what to do.", "invalid-argument")
        note = words(data.get("note"), 10 if action == "owner_said" else 3, 300, "Write what you checked and with whom.")

        async def save(tx):
            attempt = record(await tx.get(f"{ATTEMPTS}/{id}"))
            require(attempt, "This payment is not here.", "not-found")
            invoice, now = record(await tx.get(f"{INVOICES}/{attempt['invoiceId']}")), self.now()
            amount, value, ours = 0, "", invoice["ownerPhone"] == model.US
            require(ours or action not in ("received", "not_received"), "Only the owner who gets this money can answer.", "permission-denied")
            require(not ours or action != "owner_said", "This money comes to TrustKeyper. Look in our own account.")
            if action == "ask_again":
                require(attempt["state"] == "disputed", "The owner has not refused this payment.")
                invoice, attempt = move(invoice, attempt, "awaiting", now=now)
            elif action == "not_paid":
                require(attempt["state"] in model.OPEN_STATES, "This payment is already closed.")
                invoice, attempt = move(invoice, attempt, "failed", now=now)
            elif action == "undo":
                require(attempt["state"] == "confirmed", "This payment is not confirmed.")
                invoice, attempt = move(invoice, attempt, "disputed", now=now)
            elif ours:
                require(attempt["state"] != "confirmed", "This payment is already confirmed.")
                amount = paise(data.get("amountPaise", attempt["amountPaise"])) if action == "received" else 0
                invoice, attempt, _ = settle(invoice, attempt, action == "received", amount, "office_confirmed", now)
            else:
                require(attempt["state"] != "confirmed", "The owner already confirmed this payment.")
                value = model.bank_reference(data.get("bankReference") or attempt["bankReference"], attempt["method"])
                if not await self.claim_reference(tx, value, attempt):
                    return None
                amount = paise(data.get("amountPaise"))
                invoice, attempt, _ = settle(invoice, attempt, True, amount, "owner_told_office", now)
                attempt["bankReference"] = value
                tx.set(f"{REFERENCES}/{value}", {"attemptId": id, "invoiceId": invoice["id"], "atMs": now})
            tx.set(f"{ATTEMPTS}/{id}", attempt)
            tx.set(f"{INVOICES}/{invoice['id']}", invoice)
            self.log(tx, admin, f"office_{action}", f"{ATTEMPTS}/{id}", invoice=invoice, attempt=attempt, amount=amount, detail=f"{note} {value}".strip())
            return attempt

        attempt = await self.store.transaction(save)
        require(attempt, DUPLICATE, "already-exists")
        return DirectRent.attempt_view(attempt)
