"""Reads for the owner's own page. Each query filters on one field, so no index is needed."""

from backend.infrastructure.repositories.records import RecordRepository, documents


class OwnerHomesRepository(RecordRepository):
    async def find(self, collection, field, value):
        return documents(await self.database.collection(collection).where(field, "==", value).limit(100).get())

    async def managed(self, broker):
        return documents(await self.database.collection(f"tk2Brokers/{broker}/managed").limit(500).get())
