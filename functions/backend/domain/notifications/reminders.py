"""Private device subscriptions and bounded, retryable staging reminders."""
import hashlib
import re
import time
import uuid

from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.payments import visit_policy
from backend.shared.compat import DomainError

MINUTE = 60_000
DAY = 1440 * MINUTE
NEVER = 10**15
DEVICES = "tk2ReminderDevices"
ALERTS = "tk2VisitAlerts"
MESSAGES = {
    "bank_verified": "Your payout bank is verified. Open TrustKeyper to view Payments.",
    "booking": "A new visit was booked. Open Plan to review it.",
    "visit": "An upcoming visit starts within an hour. Check Plan.",
    "cancelled": "A visit was cancelled. Check your updated Plan.",
    "tenant_cancel": "Tenant cancelled or missed a visit. Your share is 50% after the 10% refund is confirmed.",
    "waiver_due": "Full tenant refund requested. One free visit added. Check Plan for your remaining balance.",
    "waiver_used": "Free visit completed. You earned ₹0. The standard share is 95% again.",
    "more_waivers": "Free visit completed. Another free visit is still due. Check Visits.",
    "earned": "Visit code confirmed. Your share is 95% of the visit fee. Check Payments.",
    "absence": "A tenant reported a missed visit. The booking is under review.",
    "review_closed": "The missed visit report was dismissed. Check Visits.",
    "owner_house": "An owner sent their house details. Open TrustKeyper to check and share it.",
    "plan": "You have a reminder. Open TrustKeyper to review your work.",
}


class ReminderError(DomainError):
    pass


def record(value):
    return value if isinstance(value, dict) else {}


def queue_visit(tx, visit_id, visit, now):
    """Persist alerts atomically with a real booking or a customer cancellation."""
    if visit.get("allocationPolicy") == visit_policy.POLICY and visit["status"] != "booked":
        if visit["status"] == "cancelled" and visit.get("penaltyVisitOwed"):
            kind = "waiver_due"
        elif visit["status"] in visit_policy.TENANT_CANCEL:
            kind = "tenant_cancel"
        elif visit["status"] == "done":
            kind = ("more_waivers" if visit.get("remainingPenaltyVisits") else "waiver_used") if visit.get("penaltyVisit") else "earned"
        else:
            return
        due = {kind: now}
    elif visit["status"] == "booked" and visit.get("brokerAbsence") in ("reported", "rejected"):
        due = {"absence" if visit["brokerAbsence"] == "reported" else "review_closed": now}
    elif visit["status"] == "booked":
        due = {"booking": now}
        if visit["at"] - now > 61 * MINUTE:
            due["visit"] = visit["at"] - 60 * MINUTE
    elif visit["status"] in ("customerCancelled", "customerCancelledLate"):
        due = {"cancelled": now}
    else:
        return
    for kind, when in due.items():
        tx.set(f"{ALERTS}/{visit_id}_{kind}", {
            "kind": kind, "visitId": visit_id, "dueMs": when, "scheduledMs": when,
        })


