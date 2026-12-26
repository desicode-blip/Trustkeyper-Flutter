"""Explicit Firestore unit-of-work used by domain service ports."""

import os

from backend.infrastructure.firebase.firestore import FieldValue, getFirestore
from backend.shared.compat import UNDEFINED, async_function, resolve


def documents(snapshot, id_field="id", *, id_first=False):
    rows = []
    for document in snapshot.docs:
        data = document.data()
        rows.append(
            {id_field: document.id, **data}
            if id_first
            else {**data, id_field: document.id}
        )
    return rows


class TransactionRecords:
    def __init__(
        self, transaction, database, *, stamp_updates=False, order_field="createdAt"
    ):
        # Only the production project hosts the Live Route verification service.
        self.requires_live_bank = "trustkeyper" in (
            os.getenv("GCLOUD_PROJECT"), os.getenv("GOOGLE_CLOUD_PROJECT"))
        self.transaction = transaction
        self.database = database
        self.stamp_updates = stamp_updates
        self.order_field = order_field

    async def get(self, path):
        return (await self.transaction.get(self.database.doc(path))).data()

    def set(self, path, data):
        return self.transaction.set(self.database.doc(path), data)

    def update(self, path, data):
        values = (
            {**data, "updatedAt": FieldValue["serverTimestamp"]()}
            if self.stamp_updates
            else data
        )
        return self.transaction.update(self.database.doc(path), values)

    async def list(self, path, limit):
        query = (
            self.database.collection(path)
            .orderBy(self.order_field, "desc")
            .limit(limit)
        )
        return documents(await self.transaction.get(query))


class RecordRepository:
    """Only persistence mechanics; callers still authorize in the domain service."""

    transaction_type = TransactionRecords

    def __init__(self, database=None, *, stamp_updates=False, order_field="createdAt"):
        self._database = database
        self.stamp_updates = stamp_updates
        self.order_field = order_field

    @property
    def database(self):
        return self._database if self._database is not None else getFirestore()

    @async_function
    async def transaction(self, handler):
        async def execute(native_transaction):
            records = self.transaction_type(
                native_transaction,
                self.database,
                stamp_updates=self.stamp_updates,
                order_field=self.order_field,
            )
            return await resolve(handler(records))

        return await self.database.runTransaction(execute)

    async def read(self, path):
        return (await self.database.doc(path).get()).data()

    def timestamp(self):
        return FieldValue["serverTimestamp"]()
