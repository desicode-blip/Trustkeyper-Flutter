"""Python port of email-otp.js; callable/data contracts preserved."""

from backend.shared.compat import *


def nextRate(
    previous=UNDEFINED,
    timestamp=UNDEFINED,
    interval=UNDEFINED,
    limit=UNDEFINED,
    *_extra,
):
    current = (
        previous
        if truth(
            (
                binary(
                    "<",
                    binary("-", timestamp, get(previous, "startedAt", False)),
                    interval,
                )
                if truth(_v1 := previous)
                else _v1
            )
        )
        else obj({"startedAt": timestamp}, {"count": 0})
    )
    if truth(binary(">=", get(current, "count", False), limit)):
        raise as_exception(
            construct(
                OtpError,
                "resource-exhausted",
                "Too many requests. Please try again later.",
            )
        )
    return obj(
        {"startedAt": get(current, "startedAt", False)},
        {"count": binary("+", get(current, "count", False), 1)},
    )
    return UNDEFINED


from backend.shared.crypto import createHmac, randomInt, randomUUID, timingSafeEqual

lifetimeMs = binary("*", binary("*", 5, 60), 1000)
hourMs = binary("*", binary("*", 60, 60), 1000)


class OtpError(DomainError):
    pass


def normalizeEmail(value=UNDEFINED, *_extra):
    if truth(
        (
            _v3
            if truth(
                _v3 := (
                    _v2
                    if truth(_v2 := binary("!==", unary("typeof", value), "string"))
                    else binary(">", get(value, "length", False), 254)
                )
            )
            else unary(
                "!",
                call(
                    get(Regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", ""), "test", False),
                    call(get(value, "trim", False)),
                ),
            )
        )
    ):
        raise as_exception(
            construct(OtpError, "invalid-argument", "Enter a valid email address.")
        )
    return call(get(call(get(value, "trim", False)), "toLowerCase", False))
    return UNDEFINED


def createEmailOtpService(_arg4=UNDEFINED, *_extra):
    _v5 = _arg4
    store = get(_v5, "store")
    sendMail = get(_v5, "sendMail")
    issueToken = get(_v5, "issueToken")
    secret = get(_v5, "secret")
    _v6 = get(_v5, "purpose")
    if _v6 is UNDEFINED:
        _v6 = "sign-in"
    purpose = _v6
    _v7 = get(_v5, "subjectUid")
    if _v7 is UNDEFINED:
        _v7 = None
    subjectUid = _v7
    _v8 = get(_v5, "subjectContext")
    if _v8 is UNDEFINED:
        _v8 = None
    subjectContext = _v8
    _v9 = get(_v5, "now")
    if _v9 is UNDEFINED:
        _v9 = get(Date, "now", False)
    now = _v9
    _v10 = get(_v5, "generateCode")

    def _fn11(*_extra):
        return call(
            get(
                call(get(call(randomInt, 0, 1000000), "toString", False)),
                "padStart",
                False,
            ),
            6,
            "0",
        )
        return UNDEFINED

    if _v10 is UNDEFINED:
        _v10 = _fn11
    generateCode = _v10
    _v12 = get(_v5, "generateId")
    if _v12 is UNDEFINED:
        _v12 = randomUUID
    generateId = _v12

    @async_function
    async def request(_arg13=UNDEFINED, *_extra):
        _v14 = _arg13
        value = get(_v14, "email")
        ip = get(_v14, "ip")
        email = call(normalizeEmail, value)
        challengeId = call(generateId)
        code = call(generateCode)
        timestamp = call(now)
        path = (
            "emailOtpChallenges/"
            + string(call(digest, ("email:" + string(email) + "")))
            + ""
        )
        ipPath = (
            "emailOtpRates/"
            + string(
                call(
                    digest,
                    ("ip:" + string((_v15 if truth(_v15 := ip) else "unknown")) + ""),
                )
            )
            + ""
        )
        globalPath = "emailOtpRates/global"

        @async_function
        async def _fn16(transaction=UNDEFINED, *_extra):
            _v17 = await resolve(
                call(
                    get(Promise, "all", False),
                    array(
                        [
                            call(get(transaction, "get", False), path),
                            call(get(transaction, "get", False), ipPath),
                            call(get(transaction, "get", False), globalPath),
                        ]
                    ),
                )
            )
            previous = get(_v17, 0)
            ipRate = get(_v17, 1)
            globalRate = get(_v17, 2)
            if truth(
                binary(">", chain_end(get(previous, "lockedUntil", True)), timestamp)
            ):
                raise as_exception(
                    construct(
                        OtpError,
                        "resource-exhausted",
                        "Too many incorrect codes. Try again after 15 minutes.",
                    )
                )
            if truth(
                (
                    binary(
                        "<",
                        binary("-", timestamp, get(previous, "requestedAt", False)),
                        60000,
                    )
                    if truth(_v18 := previous)
                    else _v18
                )
            ):
                raise as_exception(
                    construct(
                        OtpError,
                        "resource-exhausted",
                        "Wait 60 seconds before requesting another code.",
                    )
                )
            emailRate = call(
                nextRate, chain_end(get(previous, "rate", True)), timestamp, hourMs, 5
            )
            nextIpRate = call(nextRate, ipRate, timestamp, hourMs, 20)
            nextGlobalRate = call(
                nextRate, globalRate, timestamp, binary("*", 24, hourMs), 200
            )
            call(
                get(transaction, "set", False),
                path,
                obj(
                    {"challengeId": challengeId},
                    {
                        "hash": call(
                            digest,
                            (
                                ""
                                + string(email)
                                + ":"
                                + string(challengeId)
                                + ":"
                                + string(code)
                                + ""
                            ),
                        )
                    },
                    {"purpose": purpose},
                    {"subjectUid": subjectUid},
                    {"contextHash": contextHash},
                    {"requestedAt": timestamp},
                    {"expiresAt": binary("+", timestamp, lifetimeMs)},
                    {"attempts": 0},
                    {"status": "pending"},
                    {"rate": emailRate},
                ),
            )
            call(get(transaction, "set", False), ipPath, nextIpRate)
            call(get(transaction, "set", False), globalPath, nextGlobalRate)
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn16)))
        try:
            (
                await resolve(
                    call(
                        sendMail,
                        obj(
                            {"email": email},
                            {"code": code},
                            {"challengeId": challengeId},
                        ),
                    )
                )
            )
        except Exception as _error19:

            @async_function
            async def _fn20(transaction=UNDEFINED, *_extra):
                current = await resolve(call(get(transaction, "get", False), path))
                if truth(
                    binary(
                        "===", chain_end(get(current, "challengeId", True)), challengeId
                    )
                ):
                    call(
                        get(transaction, "set", False),
                        path,
                        obj(current, {"status": "failed"}),
                    )
                return UNDEFINED

            (await resolve(call(get(store, "transaction", False), _fn20)))
            raise as_exception(
                construct(
                    OtpError,
                    "unavailable",
                    "The email could not be sent. Please try again shortly.",
                )
            )

        @async_function
        async def _fn21(transaction=UNDEFINED, *_extra):
            current = await resolve(call(get(transaction, "get", False), path))
            if truth(
                (
                    _v22
                    if truth(
                        _v22 := binary(
                            "!==",
                            chain_end(get(current, "challengeId", True)),
                            challengeId,
                        )
                    )
                    else binary("!==", get(current, "status", False), "pending")
                )
            ):
                raise as_exception(
                    construct(
                        OtpError, "failed-precondition", "Request a new email code."
                    )
                )
            call(
                get(transaction, "set", False),
                path,
                obj(
                    current,
                    {"status": "sent"},
                    {"expiresAt": binary("+", call(now), lifetimeMs)},
                ),
            )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn21)))
        return obj(
            {"challengeId": challengeId},
            {"expiresInSeconds": 300},
            {"resendAfterSeconds": 60},
        )
        return UNDEFINED

    @async_function
    async def verify(_arg23=UNDEFINED, *_extra):
        _v24 = _arg23
        value = get(_v24, "email")
        challengeId = get(_v24, "challengeId")
        code = get(_v24, "code")
        email = call(normalizeEmail, value)
        if truth(
            (
                _v27
                if truth(
                    _v27 := (
                        _v26
                        if truth(
                            _v26 := (
                                _v25
                                if truth(
                                    _v25 := binary(
                                        "!==", unary("typeof", challengeId), "string"
                                    )
                                )
                                else binary(">", get(challengeId, "length", False), 128)
                            )
                        )
                        else binary("!==", unary("typeof", code), "string")
                    )
                )
                else unary("!", call(get(Regex("^\\d{6}$", ""), "test", False), code))
            )
        ):
            raise as_exception(
                construct(
                    OtpError, "invalid-argument", "Enter the six-digit email code."
                )
            )
        path = (
            "emailOtpChallenges/"
            + string(call(digest, ("email:" + string(email) + "")))
            + ""
        )

        @async_function
        async def _fn28(transaction=UNDEFINED, *_extra):
            current = await resolve(call(get(transaction, "get", False), path))
            if truth(
                (
                    _v37
                    if truth(
                        _v37 := (
                            _v36
                            if truth(
                                _v36 := (
                                    _v35
                                    if truth(
                                        _v35 := (
                                            _v33
                                            if truth(
                                                _v33 := (
                                                    _v31
                                                    if truth(
                                                        _v31 := (
                                                            _v29
                                                            if truth(
                                                                _v29 := unary(
                                                                    "!", current
                                                                )
                                                            )
                                                            else binary(
                                                                "!==",
                                                                get(
                                                                    current,
                                                                    "challengeId",
                                                                    False,
                                                                ),
                                                                challengeId,
                                                            )
                                                        )
                                                    )
                                                    else binary(
                                                        "!==",
                                                        (
                                                            "sign-in"
                                                            if nullish(
                                                                _v30 := get(
                                                                    current,
                                                                    "purpose",
                                                                    False,
                                                                )
                                                            )
                                                            else _v30
                                                        ),
                                                        purpose,
                                                    )
                                                )
                                            )
                                            else binary(
                                                "!==",
                                                (
                                                    None
                                                    if nullish(
                                                        _v32 := get(
                                                            current, "subjectUid", False
                                                        )
                                                    )
                                                    else _v32
                                                ),
                                                subjectUid,
                                            )
                                        )
                                    )
                                    else binary(
                                        "!==",
                                        (
                                            None
                                            if nullish(
                                                _v34 := get(
                                                    current, "contextHash", False
                                                )
                                            )
                                            else _v34
                                        ),
                                        contextHash,
                                    )
                                )
                            )
                            else binary("!==", get(current, "status", False), "sent")
                        )
                    )
                    else binary("<=", get(current, "expiresAt", False), call(now))
                )
            ):
                return "expired"
            if truth(binary(">=", get(current, "attempts", False), 5)):
                return "locked"
            expected = call(
                get(Buffer, "from", False), get(current, "hash", False), "hex"
            )
            supplied = call(
                get(Buffer, "from", False),
                call(
                    digest,
                    (
                        ""
                        + string(email)
                        + ":"
                        + string(challengeId)
                        + ":"
                        + string(code)
                        + ""
                    ),
                ),
                "hex",
            )
            if truth(unary("!", call(timingSafeEqual, expected, supplied))):
                attempts = binary("+", get(current, "attempts", False), 1)
                call(
                    get(transaction, "set", False),
                    path,
                    obj(
                        current,
                        {"attempts": attempts},
                        (
                            obj(
                                {
                                    "lockedUntil": binary(
                                        "+",
                                        call(now),
                                        binary("*", binary("*", 15, 60), 1000),
                                    )
                                }
                            )
                            if truth(binary(">=", attempts, 5))
                            else obj()
                        ),
                    ),
                )
                return "locked" if truth(binary(">=", attempts, 5)) else "incorrect"
            call(
                get(transaction, "set", False),
                path,
                obj(current, {"status": "used"}, {"usedAt": call(now)}),
            )
            return "verified"
            return UNDEFINED

        verdict = await resolve(call(get(store, "transaction", False), _fn28))
        if truth(binary("===", verdict, "expired")):
            raise as_exception(
                construct(
                    OtpError,
                    "failed-precondition",
                    "This email code expired or was already used. Request a new one.",
                )
            )
        if truth(binary("===", verdict, "locked")):
            raise as_exception(
                construct(
                    OtpError,
                    "resource-exhausted",
                    "Too many incorrect codes. Try again after 15 minutes.",
                )
            )
        if truth(binary("===", verdict, "incorrect")):
            raise as_exception(
                construct(
                    OtpError,
                    "invalid-argument",
                    "That email code is incorrect. Try again.",
                )
            )
        return call(issueToken, email)
        return UNDEFINED

    if truth(
        (
            _v38
            if truth(_v38 := binary("!==", unary("typeof", secret), "string"))
            else binary("<", get(secret, "length", False), 32)
        )
    ):
        raise as_exception(
            construct(Error, "Email OTP secret must contain at least 32 characters.")
        )
    if truth(
        (
            _v44
            if truth(
                _v44 := (
                    _v41
                    if truth(
                        _v41 := unary(
                            "!",
                            call(
                                get(
                                    array(
                                        ["sign-in", "profile-email", "account-email"]
                                    ),
                                    "includes",
                                    False,
                                ),
                                purpose,
                            ),
                        )
                    )
                    else (
                        (
                            _v39
                            if truth(
                                _v39 := binary(
                                    "!==", unary("typeof", subjectUid), "string"
                                )
                            )
                            else unary("!", subjectUid)
                        )
                        if truth(_v40 := binary("!==", purpose, "sign-in"))
                        else _v40
                    )
                )
            )
            else (
                (
                    _v42
                    if truth(
                        _v42 := binary("!==", unary("typeof", subjectContext), "string")
                    )
                    else unary("!", subjectContext)
                )
                if truth(_v43 := binary("===", purpose, "account-email"))
                else _v43
            )
        )
    ):
        raise as_exception(
            construct(Error, "Profile email codes require an authenticated subject.")
        )

    def _fn45(value=UNDEFINED, *_extra):
        return call(
            get(
                call(get(call(createHmac, "sha256", secret), "update", False), value),
                "digest",
                False,
            ),
            "hex",
        )
        return UNDEFINED

    digest = _fn45
    contextHash = (
        None
        if truth(binary("===", subjectContext, None))
        else call(digest, ("identity:" + string(subjectContext) + ""))
    )
    return obj({"request": request}, {"verify": verify})
    return UNDEFINED
