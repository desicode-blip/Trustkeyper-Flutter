"""infrastructure / firebase / firestore: one infrastructure responsibility."""

import asyncio
import secrets
from datetime import datetime
from firebase_admin import firestore, firestore_async
from google.cloud.firestore_v1 import FieldFilter
from google.cloud.firestore_v1.async_transaction import async_transactional
from backend.shared.compat import UNDEFINED, async_function, resolve


_database = None


def _read_value(value):
    if isinstance(value, datetime):
        return Timestamp(value)
    if isinstance(value, dict):
        return {key: _read_value(entry) for key, entry in value.items()}
    if isinstance(value, list):
        return [_read_value(entry) for entry in value]
    return value


def _write_value(value):
    if value is UNDEFINED:
        raise ValueError("Undefined fields cannot be persisted.")
    if isinstance(value, Timestamp):
        return value.value
    if isinstance(value, dict):
        return {key: _write_value(entry) for key, entry in value.items()}
    if isinstance(value, list):
        return [_write_value(entry) for entry in value]
    return value


class Timestamp:
    def __init__(self, value):
        self.value = value

    def toMillis(self, *_):
        return int(self.value.timestamp() * 1000)

    def toJSON(self):
        return {
            "_seconds": int(self.value.timestamp()),
            "_nanoseconds": getattr(
                self.value, "nanosecond", self.value.microsecond * 1000
            ),
        }


class Snapshot:
    def __init__(self, value):
        self.raw = value
        self.id = value.id

    def data(self, *_):
        return _read_value(self.raw.to_dict()) if self.raw.exists else UNDEFINED


class QuerySnapshot:
    def __init__(self, values):
        self.docs = [Snapshot(value) for value in values]
        self.size = len(self.docs)


class Document:
    def __init__(self, reference):
        self.raw = reference

    @async_function
    async def get(self, *_):
        return Snapshot(await self.raw.get())

    @async_function
    async def update(self, values, *_):
        await self.raw.update(_write_value(values))
        return UNDEFINED

    @async_function
    async def set(self, values, *_):
        await self.raw.set(_write_value(values))
        return UNDEFINED


class Query:
    def __init__(self, query):
        self.raw = query

    def where(self, field, operator, value, *_):
        # Services keep the JavaScript spelling; the Python client refuses it.
        operator = {"array-contains": "array_contains"}.get(operator, operator)
        return Query(self.raw.where(filter=FieldFilter(field, operator, value)))

    def orderBy(self, field, direction="asc", *_):
        return Query(
            self.raw.order_by(
                field, direction="DESCENDING" if direction == "desc" else "ASCENDING"
            )
        )

    def limit(self, count, *_):
        return Query(self.raw.limit(count))

    @async_function
    async def get(self, *_):
        return QuerySnapshot(await self.raw.get())


class Transaction:
    def __init__(self, transaction):
        self.raw = transaction

    @async_function
    async def get(self, reference, *_):
        if isinstance(reference, Document):
            return Snapshot(await reference.raw.get(transaction=self.raw))
        return QuerySnapshot(await reference.raw.get(transaction=self.raw))

    def set(self, reference, values, *_):
        self.raw.set(reference.raw, _write_value(values))
        return UNDEFINED

    def update(self, reference, values, *_):
        self.raw.update(reference.raw, _write_value(values))
        return UNDEFINED


class Database:
    def __init__(self, client):
        self.raw = client

    def doc(self, path, *_):
        return Document(self.raw.document(path))

    def collection(self, path, *_):
        return Query(self.raw.collection(path))

    @async_function
    async def runTransaction(self, handler, *_):
        attempts = 0

        @async_transactional
        async def execute(transaction):
            nonlocal attempts
            attempts += 1
            if attempts > 1:
                # Avoid synchronized retries under document contention. The
                # five-attempt limit and Firestore's atomic commit remain intact.
                await asyncio.sleep(
                    (secrets.randbelow(21) + 5) / 1000 * 2 ** (attempts - 2)
                )
            return await resolve(handler(Transaction(transaction)))

        return await execute(self.raw.transaction(max_attempts=5))


def getFirestore(*_):
    global _database
    if _database is None:
        _database = Database(firestore_async.client())
    return _database


FieldValue = {"serverTimestamp": lambda *_: firestore.SERVER_TIMESTAMP}
