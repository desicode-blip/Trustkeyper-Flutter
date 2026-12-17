"""Firebase Python SDK adapters and deployment registration.

Services retain their existing JSON contracts. Firestore uses native async
transactions; external Auth/Storage/FCM calls use the official Admin SDK.
Clients are created on one worker event loop so pooled gRPC channels never
cross event loops between concurrent HTTP requests.
"""

import asyncio
import json
import logging
import os
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime
from functools import partial

import firebase_admin
from firebase_admin import (
    auth,
    credentials,
    firestore,
    firestore_async,
    messaging,
    storage,
)
from firebase_functions import firestore_fn, https_fn, options, params
from google.cloud.firestore_v1 import FieldFilter
from google.cloud.firestore_v1.async_transaction import async_transactional

from backend.compat import (
    Buffer,
    DomainError,
    Promise,
    UNDEFINED,
    _clean_json,
    async_function,
    nullish,
    resolve,
    string,
)

_logger = logging.getLogger("trustkeyper")
_loop = None
_loop_lock = threading.Lock()
_database = None


def initializeApp(*_):
    if not firebase_admin._apps:
        project = os.environ.get("GCLOUD_PROJECT") or os.environ.get(
            "GOOGLE_CLOUD_PROJECT"
        )
        configuration = os.environ.get("FIREBASE_CONFIG", "")
        settings = json.loads(configuration) if configuration.startswith("{") else {}
        if project:
            settings.setdefault("projectId", project)
        credential = None
        if (project or "").startswith("demo-") and os.environ.get(
            "FIRESTORE_EMULATOR_HOST", ""
        ).startswith("127.0.0.1:"):
            from google.auth.credentials import AnonymousCredentials

            class EmulatorCredential(credentials.Base):
                def get_credential(self):
                    return AnonymousCredentials()

            credential = EmulatorCredential()
        firebase_admin.initialize_app(credential=credential, options=settings or None)
    return firebase_admin.get_app()


def getApps(*_):
    return list(firebase_admin._apps.values())


def run(value):
    global _loop
    with _loop_lock:
        if _loop is None:
            _loop = asyncio.new_event_loop()
            threading.Thread(
                target=_loop.run_forever, name="firebase-async-worker", daemon=True
            ).start()
    return asyncio.run_coroutine_threadsafe(resolve(value), _loop).result()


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


def _auth_user(value):
    return {
        "uid": value.uid,
        "email": value.email,
        "emailVerified": value.email_verified,
        "phoneNumber": value.phone_number,
        "displayName": value.display_name,
        "disabled": value.disabled,
        "customClaims": value.custom_claims or {},
        "providerData": [
            {"providerId": p.provider_id, "uid": p.uid} for p in value.provider_data
        ],
    }


def _auth_options(values):
    names = {
        "displayName": "display_name",
        "emailVerified": "email_verified",
        "phoneNumber": "phone_number",
        "photoURL": "photo_url",
    }
    return {names.get(key, key): value for key, value in values.items()}


@async_function
async def _auth_call(operation, *args):
    try:
        if operation == "getUser":
            return _auth_user(await asyncio.to_thread(auth.get_user, *args))
        if operation == "getUserByEmail":
            return _auth_user(await asyncio.to_thread(auth.get_user_by_email, *args))
        if operation == "createUser":
            return _auth_user(
                await asyncio.to_thread(auth.create_user, **_auth_options(args[0]))
            )
        if operation == "updateUser":
            return _auth_user(
                await asyncio.to_thread(
                    auth.update_user, args[0], **_auth_options(args[1])
                )
            )
        if operation == "createCustomToken":
            token = await asyncio.to_thread(auth.create_custom_token, *args)
            return token.decode("utf-8") if isinstance(token, bytes) else token
        if operation == "revokeRefreshTokens":
            await asyncio.to_thread(auth.revoke_refresh_tokens, *args)
            return UNDEFINED
        raise ValueError("Unsupported identity operation")
    except auth.UserNotFoundError as error:
        raise DomainError("auth/user-not-found", "Identity not found.") from error
    except auth.EmailAlreadyExistsError as error:
        raise DomainError(
            "auth/email-already-exists", "Identity already exists."
        ) from error
    except auth.PhoneNumberAlreadyExistsError as error:
        raise DomainError(
            "auth/phone-number-already-exists", "Identity already exists."
        ) from error


def getAuth(*_):
    return {
        name: partial(_auth_call, name)
        for name in [
            "getUser",
            "getUserByEmail",
            "createUser",
            "updateUser",
            "createCustomToken",
            "revokeRefreshTokens",
        ]
    }


