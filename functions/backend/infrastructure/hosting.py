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
        async with self.client_factory(timeout=20, follow_redirects=False) as client:
            response = await client.get(self.base_url + "/index.html")
            response.raise_for_status()
        self._html = response.text
        self._loaded_at = self.clock()
        return self._html
