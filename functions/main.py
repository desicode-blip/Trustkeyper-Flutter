"""Firebase Functions: Python entrypoint, preserving all existing API names."""

from backend.bootstrap import build_exports

globals().update(build_exports())
