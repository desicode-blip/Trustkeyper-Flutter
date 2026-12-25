"""Server-only Firestore queries for Live visits."""
from backend.infrastructure.repositories.records import RecordRepository


class LiveVisitRecords(RecordRepository):
    async def due(self, now):
        queue = self.database.collection("tkLiveVisitQueue")
        jobs = await queue.where("dueAtMs", "<=", now).orderBy("dueAtMs").limit(8).get()
        return [doc.id for doc in jobs.docs]

    async def listings(self, uid):
        rows = await self.database.collection("tk2Listings").where("brokerUid", "==", uid).limit(100).get()
        return [(doc.id, doc.data()) for doc in rows.docs]

    async def history(self, uid, broker):
        key = "brokerUid" if broker else "customerUid"
        rows = await self.database.collection("tk2Visits").where(key, "==", uid).limit(50).get()
        return [(doc.id, doc.data()) for doc in rows.docs]
