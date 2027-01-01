"""Explicit API module registry; duplicate public names are rejected at startup."""

import os
from dataclasses import replace

from backend.api.tk2_environment import reminders_enabled, sandbox

from backend.api import (
    accounts,
    admin_portal,
    owner_homes,
    owner_links,
    agreements,
    direct_rent,
    documents,
    email,
    finance,
    inspections,
    live_finance,
    live_visits,
    manager_callbacks,
    notifications,
    payments,
    properties,
    reminders,
    repairs,
    route_webhook,
    tenancy,
    tk2,
    visit_payments,
)

MODULES = (
    accounts,
    admin_portal,
    owner_homes,
    owner_links,
    agreements,
    direct_rent,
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
    result.update(live_visits.endpoints(os.environ))
    result.update(route_webhook.endpoints(os.environ))
    for module in MODULES:
        # Never publish Test checkout, synthetic ledger tools or their timers
        # into production. Existing deployed functions require separate review.
        if module in (finance, visit_payments, payments) and not sandbox(os.environ):
            continue
        if module is direct_rent and not direct_rent.enabled(os.environ, sandbox(os.environ)):
            continue
        if module is reminders and not reminders_enabled(os.environ):
            continue
        for name, endpoint in module.ENDPOINTS.items():
            if name in result:
                raise RuntimeError(f"Duplicate API registration: {name}")
            if module is reminders and endpoint.kind == "schedule":
                endpoint = replace(endpoint, settings={**endpoint.settings, **reminders.worker_settings()})
            result[name] = endpoint
    return result
