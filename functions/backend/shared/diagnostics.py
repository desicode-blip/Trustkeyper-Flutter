"""Safe request correlation and code locations; never dump payloads or locals."""

from contextlib import contextmanager
from contextvars import ContextVar
import json
import logging
from pathlib import Path
import traceback
from uuid import uuid4

_context = ContextVar("trustkeyper_request", default=None)
_logger = logging.getLogger("trustkeyper")
_source_root = Path(__file__).resolve().parents[2]


@contextmanager
def request_scope(function):
    context = {"request_id": uuid4().hex, "function": function}
    token = _context.set(context)
    try:
        yield context
    finally:
        _context.reset(token)


def report_failure(error, operation):
    locations = []
    for frame in traceback.extract_tb(error.__traceback__)[-5:]:
        path = Path(frame.filename)
        try:
            label = path.resolve().relative_to(_source_root).as_posix()
        except ValueError:
            label = path.name
        locations.append(f"{label}:{frame.lineno}")
    event = {
        **(_context.get() or {}),
        "operation": operation,
        "error_type": type(error).__name__,
        "locations": locations,
    }
    _logger.error(json.dumps(event, separators=(",", ":")))


def provider_event(provider, *, status=None, error_type=None):
    """Transport diagnostics with an explicit field allowlist."""
    event = {
        **(_context.get() or {}),
        "operation": "provider.request",
        "provider": provider,
    }
    if isinstance(status, int):
        event["http_status"] = status
    if error_type is not None:
        event["error_type"] = error_type
    _logger.warning(json.dumps(event, separators=(",", ":")))
