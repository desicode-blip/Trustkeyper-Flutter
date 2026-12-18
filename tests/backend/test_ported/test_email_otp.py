"""Python port of test/email-otp.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(options=UNDEFINED, *_extra):
    if options is UNDEFINED:
        options = obj()
    documents = construct(Map)
    messages = array([])
    issued = array([])
    timestamp = 100000
    sequence = 0
    deliveryFails = False
    queue = call(get(Promise, "resolve", False))

    def _fn1(*_extra):
        return timestamp
        return UNDEFINED

    def _fn2(*_extra):
        return "123456"
        return UNDEFINED

    def _fn3(*_extra):
        nonlocal sequence
        return "challenge-" + string((sequence := binary("+", sequence, 1))) + ""
        return UNDEFINED

    def _fn4(handler=UNDEFINED, *_extra):
        nonlocal queue

        @async_function
        async def _fn5(*_extra):
            snapshot = call(structuredClone, documents)

            @async_function
            async def _fn6(path=UNDEFINED, *_extra):
                return call(get(snapshot, "get", False), path)
                return UNDEFINED

            def _fn7(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(get(snapshot, "set", False), path, data)
                return UNDEFINED

            result = await resolve(call(handler, obj({"get": _fn6}, {"set": _fn7})))
            call(get(documents, "clear", False))
            for _item8 in iterable(snapshot):
                _v9 = _item8
                path = get(_v9, 0)
                data = get(_v9, 1)
                call(get(documents, "set", False), path, data)
            return result
            return UNDEFINED

        pending = call(get(queue, "then", False), _fn5)

        def _fn10(*_extra):
            pass
            return UNDEFINED

        (queue := call(get(pending, "catch", False), _fn10))
        return pending
        return UNDEFINED

    @async_function
    async def _fn11(message=UNDEFINED, *_extra):
        if truth(deliveryFails):
            raise as_exception(construct(Error, "Provider unavailable"))
        call(get(messages, "push", False), message)
        return UNDEFINED

    @async_function
    async def _fn12(email=UNDEFINED, *_extra):
        call(get(issued, "push", False), email)
        return obj({"customToken": "test-custom-token"})
        return UNDEFINED

    settings = obj(
        {"secret": "test-only-secret-with-at-least-32-characters"},
        {"now": _fn1},
        {"generateCode": _fn2},
        {"generateId": _fn3},
        {"store": obj({"transaction": _fn4})},
        {"sendMail": _fn11},
        {"issueToken": _fn12},
    )
    service = call(createEmailOtpService, obj(settings, options))

    def _fn13(scope=UNDEFINED, *_extra):
        return call(createEmailOtpService, obj(settings, scope))
        return UNDEFINED

    def _fn14(milliseconds=UNDEFINED, *_extra):
        nonlocal timestamp
        (timestamp := binary("+", timestamp, milliseconds))
        return UNDEFINED

    def _fn15(*_extra):
        nonlocal deliveryFails
        (deliveryFails := True)
        return UNDEFINED

    def _fn16(email=UNDEFINED, *_extra):
        return call(
            get(service, "request", False),
            obj(
                {"email": ("ajay@example.com" if nullish(_v17 := email) else _v17)},
                {"ip": "test-ip"},
            ),
        )
        return UNDEFINED

    def _fn18(challenge=UNDEFINED, *_extra):
        return call(
            get(service, "verify", False),
            obj({"email": "ajay@example.com"}, {"code": "123456"}, challenge),
        )
        return UNDEFINED

    return obj(
        {"service": service},
        {"documents": documents},
        {"messages": messages},
        {"issued": issued},
        {"scoped": _fn13},
        {"advance": _fn14},
        {"failDelivery": _fn15},
        {"request": _fn16},
        {"verify": _fn18},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.email_otp import createEmailOtpService, normalizeEmail


@async_function
async def _fn19(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False), " AJAY@example.com "))
    call(
        get(js_assert, "equal", False),
        get(get(get(flow, "messages", False), 0, False), "email", False),
        "ajay@example.com",
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(flow, "messages", False), 0, False), "code", False),
        "123456",
    )
    call(get(js_assert, "equal", False), get(challenge, "code", False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        call(
            get(
                call(
                    get(JSON, "stringify", False),
                    array([Spread(get(flow, "documents", False))]),
                ),
                "includes",
                False,
            ),
            "123456",
        ),
        False,
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "verify", False), challenge))),
        obj({"customToken": "test-custom-token"}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), challenge),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "issued", False),
        array(["ajay@example.com"]),
    )
    return UNDEFINED


call(test, "request delivers six digits and verification returns a token once", _fn19)


@async_function
async def _fn20(*_extra):
    flow = call(fixture)
    call(get(flow, "failDelivery", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False)),
                obj({"code": "unavailable"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), obj({"challengeId": "challenge-1"})),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "failed delivery never returns a sent challenge or signs anyone in", _fn20)


@async_function
async def _fn21(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    attempt = 0
    while truth(binary("<", attempt, 4)):
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(flow, "verify", False), obj(challenge, {"code": "000000"})
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
        update_local(attempt, (attempt := binary("+", attempt, 1)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), obj(challenge, {"code": "000000"})),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), challenge),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "wrong codes persist attempts and lock after five guesses", _fn21)


@async_function
async def _fn22(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    call(get(js_assert, "equal", False), get(challenge, "expiresInSeconds", False), 300)
    call(get(flow, "advance", False), 300000)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), challenge),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(test, "codes expire after five minutes", _fn22)


@async_function
async def _fn23(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    attempt = 0
    while truth(binary("<", attempt, 5)):
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(flow, "verify", False), obj(challenge, {"code": "000000"})
                    ),
                )
            )
        )
        update_local(attempt, (attempt := binary("+", attempt, 1)))
    call(get(flow, "advance", False), 60000)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False)),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    call(get(flow, "advance", False), 840000)
    (await resolve(call(get(flow, "request", False))))
    call(
        get(js_assert, "equal", False),
        get(get(flow, "messages", False), "length", False),
        2,
    )
    return UNDEFINED


call(test, "five incorrect codes block resend for fifteen minutes", _fn23)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    first = await resolve(call(get(flow, "request", False)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False)),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    call(get(flow, "advance", False), 60000)
    second = await resolve(call(get(flow, "request", False)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), first),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "verify", False), second))),
        obj({"customToken": "test-custom-token"}),
    )
    return UNDEFINED


call(test, "resend cooldown and replacement prevent old codes from signing in", _fn24)


@async_function
async def _fn25(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    outcomes = await resolve(
        call(
            get(Promise, "allSettled", False),
            array(
                [
                    call(get(flow, "verify", False), challenge),
                    call(get(flow, "verify", False), challenge),
                ]
            ),
        )
    )

    def _fn26(result=UNDEFINED, *_extra):
        return binary("===", get(result, "status", False), "fulfilled")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(call(get(outcomes, "filter", False), _fn26), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        1,
    )
    return UNDEFINED


call(test, "simultaneous verification consumes the challenge exactly once", _fn25)


@async_function
async def _fn27(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "verify", False),
                    obj(challenge, {"email": "other@example.com"}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "challenge is bound to its email address", _fn27)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    request = 0
    while truth(binary("<", request, 5)):
        (await resolve(call(get(flow, "request", False))))
        call(get(flow, "advance", False), 60000)
        update_local(request, (request := binary("+", request, 1)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False)),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "messages", False), "length", False),
        5,
    )
    return UNDEFINED


call(test, "email hourly quota limits repeated delivery", _fn28)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    request = 0
    while truth(binary("<", request, 20)):
        (
            await resolve(
                call(
                    get(flow, "request", False),
                    ("person" + string(request) + "@example.com"),
                )
            )
        )
        update_local(request, (request := binary("+", request, 1)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False), "extra@example.com"),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    return UNDEFINED


call(test, "IP quota limits delivery to many different addresses", _fn29)


@async_function
async def _fn30(*_extra):
    call(
        get(js_assert, "equal", False),
        call(normalizeEmail, " AJAY@example.com "),
        "ajay@example.com",
    )
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "request", False), "invalid\n@example.com"),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "messages", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "invalid addresses are rejected before any delivery", _fn30)


@async_function
async def _fn31(*_extra):
    flow = call(
        fixture, obj({"purpose": "profile-email"}, {"subjectUid": "phone-user"})
    )
    challenge = await resolve(call(get(flow, "request", False)))
    input = obj({"email": "ajay@example.com"}, {"code": "123456"}, challenge)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "scoped", False), obj({"purpose": "sign-in"})),
                        "verify",
                        False,
                    ),
                    input,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "scoped", False),
                            obj(
                                {"purpose": "profile-email"},
                                {"subjectUid": "other-user"},
                            ),
                        ),
                        "verify",
                        False,
                    ),
                    input,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        0,
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "verify", False), challenge))),
        obj({"customToken": "test-custom-token"}),
    )
    return UNDEFINED


call(test, "profile challenges cannot sign in or verify another phone account", _fn31)


@async_function
async def _fn32(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "request", False))))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "scoped", False),
                            obj(
                                {"purpose": "profile-email"},
                                {"subjectUid": "phone-user"},
                            ),
                        ),
                        "request",
                        False,
                    ),
                    obj({"email": "ajay@example.com"}, {"ip": "other-ip"}),
                ),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "messages", False), "length", False),
        1,
    )
    return UNDEFINED


call(test, "profile scope shares the email cooldown with sign-in", _fn32)


@async_function
async def _fn33(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False)))
    for _item34 in iterable(call(get(get(flow, "documents", False), "values", False))):
        document = _item34
        if truth(get(document, "challengeId", False)):
            delete(document, "purpose")
            delete(document, "subjectUid")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "scoped", False),
                            obj(
                                {"purpose": "profile-email"},
                                {"subjectUid": "phone-user"},
                            ),
                        ),
                        "verify",
                        False,
                    ),
                    obj({"email": "ajay@example.com"}, {"code": "123456"}, challenge),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (await resolve(call(get(flow, "verify", False), challenge)))
    call(
        get(js_assert, "equal", False),
        get(get(flow, "issued", False), "length", False),
        1,
    )
    return UNDEFINED


call(
    test,
    "legacy sign-in challenges remain valid but cannot bind a phone account",
    _fn33,
)
