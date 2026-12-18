"""Python port of test/profile-email.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(options=UNDEFINED, *_extra):
    if options is UNDEFINED:
        options = obj()
    user = obj(
        {"uid": "phone-user"},
        {"phoneNumber": "+910000000000"},
        get(options, "user", False),
    )
    updates = array([])
    profiles = array([])

    @async_function
    async def _fn1(uid=UNDEFINED, *_extra):
        call(get(js_assert, "equal", False), uid, get(user, "uid", False))
        return user
        return UNDEFINED

    @async_function
    async def _fn2(*_extra):
        if truth(get(options, "existing", False)):
            return get(options, "existing", False)
        raise as_exception(
            call(
                get(Object, "assign", False),
                construct(Error, "Not found"),
                obj({"code": "auth/user-not-found"}),
            )
        )
        return UNDEFINED

    @async_function
    async def _fn3(uid=UNDEFINED, data=UNDEFINED, *_extra):
        if truth(get(options, "updateError", False)):
            raise as_exception(get(options, "updateError", False))
        call(get(updates, "push", False), obj({"uid": uid}, data))
        return UNDEFINED

    auth = obj({"getUser": _fn1}, {"getUserByEmail": _fn2}, {"updateUser": _fn3})

    def _fn4(*_extra):
        return 100000
        return UNDEFINED

    @async_function
    async def _fn5(*_extra):
        return get(options, "profile", False)
        return UNDEFINED

    @async_function
    async def _fn6(uid=UNDEFINED, email=UNDEFINED, *_extra):
        return call(get(profiles, "push", False), obj({"uid": uid}, {"email": email}))
        return UNDEFINED

    binding = call(
        createProfileEmailBinding,
        obj(
            {"auth": auth},
            {
                "uid": (
                    get(user, "uid", False)
                    if truth(binary("===", get(options, "uid", False), UNDEFINED))
                    else get(options, "uid", False)
                )
            },
            {
                "authTime": (
                    100
                    if truth(binary("===", get(options, "authTime", False), UNDEFINED))
                    else get(options, "authTime", False)
                )
            },
            {"now": _fn4},
            {"getProfile": _fn5},
            {"updateProfile": _fn6},
        ),
    )
    return obj({"binding": binding}, {"updates": updates}, {"profiles": profiles})
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.profile_email import createProfileEmailBinding
from backend.domain.accounts.email_otp import createEmailOtpService


@async_function
async def _fn7(*_extra):
    flow = call(fixture, obj({"profile": obj({"roles": array(["broker"])})}))
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "binding", False), "link", False),
                    " AJAY@example.com ",
                )
            )
        ),
        obj({"uid": "phone-user"}, {"email": "ajay@example.com"}, {"verified": True}),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "updates", False),
        array(
            [
                obj(
                    {"uid": "phone-user"},
                    {"email": "ajay@example.com"},
                    {"emailVerified": True},
                )
            ]
        ),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "profiles", False),
        array([obj({"uid": "phone-user"}, {"email": "ajay@example.com"})]),
    )
    return UNDEFINED


call(test, "binds verified email to phone UID without creating another user", _fn7)


@async_function
async def _fn8(*_extra):
    for _item9 in iterable(
        array(
            [
                obj({"uid": None}),
                obj({"authTime": None}),
                obj({"authTime": unary("-", 900)}),
                obj({"authTime": 200}),
            ]
        )
    ):
        options = _item9
        flow = call(fixture, options)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "binding", False), "link", False),
                        "ajay@example.com",
                    ),
                    obj({"code": "unauthenticated"}),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "updates", False), "length", False),
            0,
        )
    return UNDEFINED


call(test, "missing or stale authentication cannot bind an email", _fn8)


@async_function
async def _fn10(*_extra):
    for _item11 in iterable(
        array(
            [
                obj({"user": obj({"disabled": True})}),
                obj({"profile": obj({"paused": True})}),
                obj({"profile": obj({"roles": array(["admin"])})}),
                obj({"user": obj({"customClaims": obj({"admin": True})})}),
                obj({"user": obj({"customClaims": obj({"roles": array(["admin"])})})}),
                obj({"user": obj({"phoneNumber": None})}),
            ]
        )
    ):
        options = _item11
        flow = call(fixture, options)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "binding", False), "link", False),
                        "ajay@example.com",
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "updates", False), "length", False),
            0,
        )
    return UNDEFINED


call(test, "disabled, paused, admin and non-phone accounts are rejected", _fn10)


@async_function
async def _fn12(*_extra):
    flow = call(fixture, obj({"existing": obj({"uid": "someone-else"})}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "binding", False), "link", False), "ajay@example.com"
                ),
                obj({"code": "already-exists"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "existing email identities are never automatically merged", _fn12)


@async_function
async def _fn13(*_extra):
    flow = call(fixture, obj({"user": obj({"email": "original@example.com"})}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "binding", False), "link", False), "ajay@example.com"
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "existing account email cannot be changed through onboarding", _fn13)


@async_function
async def _fn14(*_extra):
    flow = call(
        fixture,
        obj(
            {"existing": obj({"uid": "phone-user"})},
            {"user": obj({"email": "ajay@example.com"})},
        ),
    )
    (
        await resolve(
            call(get(get(flow, "binding", False), "link", False), "ajay@example.com")
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "profiles", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "same UID is idempotent; new profiles are not fabricated", _fn14)


@async_function
async def _fn15(*_extra):
    flow = call(
        fixture,
        obj(
            {
                "updateError": call(
                    get(Object, "assign", False),
                    construct(Error, "Collision"),
                    obj({"code": "auth/email-already-exists"}),
                )
            }
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "binding", False), "link", False), "ajay@example.com"
                ),
                obj({"code": "already-exists"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "profiles", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "concurrent Auth email collision is a safe recoverable error", _fn15)


@async_function
async def _fn16(*_extra):
    flow = call(fixture)
    documents = construct(Map)

    def _fn17(*_extra):
        return 100000
        return UNDEFINED

    def _fn18(*_extra):
        return "123456"
        return UNDEFINED

    def _fn19(*_extra):
        return "profile-challenge"
        return UNDEFINED

    def _fn20(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn21(path=UNDEFINED, *_extra):
            return call(get(documents, "get", False), path)
            return UNDEFINED

        def _fn22(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(get(documents, "set", False), path, value)
            return UNDEFINED

        return call(handler, obj({"get": _fn21}, {"set": _fn22}))
        return UNDEFINED

    @async_function
    async def _fn23(*_extra):
        pass
        return UNDEFINED

    service = call(
        createEmailOtpService,
        obj(
            {"purpose": "profile-email"},
            {"subjectUid": get(get(flow, "binding", False), "uid", False)},
            {"secret": "test-only-secret-with-at-least-32-characters"},
            {"now": _fn17},
            {"generateCode": _fn18},
            {"generateId": _fn19},
            {"store": obj({"transaction": _fn20})},
            {"sendMail": _fn23},
            {"issueToken": get(get(flow, "binding", False), "link", False)},
        ),
    )
    challenge = await resolve(
        call(
            get(service, "request", False),
            obj({"email": "ajay@example.com"}, {"ip": "test"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        0,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(service, "verify", False),
                    obj(challenge, {"email": "ajay@example.com"}, {"code": "000000"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        0,
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "verify", False),
                    obj(challenge, {"email": "ajay@example.com"}, {"code": "123456"}),
                )
            )
        ),
        obj({"uid": "phone-user"}, {"email": "ajay@example.com"}, {"verified": True}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(service, "verify", False),
                    obj(challenge, {"email": "ajay@example.com"}, {"code": "123456"}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "updates", False), "length", False),
        1,
    )
    return UNDEFINED


call(test, "binding occurs only after a valid code and cannot be replayed", _fn16)
