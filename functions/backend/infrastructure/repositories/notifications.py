"""Persistence for the broker-update delivery worker."""

from backend.infrastructure.repositories.records import RecordRepository


class BrokerUpdateRepository(RecordRepository):
    async def devices(self, uid):
        snapshot = (
            await self.database.collection(f"users/{uid}/pushDevices")
            .orderBy("updatedAt", "desc")
            .limit(100)
            .get()
        )
        result = []
        for document in snapshot.docs:
            data = document.data()
            updated = data.get("updatedAt")
            result.append(
                {
                    **data,
                    "id": document.id,
                    "updatedAtMs": updated.toMillis() if updated is not None else 0,
                }
            )
        return result

    async def update(self, path, values):
        return await self.database.doc(path).update(values)

    async def disableDevice(self, uid, device_id):
        return await self.database.doc(f"users/{uid}/pushDevices/{device_id}").update(
            {"enabled": False}
        )



class ReminderRepository(RecordRepository):
    async def due_ids(self, collection, now):
        query = self.database.collection(collection).where("dueMs", "<=", now).orderBy("dueMs").limit(40)
        return [doc.id for doc in (await query.get()).docs]

    async def devices(self, uid):
        query = self.database.collection("tk2ReminderDevices").where("uid", "==", uid).limit(10)
        return [doc.id for doc in (await query.get()).docs]
