"""Queries for direct rent. Each uses one field, so no composite index is needed."""

from backend.infrastructure.repositories.records import RecordRepository, documents


class DirectRentRepository(RecordRepository):
    async def find(self, collection, field, operator, value, limit=500):
        return documents(await self.database.collection(collection).where(
            field, operator, value).limit(limit).get())

    async def newest(self, collection, field, limit):
        return documents(await self.database.collection(collection).orderBy(field, "desc").limit(limit).get())

    async def sample(self, collection, limit):
        return documents(await self.database.collection(collection).limit(limit).get())
