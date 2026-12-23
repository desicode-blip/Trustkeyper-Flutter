"""Read-only hosted app-shell fetch/cache for public property previews."""

import time
import httpx


class HostedAppShell:
    def __init__(
        self, base_url, *, clock=time.monotonic, client_factory=httpx.AsyncClient
    ):
        self.base_url = base_url
        self.clock = clock
        self.client_factory = client_factory
        self._html = ""
        self._loaded_at = 0

    async def html(self):
        now = self.clock()
        if self._html and now - self._loaded_at < 300:
            return self._html
        # Hosting cleanUrls redirects /index.html. Read the canonical root
        # directly and stay inside the preview function's 15 second deadline.
        async with self.client_factory(timeout=5, follow_redirects=False) as client:
            response = await client.get(self.base_url.rstrip("/") + "/")
            response.raise_for_status()
        if "<head" not in response.text.lower() or "flutter_bootstrap.js" not in response.text:
            raise ValueError("Invalid Flutter app shell")
        self._html = response.text
        self._loaded_at = self.clock()
        return self._html
