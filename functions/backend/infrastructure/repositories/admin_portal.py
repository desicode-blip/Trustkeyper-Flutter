"""Bounded reads for the admin portal. Newest records first."""

import asyncio

from backend.infrastructure.firebase.auth import list_logins
from backend.infrastructure.firebase.firestore import Snapshot
from backend.domain.admin.rows import houses_of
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
    "users": ("users", None, 3000),
    "private": ("tk2Private", None, 3000),
    # Written only by the live payment service; always empty on staging.
    "liveTransfers": ("tkLiveVisitTransfers", None, 3000),
    "liveQueue": ("tkLiveVisitQueue", None, 3000),
    "beneficiaries": ("tkLiveBeneficiaries", None, 1000),
    "onboarding": ("tkLiveOnboarding", None, 1000),
}
# Kept under each broker: tk2Brokers/{uid}/{kind}/{id}
BROKER_RECORDS = {"tenants": 5000, "managed": 2000}
LOGINS = 2000


def broker_record(document):
    """The saved record with its broker, or None for a deleted or foreign one."""
    path = document.reference.path.split("/")
    data = Snapshot(document).data()
    if len(path) != 4 or path[0] != "tk2Brokers" or data.get("deleted") is True or not isinstance(data.get("data"), dict):
        return None
    return {**data["data"], "id": document.id, "brokerUid": path[1]}


class AdminPortalRepository(RecordRepository):
    def __init__(self, database=None, *, mode="test", logins=list_logins):
        super().__init__(database)
        self.mode, self.logins = mode, logins

    async def _rows(self, collection, newest, limit):
        query = self.database.collection(collection)
        if newest:
            query = query.orderBy(newest, "desc")
        rows = documents(await query.limit(limit + 1).get())
        return rows[:limit], len(rows) > limit

    async def everything(self):
        names = (*COLLECTIONS, *BROKER_RECORDS, "logins")
        results = await asyncio.gather(*(self._rows(*settings) for settings in COLLECTIONS.values()),
                                       *(self._broker_records(*settings) for settings in BROKER_RECORDS.items()), self.logins(LOGINS))
        # Without access to the logins everything else still shows.
        found = {name: rows for name, rows in zip(names, results) if rows is not None}
        return {"mode": self.mode, **{name: rows for name, (rows, _) in found.items()},
                "truncated": [name for name, (_, cut) in found.items() if cut]}

    async def _broker_records(self, kind, limit):
        rows = await self.database.raw.collection_group(kind).limit(limit + 1).get()
        return [row for document in rows[:limit] if (row := broker_record(document))], len(rows) > limit

    async def houses(self, uid):
        """One broker's managed houses, also from a profile saved the old way."""
        profile = await self.read(f"tk2Brokers/{uid}")
        rows = await self.database.raw.collection(f"tk2Brokers/{uid}/managed").limit(500).get()
        return houses_of(uid, profile, [row for document in rows if (row := broker_record(document))])

    async def rename_homes(self, uid, fields):
        """The broker's name and number are copied onto each home tenants see."""
        rows = await self.database.collection("tk2Listings").where("brokerUid", "==", uid).limit(500).get()
        await asyncio.gather(*(self.database.doc(f"tk2Listings/{row.id}").update(fields) for row in rows.docs))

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
