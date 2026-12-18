"""Python port of test/email-identity.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def identityFixture(_arg1=UNDEFINED, *_extra):
    if _arg1 is UNDEFINED:
        _arg1 = obj()
    _v2 = _arg1
    user = get(_v2, "user")
    profile = get(_v2, "profile")
    created = array([])
    updated = array([])
    tokens = array([])

    @async_function
    async def _fn3(*_extra):
        if truth(unary("!", user)):
            raise as_exception(obj({"code": "auth/user-not-found"}))
        return user
        return UNDEFINED

    @async_function
    async def _fn4(data=UNDEFINED, *_extra):
        call(get(created, "push", False), data)
        return obj({"uid": "new-user"}, data)
        return UNDEFINED

    @async_function
    async def _fn5(uid=UNDEFINED, data=UNDEFINED, *_extra):
        call(get(updated, "push", False), obj({"uid": uid}, data))
        return UNDEFINED

    @async_function
    async def _fn6(uid=UNDEFINED, claims=UNDEFINED, *_extra):
        call(get(tokens, "push", False), obj({"uid": uid}, {"claims": claims}))
        return "token-for-" + string(uid) + ""
        return UNDEFINED

    auth = obj(
        {"getUserByEmail": _fn3},
        {"createUser": _fn4},
        {"updateUser": _fn5},
        {"createCustomToken": _fn6},
    )

    @async_function
    async def _fn7(*_extra):
        return profile
        return UNDEFINED

    return obj(
        {"created": created},
        {"updated": updated},
        {"tokens": tokens},
        {
            "issue": call(
                createEmailTokenIssuer, obj({"auth": auth}, {"getProfile": _fn7})
            )
        },
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.email_identity import createEmailTokenIssuer


@async_function
async def _fn8(*_extra):
    flow = call(
        identityFixture,
        obj({"user": obj({"uid": "existing-user"}, {"emailVerified": False})}),
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "issue", False), "ajay@example.com"))),
        obj({"customToken": "token-for-existing-user"}),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "updated", False),
        array([obj({"uid": "existing-user"}, {"emailVerified": True})]),
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "created", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "existing email identity keeps its UID and verifies its email", _fn8)


@async_function
async def _fn9(*_extra):
    flow = call(identityFixture)
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "issue", False), "ajay@example.com"))),
        obj({"customToken": "token-for-new-user"}),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "created", False),
        array([obj({"email": "ajay@example.com"}, {"emailVerified": True})]),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "tokens", False),
        array(
            [obj({"uid": "new-user"}, {"claims": obj({"trustkeyper_email_otp": True})})]
        ),
    )
    return UNDEFINED


call(
    test,
    "first-time verified email creates an identity without seeded profile data",
    _fn9,
)


@async_function
async def _fn10(*_extra):
    flow = call(
        identityFixture,
        obj(
            {
                "user": obj(
                    {"uid": "linked"},
                    {"emailVerified": True},
                    {"phoneNumber": "+911111111111"},
                )
            },
            {"profile": obj({"roles": array(["owner"])}, {"phone": "+919999999999"})},
        ),
    )
    (await resolve(call(get(flow, "issue", False), "owner@example.com")))
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "tokens", False),
        array(
            [
                obj(
                    {"uid": "linked"},
                    {
                        "claims": obj(
                            {"trustkeyper_email_otp": True},
                            {"trustkeyper_verified_phone": "+911111111111"},
                        )
                    },
                )
            ]
        ),
    )
    return UNDEFINED


call(
    test,
    "email login carries only the phone already verified on the same Auth identity",
    _fn10,
)


@async_function
async def _fn11(*_extra):
    flow = call(
        identityFixture,
        obj(
            {"user": obj({"uid": "email-only"}, {"emailVerified": True})},
            {"profile": obj({"roles": array(["tenant"])}, {"phone": "+912222222222"})},
        ),
    )
    (await resolve(call(get(flow, "issue", False), "tenant@example.com")))
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "tokens", False),
        array(
            [
                obj(
                    {"uid": "email-only"},
                    {"claims": obj({"trustkeyper_email_otp": True})},
                )
            ]
        ),
    )
    return UNDEFINED


call(test, "unverified profile contact never becomes a verified phone claim", _fn11)


@async_function
async def _fn12(*_extra):
    flow = call(
        identityFixture,
        obj(
            {"user": obj({"uid": "admin-user"}, {"emailVerified": True})},
            {"profile": obj({"roles": array(["admin"])})},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "issue", False), "admin@example.com"),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "tokens", False), "length", False),
        0,
    )
    return UNDEFINED


call(test, "admin email OTP cannot bypass separate admin authentication", _fn12)


@async_function
async def _fn13(*_extra):
    for _item14 in iterable(
        array(
            [
                obj({"user": obj({"uid": "disabled"}, {"disabled": True})}),
                obj(
                    {"user": obj({"uid": "paused"})}, {"profile": obj({"paused": True})}
                ),
            ]
        )
    ):
        settings = _item14
        flow = call(identityFixture, settings)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(flow, "issue", False), "ajay@example.com"),
                    obj({"code": "permission-denied"}),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "tokens", False), "length", False),
            0,
        )
    return UNDEFINED


call(test, "disabled and paused users receive no sign-in token", _fn13)