class ReminderService:
    def __init__(self, store, send=None, now=None):
        self.store = store
        self.send = send
        self.now = now or (lambda: int(time.time() * 1000))

    async def register(self, auth, data):
        if not record(auth) or not verifiedPhone(auth):
            raise ReminderError("unauthenticated", "Verify your phone first.")
        uid = auth["uid"]
        token = record(data).get("token")
        if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_:.=-]{20,4096}", token):
            raise ReminderError("invalid-argument", "Invalid notification registration.")
        device = hashlib.sha256(token.encode()).hexdigest()
        path = f"{DEVICES}/{device}"
        now = self.now()
        remove = data.get("remove") is True
        bank_only = data.get("bankOnly") is True
        if data.get("expectedUid", uid) != uid:
            raise ReminderError("permission-denied", "The signed-in account changed.")
        slots = data.get("slots", [])
        if (not isinstance(slots, list) or len(slots) > 128 or
                any(type(t) is not int or t % MINUTE or not now - DAY < t <= now + 32 * DAY for t in slots)):
            raise ReminderError("invalid-argument", "Invalid reminder schedule.")
        slots = sorted(set(t for t in slots if t > now))

        async def save(tx):
            old = record(await tx.get(path))
            if remove:
                if old.get("uid") == uid:
                    tx.set(path, {"dueMs": NEVER})
                return
            if old.get("uid") != uid:
                old = {}
            if now - old.get("window", 0) < MINUTE and old.get("updates", 0) >= 20:
                raise ReminderError("resource-exhausted", "Retry reminders in one minute.")
            fresh = now - old.get("window", 0) >= MINUTE
            # A locked broker has no workspace schedule yet. A replacement
            # must preserve existing reminders and the device's payment mute.
            if bank_only:
                bank_alerts = old.get("bankAlerts", True) is True
                schedule = old.get("slots", [])
                visits = old.get("visits") is True
            else:
                bank_alerts = data.get("bankAlerts", old.get("bankAlerts")) is True
                schedule = slots
                visits = data.get("visits") is True
            tx.set(path, {
                "uid": uid, "token": token, "expiresMs": now + 32 * DAY,
                "visits": visits, "slots": schedule, "bankAlerts": bank_alerts,
                "dueMs": schedule[0] if schedule else now + 32 * DAY,
                "window": now if fresh else old["window"],
                "updates": 1 if fresh else old["updates"] + 1,
            })

            return bank_alerts

        enabled = await self.store.transaction(save)
        if bank_only and not remove:
            return {"registered": True, "bankAlerts": enabled}
        return {"registered": not remove}

    async def _claim(self, path, now):
        lease = uuid.uuid4().hex

        async def take(tx):
            row = record(await tx.get(path))
            if row.get("dueMs", NEVER) > now:
                return None
            tx.update(path, {"lease": lease, "dueMs": now + 3 * MINUTE})
            return {**row, "lease": lease}

        return await self.store.transaction(take)

    async def _finish(self, path, lease, fields):
        async def save(tx):
            current = record(await tx.get(path))
            if current.get("lease") == lease:
                tx.set(path, fields)
        await self.store.transaction(save)

    async def _send(self, device, uid, kind, tag):
        path = f"{DEVICES}/{device}"
        row = record(await self.store.read(path))
        if (row.get("uid") != uid or row.get("expiresMs", 0) <= self.now()
                or not row.get("token") or (kind not in ("plan", "owner_house") and not row.get("visits"))):
            return True
        try:
            return await self._deliver(path, row, uid, kind, tag)
        except Exception:
            # No provider payloads or device identifiers in logs or errors.
            return False

    async def send_bank_alert(self, device, uid, event):
        """Only the private worker can choose this category and its recipient."""
        path = f"{DEVICES}/{device}"
        row = record(await self.store.read(path))
        if (row.get("uid") != uid or row.get("expiresMs", 0) <= self.now()
                or not row.get("token") or row.get("bankAlerts") is not True):
            return "skipped"
        try:
            sent = await self._deliver(path, row, uid, "bank_verified", "bank-" + event)
        except Exception:
            return "retry"
        if sent is None:
            return "skipped"
        return "accepted" if sent else "retry"

    async def _deliver(self, path, row, uid, kind, tag):
        response = await self.send({
            "tokens": [row["token"]],
            "notification": {"title": "TrustKeyper", "body": MESSAGES[kind]},
            "data": {"kind": "tk2_reminder", "screen": "plan" if kind in ("plan", "booking", "visit") else "notifications", "category": kind},
            "android": {"priority": "high", "notification": {"tag": tag}},
        })
        result = response["responses"][0]
        if result["success"]:
            return True
        if record(result.get("error")).get("code") in (
            "messaging/registration-token-not-registered", "messaging/invalid-registration-token"
        ):
            await self.register_expired(path, uid)
            return None if kind == "bank_verified" else True
        return False

    async def register_expired(self, path, uid):
        async def expire(tx):
            current = record(await tx.get(path))
            if current.get("uid") == uid:
                tx.set(path, {"dueMs": NEVER})
        await self.store.transaction(expire)

    async def _visit(self, key, row, now):
        if row["kind"] == "owner_house":
            return await self._owner_house(key, row, now)
        visit = record(await self.store.read("tk2Visits/" + row["visitId"]))
        kind = row["kind"]
        status = visit.get("status")
        valid = {
            "cancelled": status in ("customerCancelled", "customerCancelledLate"),
            "tenant_cancel": status in visit_policy.TENANT_CANCEL,
            "waiver_due": status == "cancelled" and visit.get("penaltyVisitOwed"),
            "earned": status == "done" and not visit.get("penaltyVisit"),
            "waiver_used": status == "done" and visit.get("penaltyVisit"),
            "more_waivers": status == "done" and visit.get("penaltyVisit"),
            "absence": status == "booked" and visit.get("brokerAbsence") == "reported",
            "review_closed": status == "booked" and visit.get("brokerAbsence") == "rejected",
        }.get(kind, kind in ("booking", "visit") and status == "booked" and visit.get("at", 0) > now)
        uid = visit.get("brokerUid")
        if not uid or not valid or row["scheduledMs"] < now - 30 * MINUTE:
            return {"dueMs": NEVER}
        return await self._alert(key, row, uid, kind, "visits", now)

    async def queue_owner_house(self, listing_id):
        """An owner sent a house from the agent's link. Safe to run twice."""
        path = f"{ALERTS}/{listing_id}_owner_house"
        now = self.now()

        async def save(tx):
            house = record(await tx.get("tk2Private/" + listing_id))
            if not all(house.get(k) for k in ("brokerUid", "ownerUid", "inviteId")) or await tx.get(path):
                return
            tx.set(path, {"kind": "owner_house", "listingId": listing_id, "dueMs": now, "scheduledMs": now})

        await self.store.transaction(save)

    async def _owner_house(self, key, row, now):
        house = record(await self.store.read("tk2Private/" + row["listingId"]))
        uid = house.get("brokerUid")
        if not uid or row["scheduledMs"] < now - 30 * MINUTE:
            return {"dueMs": NEVER}
        return await self._alert(key, row, uid, "owner_house", "owners", now)

    async def _alert(self, key, row, uid, kind, setting, now):
        profile = record(await self.store.read("tk2Brokers/" + uid))
        muted = record(profile.get("notify")).get("off", [])
        if not profile or not isinstance(muted, list) or setting in muted:
            return {"dueMs": NEVER}
        failed = []
        for device in row.get("retry", []) or await self.store.devices(uid):
            if not await self._send(device, uid, kind, hashlib.sha256(key.encode()).hexdigest()):
                failed.append(device)
        if failed:
            return {**row, "dueMs": now + 3 * MINUTE, "retry": failed}
        return {"dueMs": NEVER}

    async def _plan(self, key, row, now):
        if row["expiresMs"] <= now or not record(await self.store.read("tk2Brokers/" + row["uid"])):
            return {"dueMs": NEVER}
        if any(now - 15 * MINUTE <= t <= now for t in row["slots"]):
            if not await self._send(key, row["uid"], "plan", "tk2-plan"):
                return {**row, "dueMs": now + 3 * MINUTE}
        slots = [t for t in row["slots"] if t > now]
        return {**row, "slots": slots, "dueMs": slots[0] if slots else row["expiresMs"]}

    async def run(self):
        now = self.now()
        for collection, process in ((ALERTS, self._visit), (DEVICES, self._plan)):
            for key in await self.store.due_ids(collection, now):
                path = f"{collection}/{key}"
                row = await self._claim(path, now)
                if row:
                    fields = await process(key, row, now)
                    fields.pop("lease", None)
                    await self._finish(path, row["lease"], fields)
