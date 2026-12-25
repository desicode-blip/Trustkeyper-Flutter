"""Entrypoint packaged as main.py for the isolated production visit release."""
import os

from backend.api.live_visits import endpoints
from backend.api.transport import bind_export
from backend.infrastructure.firebase.app import initializeApp

initializeApp()
globals().update({name: bind_export(name, endpoint) for name, endpoint in endpoints(os.environ).items()})
