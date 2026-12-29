"""Server-only Firestore queries for Live visits."""
import asyncio
from weakref import WeakValueDictionary

from google.api_core.exceptions import AlreadyExists

from backend.domain.payments.route_events import INBOX
from backend.infrastructure.firebase.firestore import getFirestore
from backend.infrastructure.repositories.records import RecordRepository


class RouteInbox:
    # The Firebase runtime shares one event loop per instance. Serialize
    # concurrent notifications for one account here to reduce contention.
    # Across instances the create-only precondition remains authoritative.
    _locks = WeakValueDictionary()

    async def create_hint(self, path, data):
        key = (asyncio.get_running_loop(), path)
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            try:
                await getFirestore().doc(path).raw.create(data, timeout=3, retry=None)
                return True
            except AlreadyExists:
                return False


class LiveVisitRecords(RecordRepository):
    async def recent_route_hints(self, since, now):
        # Only signed, still-unclaimed notifications in this POST's short window.
        queue = self.database.collection(INBOX.rstrip("/"))
        rows = await (queue.where("dueAtMs", ">=", since).where("dueAtMs", "<=", now)
                      .orderBy("dueAtMs").limit(4).get())
        return [doc.id for doc in rows.docs]

    async def bank_checks(self, now):
        queue = self.database.collection("tkLiveOnboarding")
        rows = await queue.where("nextBankCheckMs", "<=", now).orderBy("nextBankCheckMs").limit(4).get()
        return [doc.id for doc in rows.docs]

    async def route_hints(self, now):
        queue = self.database.collection(INBOX.rstrip("/"))
        rows = await queue.where("dueAtMs", "<=", now).orderBy("dueAtMs").limit(4).get()
        return [doc.id for doc in rows.docs]

    async def due(self, now):
        queue = self.database.collection("tkLiveVisitQueue")
        jobs = await queue.where("dueAtMs", "<=", now).orderBy("dueAtMs").limit(8).get()
        return [doc.id for doc in jobs.docs]

    async def broker_payments(self, tx, uid):
        # Read within the transaction that freezes the beneficiary. Reservations
        # also read that document, so a new booking cannot race the bank change.
        query = self.database.collection("tk2VisitPayments").where("brokerUid", "==", uid).limit(301)
        return [(doc.id, doc.data()) for doc in (await tx.transaction.get(query)).docs]

    async def open_checkout(self, tx, listing_id, now):
        # Reservation reads the same listing in its transaction. Never close
        # over a pending checkout, or let an expired slot lock a link forever.
        base = self.database.collection("tk2VisitPayments").where("listingId", "==", listing_id)
        for state in ("creating", "ready"):
            query = base.where("state", "==", state)
            for doc in (await tx.transaction.get(query)).docs:
                payment = doc.data()
                if payment.get("mode") == "live" and payment.get("at", 0) > now:
                    return True
        return False

    async def listings(self, uid):
        rows = await self.database.collection("tk2Listings").where("brokerUid", "==", uid).limit(100).get()
        return [(doc.id, doc.data()) for doc in rows.docs]

    async def history(self, uid, broker):
        key = "brokerUid" if broker else "customerUid"
        base = self.database.collection("tk2Visits").where(key, "==", uid)
        # Completed visits must not crowd current bookings out of the first page.
        booked, history = await asyncio.gather(
            base.where("status", "==", "booked").limit(50).get(), base.limit(50).get())
        return list({doc.id: doc.data() for doc in [*booked.docs, *history.docs]}.items())
