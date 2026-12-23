"""Explicit API module registry; duplicate public names are rejected at startup."""

import os

from backend.api import (
    accounts,
    admin_portal,
    agreements,
    documents,
    email,
    finance,
    inspections,
    live_finance,
    manager_callbacks,
    notifications,
    payments,
    properties,
    reminders,
    repairs,
    tenancy,
    tk2,
    visit_payments,
)

MODULES = (
    accounts,
    admin_portal,
    agreements,
    documents,
    email,
    finance,
    inspections,
    manager_callbacks,
    notifications,
    payments,
    properties,
    reminders,
    repairs,
    tenancy,
    tk2,
    visit_payments,
)


def endpoints():
    result = live_finance.endpoints(os.environ)
    for module in MODULES:
        for name, endpoint in module.ENDPOINTS.items():
            if name in result:
                raise RuntimeError(f"Duplicate API registration: {name}")
            result[name] = endpoint
    return result
