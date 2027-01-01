"""Entrypoint packaged as main.py for the admin portal release on the live project."""
from backend.api.admin_portal import ENDPOINTS
from backend.api.transport import bind_export
from backend.infrastructure.firebase.app import initializeApp

initializeApp()
globals().update({name: bind_export(name, endpoint) for name, endpoint in ENDPOINTS.items()})
