"""Firebase Functions: Python entrypoint, preserving all existing API names."""

from backend import index
from backend.firebase_bridge import Endpoint, bind_export

for _name, _endpoint in vars(index).copy().items():
    if isinstance(_endpoint, Endpoint):
        globals()[_name] = bind_export(_name, _endpoint)
