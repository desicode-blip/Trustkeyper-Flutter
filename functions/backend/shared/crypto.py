"""Cryptographic operations using Python's audited standard library primitives."""

import hashlib
import hmac
import secrets
import uuid
from backend.shared.compat import Buffer, string


class Digest:
    def __init__(self, algorithm, key=None):
        self.digestor = (
            hmac.new(
                bytes(key)
                if isinstance(key, (bytes, bytearray))
                else string(key).encode(),
                digestmod=algorithm,
            )
            if key is not None
            else hashlib.new(algorithm)
        )

    def update(self, value, *_):
        self.digestor.update(
            bytes(value)
            if isinstance(value, (bytes, bytearray))
            else string(value).encode()
        )
        return self

    def digest(self, encoding=None, *_):
        value = Buffer(self.digestor.digest())
        return value.toString(encoding) if encoding else value


def createHash(algorithm, *_):
    return Digest(algorithm)


def createHmac(algorithm, key, *_):
    return Digest(algorithm, key)


def randomUUID(*_):
    return str(uuid.uuid4())


def randomInt(start, stop=None, *_):
    if stop is None:
        start, stop = 0, start
    return start + secrets.randbelow(stop - start)


def randomBytes(length, *_):
    return Buffer(secrets.token_bytes(length))


def timingSafeEqual(left, right, *_):
    return hmac.compare_digest(bytes(left), bytes(right))
