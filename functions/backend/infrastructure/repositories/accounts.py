"""Account-specific bounded queries and verified profile persistence."""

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


class AccountRepository(RecordRepository):
    transaction_type = AccountTransaction

    async def pending(self):
        query = (
            self.database.collection("accountClosures")
            .where("status", "in", ["closing", "closed", "restoring"])
            .limit(100)
        )
        return documents(await query.get(), "uid", id_first=True)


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
