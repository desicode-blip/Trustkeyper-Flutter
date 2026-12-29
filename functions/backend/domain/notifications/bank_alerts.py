"""One private outbox record per channel per confirmed payout destination."""
import time
import uuid

from backend.domain.admin.holds import money_paused

COLLECTION = "tkLiveBankNotices"
MINUTE = 60_000
NEVER = 10**15


def queue_verified(tx, uid, now):
    # Only called in the transaction that installs a NEW verified beneficiary.
    # A transaction retry cannot publish its discarded writes.
    event = uuid.uuid4().hex
    for channel in ("email", "sms", "push"):
        tx.set(f"{COLLECTION}/{event}_{channel}", {
            "uid": uid, "event": event, "channel": channel, "dueMs": now,
            "createdMs": now, "state": "queued", "attempts": 0,
        })
    return {"bankNotice": event, "bankNoticeMs": now}


class BankAlerts:
    def __init__(self, store, contacts, deliver, now=None, *, channels=("email", "sms"), push=None):
        self.push = push
        self.channels = frozenset(channels)
        self.store = store
        self.contacts = contacts
        self.deliver = deliver
        self.now = now or (lambda: int(time.time() * 1000))

    async def _claim(self, path):
        from backend.domain.payments.live_onboarding import approved
        from backend.domain.payments.live_visits import destination
        from backend.domain.payments.finance.model import FinanceError, record

        now = self.now()
        lease = uuid.uuid4().hex

        async def claim(tx):
            row = record(await tx.get(path))
            if row.get("dueMs", NEVER) > now:
                return None
            if row["channel"] not in self.channels:
                tx.set(path, {"state": "disabled", "dueMs": NEVER})
                return None
            uid = row["uid"]
            bank = record(await tx.get("tkLiveBeneficiaries/" + uid))
            profile = record(await tx.get("users/" + uid))
            try:
                account = destination(bank, uid)["accountId"]
                owner = record(await tx.get("tkLiveRouteOwners/" + account))
                active = (owner.get("uid") == uid and owner.get("mode") == "live"
                          and bank.get("bankNotice") == row["event"] and approved(profile)
                          and not await money_paused(tx, uid))
            except FinanceError:
                active = False
            if not active or now - row["createdMs"] >= 12 * 60 * MINUTE or row["attempts"] >= 6:
                tx.set(path, {"state": "expired" if active else "superseded", "dueMs": NEVER})
                return None
            fields = {"lease": lease, "attempts": row["attempts"] + 1,
                      "state": "claimed", "dueMs": now + 3 * MINUTE}
            tx.update(path, fields)
            return {**row, **fields, "profile": profile}
        return await self.store.transaction(claim)

    async def _reserve_send(self, path, row):
        # Directory lookup may take time. Recheck the event and contacts before
        # handing off, including edits or suspensions made during that lookup.
        async def reserve(tx):
            current = await tx.get(path)
            if not current or current.get("lease") != row["lease"]:
                return False
            uid = row["uid"]
            bank = await tx.get("tkLiveBeneficiaries/" + uid)
            profile = await tx.get("users/" + uid)
            if (not isinstance(bank, dict) or bank.get("bankNotice") != row["event"]
                    or bank.get("approved") is not True or bank.get("verificationSuspended")
                    or not isinstance(profile, dict) or profile.get("paused")
                    or profile.get("approvalStatus") != "approved"
                    or any(profile.get(k) != row["profile"].get(k) for k in ("phone", "email", "roles"))
                    or await money_paused(tx, uid)):
                tx.set(path, {"state": "superseded", "dueMs": NEVER})
                return False
            if row["channel"] == "sms":
                # Never retry a possibly accepted SMS after a crash or timeout.
                tx.update(path, {"state": "uncertain", "dueMs": NEVER})
            return True
        return await self.store.transaction(reserve)

    async def _save(self, path, row, state, delay=None):
        async def finish(tx):
            current = await tx.get(path)
            if not current or current.get("lease") != row["lease"]:
                return False
            if delay is None:
                # Drop user references on completion. Never store provider payloads.
                tx.set(path, {"state": state, "dueMs": NEVER, "attempts": row["attempts"]})
            else:
                tx.update(path, {"state": state, "dueMs": self.now() + delay})
            return True
        return await self.store.transaction(finish)

    async def _notify_devices(self, path, row, delay):
        # Device IDs are private token hashes. Keep only failed targets for
        # retry so a second phone cannot cause a successful one to be resent.
        uid = row["uid"]
        devices = row.get("retryDevices")
        if devices is None:
            devices = await self.store.devices(uid)
        if not devices:
            # A fast verification can race first-time token registration.
            if row["attempts"] < 3:
                await self._save(path, row, "awaiting_device", delay)
            else:
                await self._save(path, row, "no_device")
            return
        failed = []
        accepted = row.get("acceptedDevices", 0)
        for device in devices:
            if not await self._reserve_send(path, row):
                return
            outcome = await self.push(device, uid, row["event"])
            if outcome == "retry":
                failed.append(device)
            elif outcome == "accepted":
                accepted += 1
        if not failed:
            await self._save(path, row, "accepted" if accepted else "no_device")
            return

        async def retry(tx):
            current = await tx.get(path)
            if current and current.get("lease") == row["lease"]:
                tx.update(path, {"state": "retry", "dueMs": self.now() + delay,
                                 "retryDevices": failed, "acceptedDevices": accepted})
        await self.store.transaction(retry)

    async def process(self, key):
        path = f"{COLLECTION}/{key}"
        row = await self._claim(path)
        if not row:
            return
        channel = row["channel"]
        delay = 2 ** row["attempts"] * MINUTE
        if channel == "push":
            await self._notify_devices(path, row, delay)
            return
        try:
            address = await self.contacts(row["uid"], row["profile"], channel)
        except Exception:
            await self._save(path, row, "directory_unavailable", delay)
            return
        if not address:
            await self._save(path, row, "no_verified_contact")
            return
        if not await self._reserve_send(path, row):
            return
        try:
            state = await self.deliver(channel, address, row["event"])
        except Exception:
            state = "uncertain" if channel == "sms" else "retry"
        await self._save(path, row, state, delay if state in ("retry", "unconfigured") else None)

    async def run(self):
        # Keep bounded headroom in the existing single scheduled worker.
        started = time.monotonic()
        for key in await self.store.due_ids(COLLECTION, self.now()):
            if time.monotonic() - started > 30:
                break
            await self.process(key)
