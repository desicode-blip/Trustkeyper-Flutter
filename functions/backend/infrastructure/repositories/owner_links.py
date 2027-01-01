"""Owner links a broker already has for one person."""

from backend.infrastructure.repositories.records import RecordRepository, documents


class OwnerLinkRepository(RecordRepository):
    async def owner_invites(self, uid, recipient):
        # Equality on one field only: no composite index is needed.
        found = await self.database.collection("tk2Invites").where("recipient", "==", recipient).limit(200).get()
        return [row for row in documents(found) if row.get("brokerUid") == uid]
