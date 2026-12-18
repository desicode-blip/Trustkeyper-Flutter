"""Bounded queries and transaction semantics extracted from entrypoint wiring."""

from types import SimpleNamespace

import pytest

from backend.domain.accounts.account_closure import AccountClosureError
from backend.infrastructure.repositories.accounts import (
    AccountRepository,
    AccountTransaction,
    TenantSetupRepository,
)
from backend.infrastructure.repositories.properties import (
    OwnerPropertyRepository,
    AgreementImportRepository,
)
from backend.infrastructure.repositories.records import TransactionRecords


class FakeDatabase:
    def __init__(self, docs=None):
        self.calls = []
        self.snapshot = SimpleNamespace(docs=docs or [], size=len(docs or []))

    def doc(self, path):
        return path

    def collection(self, path):
        self.calls.append(("collection", path))
        return self

    def where(self, *args):
        self.calls.append(("where", *args))
        return self

    def limit(self, value):
        self.calls.append(("limit", value))
        return self

    def orderBy(self, *args):
        self.calls.append(("orderBy", *args))
        return self

    async def get(self, *_):
        return self.snapshot


def test_transaction_update_timestamp_is_opt_in(monkeypatch):
    from backend.infrastructure.repositories import records

    monkeypatch.setattr(
        records, "FieldValue", {"serverTimestamp": lambda: "synthetic-stamp"}
    )
    calls = []
    transaction = SimpleNamespace(update=lambda *args: calls.append(args))
    data = {"status": "pending"}
    TransactionRecords(transaction, FakeDatabase()).update("records/a", data)
    TransactionRecords(transaction, FakeDatabase(), stamp_updates=True).update(
        "records/b", data
    )
    assert calls == [
        ("records/a", data),
        ("records/b", {**data, "updatedAt": "synthetic-stamp"}),
    ]
    assert "updatedAt" not in data


@pytest.mark.asyncio
async def test_account_closure_related_history_is_bounded_and_fails_closed():
    database = FakeDatabase([SimpleNamespace(data=lambda: {})] * 1001)
    transaction = AccountTransaction(database, database)
    with pytest.raises(AccountClosureError) as result:
        await transaction.related("agreements", "participantUids", "synthetic", True)
    assert result.value.code == "failed-precondition"
    assert database.calls == [
        ("collection", "agreements"),
        ("where", "participantUids", "array-contains", "synthetic"),
        ("limit", 1001),
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "repository,expected",
    [
        (
            AccountRepository,
            [
                ("collection", "accountClosures"),
                ("where", "status", "in", ["closing", "closed", "restoring"]),
                ("limit", 100),
            ],
        ),
        (
            TenantSetupRepository,
            [
                ("collection", "tenantSetups"),
                ("where", "request.status", "==", "pending"),
                ("limit", 100),
            ],
        ),
    ],
)
async def test_pending_queries_keep_filters_limits_and_id_precedence(
    repository, expected
):
    database = FakeDatabase(
        [
            SimpleNamespace(
                id="document-id", data=lambda: {"id": "stored-id", "uid": "stored-uid"}
            )
        ]
    )
    result = await repository(database).pending()
    assert database.calls == expected
    assert result == [{"id": "stored-id", "uid": "stored-uid"}]


@pytest.mark.asyncio
async def test_owner_property_and_import_queries_preserve_scoping_and_order():
    database = FakeDatabase()
    await OwnerPropertyRepository(database).list("synthetic-owner", 20)
    assert database.calls == [
        ("collection", "ownerProperties"),
        ("where", "ownerUid", "==", "synthetic-owner"),
        ("orderBy", "updatedAtMs", "desc"),
        ("limit", 20),
    ]
    database.calls.clear()
    await AgreementImportRepository(database).list(
        "agreementImports", "synthetic-broker", 30
    )
    assert database.calls == [
        ("collection", "agreementImports"),
        ("where", "brokerUid", "==", "synthetic-broker"),
        ("orderBy", "createdAtMs", "desc"),
        ("limit", 30),
    ]
