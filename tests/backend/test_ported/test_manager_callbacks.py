"""Python port of test/manager-callbacks.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    def service(uid=UNDEFINED, token=UNDEFINED, *_extra):
        if uid is UNDEFINED:
            uid = "owner"
        if token is UNDEFINED:
            token = obj(
                {
                    "phone_number": chain_end(
                        get(
                            call(
                                get(records, "get", False),
                                ("users/" + string(uid) + ""),
                            ),
                            "phone",
                            True,
                        )
                    )
                },
                {"firebase": obj({"sign_in_provider": "phone"})},
            )

        @async_function
        async def _fn1(ownerUid=UNDEFINED, *_extra):
            return (
                "+911111111111"
                if truth(binary("===", ownerUid, "owner"))
                else "+913333333333"
            )
            return UNDEFINED

        def _fn2(*_extra):
            return clock
            return UNDEFINED

        return call(
            createManagerCallbackService,
            obj(
                {"auth": (obj({"uid": uid}, {"token": token}) if truth(uid) else None)},
                {"store": store},
                {"phoneForUser": _fn1},
                {"now": _fn2},
            ),
        )
        return UNDEFINED

    def input(action=UNDEFINED, payload=UNDEFINED, ownerUid=UNDEFINED, *_extra):
        nonlocal sequence
        if payload is UNDEFINED:
            payload = obj()
        return obj(
            {"action": action},
            {"payload": payload},
            (obj({"ownerUid": ownerUid}) if truth(ownerUid) else obj()),
            {
                "version": (
                    0
                    if nullish(
                        _v4 := chain_end(
                            get(
                                call(
                                    get(records, "get", False),
                                    (
                                        "ownerCallbacks/"
                                        + string(
                                            (
                                                "owner"
                                                if nullish(_v3 := ownerUid)
                                                else _v3
                                            )
                                        )
                                        + ""
                                    ),
                                ),
                                "version",
                                True,
                            )
                        )
                    )
                    else _v4
                )
            },
            {
                "operationId": call(
                    get(
                        call(
                            get(
                                (sequence := binary("+", sequence, 1)),
                                "toString",
                                False,
                            ),
                            16,
                        ),
                        "padStart",
                        False,
                    ),
                    32,
                    "0",
                )
            },
        )
        return UNDEFINED

    clock = call(get(Date, "parse", False), "2026-10-10T04:30:00Z")
    sequence = 0
    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/owner",
                        obj(
                            {"roles": array(["owner"])},
                            {"phone": "+911111111111"},
                            {"displayName": "TEST Owner"},
                        ),
                    ]
                ),
                array(
                    [
                        "users/other",
                        obj({"roles": array(["owner"])}, {"phone": "+913333333333"}),
                    ]
                ),
                array(
                    [
                        "users/manager",
                        obj(
                            {"roles": array(["admin"])}, {"displayName": "TEST Manager"}
                        ),
                    ]
                ),
                array(
                    [
                        "users/admin",
                        obj({"roles": array(["admin"])}, {"displayName": "TEST Team"}),
                    ]
                ),
                array(
                    [
                        "users/tenant",
                        obj({"roles": array(["tenant"])}, {"phone": "+912222222222"}),
                    ]
                ),
            ]
        ),
    )

    @async_function
    async def _fn5(handler=UNDEFINED, *_extra):
        copy = call(structuredClone, records)
        written = False

        @async_function
        async def _fn6(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), written, False)
            return call(structuredClone, call(get(copy, "get", False), path))
            return UNDEFINED

        @async_function
        async def _fn7(prefix=UNDEFINED, *_extra):
            def _fn8(_arg9=UNDEFINED, *_extra):
                _v10 = _arg9
                path = get(_v10, 0)
                return (
                    binary(
                        "===",
                        get(call(get(path, "split", False), "/"), "length", False),
                        2,
                    )
                    if truth(
                        _v11 := call(
                            get(path, "startsWith", False), ("" + string(prefix) + "/")
                        )
                    )
                    else _v11
                )
                return UNDEFINED

            def _fn12(_arg13=UNDEFINED, *_extra):
                _v14 = _arg13
                data = get(_v14, 1)
                return data
                return UNDEFINED

            return call(
                get(
                    call(get(array([Spread(copy)]), "filter", False), _fn8),
                    "map",
                    False,
                ),
                _fn12,
            )
            return UNDEFINED

        def _fn15(path=UNDEFINED, data=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(get(copy, "set", False), path, call(structuredClone, data))
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn6}, {"list": _fn7}, {"set": _fn15}))
        )
        call(get(records, "clear", False))
        for _item16 in iterable(copy):
            _v17 = _item16
            path = get(_v17, 0)
            value = get(_v17, 1)
            call(get(records, "set", False), path, value)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn5})

    def _fn18(millis=UNDEFINED, *_extra):
        nonlocal clock
        (clock := binary("+", clock, millis))
        return UNDEFINED

    def _fn19(*_extra):
        return clock
        return UNDEFINED

    return obj(
        {"records": records},
        {"service": service},
        {"input": input},
        {"advance": _fn18},
        {"time": _fn19},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.manager_callbacks import createManagerCallbackService, callbackWindow


def _fn20(*_extra):
    evening = call(get(Date, "parse", False), "2026-10-10T14:20:00Z")

    def _fn21(*_extra):
        return call(callbackWindow, "soon", evening)
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn21, obj({"code": "invalid-argument"}))

    def _fn22(*_extra):
        return call(callbackWindow, "made_up", evening)
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn22, obj({"code": "invalid-argument"}))
    call(
        get(js_assert, "equal", False),
        call(
            get(
                construct(
                    Date,
                    get(
                        call(callbackWindow, "tomorrow_morning", evening),
                        "fromMs",
                        False,
                    ),
                ),
                "toISOString",
                False,
            )
        ),
        "2026-10-11T03:30:00.000Z",
    )
    return UNDEFINED


call(
    test,
    "callback slots use India working hours and reject past/out-of-hours requests",
    _fn20,
)


@async_function
async def _fn23(*_extra):
    flow = call(fixture)
    token = obj(
        {"firebase": obj({"sign_in_provider": "custom"})},
        {"phone_number": "+911111111111"},
        {"email": "owner@example.com"},
        {"email_verified": True},
        {"trustkeyper_email_otp": True},
        {"trustkeyper_verified_phone": "+911111111111"},
    )
    result = await resolve(
        call(
            get(call(get(flow, "service", False), "owner", token), "record", False),
            call(
                get(flow, "input", False),
                "request",
                obj({"topic": "property"}, {"window": "soon"}),
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "callback", False), "phone", False),
        "+911111111111",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "service", False),
                            "owner",
                            obj(token, {"trustkeyper_verified_phone": UNDEFINED}),
                        ),
                        "read",
                        False,
                    )
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "linked email session can request callbacks, but profile-only phone cannot",
    _fn23,
)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    result = await resolve(
        call(
            get(call(get(flow, "service", False)), "record", False),
            call(
                get(flow, "input", False),
                "request",
                obj(
                    {"topic": "property"},
                    {"window": "soon"},
                    {"phone": "+919999999999"},
                ),
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "callback", False), "phone", False),
        "+911111111111",
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "callback", False), "status", False),
        "requested",
    )
    call(get(js_assert, "equal", False), get(result, "manager", False), None)
    call(
        get(js_assert, "equal", False),
        get(get(result, "callback", False), "scheduledAtMs", False),
        None,
    )
    call(
        get(js_assert, "equal", False),
        get(result, "deliveryStatus", False),
        "in_app_only",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(flow, "service", False), "other"), "read", False))
                )
            ),
            "callback",
            False,
        ),
        None,
    )
    call(
        get(js_assert, "equal", False),
        call(get(get(flow, "records", False), "has", False), "users/owner/property"),
        False,
    )
    return UNDEFINED


call(
    test,
    "owner requests verified-phone callbacks; no invented manager or confirmed booking",
    _fn24,
)


@async_function
async def _fn25(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False)), "record", False),
                call(
                    get(flow, "input", False),
                    "request",
                    obj({"topic": "tenant"}, {"window": "soon"}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "assign",
                    obj(
                        {"managerUid": "manager"},
                        {"phone": "+918088516875"},
                        {"email": "help@trustkeyper.com"},
                    ),
                    "owner",
                ),
            )
        )
    )
    record = call(
        get(get(flow, "records", False), "get", False), "ownerCallbacks/owner"
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "confirm",
                    obj({"scheduledAtMs": get(record, "requestedFromMs", False)}),
                    "owner",
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(get(call(get(flow, "service", False)), "read", False))
                    )
                ),
                "manager",
                False,
            ),
            "name",
            False,
        ),
        "TEST Manager",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "missed",
                        obj({"note": "TEST no answer on verified phone"}),
                        "owner",
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(get(flow, "advance", False), binary("*", 10, 60000))
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "missed",
                    obj({"note": "TEST no answer on verified phone"}),
                    "owner",
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(get(call(get(flow, "service", False)), "read", False))
                    )
                ),
                "callback",
                False,
            ),
            "status",
            False,
        ),
        "missed",
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False)), "record", False),
                call(
                    get(flow, "input", False),
                    "request",
                    obj({"topic": "tenant"}, {"window": "tomorrow_morning"}),
                ),
            )
        )
    )
    (
        record := call(
            get(get(flow, "records", False), "get", False), "ownerCallbacks/owner"
        )
    )
    call(get(js_assert, "equal", False), get(record, "status", False), "requested")
    call(get(js_assert, "equal", False), get(record, "attemptedAtMs", False), None)

    def _fn26(path=UNDEFINED, *_extra):
        return call(get(path, "includes", False), "/events/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(
                    array(
                        [Spread(call(get(get(flow, "records", False), "keys", False)))]
                    ),
                    "filter",
                    False,
                ),
                _fn26,
            ),
            "length",
            False,
        ),
        5,
    )
    return UNDEFINED


call(
    test,
    "admin assignment, confirmed slot, missed attempt and owner reschedule are audited",
    _fn25,
)


@async_function
async def _fn27(*_extra):
    flow = call(fixture)
    request = call(
        get(flow, "input", False), "request", obj({"topic": "plan"}, {"window": "soon"})
    )
    first = await resolve(
        call(get(call(get(flow, "service", False)), "record", False), request)
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(get(call(get(flow, "service", False)), "record", False), request)
            )
        ),
        first,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False)), "record", False),
                    obj(
                        request,
                        {"payload": obj({"topic": "tenant"}, {"window": "soon"})},
                    ),
                ),
                obj({"code": "already-exists"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False)), "record", False),
                    obj(call(get(flow, "input", False), "cancel"), {"version": 0}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False), "ownerCallbacks/owner"
            ),
            "status",
            False,
        ),
        "requested",
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False)), "record", False),
                call(get(flow, "input", False), "cancel"),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(
                            get(call(get(flow, "service", False)), "record", False),
                            request,
                        )
                    )
                ),
                "callback",
                False,
            ),
            "status",
            False,
        ),
        "cancelled",
    )
    return UNDEFINED


call(
    test,
    "changed versions and changed retry payloads never overwrite existing requests",
    _fn27,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False), None), "read", False)),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False), "tenant"), "read", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False)), "list", False)),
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
                        call(
                            get(flow, "service", False),
                            "owner",
                            obj(
                                {"phone_number": "+913333333333"},
                                {"firebase": obj({"sign_in_provider": "phone"})},
                            ),
                        ),
                        "read",
                        False,
                    )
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
                    get(
                        call(
                            get(flow, "service", False),
                            "owner",
                            obj(
                                {"phone_number": "+911111111111"},
                                {"firebase": obj({"sign_in_provider": "password"})},
                            ),
                        ),
                        "read",
                        False,
                    )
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
                    get(call(get(flow, "service", False)), "record", False),
                    call(
                        get(flow, "input", False),
                        "assign",
                        obj({"managerUid": "admin"}),
                        "other",
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/owner"),
        "paused",
        True,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False)), "read", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "paused, wrong-provider, other-role and owner team escalation are denied",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False)), "record", False),
                call(
                    get(flow, "input", False),
                    "request",
                    obj({"topic": "plan"}, {"window": "soon"}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "assign",
                        obj(
                            {"managerUid": "tenant"},
                            {"phone": "+918088516875"},
                            {"email": "help@trustkeyper.com"},
                        ),
                        "owner",
                    ),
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
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "assign",
                        obj(
                            {"managerUid": "manager"},
                            {"phone": "invalid"},
                            {"email": "fake@example.com"},
                        ),
                        "owner",
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "assign",
                    obj(
                        {"managerUid": "manager"},
                        {"phone": "+918088516875"},
                        {"email": "help@trustkeyper.com"},
                    ),
                    "owner",
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "confirm",
                        obj(
                            {
                                "scheduledAtMs": binary(
                                    "+",
                                    call(get(flow, "time", False)),
                                    binary("*", 60, 60000),
                                )
                            }
                        ),
                        "owner",
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/manager"),
        "paused",
        True,
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(flow, "service", False)), "read", False))
                )
            ),
            "manager",
            False,
        ),
        None,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "confirm",
                        obj(
                            {
                                "scheduledAtMs": binary(
                                    "+",
                                    call(get(flow, "time", False)),
                                    binary("*", 10, 60000),
                                )
                            }
                        ),
                        "owner",
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "manager must be active team; invalid contact, expired confirmation and future outcomes fail",
    _fn29,
)


@async_function
async def _fn30(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False)), "record", False),
                call(
                    get(flow, "input", False),
                    "request",
                    obj({"topic": "property"}, {"window": "soon"}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False)), "record", False),
                    call(
                        get(flow, "input", False),
                        "request",
                        obj({"topic": "property"}, {"window": "soon"}),
                    ),
                ),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "assign",
                    obj(
                        {"managerUid": "manager"},
                        {"phone": "+918088516875"},
                        {"email": "help@trustkeyper.com"},
                    ),
                    "owner",
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "confirm",
                    obj(
                        {
                            "scheduledAtMs": binary(
                                "+",
                                call(get(flow, "time", False)),
                                binary("*", 10, 60000),
                            )
                        }
                    ),
                    "owner",
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                call(
                    get(flow, "input", False),
                    "assign",
                    obj(
                        {"managerUid": "admin"},
                        {"phone": "+918088516875"},
                        {"email": "team@trustkeyper.com"},
                    ),
                    "owner",
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False), "ownerCallbacks/owner"
            ),
            "status",
            False,
        ),
        "requested",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False), "ownerCallbacks/owner"
            ),
            "scheduledAtMs",
            False,
        ),
        None,
    )
    return UNDEFINED


call(
    test,
    "rescheduling is rate limited and reassigning requires fresh confirmation",
    _fn30,
)


@async_function
async def _fn31(*_extra):
    flow = call(fixture)
    assign(
        call(get(get(flow, "records", False), "get", False), "users/owner"),
        "phone",
        "+919999999999",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "read", False),
                    obj({"ownerUid": "owner"}),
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
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    call(
                        get(flow, "input", False),
                        "assign",
                        obj(
                            {"managerUid": "manager"},
                            {"phone": "+918088516875"},
                            {"email": "help@trustkeyper.com"},
                        ),
                        "owner",
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "admin cannot treat an edited profile phone as a verified callback destination",
    _fn31,
)


@async_function
async def _fn32(*_extra):
    flow = call(fixture)
    request = call(
        get(flow, "input", False),
        "request",
        obj({"topic": "property"}, {"window": "soon"}),
    )
    (
        await resolve(
            call(get(call(get(flow, "service", False)), "record", False), request)
        )
    )
    assignment = call(
        get(flow, "input", False),
        "assign",
        obj(
            {"managerUid": "manager"},
            {"phone": "+918088516875"},
            {"email": "help@trustkeyper.com"},
        ),
        "owner",
    )
    assign(assignment, "operationId", get(request, "operationId", False), "=")
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                assignment,
            )
        )
    )

    def _fn33(path=UNDEFINED, *_extra):
        return call(get(path, "includes", False), "/events/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(
                    array(
                        [Spread(call(get(get(flow, "records", False), "keys", False)))]
                    ),
                    "filter",
                    False,
                ),
                _fn33,
            ),
            "length",
            False,
        ),
        2,
    )
    return UNDEFINED


call(
    test,
    "different actors reusing an operation id cannot overwrite each other’s audit events",
    _fn32,
)
