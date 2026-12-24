"""Admin portal: who may open it, what it reads, and the few things it changes.

Payouts themselves stay with the finance service. This one can only hold money
or bookings for a broker, and every change is written to the audit log.
"""

import base64
import time

from backend.domain.admin.holds import broker_path
from backend.domain.admin.problems import find_problems
from backend.domain.admin.rows import (
    Snapshot, bank_rows, bank_state, broker_rows, history_rows, home_rows, money_rows, papers, record, request_rows, text, totals,
)
from backend.domain.payments.commissions import POLICY, SOURCES, effective, valid_rates
from backend.domain.payments.finance.model import digest
from backend.shared.compat import DomainError

MAX_FILE_BYTES = 7 * 1024 * 1024
FILE_TYPES = ("application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic")
SWITCHES = {"moneyPaused": ("broker.moneyPaused", "broker.moneyResumed"),
            "bookingsStopped": ("broker.bookingsStopped", "broker.bookingsResumed")}
KINDS = {"staff": "Our staff", "outside": "Outside"}


class AdminError(DomainError):
    pass


def require(condition, message, code="invalid-argument"):
    if not condition:
        raise AdminError(code, message)


def document_id(value):
    require(isinstance(value, str) and 0 < len(value) <= 128 and "/" not in value and value not in (".", ".."), "Unknown broker.")
    return value


def words(value, low, high, message):
    require(isinstance(value, str) and low <= len(value.strip()) <= high, message)
    return value.strip()


