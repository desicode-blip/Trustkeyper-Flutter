"""Account actions for the office: edit, approve, reject, pause and delete.

Nobody can use these on an admin account, their own included. Deleting follows
the same rules as a broker deleting the account in the app: booked visits and
unpaid money block it, and payment and agreement records stay.
"""

import re

from backend.domain.accounts.account_closure import AccountClosureError
from backend.domain.accounts.account_deletion import DEALING, AccountDeletion, safe
from backend.domain.admin.deals import parts, stage
from backend.domain.admin.holds import broker_path
from backend.domain.admin.portal import AdminError, AdminPortal, require, words
from backend.domain.admin.rows import last_ten, record, text
from backend.shared.compat import DomainError

ACCOUNT_PAUSED = "Account paused"
NOT_SAVED = "The login could not be changed just now. Try again."
CLOSED = ("closing", "closed", "restoring")


def phone_number(value):
    digits = re.sub(r"\D", "", text(value))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    require(len(digits) == 10 and digits[0] in "6789", "Enter a 10 digit Indian mobile number.")
    return "+91" + digits


def email_address(value):
    value = text(value).lower()
    require(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", value) is not None and len(value) <= 200, "Enter a correct email.")
    return value


class WithoutPause:
    """Lets the older checks read an account that the office has paused."""

    def __init__(self, tx, uid):
        self.tx, self.path = tx, "users/" + uid

    def __getattr__(self, name):
        return getattr(self.tx, name)

    async def get(self, path):
        row = await self.tx.get(path)
        if path != self.path:
            return row
        row = record(row)
        roles = [role for role in row.get("roles") or [] if role in ("broker", "owner", "tenant")]
        return {**row, "paused": False, "roles": roles or ["tenant"]}


class OfficeDeletion(AccountDeletion):
    """The app's own deletion, started by the office for somebody else."""

    async def _checks(self, tx):
        uid = self.auth["uid"]
        result = await super()._checks(WithoutPause(tx, uid))
        if result["status"] == "closing":
            return result
        # A finished move-in must not block for ever. Stages come from the
        # confirmed records, and an owner's open move-ins count as well.
        rows = {key: row for field in ("brokerUid", "tenantUid", "verifiedOwnerUid") for key, row in await tx.rows("tk2Deals", field, uid)}
        going = any(not parts(row)[0].get("ended") and stage(row, self.now())[0] < 9 for row in rows.values())
        result["blockers"] = [line for line in result["blockers"] if line != DEALING] + ([DEALING] if going else [])
        result["canClose"] = not result["blockers"]
        return result

    async def start(self, operation, reason, started):
        """Locks the account after one last check. Safe to repeat."""
        uid = self.auth["uid"]

        async def claim(tx):
            checks = await self._checks(tx)
            require(checks["canClose"], "\n".join(checks["blockers"]), "failed-precondition")
            profile = record(await tx.get("users/" + uid))
            require("admin" not in (profile.get("roles") or []), "An admin account cannot be deleted here.", "failed-precondition")
            if record(profile.get("accountClosure")).get("status") == "closing":
                return
            now = self.now()
            closure = {"status": "closing", "permanent": True, "operation": operation, "requestedAtMs": now, "reason": "", "byOffice": True}
            tx.set("users/" + uid, {**profile, "roles": profile.get("roles") or [], "paused": True, "accountClosure": closure, "updatedAtMs": now})
            tx.set("accountClosures/" + uid, {"uid": uid, "displayName": profile.get("displayName") or "", **closure})
            started(tx, reason)

        await self.store.transaction(claim)
        return await self._delete(uid)


class AccountDesk(AdminPortal):
    """`accounts` reads what a deletion needs; `identity` is the login service."""

    def __init__(self, store, files=None, *, accounts=None, identity=None, account_files=None, now=None, mode="test"):
        super().__init__(store, files, now=now)
        self.accounts, self.identity, self.account_files, self.mode = accounts, identity, account_files, mode

    async def target(self, auth, data):
        admin = await self.admin(auth)
        uid = record(data).get("uid")
        require(safe(uid), "Unknown account.")
        require(uid != admin["uid"], "You cannot change your own login here.", "failed-precondition")
        return admin, uid

    def guard(self, user):
        require("admin" not in (record(user).get("roles") or []), "An admin account cannot be changed here.", "failed-precondition")
        require(record(record(user).get("accountClosure")).get("status") not in CLOSED,
                "This person already closed the account.", "failed-precondition")

    async def login(self, action, *values):
        try:
            return await self.identity[action](*values)
        except DomainError as error:
            if error.code == "auth/user-not-found":
                return None  # Known only from records, there is no login to change.
            if error.code in ("auth/phone-number-already-exists", "auth/email-already-exists"):
                raise AdminError("already-exists", "Another account already uses this phone or email.") from error
            raise AdminError("unavailable", NOT_SAVED) from error
        except Exception as error:
            raise AdminError("unavailable", NOT_SAVED) from error

    async def save_account(self, auth, data):
        admin, uid = await self.target(auth, data)
        action = record(data).get("action")
        handler = {"edit": self.edit, "approve": self.approve, "reject": self.reject, "pause": self.pause, "resume": self.resume}.get(action)
        require(handler, "Nothing to save.")
        await handler(admin, uid, record(data))
        return {"saved": True}

    async def known(self, tx, uid):
        user, profile, control = [record(await tx.get(path)) for path in (f"users/{uid}", f"tk2Brokers/{uid}", broker_path(uid))]
        self.guard(user)
        return user, profile, control

    async def approve(self, admin, uid, data):
        await self.decide(admin, uid, {"approvalStatus": "approved", "approvedAt": self.store.timestamp(), "rejectionReason": ""}, "account.approved", "")

    async def reject(self, admin, uid, data):
        reason = words(data.get("reason"), 3, 300, "Write a short reason.")
        await self.decide(admin, uid, {"approvalStatus": "rejected", "rejectedAt": self.store.timestamp(), "rejectionReason": reason}, "account.rejected", reason)

    async def decide(self, admin, uid, fields, action, detail):
        async def save(tx):
            user, _, _ = await self.known(tx, uid)
            require("broker" in (user.get("roles") or []), "Only an agent account needs approval.", "failed-precondition")
            tx.update(f"users/{uid}", {**fields, "updatedAtMs": self.now()})
            self.audit(tx, admin, action, f"users/{uid}", uid, detail)
        await self.store.transaction(save)

    async def pause(self, admin, uid, data):
        reason = words(data.get("reason"), 3, 300, "Write a short reason.")

        async def check(tx):
            await self.known(tx, uid)
        await self.store.transaction(check)
        # The login first: if it cannot be closed, nothing is marked as paused.
        await self.login("disable", uid)
        await self.login("revoke", uid)

        async def save(tx):
            user, _, control = await self.known(tx, uid)
            if user:
                tx.update(f"users/{uid}", {"paused": True, "updatedAtMs": self.now()})
            fields = {"accountPaused": True, "accountPausedReason": reason, "accountPausedAtMs": self.now()}
            if control.get("bookingsStopped") is not True:
                fields.update({"bookingsStopped": True, "bookingsStoppedReason": ACCOUNT_PAUSED, "bookingsStoppedAtMs": self.now()})
            tx.set(broker_path(uid), {**control, **fields, "updatedAtMs": self.now(), "updatedBy": admin["uid"]})
            self.audit(tx, admin, "account.paused", f"users/{uid}", uid, reason)
        await self.store.transaction(save)

    async def resume(self, admin, uid, data):
        async def check(tx):
            await self.known(tx, uid)
        await self.store.transaction(check)
        await self.login("enable", uid)

        async def save(tx):
            user, _, control = await self.known(tx, uid)
            if user:
                tx.update(f"users/{uid}", {"paused": False, "updatedAtMs": self.now()})
            fields = {"accountPaused": False, "accountPausedReason": "", "accountPausedAtMs": 0}
            if control.get("bookingsStoppedReason") == ACCOUNT_PAUSED:
                fields.update({"bookingsStopped": False, "bookingsStoppedReason": "", "bookingsStoppedAtMs": 0})
            tx.set(broker_path(uid), {**control, **fields, "updatedAtMs": self.now(), "updatedBy": admin["uid"]})
            self.audit(tx, admin, "account.resumed", f"users/{uid}", uid)
        await self.store.transaction(save)

    async def edit(self, admin, uid, data):
        changes = record(data.get("changes"))
        require(changes and set(changes) <= {"name", "phone", "email", "city"}, "Nothing to save.")
        fields = {}
        if "name" in changes:
            fields["name"] = words(changes["name"], 2, 80, "Write the full name.")
        if "city" in changes:
            fields["city"] = words(changes["city"], 0, 60, "Keep the city short.")
        if "phone" in changes:
            fields["phone"] = phone_number(changes["phone"])
            bank = self.mode == "live" and (await self.store.read(f"tkLiveOnboarding/{uid}") or await self.store.read(f"tkLiveBeneficiaries/{uid}"))
            require(not bank, "Razorpay checked the bank with the old number, so the number cannot change here.", "failed-precondition")
        if "email" in changes:
            fields["email"] = email_address(changes["email"])
        self.guard(await self.store.read(f"users/{uid}"))

        # The login first: it refuses a phone or email that somebody else uses.
        login = {key: value for key, value in (("displayName", fields.get("name")), ("phoneNumber", fields.get("phone")),
                                               ("email", fields.get("email"))) if value}
        if "email" in fields:
            login["emailVerified"] = False
        if login:
            await self.login("update", uid, login)

        async def save(tx):
            user, profile, _ = await self.known(tx, uid)
            require(user or profile, "This account is no longer here.", "not-found")
            if user:
                own = {saved: fields[key] for key, saved in (("name", "displayName"), ("phone", "phone"), ("email", "email")) if key in fields}
                if "email" in fields and user.get("emailVerifiedAt"):
                    own["emailVerifiedAt"] = None
                tx.update(f"users/{uid}", {**own, "updatedAtMs": self.now()})
            if profile:
                extra = {key: fields[key] for key in ("email", "city") if key in fields}
                tx.update(f"tk2Brokers/{uid}", {**{key: fields[key] for key in ("name", "phone") if key in fields},
                                                **({"account": {**record(profile.get("account")), **extra}} if extra else {})})
            self.audit(tx, admin, "account.edited", f"users/{uid}", uid, ", ".join(sorted(fields)))
        await self.store.transaction(save)
        shown = {saved: fields[key] for key, saved in (("name", "bn"), ("phone", "bp")) if key in fields}
        if shown:
            await self.store.rename_homes(uid, shown)

    # ---------------------------------------------------------------- delete

    def deletion(self, uid):
        # The office already proved who it is; the person's own login age does not matter.
        auth = {"uid": uid, "token": {"auth_time": self.now() // 1000}}
        return OfficeDeletion(auth, self.accounts, self.identity, self.account_files, now=self.now)

    async def delete_account(self, auth, data):
        """Without `confirm` it only says what stands in the way."""
        admin, uid = await self.target(auth, data)
        user = record(await self.store.read(f"users/{uid}"))
        closure = record(user.get("accountClosure"))
        require("admin" not in (user.get("roles") or []), "An admin account cannot be deleted here.", "failed-precondition")
        require(closure.get("permanent") is True or closure.get("status") not in CLOSED,
                "This person closed the account and can still restore it. Use Old app tools.", "failed-precondition")
        deletion = self.deletion(uid)
        try:
            if record(data).get("confirm") != "DELETE":
                checks = await self.accounts.transaction(deletion._checks)
                return {"canDelete": checks["canClose"], "blockers": list(checks["blockers"])}
            reason = words(data.get("reason"), 3, 300, "Write a short reason.")

            def started(tx, detail):
                self.audit(tx, admin, "account.deleteStarted", f"users/{uid}", uid, detail)
            checks = await self.accounts.transaction(deletion._checks)
            require(checks["canClose"] or closure.get("status") == "closing", "\n".join(checks["blockers"]), "failed-precondition")
            # Proves that this server may change logins before anything is erased.
            await self.login("disable", uid)
            await deletion.start(f"office_{uid}_{self.now()}"[:200], reason, started)
        except AccountClosureError as error:
            message = "The account is locked but not fully deleted yet. Press delete again to finish." if error.code == "unavailable" else str(error)
            raise AdminError(error.code, message) from error

        async def log(tx):
            self.audit(tx, admin, "account.deleted", f"users/{uid}", uid)
        await self.store.transaction(log)
        return {"deleted": True}

    # --------------------------------------------- a tenant without an account

    async def save_tenant(self, auth, data):
        """A tenant in a broker's own list. The broker's phone picks up the change."""
        admin = await self.admin(auth)
        data = record(data)
        uid, id, changes = data.get("brokerUid"), data.get("recordId"), record(data.get("changes"))
        require(safe(uid) and safe(id), "Unknown tenant.")
        remove = data.get("remove") is True
        require(remove or changes and set(changes) <= {"name", "phone", "email"}, "Nothing to save.")
        fields = {}
        if not remove:
            if "name" in changes:
                fields["name"] = words(changes["name"], 2, 80, "Write the full name.")
            if "phone" in changes:
                fields["phone"] = phone_number(changes["phone"])
            if "email" in changes:
                fields["email"] = email_address(changes["email"]) if text(changes["email"]) else ""
        path = f"tk2Brokers/{uid}/tenants/{id}"

        async def save(tx):
            saved = record(await tx.get(path))
            require(saved.get("deleted") is False and isinstance(saved.get("data"), dict), "This tenant is no longer here.", "not-found")
            if "phone" in fields and not text(saved["data"].get("phone")).startswith("+"):
                fields["phone"] = last_ten(fields["phone"])  # Same spelling as before.
            if remove:
                tx.set(path, {"deleted": True, "updatedAt": self.store.timestamp()})
            else:
                tx.set(path, {"deleted": False, "data": {**saved["data"], **fields, "updatedAt": self.now()}, "updatedAt": self.store.timestamp()})
            self.audit(tx, admin, "tenant.removed" if remove else "tenant.edited", path, uid,
                       "" if remove else ", ".join(sorted(fields)))
        await self.store.transaction(save)
        return {"saved": True}
