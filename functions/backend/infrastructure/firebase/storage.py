"""infrastructure / firebase / storage: one infrastructure responsibility."""

import asyncio
import os
import firebase_admin
from firebase_admin import storage
from backend.shared.compat import Buffer, UNDEFINED, async_function, resolve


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
