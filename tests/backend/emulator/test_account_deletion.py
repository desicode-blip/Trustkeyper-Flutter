"""Deletes one synthetic broker through the real Firestore, Storage and Auth adapters."""
import os
import re
import time
import uuid

import firebase_admin
import pytest
from firebase_admin import auth
from google.auth.credentials import AnonymousCredentials
from google.cloud import storage
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.accounts.account_closure import AccountClosureError
from backend.domain.accounts.account_deletion import BOOKED, AccountDeletion
from backend.infrastructure.files.account_files import AccountFiles
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.firebase.storage import Bucket
from backend.infrastructure.identity.accounts import account_identity
from backend.infrastructure.repositories.accounts import AccountRepository

PROJECT = os.environ.get("GCLOUD_PROJECT", "")
BUCKET = PROJECT + ".firebasestorage.app"


async def test_a_synthetic_broker_is_deleted_from_every_service():
    for name in ("FIRESTORE_EMULATOR_HOST", "FIREBASE_AUTH_EMULATOR_HOST", "FIREBASE_STORAGE_EMULATOR_HOST"):
        if name not in os.environ:
            pytest.skip(name + " is not running")
        assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", os.environ[name])
    assert PROJECT.startswith("demo-")
    if not firebase_admin._apps:
        firebase_admin.initialize_app(options={"projectId": PROJECT, "storageBucket": BUCKET})
    client = AsyncClient(project=PROJECT, credentials=AnonymousCredentials())
    key = uuid.uuid4().hex
    uid, other = "broker_" + key, "other_" + key
    now = int(time.time() * 1000)
    for person in (uid, other):
        auth.create_user(uid=person)
    records = {
        f"users/{uid}": {"roles": ["broker"], "displayName": "Synthetic"}, f"users/{uid}/pushDevices/a": {"token": "t"},
        f"users/{other}": {"roles": ["broker"]}, f"tk2Brokers/{uid}/tenants/x": {"deleted": False},
        f"tk2Listings/{key}": {"brokerUid": uid, "active": True}, f"tk2Private/{key}": {"brokerUid": uid},
        f"tk2Listings/o{key}": {"brokerUid": other, "active": True}, f"tk2Invites/{key}": {"brokerUid": uid},
        f"tk2Visits/{key}": {"brokerUid": uid, "status": "booked", "at": now + 3600000},
        f"agreements/{key}": {"brokerUid": uid, "status": "completed", "participantUids": [uid, "tenant"]},
    }
    for path, data in records.items():
        await client.document(path).set(data)
    # tk2Brokers/{uid} itself is deliberately missing: its subcollection must still go.
    bucket = storage.Client(PROJECT, AnonymousCredentials(), client_options={
        "api_endpoint": "http://" + os.environ["FIREBASE_STORAGE_EMULATOR_HOST"]}).bucket(BUCKET)
    gone = [f"tk2/listings/{key}/1", f"users/{uid}/documents/onboarding/selfie", f"tk2/ownerPhotos/{key}/1", f"tk2/owners/{key}/1"]
    stays = [f"tk2/listings/o{key}/1", f"users/{uid}/documents/drafts/{key}/revisions/1/p", f"agreements/{key}/final.pdf"]
    for name in gone + stays:
        bucket.blob(name).upload_from_string(b"synthetic", content_type="image/png")

    service = AccountDeletion({"uid": uid, "token": {"auth_time": now // 1000}}, AccountRepository(Database(client)),
                              account_identity(), AccountFiles(Bucket(bucket)), now=lambda: int(time.time() * 1000))
    consent = {"operationId": key, "confirmed": True}
    assert (await service["read"]())["blockers"] == [BOOKED]
    with pytest.raises(AccountClosureError):
        await service["close"](consent)
    assert auth.get_user(uid)

    await client.document(f"tk2Visits/{key}").update({"status": "cancelled"})
    assert (await service["close"](consent))["status"] == "deleted"
    with pytest.raises(auth.UserNotFoundError):
        auth.get_user(uid)
    assert auth.get_user(other)

    async def exists(path):
        return (await client.document(path).get()).exists
    left = {path for path in records if await exists(path)}
    assert left == {f"users/{uid}", f"users/{other}", f"tk2Listings/o{key}", f"tk2Visits/{key}", f"agreements/{key}"}
    profile = (await client.document(f"users/{uid}").get()).to_dict()
    assert set(profile) == {"roles", "paused", "updatedAtMs", "accountClosure"} and profile["paused"] is True
    assert [name for name in gone + stays if bucket.blob(name).exists()] == stays
    client.close()
