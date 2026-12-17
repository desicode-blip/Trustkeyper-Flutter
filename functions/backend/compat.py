"""Native Python helpers preserving existing JSON, date and numeric contracts.

No JavaScript engine, subprocess or Node dependency is used by the backend.
The explicit undefined/null distinction is necessary for migrated optional
fields, strict validation and canonical agreement hashes.
"""

import asyncio
import base64
import builtins
import copy
import contextvars
import datetime as dt
import functools
import inspect
import json
import logging
import math
import re
import struct
import time
from urllib.parse import urlsplit


class Undefined:
    def __bool__(self):
        return False

    def __repr__(self):
        return "undefined"

    def __deepcopy__(self, memo):
        return self


UNDEFINED = Undefined()
CHAIN_STOP = Undefined()
NaN = float("nan")
_JS_WHITESPACE = "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


def nullish(value):
    return value is None or value is UNDEFINED


def truth(value):
    if nullish(value) or value is False:
        return False
    if isinstance(value, (int, float)):
        return value != 0 and not math.isnan(value)
    return value != "" if isinstance(value, str) else True


def string(value=UNDEFINED, *_):
    if value is UNDEFINED:
        return "undefined"
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        if isinstance(value, float):
            if math.isnan(value):
                return "NaN"
            if math.isinf(value):
                return "Infinity" if value > 0 else "-Infinity"
            if value.is_integer():
                return str(int(value))
        return str(value)
    if isinstance(value, (list, tuple)):
        return ",".join("" if nullish(v) else string(v) for v in value)
    if isinstance(value, dict):
        return "[object Object]"
    return str(value)


def number(value=UNDEFINED, *_):
    if isinstance(value, BigInt):
        return int(value)
    if isinstance(value, Date):
        return value.ms
    if value is UNDEFINED:
        return NaN
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    try:
        text = string(value).strip()
        if not text:
            return 0
        result = float(text)
        return int(result) if math.isfinite(result) and result.is_integer() else result
    except (ValueError, TypeError, OverflowError):
        return NaN


def typeof(value):
    if value is UNDEFINED:
        return "undefined"
    if value is None:
        return "object"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, BigInt):
        return "bigint"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return "function" if callable(value) else "object"


def strict_equal(a, b):
    if typeof(a) != typeof(b):
        return False
    if isinstance(a, (dict, list, tuple, set, Map, Set)):
        return a is b
    return a == b


