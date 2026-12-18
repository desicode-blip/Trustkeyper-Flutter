"""Composition root: initialize Firebase once, then register API modules."""

from backend.infrastructure.firebase.app import initializeApp


def build_exports():
    initializeApp()
    from backend.api.registry import endpoints
    from backend.api.transport import bind_export

    return {name: bind_export(name, endpoint) for name, endpoint in endpoints().items()}