class Blob:
    def __init__(self, bucket, name, settings=None):
        self.name = name
        self.bucket = bucket
        settings = settings or {}
        generation = settings.get("generation")
        self.raw = bucket.raw.blob(
            name, generation=int(generation) if generation is not None else None
        )

    @async_function
    async def getMetadata(self, *_):
        await asyncio.to_thread(self.raw.reload)
        return [
            {
                "size": str(self.raw.size),
                "contentType": self.raw.content_type,
                "generation": str(self.raw.generation),
                "metageneration": str(self.raw.metageneration),
                "md5Hash": self.raw.md5_hash,
                "metadata": self.raw.metadata or {},
            }
        ]

    @async_function
    async def download(self, settings=None, *_):
        settings = settings or {}
        content = await asyncio.to_thread(
            self.raw.download_as_bytes,
            start=settings.get("start"),
            end=settings.get("end"),
            if_generation_match=self.raw.generation,
        )
        return [Buffer(content)]

    @async_function
    async def delete(self, settings=None, *_):
        try:
            await asyncio.to_thread(
                self.raw.delete, if_generation_match=self.raw.generation
            )
        except Exception as error:
            if getattr(error, "code", None) != 404 or not (settings or {}).get(
                "ignoreNotFound"
            ):
                raise
        return UNDEFINED

    @async_function
    async def copy(self, destination, settings=None, *_):
        settings = settings or {}
        destination.raw.content_type = settings.get("contentType")
        destination.raw.cache_control = settings.get("cacheControl")
        destination.raw.metadata = {
            key: value
            for key, value in settings.get("metadata", {}).items()
            if value is not None
        }
        precondition = settings.get("preconditionOpts", {}).get("ifGenerationMatch")
        token = None
        while True:
            try:
                token, _, _ = await asyncio.to_thread(
                    destination.raw.rewrite,
                    self.raw,
                    token=token,
                    if_generation_match=precondition,
                    if_source_generation_match=self.raw.generation,
                )
            except Exception as error:
                # Firebase Storage Emulator does not implement rewriteTo. This
                # substitute is confined to local demo projects; production
                # always uses the atomic server-side rewrite above.
                host = os.environ.get("FIREBASE_STORAGE_EMULATOR_HOST", "")
                project = os.environ.get("GCLOUD_PROJECT") or os.environ.get(
                    "GOOGLE_CLOUD_PROJECT", ""
                )
                if (
                    getattr(error, "code", None) != 501
                    or not project.startswith("demo-")
                    or not host.startswith("127.0.0.1:")
                ):
                    raise
                data = (await self.download())[0]
                await asyncio.to_thread(
                    destination.raw.upload_from_string,
                    bytes(data),
                    content_type=settings.get("contentType"),
                    if_generation_match=precondition,
                )
                token = None
            if token is None:
                break
        return [destination]

    @async_function
    async def save(self, value, settings=None, *_):
        settings = settings or {}
        metadata = settings.get("metadata", {})
        self.raw.cache_control = metadata.get(
            "cacheControl", settings.get("cacheControl")
        )
        self.raw.metadata = {
            key: entry
            for key, entry in metadata.get("metadata", {}).items()
            if entry is not None
        }
        await asyncio.to_thread(
            self.raw.upload_from_string,
            bytes(value),
            content_type=settings.get("contentType"),
            if_generation_match=settings.get("preconditionOpts", {}).get(
                "ifGenerationMatch"
            ),
        )
        return UNDEFINED

    @async_function
    async def setMetadata(self, values, settings=None, *_):
        metadata = dict(self.raw.metadata or {})
        for key, value in values.get("metadata", {}).items():
            if value is None:
                metadata.pop(key, None)
            else:
                metadata[key] = value
        self.raw.metadata = metadata
        if "cacheControl" in values:
            self.raw.cache_control = values["cacheControl"]
        await asyncio.to_thread(
            self.raw.patch,
            if_metageneration_match=(settings or {})
            .get("preconditionOpts", {})
            .get("ifMetagenerationMatch"),
        )
        return await resolve(self.getMetadata())


class Bucket:
    def __init__(self, bucket):
        self.raw = bucket

    def file(self, name, settings=None, *_):
        return Blob(self, name, settings)


def _bucket(name=UNDEFINED, *_):
    app = firebase_admin.get_app()
    configured = os.environ.get("TRUSTKEYPER_STORAGE_BUCKET") or app.options.get(
        "storageBucket"
    )
    if name is not UNDEFINED:
        if not name.startswith(app.project_id + "."):
            raise ValueError(
                "Storage bucket does not match the active Firebase project."
            )
        configured = name
    return Bucket(storage.bucket(configured or f"{app.project_id}.firebasestorage.app"))


def getStorage(*_):
    return {"bucket": _bucket}


