"""Python port of test/account-email.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(options=UNDEFINED, *_extra):
    if options is UNDEFINED:
        options = obj()

    @async_function
    async def service(email=UNDEFINED, *_extra):
        binding = await resolve(call(createAccountEmailBinding, bindingOptions, email))

        def _fn1(*_extra):
            return time
            return UNDEFINED

        def _fn2(*_extra):
            return "123456"
            return UNDEFINED

        def _fn3(*_extra):
            nonlocal sequence
            return (
                "account-challenge-"
                + string((sequence := binary("+", sequence, 1)))
                + ""
            )
            return UNDEFINED

        def _fn4(handler=UNDEFINED, *_extra):
            @async_function
            async def _fn5(path=UNDEFINED, *_extra):
                return call(get(documents, "get", False), path)
                return UNDEFINED

            def _fn6(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(documents, "set", False), path, call(structuredClone, data)
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn5}, {"set": _fn6}))
            return UNDEFINED

        @async_function
        async def _fn7(message=UNDEFINED, *_extra):
            return call(get(messages, "push", False), message)
            return UNDEFINED

        return call(
            createEmailOtpService,
            obj(
                {"purpose": "account-email"},
                {"subjectUid": get(binding, "uid", False)},
                {"subjectContext": get(binding, "identityContext", False)},
                {"secret": "account-email-test-secret-at-least-32-characters"},
                {"now": _fn1},
                {"generateCode": _fn2},
                {"generateId": _fn3},
                {"store": obj({"transaction": _fn4})},
                {"sendMail": _fn7},
                {"issueToken": get(binding, "link", False)},
            ),
        )
        return UNDEFINED

    user = obj(
        {"uid": "customer"},
        {"email": "old@example.com"},
        {"emailVerified": True},
        {"phoneNumber": "+918000000046"},
        get(options, "user", False),
    )
    profile = obj(
        {"roles": array(["broker", "owner"])},
        {"approvalStatus": "approved"},
        {"displayName": "TEST"},
        get(options, "profile", False),
    )
    documents = construct(Map)
    messages = array([])
    tokens = array([])
    time = 100000
    sequence = 0
    profileFailure = False

    @async_function
    async def _fn8(uid=UNDEFINED, *_extra):
        call(get(js_assert, "equal", False), uid, get(user, "uid", False))
        return obj(user)
        return UNDEFINED

    @async_function
    async def _fn9(email=UNDEFINED, *_extra):
        if truth(get(options, "collision", False)):
            return obj({"uid": "other-customer"})
        if truth(binary("===", get(user, "email", False), email)):
            return obj(user)
        raise as_exception(
            call(
                get(Object, "assign", False),
                construct(Error, "Missing"),
                obj({"code": "auth/user-not-found"}),
            )
        )
        return UNDEFINED

    @async_function
    async def _fn10(uid=UNDEFINED, values=UNDEFINED, *_extra):
        call(get(js_assert, "equal", False), uid, get(user, "uid", False))
        if truth(get(options, "updateCollision", False)):
            raise as_exception(
                call(
                    get(Object, "assign", False),
                    construct(Error, "Collision"),
                    obj({"code": "auth/email-already-exists"}),
                )
            )
        call(get(Object, "assign", False), user, values)
        return UNDEFINED

    @async_function
    async def _fn11(uid=UNDEFINED, claims=UNDEFINED, *_extra):
        call(get(tokens, "push", False), obj({"uid": uid}, {"claims": claims}))
        return "emulator-test-token"
        return UNDEFINED

    auth = obj(
        {"getUser": _fn8},
        {"getUserByEmail": _fn9},
        {"updateUser": _fn10},
        {"createCustomToken": _fn11},
    )

    def _fn13(*_extra):
        return time
        return UNDEFINED

    @async_function
    async def _fn14(*_extra):
        return profile
        return UNDEFINED

    @async_function
    async def _fn15(uid=UNDEFINED, email=UNDEFINED, *_extra):
        if truth(profileFailure):
            raise as_exception(construct(Error, "Profile unavailable"))
        call(get(js_assert, "equal", False), uid, get(user, "uid", False))
        assign(profile, "email", email, "=")
        return UNDEFINED

    bindingOptions = obj(
        {"auth": auth},
        {"uid": get(user, "uid", False)},
        {
            "authTime": (
                100 if nullish(_v12 := get(options, "authTime", False)) else _v12
            )
        },
        {"now": _fn13},
        {"getProfile": _fn14},
        {"updateProfile": _fn15},
    )

    def _fn16(milliseconds=UNDEFINED, *_extra):
        nonlocal time
        (time := binary("+", time, milliseconds))
        return UNDEFINED

    def _fn17(value=UNDEFINED, *_extra):
        nonlocal profileFailure
        (profileFailure := value)
        return UNDEFINED

    @async_function
    async def _fn18(email=UNDEFINED, *_extra):
        return call(
            get((await resolve(call(service, email))), "request", False),
            obj({"email": email}, {"ip": "emulator"}),
        )
        return UNDEFINED

    @async_function
    async def _fn19(email=UNDEFINED, challenge=UNDEFINED, code=UNDEFINED, *_extra):
        if code is UNDEFINED:
            code = "123456"
        return call(
            get((await resolve(call(service, email))), "verify", False),
            obj({"email": email}, challenge, {"code": code}),
        )
        return UNDEFINED

    return obj(
        {"user": user},
        {"profile": profile},
        {"documents": documents},
        {"messages": messages},
        {"tokens": tokens},
        {"bindingOptions": bindingOptions},
        {"advance": _fn16},
        {"failProfile": _fn17},
        {"request": _fn18},
        {"verify": _fn19},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.account_email import createAccountEmailBinding
from backend.domain.accounts.email_otp import createEmailOtpService


@async_function
async def _fn20(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False), "new@example.com"))
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "email", False),
        "old@example.com",
    )
    result = await resolve(
        call(get(flow, "verify", False), "new@example.com", challenge)
    )
    call(
        get(js_assert, "deepEqual", False),
        result,
        obj(
            {"uid": "customer"},
            {"email": "new@example.com"},
            {"verified": True},
            {"customToken": "emulator-test-token"},
        ),
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "uid", False),
        "customer",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "phoneNumber", False),
        "+918000000046",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "profile", False), "email", False),
        "new@example.com",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(get(flow, "profile", False), "roles", False),
        array(["broker", "owner"]),
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "profile", False), "approvalStatus", False),
        "approved",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "tokens", False),
        array(
            [
                obj(
                    {"uid": "customer"},
                    {
                        "claims": obj(
                            {"trustkeyper_email_otp": True},
                            {"trustkeyper_verified_phone": "+918000000046"},
                        )
                    },
                )
            ]
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), "new@example.com", challenge),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "verified account email editing keeps the same phone UID, roles and saved profile",
    _fn20,
)


@async_function
async def _fn21(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False), "new@example.com"))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "verify", False), "new@example.com", challenge, "000000"
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), "wrong@example.com", challenge),
                obj({"code": "failed-precondition"}),
            )
        )
    )

    @async_function
    async def _fn22(*_extra):
        return obj(get(flow, "user", False), {"uid": "stranger"})
        return UNDEFINED

    stranger = obj(
        get(flow, "bindingOptions", False),
        {"uid": "stranger"},
        {
            "auth": obj(
                get(get(flow, "bindingOptions", False), "auth", False),
                {"getUser": _fn22},
            )
        },
    )
    binding = await resolve(
        call(createAccountEmailBinding, stranger, "new@example.com")
    )

    def _fn23(*_extra):
        return 100000
        return UNDEFINED

    def _fn24(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn25(path=UNDEFINED, *_extra):
            return call(get(get(flow, "documents", False), "get", False), path)
            return UNDEFINED

        def _fn26(*_extra):
            return call(get(js_assert, "fail", False), "No write")
            return UNDEFINED

        return call(handler, obj({"get": _fn25}, {"set": _fn26}))
        return UNDEFINED

    def _fn27(*_extra):
        return call(get(js_assert, "fail", False), "No identity change")
        return UNDEFINED

    def _fn28(*_extra):
        return call(get(js_assert, "fail", False), "No email")
        return UNDEFINED

    service = call(
        createEmailOtpService,
        obj(
            {"purpose": "account-email"},
            {"subjectUid": get(binding, "uid", False)},
            {"subjectContext": get(binding, "identityContext", False)},
            {"secret": "account-email-test-secret-at-least-32-characters"},
            {"now": _fn23},
            {"store": obj({"transaction": _fn24})},
            {"issueToken": _fn27},
            {"sendMail": _fn28},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(service, "verify", False),
                    obj({"email": "new@example.com"}, challenge, {"code": "123456"}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "email", False),
        "old@example.com",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "tokens", False), "length", False),
        0,
    )
    return UNDEFINED


call(
    test,
    "wrong code, changed address and another UID cannot change the verified identity",
    _fn21,
)


@async_function
async def _fn29(*_extra):
    for _item30 in iterable(array(["email", "phoneNumber"])):
        field = _item30
        flow = call(fixture)
        challenge = await resolve(call(get(flow, "request", False), "new@example.com"))
        assign(
            get(flow, "user", False),
            field,
            (
                "changed@example.com"
                if truth(binary("===", field, "email"))
                else "+918000000047"
            ),
            "=",
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(flow, "verify", False), "new@example.com", challenge),
                    obj({"code": "failed-precondition"}),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "tokens", False), "length", False),
            0,
        )
    return UNDEFINED


call(
    test,
    "account change codes expire when the original email or verified phone changes",
    _fn29,
)


@async_function
async def _fn31(*_extra):
    for _item32 in iterable(
        array(
            [
                obj({"authTime": unary("-", 900)}),
                obj({"user": obj({"disabled": True})}),
                obj({"profile": obj({"paused": True})}),
                obj({"profile": obj({"roles": array(["admin", "broker"])})}),
                obj({"profile": obj({"roles": array([])})}),
                obj({"user": obj({"phoneNumber": None})}),
                obj({"user": obj({"customClaims": obj({"admin": True})})}),
            ]
        )
    ):
        options = _item32
        flow = call(fixture, options)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(flow, "request", False), "new@example.com"),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "messages", False), "length", False),
            0,
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "user", False), "email", False),
            "old@example.com",
        )
    return UNDEFINED


call(
    test,
    "fresh customer authentication is required and admin/closed/unconfigured accounts are denied",
    _fn31,
)


@async_function
async def _fn33(*_extra):
    duplicate = call(fixture, obj({"collision": True}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(duplicate, "request", False), "new@example.com"),
                obj({"code": "already-exists"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(duplicate, "messages", False), "length", False),
        0,
    )
    concurrent = call(fixture, obj({"updateCollision": True}))
    challenge = await resolve(
        call(get(concurrent, "request", False), "new@example.com")
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(concurrent, "verify", False), "new@example.com", challenge),
                obj({"code": "already-exists"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(concurrent, "user", False), "email", False),
        "old@example.com",
    )
    call(
        get(js_assert, "equal", False),
        get(get(concurrent, "tokens", False), "length", False),
        0,
    )
    return UNDEFINED


call(
    test,
    "an existing different identity and an Auth collision never merge accounts",
    _fn33,
)


@async_function
async def _fn34(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False), "new@example.com"))
    assign(get(flow, "profile", False), "paused", True, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), "new@example.com", challenge),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "email", False),
        "old@example.com",
    )
    assign(get(flow, "profile", False), "paused", False, "=")
    binding = await resolve(
        call(
            createAccountEmailBinding,
            get(flow, "bindingOptions", False),
            "new@example.com",
        )
    )
    assign(get(flow, "user", False), "email", "changed@example.com", "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(binding, "link", False), "new@example.com"),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "paused account and stale identity are checked again after issuing a valid code",
    _fn34,
)


@async_function
async def _fn35(*_extra):
    flow = call(fixture)
    challenge = await resolve(call(get(flow, "request", False), "new@example.com"))
    call(get(flow, "failProfile", False), True)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "verify", False), "new@example.com", challenge),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "user", False), "email", False),
        "new@example.com",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "tokens", False), "length", False),
        0,
    )
    call(get(flow, "failProfile", False), False)
    call(get(flow, "advance", False), 60000)
    retry = await resolve(call(get(flow, "request", False), "new@example.com"))
    call(
        get(js_assert, "equal", False),
        get(
            (await resolve(call(get(flow, "verify", False), "new@example.com", retry))),
            "uid",
            False,
        ),
        "customer",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "profile", False), "email", False),
        "new@example.com",
    )
    return UNDEFINED


call(
    test,
    "profile storage failure recovers with a fresh normal code without creating a new UID",
    _fn35,
)
