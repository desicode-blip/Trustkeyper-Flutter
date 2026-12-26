"""Isolated deployment source for the production Route webhook only."""
import os

from backend.api.route_webhook import endpoints
from backend.api.transport import bind_export
from backend.infrastructure.firebase.app import initializeApp

initializeApp()
globals().update({name: bind_export(name, endpoint) for name, endpoint in endpoints(os.environ).items()})
