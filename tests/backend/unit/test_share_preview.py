from types import SimpleNamespace

import httpx
import pytest

from backend.api import tk2
from backend.api.tk2_environment import STAGING, STAGING_SITE
from backend.api.transport import HttpResponse
from backend.infrastructure.hosting import HostedAppShell


async def test_clean_urls_preview_loads_flutter_and_redacts_recipient(monkeypatch):
    requests = []

    def host(request):
        requests.append(request.url.path)
        if request.url.path != "/":
            return httpx.Response(301, headers={"location": "/"})
        return httpx.Response(200, text='<html><head><base href="/"></head>'
                              '<body><script src="flutter_bootstrap.js"></script></body></html>')

    shell = HostedAppShell(STAGING_SITE, client_factory=lambda **options:
                          httpx.AsyncClient(transport=httpx.MockTransport(host), **options))
    monkeypatch.setattr(tk2.os, "environ", {"GCLOUD_PROJECT": STAGING})
    monkeypatch.setattr(tk2, "initializeApp", lambda: SimpleNamespace(project_id=STAGING))
    monkeypatch.setattr(tk2, "_shell", lambda site: shell)

    async def public(self, listing_id):
        return {"active": True, "t": "Sample", "r": "2 BHK", "rent": 20000,
                "ph": ["https://example.test/photo.jpg"], "door": "PRIVATE_UNIT"}

    monkeypatch.setattr(tk2.PublicListingRepository, "read_public", public)
    for suffix in ("", "/abc12345"):
        response = HttpResponse()
        await tk2.preview({"path": "/p/listing55" + suffix}, response)
        assert "flutter_bootstrap.js" in response.body
        assert 'og:image" content="https://example.test/photo.jpg"' in response.body
        assert f'og:url" content="{STAGING_SITE}/p/listing55"' in response.body
        assert "abc12345" not in response.body and "PRIVATE_UNIT" not in response.body
        assert "http-equiv=" not in response.body
    assert requests == ["/"]


async def test_bad_hosting_page_is_never_cached():
    mock = httpx.MockTransport(lambda _: httpx.Response(200, text="No app here"))
    shell = HostedAppShell(STAGING_SITE, client_factory=lambda **options:
                          httpx.AsyncClient(transport=mock, **options))
    with pytest.raises(ValueError):
        await shell.html()
    assert not shell._html
