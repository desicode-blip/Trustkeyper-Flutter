"""Pytest registration and assertions for the migrated characterization cases."""

import inspect
import sys
import re
from pathlib import Path
import pytest
from backend.shared.compat import UNDEFINED, Regex, get, nullish, resolve, strict_equal, truth


def test(title, handler):
    namespace = sys.modules[handler.__module__].__dict__

    async def case():
        await resolve(handler())

    name = "test_" + re.sub(r"[^a-zA-Z0-9]+", "_", title).strip("_")
    original = name
    number = 1
    while name in namespace:
        number += 1
        name = original + "_" + str(number)
    case.__name__ = name
    case.__doc__ = title
    namespace[name] = pytest.mark.asyncio(case)


test.__test__ = False


def _equal(left, right, *_):
    assert strict_equal(left, right), f"{left!r} != {right!r}"


def _deep_equal(left, right, *_):
    assert left == right, f"{left!r} != {right!r}"


def _not_equal(left, right, *_):
    assert not strict_equal(left, right)


def _match(left, pattern, *_):
    assert pattern.test(left), f"{left!r} does not match {pattern.pattern!r}"


def _does_not_match(left, pattern, *_):
    assert not pattern.test(left), f"{left!r} matches {pattern.pattern!r}"


def _check_error(error, expected):
    if expected is UNDEFINED:
        return
    if isinstance(expected, dict):
        for key, value in expected.items():
            _equal(get(error, key), value)
    elif isinstance(expected, Regex):
        assert expected.test(str(error))
    elif isinstance(expected, type):
        assert isinstance(error, expected)
    elif callable(expected):
        assert truth(expected(error))


async def _rejects(value, expected=UNDEFINED, *_):
    try:
        await resolve(value() if callable(value) else value)
    except Exception as error:
        _check_error(error, expected)
    else:
        raise AssertionError("Expected operation to reject.")


def _throws(value, expected=UNDEFINED, *_):
    try:
        value()
    except Exception as error:
        _check_error(error, expected)
    else:
        raise AssertionError("Expected operation to throw.")


def _does_not_throw(value, *_):
    value()


class Assertions:
    ok = staticmethod(
        lambda value, message=None, *_: _equal(truth(value), True, message)
    )
    equal = staticmethod(_equal)
    deepEqual = staticmethod(_deep_equal)
    notEqual = staticmethod(_not_equal)
    match = staticmethod(_match)
    doesNotMatch = staticmethod(_does_not_match)
    rejects = staticmethod(_rejects)
    throws = staticmethod(_throws)
    doesNotThrow = staticmethod(_does_not_throw)

    def __call__(self, condition, message=None, *_):
        assert truth(condition), message


assertions = Assertions()


def readFileSync(path, encoding="utf8", *_):
    return (
        Path(__file__)
        .resolve()
        .parents[3]
        .joinpath("database/storage.rules")
        .read_text(encoding="utf-8")
    )