def binary(operator, a, b):
    if operator in ("===", "!=="):
        result = strict_equal(a, b)
        return not result if operator == "!==" else result
    if operator in ("==", "!="):
        result = (nullish(a) and nullish(b)) or strict_equal(a, b)
        if not result and not nullish(a) and not nullish(b):
            result = number(a) == number(b)
        return not result if operator == "!=" else result
    if operator == "instanceof":
        return isinstance(a, b)
    if operator == "in":
        return string(a) in b if isinstance(b, dict) else 0 <= number(a) < len(b)
    if operator == "+" and (isinstance(a, str) or isinstance(b, str)):
        return string(a) + string(b)
    big = isinstance(a, BigInt) and isinstance(b, BigInt)
    if operator in ("<", "<=", ">", ">=") and isinstance(a, str) and isinstance(b, str):
        x, y = a, b
    else:
        x, y = number(a), number(b)
    if operator == "+":
        return BigInt(x + y) if big else x + y
    if operator == "-":
        return BigInt(x - y) if big else x - y
    if operator == "*":
        return BigInt(x * y) if big else x * y
    if operator == "/":
        if big:
            return BigInt(
                (abs(int(x)) // abs(int(y))) * (-1 if (x < 0) != (y < 0) else 1)
            )
        return x / y if y else (NaN if not x else math.copysign(float("inf"), x))
    if operator == "%":
        if big:
            return BigInt((abs(int(x)) % abs(int(y))) * (-1 if x < 0 else 1))
        return math.fmod(x, y) if y else NaN
    if operator == "**":
        return x**y
    if operator == "<":
        return x < y
    if operator == "<=":
        return x <= y
    if operator == ">":
        return x > y
    if operator == ">=":
        return x >= y
    if operator == "|":
        return int(x) | int(y)
    if operator == "&":
        return int(x) & int(y)
    if operator == ">>":
        return int(x) >> int(y)
    if operator == ">>>":
        return (int(x) & 0xFFFFFFFF) >> int(y)
    if operator == "<<":
        return int(x) << int(y)
    raise NotImplementedError(operator)


def unary(operator, value):
    if operator == "!":
        return not truth(value)
    if operator == "typeof":
        return typeof(value)
    if operator == "+":
        return number(value)
    if operator == "-":
        return -number(value)
    if operator == "~":
        return ~int(number(value))
    if operator == "void":
        return UNDEFINED
    raise NotImplementedError(operator)


class Spread:
    def __init__(self, value):
        self.value = value


def array(values):
    result = []
    for value in values:
        result.extend(iterable(value.value)) if isinstance(
            value, Spread
        ) else result.append(value)
    return result


def iterable(value):
    if isinstance(value, Map):
        return list(value.data.items())
    if isinstance(value, Set):
        return list(value.data)
    return value


def obj(*values):
    result = {}
    for value in values:
        if nullish(value):
            continue
        if isinstance(value, dict):
            result.update({string(k): v for k, v in value.items()})
        elif isinstance(value, (str, list, tuple)):
            result.update({str(i): v for i, v in enumerate(value)})
        else:
            result.update(vars(value))
    return result


def object_without(value, used):
    return {k: v for k, v in value.items() if k not in used}


def array_slice(value, start=0, end=UNDEFINED, *_):
    return value[int(start) : None if end is UNDEFINED else int(end)]


def string_slice(value, start=0, end=UNDEFINED, *_):
    encoded = value.encode("utf-16-le", errors="surrogatepass")
    units = len(encoded) // 2

    def offset(index):
        index = int(index)
        return max(units + index, 0) if index < 0 else min(index, units)

    first = offset(start)
    last = units if end is UNDEFINED else offset(end)
    return encoded[first * 2 : max(first, last) * 2].decode(
        "utf-16-le", errors="surrogatepass"
    )


def call(function, *args):
    if function is CHAIN_STOP:
        return CHAIN_STOP
    if not callable(function):
        raise TypeError("The operation is not callable.")
    return function(*args)


construct = call


def optional_call(function, *args):
    return CHAIN_STOP if nullish(function) else call(function, *args)


def chain_end(value):
    return UNDEFINED if value is CHAIN_STOP else value


String = string
Number = number
Boolean = lambda value=UNDEFINED, *_: truth(value)


class BigInt(int):
    def __new__(cls, value=0):
        return int.__new__(cls, int(number(value)))


_this = contextvars.ContextVar("backend_method_receiver", default=UNDEFINED)


def this_value():
    return _this.get()


def _bound(function, receiver):
    def run(*args):
        token = _this.set(receiver)
        try:
            return function(*args)
        finally:
            _this.reset(token)

    return run


structuredClone = copy.deepcopy


class DomainError(Exception):
    def __init__(self, code=UNDEFINED, message=UNDEFINED):
        self.code = code
        self.message = string(message)
        self.name = type(self).__name__
        super().__init__(self.message)


class Error(Exception):
    def __init__(self, message=""):
        self.message = string(message)
        self.name = "Error"
        super().__init__(self.message)


def as_exception(value):
    if isinstance(value, BaseException):
        return value
    result = Error("Operation failed.")
    for key, entry in obj(value).items():
        setattr(result, key, entry)
    return result


def assign(target, key, value, operator="="):
    if operator != "=":
        value = binary(operator[:-1], get(target, key), value)
    if isinstance(target, dict):
        target[string(key)] = value
    elif isinstance(target, (list, bytearray)):
        target[int(key)] = value
    else:
        setattr(target, string(key), value)
    return value


def update(target, key, delta, prefix):
    previous = get(target, key)
    result = assign(target, key, binary("+", previous, delta))
    return result if prefix else previous


def update_local(previous, current):
    return previous


def delete(target, key):
    if isinstance(target, dict):
        target.pop(string(key), None)
    else:
        delattr(target, string(key))
    return True


class Map:
    def __init__(self, entries=()):
        self.data = dict(iterable(entries))

    def get(self, key, *_):
        return self.data.get(key, UNDEFINED)

    def set(self, key, value, *_):
        self.data[key] = value
        return self

    def has(self, key, *_):
        return key in self.data

    def delete(self, key, *_):
        had = key in self.data
        self.data.pop(key, None)
        return had

    def clear(self, *_):
        self.data.clear()

    def values(self, *_):
        return list(self.data.values())

    def entries(self, *_):
        return list(self.data.items())

    def keys(self, *_):
        return list(self.data)


class Set:
    def __init__(self, entries=()):
        self.data = []
        for entry in iterable(entries):
            self.add(entry)

    def add(self, value, *_):
        if not self.has(value):
            self.data.append(value)
        return self

    def has(self, value, *_):
        return any(strict_equal(value, entry) for entry in self.data)


class Buffer(bytearray):
    @staticmethod
    def from_(value, encoding="utf8", *_):
        if isinstance(value, str):
            if encoding == "hex":
                return Buffer(bytes.fromhex(value))
            if encoding in ("base64", "base64url"):
                return Buffer(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)))
            return Buffer(
                value.encode("utf-8" if encoding in ("utf8", "utf-8") else encoding)
            )
        return Buffer(value)

    @staticmethod
    def alloc(length, fill=0, *_):
        return Buffer(bytes([fill]) * length)

    @staticmethod
    def concat(values, *_):
        return Buffer(b"".join(values))

    def toString(self, encoding="utf8", start=0, end=UNDEFINED, *_):
        value = bytes(self[int(start) : None if end is UNDEFINED else int(end)])
        if encoding == "hex":
            return value.hex()
        if encoding in ("base64", "base64url"):
            return (
                base64.urlsafe_b64encode(value).decode().rstrip("=")
                if encoding == "base64url"
                else base64.b64encode(value).decode()
            )
        return value.decode(
            "utf-8" if encoding in ("utf8", "utf-8") else encoding, errors="replace"
        )

    def subarray(self, start=0, end=UNDEFINED, *_):
        return Buffer(self[start : None if end is UNDEFINED else end])

    def equals(self, other, *_):
        return bytes(self) == bytes(other)

    def write(self, value, offset=0, encoding="utf8", *_):
        data = Buffer.from_(value, encoding)
        self[offset : offset + len(data)] = data
        return len(data)


