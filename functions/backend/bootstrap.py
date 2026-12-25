"""Composition root: initialize Firebase once, then register API modules."""

import os

from backend.api.tk2_environment import PRODUCTION, sandbox, target
from backend.infrastructure.firebase.app import initializeApp


def build_exports():
    project = target(os.environ)
    if project != PRODUCTION and not sandbox(os.environ):
        raise RuntimeError("Missing or inconsistent Firebase deployment target")
    if initializeApp().project_id != project:
        raise RuntimeError("Firebase application does not match deployment target")
    from backend.api.registry import endpoints
    from backend.api.transport import bind_export

    return {name: bind_export(name, endpoint) for name, endpoint in endpoints().items()}
