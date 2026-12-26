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

    async def listings(self, uid):
        rows = await self.database.collection("tk2Listings").where("brokerUid", "==", uid).limit(100).get()
        return [(doc.id, doc.data()) for doc in rows.docs]

    async def history(self, uid, broker):
        key = "brokerUid" if broker else "customerUid"
        rows = await self.database.collection("tk2Visits").where(key, "==", uid).limit(50).get()
        return [(doc.id, doc.data()) for doc in rows.docs]