class Regex:
    def __init__(self, pattern, flags=""):
        self.pattern = string(pattern)
        self.flags = flags
        self.regex = re.compile(
            _regex_pattern(self.pattern),
            (re.I if "i" in flags else 0) | (re.M if "m" in flags else 0),
        )

    def test(self, text, *_):
        return self.regex.search(string(text)) is not None

    def exec(self, text, *_):
        match = self.regex.search(string(text))
        return [match[0], *match.groups()] if match else None


RegExp = Regex


def _regex_pattern(pattern):
    # JavaScript identifiers/digits are ASCII even when Python's defaults are
    # Unicode. Keep JS whitespace semantics without widening document IDs.
    result = []
    in_class = False
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "\\" and index + 1 < len(pattern):
            escaped = pattern[index + 1]
            if escaped in ("w", "d"):
                replacement = "A-Za-z0-9_" if escaped == "w" else "0-9"
                result.append(replacement if in_class else "[" + replacement + "]")
            elif escaped == "s":
                result.append(
                    _JS_WHITESPACE if in_class else "[" + _JS_WHITESPACE + "]"
                )
            else:
                result.append("\\" + escaped)
            index += 2
            continue
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        result.append(char)
        index += 1
    return "".join(result)


def _replace(text, pattern, replacement):
    if isinstance(pattern, Regex):

        def replace_match(match):
            if callable(replacement):
                return string(
                    call(replacement, match[0], *match.groups(), match.start(), text)
                )
            return re.sub(
                r"\$(\d+|&)",
                lambda item: (
                    match[0] if item[1] == "&" else (match[int(item[1])] or "")
                ),
                string(replacement),
            )

        return pattern.regex.sub(
            replace_match, text, count=0 if "g" in pattern.flags else 1
        )
    return text.replace(string(pattern), string(replacement), 1)


