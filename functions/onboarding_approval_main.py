"""Entrypoint packaged as main.py for the one approval function on the live project."""
from backend.api.accounts import ENDPOINTS
from backend.api.transport import bind_export
from backend.infrastructure.firebase.app import initializeApp

initializeApp()
approveAfterOnboarding = bind_export("approveAfterOnboarding", ENDPOINTS["approveAfterOnboarding"])
