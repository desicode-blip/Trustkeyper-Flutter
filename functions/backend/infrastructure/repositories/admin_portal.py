"""Bounded reads for the admin portal. Newest records first."""

import asyncio

from backend.infrastructure.repositories.records import RecordRepository, documents

# name: (collection, newest-first field or None, most rows read)
COLLECTIONS = {
    "brokers": ("tk2Brokers", None, 1000),
    "listings": ("tk2Listings", None, 3000),
    "visits": ("tk2Visits", "createdAt", 3000),
    "payments": ("tk2VisitPayments", "createdAtMs", 3000),
    "invites": ("tk2Invites", "createdAt", 2000),
    "tenantLinks": ("tk2TenantLinks", "createdAt", 2000),
    "deals": ("tk2Deals", "createdAt", 1000),
    "invoices": ("tk2FinanceInvoices", "createdAtMs", 3000),
    "transfers": ("tk2FinanceTransfers", "createdAtMs", 4000),
    "queue": ("tk2FinanceQueue", "createdAtMs", 4000),
    "contracts": ("tk2FinanceContracts", "createdAtMs", 1000),
    "controls": ("tk2AdminBrokers", None, 1000),
    "notes": ("tk2AdminProblems", None, 2000),
}


class AdminPortalRepository(RecordRepository):
    async def _rows(self, collection, newest, limit):
        query = self.database.collection(collection)
        if newest:
            query = query.orderBy(newest, "desc")
        rows = documents(await query.limit(limit + 1).get())
        return rows[:limit], len(rows) > limit

    async def everything(self):
        results = await asyncio.gather(*(self._rows(*settings) for settings in COLLECTIONS.values()))
        found = dict(zip(COLLECTIONS, results))
        return {**{name: rows for name, (rows, _) in found.items()},
                "truncated": [name for name, (_, cut) in found.items() if cut]}

    async def broker_audits(self, uid):
        # No ordering here: it would need a composite index.
        query = self.database.collection("adminAuditLogs").where("brokerUid", "==", uid).limit(300)
        return documents(await query.get())

    async def broker_exists(self, uid):
        for collection in ("tk2Listings", "tk2Visits"):
            found = await self.database.collection(collection).where("brokerUid", "==", uid).limit(1).get()
            if found.docs:
                return True
        return False


class AdminFiles:
    """Private broker papers. The service decides which path may be read."""

    def __init__(self, bucket):
        self.bucket = bucket

    async def info(self, path):
        try:
            metadata = (await self.bucket.file(path).getMetadata())[0]
        except Exception as error:
            if getattr(error, "code", None) == 404:
                return None
            raise
        return {"size": int(metadata["size"]), "type": metadata["contentType"] or ""}

    async def content(self, path):
        return bytes((await self.bucket.file(path).download())[0])