class Date:
    def __init__(self, value=UNDEFINED, *_):
        self.ms = (
            self.now()
            if value is UNDEFINED
            else self.parse(value)
            if isinstance(value, str)
            else number(value)
        )

    @staticmethod
    def now(*_):
        return int(time.time() * 1000)

    @staticmethod
    def parse(value, *_):
        try:
            value = dt.datetime.fromisoformat(string(value).replace("Z", "+00:00"))
            if value.tzinfo is None:
                value = value.replace(tzinfo=dt.timezone.utc)
            return int(value.timestamp() * 1000)
        except (ValueError, OverflowError):
            return NaN

    @staticmethod
    def UTC(year, month=0, day=1, hour=0, minute=0, second=0, *_):
        y, m = int(year) + int(month) // 12, int(month) % 12 + 1
        return int(
            (
                dt.datetime(y, m, 1, tzinfo=dt.timezone.utc)
                + dt.timedelta(
                    days=int(day) - 1, hours=hour, minutes=minute, seconds=second
                )
            ).timestamp()
            * 1000
        )

    def value(self):
        return dt.datetime.fromtimestamp(self.ms / 1000, dt.timezone.utc)

    def getTime(self, *_):
        return self.ms

    def toISOString(self, *_):
        return self.value().isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def getUTCFullYear(self, *_):
        return self.value().year

    def getUTCMonth(self, *_):
        return self.value().month - 1

    def getUTCDate(self, *_):
        return self.value().day

    def setTime(self, ms, *_):
        self.ms = ms
        return ms

    def setUTCMonth(self, month, *_):
        current = self.value()
        self.ms = self.UTC(
            current.year,
            month,
            current.day,
            current.hour,
            current.minute,
            current.second,
        )
        return self.ms

    def setUTCDate(self, day, *_):
        current = self.value()
        self.ms = self.UTC(
            current.year,
            current.month - 1,
            day,
            current.hour,
            current.minute,
            current.second,
        )
        return self.ms


class URL:
    def __init__(self, value, base=UNDEFINED):
        if base is not UNDEFINED:
            from urllib.parse import urljoin

            value = urljoin(string(base), value)
        parsed = urlsplit(value)
        if not parsed.scheme or (not parsed.netloc and parsed.scheme != "file"):
            raise ValueError("Invalid URL")
        self.protocol = parsed.scheme + ":"
        self.hostname = parsed.hostname or ""
        self.pathname = parsed.path or "/"
        self.username = parsed.username or ""
        self.password = parsed.password or ""
        self.port = str(parsed.port) if parsed.port else ""


