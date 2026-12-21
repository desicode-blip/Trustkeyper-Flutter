"""Explicit API module registry; duplicate public names are rejected at startup."""

from backend.api import (
    accounts,
    agreements,
    documents,
    email,
    finance,
    inspections,
    manager_callbacks,
    notifications,
    payments,
    properties,
    repairs,
    tenancy,
    tk2,
    visit_payments,
)

MODULES = (
    accounts,
    agreements,
    documents,
    email,
    finance,
    inspections,
    manager_callbacks,
    notifications,
    payments,
    properties,
    repairs,
    tenancy,
    tk2,
    visit_payments,
)


def endpoints():
    result = {}
    for module in MODULES:
        for name, endpoint in module.ENDPOINTS.items():
            if name in result:
                raise RuntimeError(f"Duplicate API registration: {name}")
            result[name] = endpoint
    return result
