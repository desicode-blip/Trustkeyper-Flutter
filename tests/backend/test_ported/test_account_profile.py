"""Python port of test/account-profile.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/customer",
                        obj(
                            {"roles": array(["broker"])},
                            {"approvalStatus": "pending"},
                            {"displayName": "TEST name"},
                            {"phone": "forged-profile-phone"},
                            {"email": ""},
                            {"city": ""},
                            {"reraNumber": ""},
                        ),
                    ]
                )
            ]
        ),
    )
    person = obj(
        {"uid": "customer"},
        {"phoneNumber": "+919999999999"},
        {"email": "test@example.invalid"},
        {"emailVerified": True},
        {"disabled": False},
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            return call(get(records, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(
                get(records, "set", False),
                path,
                obj(call(get(records, "get", False), path), value),
            )
            return UNDEFINED

        return call(handler, obj({"get": _fn2}, {"update": _fn3}))
        return UNDEFINED

    store = obj({"transaction": _fn1})

    @async_function
    async def _fn4(*_extra):
        return person
        return UNDEFINED

    @async_function
    async def _fn5(_=UNDEFINED, displayName=UNDEFINED, *_extra):
        assign(person, "displayName", displayName, "=")
        return UNDEFINED

    identity = obj({"read": _fn4}, {"updateName": _fn5})

    def _fn6(auth=UNDEFINED, *_extra):
        def _fn7(*_extra):
            return 100
            return UNDEFINED

        return call(
            createAccountProfileService,
            obj(
                {"auth": auth}, {"store": store}, {"identity": identity}, {"now": _fn7}
            ),
        )
        return UNDEFINED

    return obj({"records": records}, {"person": person}, {"service": _fn6})
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.account_profile import createAccountProfileService


@async_function
async def _fn8(*_extra):
    _v9 = call(fixture)
    service = get(_v9, "service")
    result = await resolve(
        call(get(call(service, obj({"uid": "customer"})), "read", False))
    )
    call(get(js_assert, "equal", False), get(result, "phone", False), "+919999999999")
    call(get(js_assert, "equal", False), get(result, "emailVerified", False), True)
    call(get(js_assert, "equal", False), get(result, "bankVerified", False), False)
    return UNDEFINED


call(
    test,
    "profile uses actual Auth phone/email rather than forged profile proof; no bank verification is fabricated",
    _fn8,
)


@async_function
async def _fn10(*_extra):
    _v11 = call(fixture)
    service = get(_v11, "service")
    records = get(_v11, "records")
    account = call(service, obj({"uid": "customer"}))
    result = await resolve(
        call(
            get(account, "save", False),
            obj(
                {"displayName": " TEST updated "},
                {"city": " Hyderabad "},
                {"reraNumber": "TEST-RERA"},
                {"email": "test@example.invalid"},
                {"roles": array(["admin"])},
                {"approvalStatus": "approved"},
                {"bankVerified": True},
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(result, "displayName", False),
        "TEST updated",
    )
    call(
        get(js_assert, "equal", False),
        get((await resolve(call(get(account, "read", False)))), "city", False),
        "Hyderabad",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(call(get(records, "get", False), "users/customer"), "roles", False),
        array(["broker"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(records, "get", False), "users/customer"), "approvalStatus", False
        ),
        "pending",
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(records, "get", False), "users/customer"), "bankVerified", False),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "profile fields save and reopen without changing roles, approval or bank status",
    _fn10,
)


@async_function
async def _fn12(*_extra):
    _v13 = call(fixture)
    service = get(_v13, "service")
    records = get(_v13, "records")
    person = get(_v13, "person")
    account = call(service, obj({"uid": "customer"}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(account, "save", False),
                    obj({"displayName": "TEST"}, {"email": "other@example.invalid"}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(account, "save", False), obj({"displayName": ""}, {"email": ""})
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(account, "save", False),
                    obj(
                        {"displayName": "TEST"},
                        {"city": call(get("x", "repeat", False), 101)},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(service, None), "read", False)),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(service, None), "save", False),
                    obj({"displayName": "TEST"}),
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    assign(person, "disabled", True, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(account, "read", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(person, "disabled", False, "=")
    assign(call(get(records, "get", False), "users/customer"), "paused", True, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(account, "save", False), obj({"displayName": "TEST"})),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "unverified new email, missing name, long fields, disabled identity and anonymous/paused profile are rejected",
    _fn12,
)
