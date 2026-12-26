"""Server-only Firestore queries for Live visits."""
from backend.infrastructure.repositories.records import RecordRepository


class LiveVisitRecords(RecordRepository):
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
