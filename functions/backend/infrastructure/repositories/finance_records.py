"""Finance persistence queries; business rules stay in the domain."""

from backend.infrastructure.repositories.records import RecordRepository, documents


class FinanceRepository(RecordRepository):
    def __init__(self, database=None):
        super().__init__(database, order_field="createdAtMs")

    async def due_visit_refunds(self, now, limit):
        query = (self.database.collection("tk2Visits").where("refundCheckAtMs", "<=", now)
                 .orderBy("refundCheckAtMs").limit(limit))
        return [doc.id for doc in (await query.get()).docs]

    async def due(self, now, limit):
        query = self.database.collection("tk2FinanceQueue").where("dueAtMs", "<=", now).orderBy("dueAtMs").limit(limit)
        return documents(await query.get())
