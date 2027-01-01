"""Entrypoint packaged as main.py for the owner page on the production project.

Only readOwnerHomes, in its own codebase, so a release never touches the
other production functions. See docs/owner-page-release.md.
"""
from backend.api.owner_homes import ENDPOINTS
from backend.api.transport import bind_export
from backend.infrastructure.firebase.app import initializeApp

initializeApp()
globals().update({name: bind_export(name, endpoint) for name, endpoint in ENDPOINTS.items()})
