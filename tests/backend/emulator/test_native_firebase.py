"""Native Python SDK acceptance on explicitly isolated local emulators only."""

import asyncio
import json
import os
import re
import time
import uuid
from pathlib import Path

import httpx
import pytest


@pytest.fixture(scope="module", autouse=True)
def isolated_emulators():
    project = os.environ.get("GCLOUD_PROJECT") or os.environ.get(
        "GOOGLE_CLOUD_PROJECT", ""
    )
    assert project.startswith("demo-"), (
        "Native emulator tests must never use a real Firebase project."
    )
    for variable in [
        "FIRESTORE_EMULATOR_HOST",
        "FIREBASE_AUTH_EMULATOR_HOST",
        "FIREBASE_STORAGE_EMULATOR_HOST",
    ]:
        assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ.get(variable, "")), (
            f"{variable} must be loopback."
        )
    from backend.infrastructure.firebase.app import initializeApp

    initializeApp()


def test_native_transaction_and_query_round_trip():
    from backend.infrastructure.firebase.firestore import getFirestore
    from backend.infrastructure.firebase.runtime import run

    suffix = uuid.uuid4().hex

    async def operation():
        database = getFirestore()
        path = f"pythonMigrationTests/{suffix}"

        async def write(transaction):
            previous = (await transaction.get(database.doc(path))).data()
            transaction.set(database.doc(path), {"owner": suffix, "count": 1})

        await database.runTransaction(write)

        async def update(transaction):
            current = (await transaction.get(database.doc(path))).data()
            transaction.update(database.doc(path), {"count": current["count"] + 1})

        await database.runTransaction(update)
        assert (await database.doc(path).get()).data()["count"] == 2
        result = (
            await database.collection("pythonMigrationTests")
            .where("owner", "==", suffix)
            .limit(2)
            .get()
        )
        assert result.size == 1 and result.docs[0].id == suffix

    run(operation())


def test_visit_payment_capture_and_refund_round_trip_with_native_transactions():
    from backend.domain.payments.visit_payments import VisitPaymentService
    from backend.infrastructure.repositories.records import RecordRepository
    from backend.infrastructure.firebase.runtime import run
    from unit.test_visit_payments import Provider

    suffix = uuid.uuid4().hex
    now = int(time.time() * 1000)
    auth = {
        "uid": "tenant_" + suffix,
        "token": {
            "phone_number": "+919000000123",
            "firebase": {"sign_in_provider": "phone"},
        },
    }
    broker = {**auth, "uid": "broker_" + suffix}

    async def operation():
        repository = RecordRepository()

        async def seed(tx):
            tx.set(
                f"tk2Listings/{suffix}",
                {
                    "brokerUid": broker["uid"],
                    "active": True,
                    "fee": 137,
                    "vf": 0,
                    "vt": 23,
                },
            )

        await repository.transaction(seed)
        provider = Provider()
        service = VisitPaymentService(
            repository, provider, now=lambda: now, code=lambda: "4821"
        )
        result = await service.begin(
            auth,
            {
                "requestId": suffix,
                "listingId": suffix,
                "name": "Synthetic Tenant",
                "at": now + 86_400_000,
            },
        )
        provider.capture(result)
        recovered = await service.status(auth, {"paymentId": result["id"]})
        assert (
            recovered["visit"]["paymentStatus"] == "captured"
            and recovered["visit"]["code"] == "4821"
        )
        cancelled = await service.cancel(
            broker, {"visitId": result["id"], "status": "cancelled"}
        )
        assert (
            cancelled["visit"]["refundStatus"] == "processed"
            and cancelled["visit"]["refundAmountPaise"] == 13700
        )
        assert provider.created == 1 and provider.refund_posts == 1

    run(operation())


def test_extracted_repository_round_trip_keeps_query_order_and_update_timestamps():
    from backend.infrastructure.firebase.firestore import Timestamp
    from backend.infrastructure.firebase.runtime import run
    from backend.infrastructure.repositories.records import RecordRepository

    path = f"pythonMigrationTests/{uuid.uuid4().hex}/records"
    repository = RecordRepository(stamp_updates=True, order_field="createdAtMs")

    async def operation():
        async def seed(transaction):
            transaction.set(f"{path}/first", {"createdAtMs": 1, "status": "pending"})
            transaction.set(f"{path}/second", {"createdAtMs": 2, "status": "pending"})

        await repository.transaction(seed)

        async def update(transaction):
            rows = await transaction.list(path, 2)
            assert [row["id"] for row in rows] == ["second", "first"]
            transaction.update(f"{path}/first", {"status": "reviewed"})

        await repository.transaction(update)
        record = await repository.read(f"{path}/first")
        assert record["status"] == "reviewed"
        assert isinstance(record["updatedAt"], Timestamp)

    run(operation())


def test_native_transaction_retries_do_not_lose_concurrent_updates():
    from backend.infrastructure.firebase.firestore import getFirestore
    from backend.infrastructure.firebase.runtime import run

    path = f"pythonMigrationTests/{uuid.uuid4().hex}"

    async def operation():
        database = getFirestore()
        await database.doc(path).set({"count": 0})

        async def increment():
            async def execute(transaction):
                current = (await transaction.get(database.doc(path))).data()
                transaction.update(database.doc(path), {"count": current["count"] + 1})

            await database.runTransaction(execute)

        await asyncio.gather(*(increment() for _ in range(4)))
        assert (await database.doc(path).get()).data()["count"] == 4

    run(operation())


