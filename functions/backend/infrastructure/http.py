"""Bounded HTTP transport shared by payment/email provider adapters."""

from urllib.parse import urlsplit
from backend.shared.compat import AbortSignal, UNDEFINED
from backend.shared.diagnostics import provider_event


async def fetch(url, options=UNDEFINED, *_):
    import httpx

    options = {} if options is UNDEFINED else options
    signal = options.get("signal", 20)
    host = urlsplit(url).hostname
    provider = {"api.resend.com": "resend", "api.razorpay.com": "razorpay"}.get(
        host, "external"
    )
    try:
        async with httpx.AsyncClient(
            timeout=signal.seconds if isinstance(signal, AbortSignal) else signal,
            follow_redirects=False,
        ) as client:
            response = await client.request(
                options.get("method", "GET"),
                url,
                headers=options.get("headers"),
                content=options.get("body"),
            )
    except Exception as error:
        provider_event(provider, error_type=type(error).__name__)
        raise
    if not 200 <= response.status_code < 300:
        provider_event(provider, status=response.status_code)
    return {
        "ok": 200 <= response.status_code < 300,
        "status": response.status_code,
        "json": lambda *_: response.json(),
        "text": lambda *_: response.text,
    }