class AdminPortal:
    def __init__(self, store, files=None, *, now=None):
        self.store, self.files = store, files
        self.now = now or (lambda: int(time.time() * 1000))

    async def admin(self, auth):
        auth = record(auth)
        uid = auth.get("uid")
        require(uid, "Log in again.", "unauthenticated")
        profile = record(await self.store.read(f"users/{uid}"))
        roles = profile.get("roles")
        require(isinstance(roles, list) and "admin" in roles and profile.get("paused") is not True,
                "This login cannot open this page.", "permission-denied")
        # A password alone is not enough once a phone is linked to the login.
        sign_in = record(record(auth.get("token")).get("firebase"))
        require(sign_in.get("sign_in_provider") != "password" or not record(sign_in.get("identities")).get("phone"),
                "Enter the phone code to finish logging in.", "permission-denied")
        name = next((text(profile.get(key)) for key in ("displayName", "name", "fullName") if text(profile.get(key))), "Admin")
        return {"uid": uid, "name": name, "email": text(record(auth.get("token")).get("email"))}

    async def load(self):
        snapshot = Snapshot(await self.store.everything(), self.now())
        money = money_rows(snapshot)
        problems = find_problems(snapshot, money)
        return snapshot, money, problems, broker_rows(snapshot, money, problems)

    async def overview(self, auth, data):
        admin = await self.admin(auth)
        policy = record(await self.store.read(POLICY))
        snapshot, money, problems, brokers = await self.load()
        for row in brokers:
            row.update(effective(policy, snapshot.control(row["uid"])))
        operator = record(await self.store.read(f"tk2FinanceOperators/{admin['uid']}"))
        return {"mode": "test", "nowMs": snapshot.now, "truncated": snapshot.truncated,
                "canMoveMoney": operator.get("enabled") is True and operator.get("mode") == "test",
                "commissionDefaults": policy.get("defaultRates"), "commissionRevision": policy.get("revision", 0),
                "totals": totals(money), "brokers": brokers, "money": money,
                "requests": request_rows(snapshot), "problems": problems}

    async def broker(self, auth, data):
        await self.admin(auth)
        uid = document_id(record(data).get("uid"))
        snapshot, money, problems, brokers = await self.load()
        row = next((item for item in brokers if item["uid"] == uid), None)
        require(row, "This broker is no longer here.", "not-found")
        profile = snapshot.profiles.get(uid, {})
        documents, own = papers(uid, profile), [item for item in money if item["brokerUid"] == uid]
        audits = await self.store.broker_audits(uid)
        return {"broker": row, "money": own,
                "requests": [item for item in request_rows(snapshot) if item["brokerUid"] == uid],
                "problems": [item for item in problems if item["brokerUid"] == uid],
                "homes": home_rows(snapshot, uid), "banks": bank_rows(profile),
                "papers": [{key: value for key, value in item.items() if key != "path"} for item in documents],
                "history": history_rows(snapshot, uid, own, documents, audits)}

    def audit(self, tx, admin, action, target, uid, detail=""):
        tx.set(f"adminAuditLogs/{digest([target, action, admin['uid'], self.now(), detail])}", {
            "action": action, "targetPath": target, "adminUid": admin["uid"], "adminEmail": admin["email"],
            "adminName": admin["name"], "brokerUid": uid, "metadata": {"text": detail},
            "atMs": self.now(), "createdAt": self.store.timestamp()})

    async def save_commission(self, auth, data):
        admin = await self.admin(auth)
        data = record(data)
        bulk = data.get("scope") == "all"
        require(data.get("scope") in ("all", "broker") and set(data) == (
            {"scope", "rates", "revision", "confirmAll"} if bulk else {"scope", "rates", "revision", "uid"}
        ), "Select one broker or all brokers.")
        if bulk:
            require(data.get("confirmAll") is True, "Confirm replacing all individual rates.")
        rate, expected = data["rates"], data["revision"]
        require(rate is None or valid_rates(rate), "Use a percentage from 0 to 100.")
        require(type(expected) is int and expected >= 0, "Refresh the commission page.")
        uid = "" if bulk else document_id(data.get("uid"))
        target = POLICY if bulk else broker_path(uid)

        async def save(tx):
            actor = record(await tx.get("users/" + admin["uid"]))
            require(isinstance(actor.get("roles"), list) and "admin" in actor["roles"]
                    and actor.get("paused") is not True, "Admin access changed.", "permission-denied")
            policy = record(await tx.get(POLICY))
            require(policy.get("revision", 0) == expected,
                    "Rates changed. Review the latest rates before saving.", "failed-precondition")
            now = self.now()
            revision = expected + 1
            changes = {**policy, "revision": revision, "updatedAtMs": now, "updatedBy": admin["uid"]}
            if bulk:
                # Advancing the epoch invalidates every override atomically, including
                # brokers outside the bounded portal list. No fan-out writes.
                before = policy.get("defaultRates")
                changes.update({"epoch": revision, "defaultRates": rate})
            else:
                control = record(await tx.get(target))
                profile = record(await tx.get("tk2Brokers/" + uid))
                require(profile or await self.store.broker_exists(uid), "Broker not found.", "not-found")
                before = effective(policy, control)["commissionRates"]
                tx.set(target, {**control, "commissionEpoch": policy.get("epoch", 0),
                                "commissionRates": rate, "updatedAtMs": now, "updatedBy": admin["uid"]})
            tx.set(POLICY, changes)
            def label(value):
                return "inherit" if value is None else ", ".join(f"{k} {value[k] / 100:.2f}%" for k in SOURCES)
            self.audit(tx, admin, "broker.commissionAll" if bulk else "broker.commission",
                       target, uid, f"Revision {revision}: {label(before)} to {label(rate)}")
            return {"saved": True, "revision": revision}

        return await self.store.transaction(save)

    async def save_broker(self, auth, data):
        admin = await self.admin(auth)
        data = record(data)
        uid, changes = document_id(data.get("uid")), record(data.get("changes"))
        known = {"kind", "note", "reason", "bankChecked", "bankMark", *SWITCHES}
        require(changes and set(changes) <= known, "Nothing to save.")
        fields, entries = {}, []
        if "kind" in changes:
            require(changes["kind"] in KINDS, "Choose Our staff or Outside.")
            fields["kind"] = changes["kind"]
            entries.append(("broker.kind", KINDS[changes["kind"]]))
        if "note" in changes:
            fields["note"] = words(changes["note"], 0, 1000, "Keep the note under 1000 letters.")
            entries.append(("broker.note", ""))
        for name, (on, off) in SWITCHES.items():
            if name in changes:
                require(isinstance(changes[name], bool), "Choose on or off.")
                reason = words(changes.get("reason"), 3, 300, "Write a short reason.") if changes[name] else ""
                fields.update({name: changes[name], f"{name}Reason": reason, f"{name}AtMs": self.now() if changes[name] else 0})
                entries.append((on if changes[name] else off, reason))
        if "bankChecked" in changes:
            require(changes["bankChecked"] is True and isinstance(changes.get("bankMark"), str), "Open the bank details again.")
        require(entries or "bankChecked" in changes, "Nothing to save.")
        target = broker_path(uid)

        async def save(tx):
            saved = record(await tx.get(target))
            profile = record(await tx.get(f"tk2Brokers/{uid}"))
            if "bankChecked" in changes:
                bank = bank_state({**profile, "id": uid}, {})
                require(bank["mark"] and bank["mark"] == changes["bankMark"],
                        "The bank details changed just now. Look at them again.", "failed-precondition")
                fields["bankMark"] = bank["mark"]
                entries.append(("broker.bankChecked", bank["summary"]))
            if not saved and not profile:
                require(await self.store.broker_exists(uid), "This broker is no longer here.", "not-found")
            tx.set(target, {**saved, **fields, "updatedAtMs": self.now(), "updatedBy": admin["uid"]})
            for action, detail in dict(entries).items():
                self.audit(tx, admin, action, target, uid, detail)

        await self.store.transaction(save)
        return {"saved": True}

    async def sort_problem(self, auth, data):
        admin = await self.admin(auth)
        data = record(data)
        note = words(data.get("note"), 3, 500, "Write a short note.")
        require(isinstance(data.get("sorted"), bool), "Choose what to save.")
        _, _, problems, _ = await self.load()
        problem = next((row for row in problems if row["id"] == data.get("id")), None)
        require(problem, "This problem is already gone.", "not-found")
        require(problem["mark"] == data.get("mark"), "Something changed. Look at this problem again.", "failed-precondition")
        require(problem["canSort"] or not data["sorted"],
                "This closes by itself when the money is correct.", "failed-precondition")
        target = f"tk2AdminProblems/{problem['id']}"

        async def save(tx):
            tx.set(target, {"kind": problem["kind"], "note": note, "sorted": data["sorted"], "mark": problem["mark"],
                            "byUid": admin["uid"], "byName": admin["name"], "atMs": self.now()})
            self.audit(tx, admin, "broker.problemSorted" if data["sorted"] else "broker.problemNote", target,
                       problem["brokerUid"], f"{problem['title']}. {note}")

        await self.store.transaction(save)
        return {"saved": True}

    async def file(self, auth, data):
        admin = await self.admin(auth)
        data = record(data)
        uid = document_id(data.get("uid"))
        documents = papers(uid, record(await self.store.read(f"tk2Brokers/{uid}")))
        document = next((row for row in documents if row["id"] == data.get("documentId")), None)
        require(document and document["canOpen"], "This paper is not here any more.", "not-found")
        saved = await self.files.info(document["path"])
        require(saved, "This paper is not here any more.", "not-found")
        require(saved["type"] in FILE_TYPES, "This kind of file cannot be opened here.", "failed-precondition")
        require(saved["size"] <= MAX_FILE_BYTES, "This file is too big to open here.", "failed-precondition")

        # Logged before it is shown: identity papers never open without a trace.
        async def log(tx):
            self.audit(tx, admin, "broker.fileOpened", broker_path(uid), uid, document["title"])

        await self.store.transaction(log)
        content = await self.files.content(document["path"])
        return {"name": document["title"], "contentType": saved["type"], "base64": base64.b64encode(content).decode()}
