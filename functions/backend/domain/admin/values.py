"""Small safe readers for saved records of any age."""

import re

from backend.domain.payments.finance.model import digest, record  # noqa: F401 (shared by the admin modules)


def text(value):
    return value.strip() if isinstance(value, str) else ""


def whole(value):
    return value if type(value) is int else 0


def listed(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def ms(value):
    if type(value) in (int, float):
        return int(value)
    return value.toMillis() if hasattr(value, "toMillis") else 0


def last_ten(phone):
    digits = re.sub(r"\D", "", text(phone))
    return digits[-10:] if len(digits) >= 10 else ""


def group(rows, key, always=()):
    """`always` adds empty groups for keys without rows."""
    result = {name: [] for name in always}
    for row in rows:
        result.setdefault(row.get(key), []).append(row)
    return result
