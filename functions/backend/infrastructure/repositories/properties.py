"""Property and agreement-import queries with their original scopes and limits."""

from backend.infrastructure.repositories.records import (
    RecordRepository,
    TransactionRecords,
    documents,
)
from backend.shared.compat import truth


class PropertyTransaction(TransactionRecords):
    async def findAddress(self, address):
        query = (
            self.database.collection("properties")
            .where("address", "==", address)
            .limit(2)
        )
        return documents(await self.transaction.get(query))


class OwnerPropertyRepository(RecordRepository):
    transaction_type = PropertyTransaction

    async def list(self, owner_uid, limit):
        query = self.database.collection("ownerProperties")
        if truth(owner_uid):
            query = query.where("ownerUid", "==", owner_uid)
        return documents(await query.orderBy("updatedAtMs", "desc").limit(limit).get())


class AgreementImportRepository(RecordRepository):
    async def list(self, collection, broker_uid, limit):
        query = self.database.collection(collection)
        if truth(broker_uid):
            query = query.where("brokerUid", "==", broker_uid)
        return documents(await query.orderBy("createdAtMs", "desc").limit(limit).get())


class PublicListingRepository(RecordRepository):
    async def read_public(self, listing_id):
        return await self.read(f"tk2Listings/{listing_id}")