def test_native_private_file_finalization_and_retry():
    from backend.infrastructure.firebase.firestore import getFirestore
    from backend.infrastructure.firebase.storage import getStorage
    from backend.infrastructure.firebase.runtime import run
    from backend.infrastructure.files.tk2_files import createTk2FileFinalizer
    from backend.shared.compat import resolve

    suffix = uuid.uuid4().hex
    path = f"tk2/visits/{suffix}/evidence.pdf"

    async def operation():
        database = getFirestore()
        bucket = getStorage()["bucket"]()
        await database.doc(f"tk2Visits/{suffix}").set({"brokerUid": "synthetic-broker"})
        staged = bucket.file(f"tk2Uploads/synthetic-broker/{path}")
        await staged.save(
            b"%PDF-1.7\nsynthetic fixture\n%%EOF",
            {
                "contentType": "application/pdf",
                "metadata": {
                    "metadata": {"firebaseStorageDownloadTokens": "synthetic-token"}
                },
            },
        )

        async def record(location):
            return (await database.doc(location).get()).data()

        finalize = createTk2FileFinalizer({"getRecord": record, "bucket": bucket})
        assert await resolve(finalize({"uid": "synthetic-broker"}, path)) == {
            "path": path
        }
        metadata = (await bucket.file(path).getMetadata())[0]
        assert metadata["metadata"].get("firebaseStorageDownloadTokens") is None
        assert metadata["metadata"]["sourceUid"] == "synthetic-broker"
        assert await resolve(finalize({"uid": "synthetic-broker"}, path)) == {
            "path": path
        }

    run(operation())


def test_native_tk2_callable_visits_use_server_transaction():
    from backend.infrastructure.firebase.firestore import getFirestore
    from backend.infrastructure.firebase.runtime import run
    from backend.api.tk2 import ENDPOINTS
    from backend.shared.compat import resolve

    suffix = uuid.uuid4().hex

    async def operation():
        database = getFirestore()
        await database.doc(f"tk2Visits/{suffix}").set(
            {
                "brokerUid": "synthetic-broker",
                "customerUid": "synthetic-tenant",
                "status": "booked",
                "at": int(time.time() * 1000),
            }
        )
        await database.doc(f"tk2Visits/{suffix}/secret/code").set({"code": "4821"})
        result = await resolve(
            ENDPOINTS["tk2ConfirmVisit"].handler(
                {
                    "auth": {"uid": "synthetic-broker", "token": {}},
                    "data": {"visitId": suffix, "code": "4821"},
                }
            )
        )
        assert result == {"result": "done"}
        assert (await database.doc(f"tk2Visits/{suffix}").get()).data()[
            "status"
        ] == "done"

    run(operation())


def test_native_auth_profile_read_uses_auth_emulator():
    from backend.infrastructure.firebase.auth import getAuth
    from backend.infrastructure.firebase.runtime import run

    suffix = uuid.uuid4().hex

    async def operation():
        identity = getAuth()
        user = await identity["createUser"](
            {
                "uid": suffix,
                "displayName": "Synthetic Emulator User",
                "phoneNumber": "+15551234567",
            }
        )
        assert user["uid"] == suffix
        assert (await identity["getUser"](suffix))[
            "displayName"
        ] == "Synthetic Emulator User"
        await identity["updateUser"](suffix, {"disabled": True})
        assert (await identity["getUser"](suffix))["disabled"] is True

    run(operation())


def test_python_http_and_callable_transports_are_running():
    host = os.environ.get("FUNCTIONS_EMULATOR_HOST", "127.0.0.1:15001")
    assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", host)
    project = os.environ.get("GCLOUD_PROJECT") or os.environ["GOOGLE_CLOUD_PROJECT"]
    base = f"http://{host}/{project}/asia-south1/"
    with httpx.Client(timeout=30) as client:
        response = client.get(base + "razorpayTestWebhook")
        assert response.status_code == 405
        response = client.post(
            base + "tk2ConfirmVisit",
            json={"data": {"visitId": "synthetic", "code": "4821"}},
        )
        assert response.status_code in (401, 403)
        assert response.json()["error"]["status"] in (
            "UNAUTHENTICATED",
            "PERMISSION_DENIED",
        )


def test_authenticated_callable_round_trip_preserves_profile_contract():
    from backend.infrastructure.firebase.auth import getAuth
    from backend.infrastructure.firebase.firestore import getFirestore
    from backend.infrastructure.firebase.runtime import run

    suffix = uuid.uuid4().hex
    email = f"synthetic-{suffix}@example.test"
    password = "synthetic-local-emulator-fixture"

    async def prepare():
        await getAuth()["createUser"](
            {
                "uid": suffix,
                "email": email,
                "password": password,
                "displayName": "Synthetic User",
            }
        )
        await (
            getFirestore()
            .doc(f"users/{suffix}")
            .set(
                {
                    "roles": ["broker"],
                    "approvalStatus": "approved",
                    "displayName": "Synthetic User",
                }
            )
        )

    run(prepare())
    project = os.environ.get("GCLOUD_PROJECT") or os.environ["GOOGLE_CLOUD_PROJECT"]
    with httpx.Client(timeout=30) as client:
        identity = client.post(
            f"http://{os.environ['FIREBASE_AUTH_EMULATOR_HOST']}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=synthetic",
            json={"email": email, "password": password, "returnSecureToken": True},
        )
        assert identity.status_code == 200
        token = identity.json()["idToken"]
        response = client.post(
            f"http://127.0.0.1:15001/{project}/asia-south1/readAccountProfile",
            headers={"Authorization": "Bearer " + token},
            json={"data": {}},
        )
        assert response.status_code == 200
        assert response.json()["result"]["displayName"] == "Synthetic User"
        assert response.json()["result"]["bankVerified"] is False
