"""Account-specific bounded queries and verified profile persistence."""

import asyncio

from backend.domain.accounts.account_closure import AccountClosureError
from backend.infrastructure.repositories.records import (
    RecordRepository,
    TransactionRecords,
    documents,
)


class AccountTransaction(TransactionRecords):
    async def related(self, collection, field, uid, array):
        query = (
            self.database.collection(collection)
            .where(field, "array-contains" if array else "==", uid)
            .limit(1001)
        )
        snapshot = await self.transaction.get(query)
        if snapshot.size > 1000:
            raise AccountClosureError(
                "failed-precondition",
                "The team must review this account history before closure.",
            )
        return [document.data() for document in snapshot.docs]

    async def rows(self, collection, field, uid):
        """Like related, with ids: records a deletion must check first."""
        query = self.database.collection(collection).where(field, "==", uid).limit(1001)
        snapshot = await self.transaction.get(query)
        if snapshot.size > 1000:
            raise AccountClosureError(
                "failed-precondition",
                "The team must review this account history before closure.",
            )
        return [(document.id, document.data()) for document in snapshot.docs]


class AccountRepository(RecordRepository):
    transaction_type = AccountTransaction

    async def pending(self):
        query = (
            self.database.collection("accountClosures")
            .where("status", "in", ["closing", "closed", "restoring"])
            .limit(100)
        )
        return documents(await query.get(), "uid", id_first=True)

    # Permanent deletion. Which records go is decided in the domain service.

    async def rows(self, collection, field, uid, *, array=False):
        query = self.database.collection(collection).where(
            field, "array-contains" if array else "==", uid
        )
        return [(document.id, document.data()) for document in (await query.get()).docs]

    async def each(self, rows, action):
        """A few at a time, and every one: the first failure is raised at the end."""
        gate = asyncio.Semaphore(8)

        async def one(row):
            async with gate:
                await action(*row)

        results = await asyncio.gather(*map(one, rows), return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException):
                raise result

    async def change(self, path, data):
        await self.database.doc(path).update(data)

    async def replace(self, path, data):
        await self.database.doc(path).set(data)

    async def erase(self, path, *, keep_document=False):
        """Remove a document and everything filed under it."""
        reference = self.database.doc(path).raw
        if keep_document:
            async for collection in reference.collections():
                await self.database.raw.recursive_delete(collection)
        else:
            await self.database.raw.recursive_delete(reference)


class ProfileRepository(RecordRepository):
    async def get_profile(self, uid):
        return await self.read(f"users/{uid}")

    async def update_verified_email(self, uid, email):
        return await self.database.doc(f"users/{uid}").update(
            {
                "email": email,
                "emailVerifiedAt": self.timestamp(),
                "updatedAt": self.timestamp(),
            }
        )


class TenantSetupRepository(RecordRepository):
    async def pending(self):
        query = (
            self.database.collection("tenantSetups")
            .where("request.status", "==", "pending")
            .limit(100)
        )
        return documents(await query.get(), id_first=True)
