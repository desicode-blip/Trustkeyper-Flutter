"""One account's files. The domain service names the paths."""

import asyncio


class AccountFiles:
    def __init__(self, bucket):
        self.bucket = bucket

    async def photo_saved(self, path):
        """A non-empty picture is stored at exactly this path."""
        blob = await asyncio.to_thread(self.bucket.raw.get_blob, path)
        return blob is not None and bool(blob.size) and (blob.content_type or "").startswith("image/")

    async def delete(self, folder, *, keep=()):
        # A short or open prefix would match other people's files.
        if not folder.endswith("/") or folder.count("/") < 2 or "//" in folder:
            raise ValueError("A complete folder is required.")

        def work():
            for blob in self.bucket.raw.list_blobs(prefix=folder):
                if not blob.name.startswith(tuple(keep)):
                    try:
                        blob.delete()
                    except Exception as error:
                        if getattr(error, "code", None) != 404:
                            raise

        await asyncio.to_thread(work)
