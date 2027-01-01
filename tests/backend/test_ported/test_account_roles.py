"""Python port of test/account-roles.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(
    profile=UNDEFINED, uid=UNDEFINED, token=UNDEFINED, extra=UNDEFINED, *_extra
):
    if profile is UNDEFINED:
        profile = obj({"roles": array(["owner"])}, {"displayName": "TEST owner"})
    if uid is UNDEFINED:
        uid = "user"
    if token is UNDEFINED:
        token = obj()
    if extra is UNDEFINED:
        extra = array([])
    records = construct(
        Map,
        array([array(["users/user", call(structuredClone, profile)]), Spread(extra)]),
    )

    def _fn1(*_extra):
        return 100
        return UNDEFINED

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn4(path=UNDEFINED, data=UNDEFINED, *_extra):
            return call(get(records, "set", False), path, data)
            return UNDEFINED

        def _fn5(path=UNDEFINED, data=UNDEFINED, *_extra):
            return call(
                get(records, "set", False),
                path,
                obj(call(get(records, "get", False), path), data),
            )
            return UNDEFINED

        return call(handler, obj({"get": _fn3}, {"set": _fn4}, {"update": _fn5}))
        return UNDEFINED

    service = call(
        createAccountRoleService,
        obj(
            {"auth": (obj({"uid": uid}, {"token": token}) if truth(uid) else obj())},
            {"now": _fn1},
            {"store": obj({"transaction": _fn2})},
        ),
    )
    return obj({"service": service}, {"records": records})
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.account_roles import createAccountRoleService


@async_function
async def _fn6(*_extra):
    flow = call(
        fixture,
        obj({"roles": array(["broker", "owner"])}, {"approvalStatus": "approved"}),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            (await resolve(call(get(get(flow, "service", False), "read", False)))),
            "roles",
            False,
        ),
        array(["broker", "owner"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(flow, "service", False), "select", False),
                        obj({"role": "owner"}),
                    )
                )
            ),
            "route",
            False,
        ),
        "/owner",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(flow, "service", False), "select", False),
                        obj({"role": "broker"}),
                    )
                )
            ),
            "route",
            False,
        ),
        "/broker",
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "records", False), "size", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "users/user"),
            "activeRole",
            False,
        ),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "roles come from the server and selecting another device never changes global session state",
    _fn6,
)


@async_function
async def _fn7(*_extra):
    flow = call(fixture)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(flow, "service", False), "add", False),
                        obj({"role": "broker"}, {"approvalStatus": "approved"}),
                    )
                )
            ),
            "route",
            False,
        ),
        "/broker/approval",
    )
    (
        await resolve(
            call(
                get(get(flow, "service", False), "add", False), obj({"role": "broker"})
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            call(get(get(flow, "records", False), "get", False), "users/user"),
            "roles",
            False,
        ),
        array(["owner", "broker"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "users/user"),
            "approvalStatus",
            False,
        ),
        "pending",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "users/user"),
            "participantUids",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "users/user/roleEvents/broker",
            ),
            "grantsHomeAccess",
            False,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "adding a customer role is idempotent and never grants a home or property agent approval",
    _fn7,
)


@async_function
async def _fn8(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "service", False), "select", False),
                    obj({"role": "tenant"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "service", False), "add", False),
                    obj({"role": "admin"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    for _item9 in iterable(
        array(
            [
                obj({"roles": array(["admin"])}),
                obj({"roles": array(["owner"])}, {"paused": True}),
                UNDEFINED,
            ]
        )
    ):
        options = _item9
        current = call(fixture, options)
        if truth(binary("===", options, UNDEFINED)):
            call(get(get(current, "records", False), "delete", False), "users/user")
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(get(current, "service", False), "read", False)),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        get(call(fixture, obj(), None), "service", False), "read", False
                    )
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "unknown, admin, unregistered, anonymous, paused and missing roles cannot be selected",
    _fn8,
)


@async_function
async def _fn10(*_extra):
    broker = obj({"roles": array(["broker"])}, {"approvalStatus": "pending"})

    def _fn11(key=UNDEFINED, status=UNDEFINED, *_extra):
        if status is UNDEFINED:
            status = "approved"
        return array(
            [
                array(
                    [
                        ("brokerDeskAllowlist/" + string(key) + ""),
                        obj({"status": status}),
                    ]
                )
            ]
        )
        return UNDEFINED

    allow = _fn11
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    obj(
                                        {"roles": array(["broker"])},
                                        {"approvalStatus": "approved"},
                                    ),
                                ),
                                "service",
                                False,
                            ),
                            "read",
                            False,
                        )
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(call(fixture, broker), "service", False), "read", False)
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    broker,
                                    "user",
                                    obj({"phone_number": "+919876543210"}),
                                    call(allow, "9876543210"),
                                ),
                                "service",
                                False,
                            ),
                            "read",
                            False,
                        )
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    broker,
                                    "user",
                                    obj(
                                        {"email": "Raj@Example.com"},
                                        {"email_verified": True},
                                    ),
                                    call(allow, "raj@example.com"),
                                ),
                                "service",
                                False,
                            ),
                            "select",
                            False,
                        ),
                        obj({"role": "broker"}),
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    broker,
                                    "user",
                                    obj(
                                        {"email": "raj@example.com"},
                                        {"email_verified": False},
                                    ),
                                    call(allow, "raj@example.com"),
                                ),
                                "service",
                                False,
                            ),
                            "read",
                            False,
                        )
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        False,
        "unverified email never counts",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    broker,
                                    "user",
                                    obj({"phone_number": "+919876543210"}),
                                    call(allow, "9876543210", "rejected"),
                                ),
                                "service",
                                False,
                            ),
                            "read",
                            False,
                        )
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    broker,
                                    "user",
                                    obj({"phone_number": "+919000000000"}),
                                    call(allow, "9876543210"),
                                ),
                                "service",
                                False,
                            ),
                            "read",
                            False,
                        )
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    obj(
                                        {"roles": array(["broker", "owner"])},
                                        {"approvalStatus": "approved"},
                                    ),
                                ),
                                "service",
                                False,
                            ),
                            "select",
                            False,
                        ),
                        obj({"role": "owner"}),
                    )
                )
            ),
            "deskAccess",
            False,
        ),
        False,
        "only the property agent role opens the desk",
    )
    return UNDEFINED


call(
    test,
    "Rental Desk access: approved property agent, or allowlisted verified phone or email, and nobody else",
    _fn10,
)