class Promise:
    def __init__(self, value):
        if callable(value):
            future = asyncio.get_running_loop().create_future()

            def fulfilled(result=UNDEFINED, *_):
                if not future.done():
                    future.set_result(result)

            def rejected(error, *_):
                if not future.done():
                    future.set_exception(error)

            value(fulfilled, rejected)
            value = future
        self.task = asyncio.ensure_future(resolve(value))

    def __await__(self):
        return self.task.__await__()

    def then(self, callback, *_):
        async def run():
            return await resolve(call(callback, await self))

        return Promise(run())

    def catch(self, callback, *_):
        async def run():
            try:
                return await self
            except Exception as error:
                return await resolve(call(callback, error))

        return Promise(run())

    @staticmethod
    def resolve(value=UNDEFINED, *_):
        return Promise(value)

    @staticmethod
    def all(values, *_):
        async def run():
            return list(await asyncio.gather(*(resolve(v) for v in values)))

        return Promise(run())

    @staticmethod
    def allSettled(values, *_):
        async def run():
            result = await asyncio.gather(
                *(resolve(v) for v in values), return_exceptions=True
            )
            return [
                {"status": "rejected", "reason": v}
                if isinstance(v, BaseException)
                else {"status": "fulfilled", "value": v}
                for v in result
            ]

        return Promise(run())


async def resolve(value):
    while inspect.isawaitable(value):
        value = await value
    return value


def async_function(function):
    @functools.wraps(function)
    def run(*args):
        return Promise(function(*args))

    return run


def _clean_json(value, in_array=False):
    if value is UNDEFINED:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, Date):
        return value.toISOString()
    if hasattr(value, "toJSON"):
        return _clean_json(value.toJSON())
    if isinstance(value, dict):
        return {str(k): _clean_json(v) for k, v in value.items() if v is not UNDEFINED}
    if isinstance(value, (list, tuple)):
        return [_clean_json(v, True) for v in value]
    return value


JSON = {
    "stringify": lambda value, *_: json.dumps(
        _clean_json(value), ensure_ascii=False, separators=(",", ":")
    ),
    "parse": lambda value, *_: json.loads(string(value)),
}
Object = {
    "keys": lambda value, *_: list(obj(value)),
    "values": lambda value, *_: list(obj(value).values()),
    "entries": lambda value, *_: [list(item) for item in obj(value).items()],
    "fromEntries": lambda values, *_: dict(iterable(values)),
    "hasOwn": lambda value, key, *_: string(key) in obj(value),
}


def _object_assign(target, *values):
    for key, value in obj(*values).items():
        assign(target, key, value)
    return target


Object["assign"] = _object_assign


def _array_from(values, mapper=UNDEFINED, *_):
    if isinstance(values, dict) and "length" in values:
        values = [values.get(str(i), UNDEFINED) for i in range(int(values["length"]))]
    return (
        list(iterable(values))
        if mapper is UNDEFINED
        else [call(mapper, v, i) for i, v in enumerate(iterable(values))]
    )


Array = {"isArray": lambda value, *_: isinstance(value, list), "from": _array_from}
Math = {
    "min": lambda *v: min(v),
    "max": lambda *v: max(v),
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "round": lambda x: math.floor(x + 0.5),
    "trunc": math.trunc,
}


class AbortSignal:
    def __init__(self, timeout):
        self.seconds = number(timeout) / 1000

    @staticmethod
    def timeout(ms, *_):
        return AbortSignal(ms)


Uint8Array = Buffer


def _integer(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, (bool, BigInt))
        and math.isfinite(value)
        and int(value) == value
    )


def _indian_number(value):
    text = string(number(value))
    integer, dot, decimal = text.partition(".")
    if len(integer) > 3:
        tail, head = integer[-3:], integer[:-3]
        groups = []
        while head:
            groups.insert(0, head[-2:])
            head = head[:-2]
        integer = ",".join(groups + [tail])
    return integer + (dot + decimal if dot else "")


def _identifier_compare(left, right):
    # The only service uses of localeCompare are allocation tie-breaks on
    # validated ASCII person IDs. Preserve default ICU ordering (punctuation,
    # digits, letters; lowercase first), rather than Python code-point order.
    def key(value):
        primary = []
        case = []
        for char in value:
            if char == "_":
                primary.append(0)
            elif char == "-":
                primary.append(1)
            elif "0" <= char <= "9":
                primary.append(2 + ord(char) - ord("0"))
            else:
                primary.append(12 + ord(char.lower()) - ord("a"))
            case.append(1 if char.isupper() else 0)
        return tuple(primary), tuple(case)

    first, second = key(left), key(right)
    return (first > second) - (first < second)