@async_function
async def _send_multicast(payload, *_):
    notification = payload.get("notification", {})
    android = payload.get("android", {})
    message = messaging.MulticastMessage(
        tokens=payload["tokens"],
        data=payload.get("data"),
        notification=messaging.Notification(
            title=notification.get("title"), body=notification.get("body")
        ),
        android=messaging.AndroidConfig(
            priority=android.get("priority"),
            notification=messaging.AndroidNotification(
                tag=android.get("notification", {}).get("tag")
            ),
        ),
    )
    result = await asyncio.to_thread(messaging.send_each_for_multicast, message)
    return {
        "responses": [
            {
                "success": entry.success,
                "error": {"code": _messaging_code(entry.exception)}
                if entry.exception
                else None,
            }
            for entry in result.responses
        ]
    }


def _messaging_code(error):
    if isinstance(error, messaging.UnregisteredError):
        return "messaging/registration-token-not-registered"
    detail = str(error).lower()
    if (
        getattr(error, "code", None) == "INVALID_ARGUMENT"
        and "registration token" in detail
        and "not a valid" in detail
    ):
        return "messaging/invalid-registration-token"
    return "messaging/internal-error"


def getMessaging(*_):
    return {"sendEachForMulticast": _send_multicast}


def defineSecret(name, *_):
    return params.SecretParam(name)


def HttpsError(code, message, *_):
    return https_fn.HttpsError(https_fn.FunctionsErrorCode(code), message)


def error(message, metadata=None, *_):
    _logger.error("%s %s", message, metadata or {})


@dataclass(frozen=True)
class Endpoint:
    kind: str
    settings: dict
    handler: object


def onCall(settings, handler, *_):
    return Endpoint("callable", settings, handler)


def onRequest(settings, handler, *_):
    return Endpoint("http", settings, handler)


def onDocumentCreated(settings, handler, *_):
    return Endpoint("firestore", settings, handler)


def _options(settings):
    mapping = {
        "maxInstances": "max_instances",
        "timeoutSeconds": "timeout_sec",
        "minInstances": "min_instances",
        "memory": "memory",
        "region": "region",
        "cpu": "cpu",
        "concurrency": "concurrency",
        "secrets": "secrets",
        "invoker": "invoker",
        "document": "document",
        "retry": "retry",
    }
    result = {mapping[key]: value for key, value in settings.items() if key in mapping}
    if "memory" in result:
        result["memory"] = int(result["memory"].replace("MiB", ""))
    return result


class HttpResponse:
    def __init__(self):
        self.status_code = 200
        self.headers = {}
        self.body = ""

    def status(self, value, *_):
        self.status_code = value
        return self

    def set(self, key, value, *_):
        self.headers[key] = value
        return self

    def type(self, value, *_):
        self.headers["Content-Type"] = (
            "text/html; charset=utf-8" if value == "html" else value
        )
        return self

    def send(self, value, *_):
        self.body = value
        return self

    def json(self, value, *_):
        self.body = json.dumps(
            _clean_json(value), ensure_ascii=False, separators=(",", ":")
        )
        self.headers["Content-Type"] = "application/json"
        return self


def bind_export(name, endpoint):
    settings = _options(endpoint.settings)
    if endpoint.kind == "callable":

        def execute(request):
            identity = (
                None
                if request.auth is None
                else {"uid": request.auth.uid, "token": request.auth.token}
            )
            raw = request.raw_request
            payload = {
                "data": request.data,
                "auth": identity,
                "rawRequest": {"ip": raw.remote_addr if raw is not None else "unknown"},
            }

            async def operation():
                return _clean_json(await resolve(endpoint.handler(payload)))

            return run(operation())

        execute.__name__ = name
        return https_fn.on_call(**settings)(execute)
    if endpoint.kind == "http":

        def execute(request):
            response = HttpResponse()
            payload = {
                "method": request.method,
                "path": request.path,
                "rawBody": Buffer(request.get_data(cache=True)),
                "get": lambda key, *_: request.headers.get(key),
            }

            async def operation():
                await resolve(endpoint.handler(payload, response))

            run(operation())
            return https_fn.Response(
                response.body, status=response.status_code, headers=response.headers
            )

        execute.__name__ = name
        return https_fn.on_request(**settings)(execute)

    def execute(event):
        async def operation():
            await resolve(endpoint.handler({"params": event.params}))

        run(operation())

    execute.__name__ = name
    retry = settings.pop("retry", False)
    function = firestore_fn.on_document_created(**settings)(execute)
    # SDK 0.7.0 omits a retry option and defaults the manifest to False.
    # Preserve the existing retrying delivery contract; covered by manifest tests.
    function.__firebase_endpoint__.eventTrigger["retry"] = retry
    return function