def get(target, key, optional=False):
    if target is CHAIN_STOP:
        return CHAIN_STOP
    if nullish(target):
        if optional:
            return CHAIN_STOP
        raise TypeError("Cannot read a field of a missing value.")
    key = string(key)
    if isinstance(target, dict):
        value = target.get(key, UNDEFINED)
        return _bound(value, target) if inspect.isfunction(value) else value
    if target is Number:
        return {
            "isSafeInteger": lambda v, *_: _integer(v) and abs(v) <= 9007199254740991,
            "isInteger": lambda v, *_: _integer(v),
            "isFinite": lambda v, *_: (
                isinstance(v, (int, float))
                and not isinstance(v, bool)
                and math.isfinite(v)
            ),
            "MAX_SAFE_INTEGER": 9007199254740991,
        }.get(key, UNDEFINED)
    if target is Buffer and key == "from":
        return Buffer.from_
    if target is Buffer and key == "isBuffer":
        return lambda value, *_: isinstance(value, Buffer)
    if key == "size" and isinstance(target, (Map, Set)):
        return len(target.data)
    if key == "length" and isinstance(target, (str, list, tuple, bytes, bytearray)):
        if isinstance(target, str):
            return len(target.encode("utf-16-le", errors="surrogatepass")) // 2
        return len(target)
    if key.lstrip("-").isdigit() and isinstance(
        target, (list, tuple, str, bytes, bytearray)
    ):
        index = int(key)
        return target[index] if 0 <= index < len(target) else UNDEFINED
    if key == "toString":
        if isinstance(target, Buffer):
            return target.toString
        return lambda *_: string(target)
    if isinstance(target, str):
        methods = {
            "trim": lambda *_: target.strip(_JS_WHITESPACE),
            "toLowerCase": lambda *_: target.lower(),
            "toUpperCase": lambda *_: target.upper(),
            "includes": lambda text, *_: string(text) in target,
            "startsWith": lambda text, *_: target.startswith(string(text)),
            "endsWith": lambda text, *_: target.endswith(string(text)),
            "slice": lambda start=0, end=UNDEFINED, *_: string_slice(
                target, start, end
            ),
            "split": lambda separator=UNDEFINED, *_: (
                [target]
                if separator is UNDEFINED
                else list(target)
                if separator == ""
                else target.split(string(separator))
            ),
            "padStart": lambda length, fill=" ", *_: (
                (string(fill) * max(0, int(length) - len(target)))[
                    : max(0, int(length) - len(target))
                ]
                + target
            ),
            "repeat": lambda count, *_: target * int(count),
            "replace": lambda pattern, value, *_: _replace(target, pattern, value),
            "localeCompare": lambda other, *_: _identifier_compare(target, other),
            "indexOf": lambda value, *_: target.find(string(value)),
            "match": lambda pattern, *_: (
                pattern if isinstance(pattern, Regex) else Regex(pattern)
            ).exec(target),
            "matchAll": lambda pattern, *_: [
                [m[0], *m.groups()] for m in pattern.regex.finditer(target)
            ],
        }
        if key in methods:
            return methods[key]
    if isinstance(target, (int, float)) and key == "toLocaleString":
        return lambda *_: _indian_number(target)
    if isinstance(target, list):

        def push(*values):
            target.extend(values)
            return len(target)

        def sort(compare=UNDEFINED, *_):
            target.sort(
                key=(lambda v: string(v))
                if compare is UNDEFINED
                else functools.cmp_to_key(lambda a, b: int(call(compare, a, b)))
            )
            return target

        def splice(start, count=UNDEFINED, *values):
            stop = len(target) if count is UNDEFINED else start + count
            removed = target[start:stop]
            target[start:stop] = list(values)
            return removed

        methods = {
            "map": lambda callback, *_: [
                call(callback, v, i, target) for i, v in enumerate(target)
            ],
            "filter": lambda callback, *_: [
                v for i, v in enumerate(target) if truth(call(callback, v, i, target))
            ],
            "find": lambda callback, *_: next(
                (
                    v
                    for i, v in enumerate(target)
                    if truth(call(callback, v, i, target))
                ),
                UNDEFINED,
            ),
            "some": lambda callback, *_: any(
                truth(call(callback, v, i, target)) for i, v in enumerate(target)
            ),
            "every": lambda callback, *_: all(
                truth(call(callback, v, i, target)) for i, v in enumerate(target)
            ),
            "includes": lambda value, *_: any(strict_equal(value, v) for v in target),
            "indexOf": lambda value, *_: next(
                (i for i, v in enumerate(target) if strict_equal(value, v)), -1
            ),
            "slice": lambda start=0, end=UNDEFINED, *_: array_slice(target, start, end),
            "at": lambda index, *_: (
                target[int(index)]
                if -len(target) <= int(index) < len(target)
                else UNDEFINED
            ),
            "reduce": lambda callback, initial=UNDEFINED, *_: functools.reduce(
                lambda a, pair: call(callback, a, pair[1], pair[0], target),
                enumerate(target if initial is not UNDEFINED else target[1:]),
                target[0] if initial is UNDEFINED else initial,
            ),
            "flatMap": lambda callback, *_: [
                x for i, v in enumerate(target) for x in call(callback, v, i, target)
            ],
            "join": lambda separator=",", *_: string(separator).join(
                "" if nullish(v) else string(v) for v in target
            ),
            "push": push,
            "pop": lambda *_: target.pop() if target else UNDEFINED,
            "shift": lambda *_: target.pop(0) if target else UNDEFINED,
            "sort": sort,
            "splice": splice,
            "concat": lambda *values: (
                target
                + array([Spread(v) if isinstance(v, list) else v for v in values])
            ),
            "forEach": lambda callback, *_: (
                [call(callback, v, i, target) for i, v in enumerate(target)]
                and UNDEFINED
            ),
        }
        if key in methods:
            return methods[key]
    if isinstance(target, Buffer) and re.fullmatch(
        r"(read|write)UInt(16|32)(BE|LE)", key
    ):
        match = re.fullmatch(r"(read|write)UInt(16|32)(BE|LE)", key)
        fmt = (">" if match[3] == "BE" else "<") + ("H" if match[2] == "16" else "I")
        if match[1] == "read":
            return lambda offset, *_: struct.unpack_from(fmt, target, offset)[0]
        return lambda value, offset=0, *_: struct.pack_into(fmt, target, offset, value)
    if isinstance(target, Buffer) and key == "includes":
        return lambda value, *_: bytes(value) in bytes(target)
    if isinstance(target, (list, tuple)) and key == "entries":
        return lambda *_: list(enumerate(target))
    return getattr(target, key, UNDEFINED)


async def fetch(url, options=UNDEFINED, *_):
    import httpx

    options = {} if options is UNDEFINED else options
    signal = options.get("signal", 20)
    async with httpx.AsyncClient(
        timeout=signal.seconds if isinstance(signal, AbortSignal) else signal,
        follow_redirects=False,
    ) as client:
        response = await client.request(
            options.get("method", "GET"),
            url,
            headers=options.get("headers"),
            content=options.get("body"),
        )
    return {
        "ok": 200 <= response.status_code < 300,
        "status": response.status_code,
        "json": lambda *_: response.json(),
        "text": lambda *_: response.text,
    }


def pdf_module():
    from backend import pdf

    return {
        name: getattr(pdf, name)
        for name in [
            "PDFDocument",
            "pushGraphicsState",
            "popGraphicsState",
            "concatTransformationMatrix",
        ]
    }


MODULE_URL = {"url": "file:///test/placeholder"}
console = {
    "error": lambda *values: logging.getLogger("trustkeyper").error(
        " ".join(string(v) for v in values)
    )
}
