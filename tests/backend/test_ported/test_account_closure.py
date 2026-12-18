"""Python port of test/account-closure.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    clock = 1000000
    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/customer",
                        obj(
                            {"roles": array(["broker"])},
                            {"paused": False},
                            {"approvalStatus": "approved"},
                        ),
                    ]
                ),
                array(["users/admin", obj({"roles": array(["admin"])})]),
            ]
        ),
    )
    related = obj(
        {"agreements": array([])},
        {"payouts": array([])},
        {"rentPaymentIntents": array([])},
        {"moveOutRefundRequests": array([])},
    )
    calls = array([])
    disableFailure = False

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(get(records, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(
                get(records, "set", False),
                path,
                obj(
                    call(get(records, "get", False), path), call(structuredClone, value)
                ),
            )
            return UNDEFINED

        @async_function
        async def _fn5(name=UNDEFINED, *_extra):
            return call(structuredClone, get(related, name, False))
            return UNDEFINED

        return call(
            handler,
            obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}, {"related": _fn5}),
        )
        return UNDEFINED

    @async_function
    async def _fn6(*_extra):
        def _fn7(_arg8=UNDEFINED, *_extra):
            _v9 = _arg8
            path = get(_v9, 0)
            value = get(_v9, 1)
            return (
                call(
                    get(array(["closing", "closed", "restoring"]), "includes", False),
                    get(value, "status", False),
                )
                if truth(
                    _v10 := call(get(path, "startsWith", False), "accountClosures/")
                )
                else _v10
            )
            return UNDEFINED

        def _fn11(_arg12=UNDEFINED, *_extra):
            _v13 = _arg12
            value = get(_v13, 1)
            return value
            return UNDEFINED

        return call(
            get(
                call(get(array([Spread(records)]), "filter", False), _fn7), "map", False
            ),
            _fn11,
        )
        return UNDEFINED

    store = obj({"transaction": _fn1}, {"pending": _fn6})

    @async_function
    async def _fn14(uid=UNDEFINED, *_extra):
        call(get(calls, "push", False), array(["disable", uid]))
        if truth(disableFailure):
            raise as_exception(construct(Error, "TEST provider outage"))
        return UNDEFINED

    @async_function
    async def _fn15(uid=UNDEFINED, *_extra):
        return call(get(calls, "push", False), array(["revoke", uid]))
        return UNDEFINED

    @async_function
    async def _fn16(uid=UNDEFINED, *_extra):
        return call(get(calls, "push", False), array(["enable", uid]))
        return UNDEFINED

    identity = obj({"disable": _fn14}, {"revoke": _fn15}, {"enable": _fn16})

    def _fn17(uid=UNDEFINED, fresh=UNDEFINED, *_extra):
        if uid is UNDEFINED:
            uid = "customer"
        if fresh is UNDEFINED:
            fresh = True

        def _fn18(*_extra):
            return clock
            return UNDEFINED

        return call(
            createAccountClosureService,
            obj(
                {
                    "auth": (
                        obj(
                            {"uid": uid},
                            {
                                "token": obj(
                                    {
                                        "auth_time": (
                                            binary("/", clock, 1000)
                                            if truth(fresh)
                                            else 1
                                        )
                                    }
                                )
                            },
                        )
                        if truth(uid)
                        else None
                    )
                },
                {"store": store},
                {"identity": identity},
                {"now": _fn18},
            ),
        )
        return UNDEFINED

    service = _fn17

    def _fn19(value=UNDEFINED, *_extra):
        nonlocal clock
        (clock := value)
        return UNDEFINED

    def _fn20(value=UNDEFINED, *_extra):
        nonlocal disableFailure
        (disableFailure := value)
        return UNDEFINED

    return obj(
        {"records": records},
        {"related": related},
        {"calls": calls},
        {"service": service},
        {"identity": identity},
        {"setTime": _fn19},
        {"failDisable": _fn20},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.account_closure import createAccountClosureService

consent = obj(
    {"operationId": "test-operation"},
    {"confirmed": True},
    {"reason": "stopped"},
    {"note": ""},
)


@async_function
async def _fn21(*_extra):
    data = call(fixture)
    account = call(get(data, "service", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False), None), "read", False)),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False), "admin"), "close", False),
                    consent,
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(account, "close", False), obj(consent, {"confirmed": False})),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(data, "service", False), "customer", False),
                        "close",
                        False,
                    ),
                    consent,
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    call(
        get(get(get(data, "related", False), "agreements", False), "push", False),
        obj(
            {"status": "active"}, {"agreementCopy": obj({"mode": "externally_signed"})}
        ),
    )
    call(
        get(js_assert, "equal", False),
        get((await resolve(call(get(account, "read", False)))), "canClose", False),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(account, "close", False), consent),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(data, "calls", False), "length", False),
        0,
    )
    return UNDEFINED


call(
    test,
    "closure needs actual final consent, fresh own login and no active signed obligation",
    _fn21,
)


@async_function
async def _fn22(*_extra):
    data = call(fixture)
    assign(
        get(data, "related", False),
        "payouts",
        array(
            [
                obj(
                    {"mode": "test"},
                    {"amountPaise": 6300000},
                    {"status": "processing"},
                    {"recipientUid": "customer"},
                )
            ]
        ),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "duePaise",
            False,
        ),
        0,
    )
    call(
        get(get(get(data, "related", False), "payouts", False), "push", False),
        obj(
            {"mode": "live"},
            {"recipientUid": "customer"},
            {"status": "failed"},
            {"amountPaise": 1100000},
        ),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "duePaise",
            False,
        ),
        1100000,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    assign(
        get(data, "related", False),
        "payouts",
        array([obj({"status": "pending"}, {"amountPaise": 1000})]),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    assign(get(data, "related", False), "payouts", array([]), "=")
    assign(
        get(data, "related", False),
        "rentPaymentIntents",
        array([obj({"mode": "live"}, {"status": "creation_unknown"})]),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "real unsettled recipient payouts and unknown payment history block; test captures do not fabricate money due",
    _fn22,
)


@async_function
async def _fn23(*_extra):
    data = call(fixture)
    call(
        get(get(data, "records", False), "set", False),
        "agreements/history",
        obj({"status": "completed"}, {"privateLegalAudit": "TEST"}),
    )
    result = await resolve(
        call(get(call(get(data, "service", False)), "close", False), consent)
    )
    call(get(js_assert, "equal", False), get(result, "closed", False), True)
    call(get(js_assert, "equal", False), get(result, "recordsRetained", False), True)
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "paused",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(get(get(data, "records", False), "get", False), "users/customer"),
                "accountClosure",
                False,
            ),
            "status",
            False,
        ),
        "closed",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(data, "calls", False),
        array([array(["disable", "customer"]), array(["revoke", "customer"])]),
    )
    call(
        get(js_assert, "ok", False),
        call(get(get(data, "records", False), "has", False), "agreements/history"),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(data, "service", False)), "close", False), consent
                    )
                )
            ),
            "closed",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(get(data, "calls", False), "length", False),
        2,
    )
    return UNDEFINED


call(
    test,
    "confirmed closure disables Auth, revokes sessions, pauses access and retains shared legal records",
    _fn23,
)


@async_function
async def _fn24(*_extra):
    data = call(fixture)
    call(get(data, "failDisable", False), True)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False)), "close", False), consent),
                obj({"code": "unavailable"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(get(get(data, "records", False), "get", False), "users/customer"),
                "accountClosure",
                False,
            ),
            "status",
            False,
        ),
        "closing",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "paused",
            False,
        ),
        True,
    )
    call(get(data, "failDisable", False), False)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(data, "service", False)), "close", False),
                        obj(consent, {"operationId": "new-reopen-operation"}),
                    )
                )
            ),
            "closed",
            False,
        ),
        True,
    )
    return UNDEFINED


call(
    test,
    "uncertain Auth disable remains paused, does not claim closed, and can resume after reopening",
    _fn24,
)


@async_function
async def _fn25(*_extra):
    data = call(fixture)
    (
        await resolve(
            call(get(call(get(data, "service", False)), "close", False), consent)
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False)), "list", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False)), "restore", False),
                    obj({"uid": "customer"}),
                ),
                obj({"code": "permission-denied"}),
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
                            get(
                                call(get(data, "service", False), "admin"),
                                "list",
                                False,
                            )
                        )
                    )
                ),
                "requests",
                False,
            ),
            "length",
            False,
        ),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(data, "service", False), "admin"), "restore", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "restored",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "paused",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "roles",
            False,
        ),
        array(["broker"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "approvalStatus",
            False,
        ),
        "approved",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(get(data, "service", False), "admin"),
                                "list",
                                False,
                            )
                        )
                    )
                ),
                "requests",
                False,
            ),
            "length",
            False,
        ),
        0,
    )
    (
        await resolve(
            call(
                get(call(get(data, "service", False)), "close", False),
                obj(consent, {"operationId": "second"}),
            )
        )
    )
    call(get(data, "setTime", False), binary("+", 1000000, binary("*", 8, 86400000)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False), "admin"), "restore", False),
                    obj({"uid": "customer"}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "only an active admin restores within seven days, retaining original roles and approvals",
    _fn25,
)


@async_function
async def _fn26(*_extra):
    data = call(fixture)
    assign(
        get(data, "related", False),
        "moveOutRefundRequests",
        array(
            [
                obj(
                    {"status": "requested"},
                    {"paymentId": "pay_fixture"},
                    {"mode": "test"},
                )
            ]
        ),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    call(
        get(get(data, "records", False), "set", False),
        "payments/pay_fixture",
        obj({"mode": "test"}, {"payerUid": "someone-else"}),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    call(
        get(get(data, "records", False), "set", False),
        "payments/pay_fixture",
        obj({"mode": "test"}, {"payerUid": "customer"}),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        True,
    )
    call(
        get(get(data, "records", False), "set", False),
        "payments/pay_fixture",
        obj({"mode": "live"}, {"payerUid": "customer"}),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(call(get(data, "service", False)), "read", False))
                )
            ),
            "canClose",
            False,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "a pending real or unknown refund blocks closure; only an actual same-payer test payment is exempt",
    _fn26,
)


@async_function
async def _fn27(*_extra):
    data = call(fixture)
    release = UNDEFINED
    started = UNDEFINED

    def _fn28(resolve=UNDEFINED, *_extra):
        nonlocal started
        (started := resolve)
        return UNDEFINED

    begun = construct(Promise, _fn28)

    def _fn29(resolve=UNDEFINED, *_extra):
        nonlocal release
        (release := resolve)
        return UNDEFINED

    held = construct(Promise, _fn29)

    @async_function
    async def _fn30(uid=UNDEFINED, *_extra):
        call(get(get(data, "calls", False), "push", False), array(["disable", uid]))
        call(started)
        (await resolve(held))
        return UNDEFINED

    assign(get(data, "identity", False), "disable", _fn30, "=")
    first = call(get(call(get(data, "service", False)), "close", False), consent)
    (await resolve(begun))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False)), "close", False), consent),
                obj({"code": "unavailable"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False), "admin"), "restore", False),
                    obj({"uid": "customer"}),
                ),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(data, "calls", False),
        array([array(["disable", "customer"])]),
    )
    call(release)
    call(
        get(js_assert, "equal", False),
        get((await resolve(first)), "closed", False),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(data, "service", False), "admin"), "restore", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "restored",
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
                            call(get(data, "service", False), "admin"), "restore", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "restored",
            False,
        ),
        True,
    )

    def _fn31(_arg32=UNDEFINED, *_extra):
        _v33 = _arg32
        action = get(_v33, 0)
        return binary("===", action, "enable")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "calls", False), "filter", False), _fn31),
            "length",
            False,
        ),
        1,
    )
    return UNDEFINED


call(
    test,
    "concurrent closure retry and restoration cannot race Auth disable against enable",
    _fn27,
)


@async_function
async def _fn34(*_extra):
    data = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False), "admin"), "finish", False),
                    obj({"uid": "customer"}),
                ),
            )
        )
    )
    call(get(data, "failDisable", False), True)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False)), "close", False), consent),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False)), "finish", False),
                    obj({"uid": "customer"}),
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
                    get(call(get(data, "service", False), "admin"), "restore", False),
                    obj({"uid": "customer"}),
                ),
            )
        )
    )
    call(get(data, "failDisable", False), False)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(data, "service", False), "admin"), "finish", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "closed",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(get(get(data, "records", False), "get", False), "users/customer"),
                "accountClosure",
                False,
            ),
            "status",
            False,
        ),
        "closed",
    )
    return UNDEFINED


call(
    test,
    "admin can finish an uncertain already-consented closure but cannot start one for a customer",
    _fn34,
)


@async_function
async def _fn35(*_extra):
    data = call(fixture)
    (
        await resolve(
            call(get(call(get(data, "service", False)), "close", False), consent)
        )
    )
    deadline = get(
        call(
            get(get(data, "records", False), "get", False), "accountClosures/customer"
        ),
        "restoreUntilMs",
        False,
    )

    @async_function
    async def _fn36(*_extra):
        raise as_exception(construct(Error, "TEST ambiguous enable"))
        return UNDEFINED

    assign(get(data, "identity", False), "enable", _fn36, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(data, "service", False), "admin"), "restore", False),
                    obj({"uid": "customer"}),
                ),
                obj({"code": "unavailable"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(data, "records", False), "get", False), "users/customer"),
            "paused",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(data, "records", False), "get", False),
                "accountClosures/customer",
            ),
            "restoreUntilMs",
            False,
        ),
        deadline,
    )
    call(get(data, "setTime", False), binary("+", deadline, 1))

    @async_function
    async def _fn37(uid=UNDEFINED, *_extra):
        return call(
            get(get(data, "calls", False), "push", False), array(["enable", uid])
        )
        return UNDEFINED

    assign(get(data, "identity", False), "enable", _fn37, "=")
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(data, "service", False), "admin"), "restore", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "restored",
            False,
        ),
        True,
    )
    return UNDEFINED


call(
    test,
    "uncertain restoration stays paused, retries the same transition and does not extend the original deadline",
    _fn35,
)


@async_function
async def _fn38(*_extra):
    data = call(fixture)
    call(get(data, "failDisable", False), True)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(data, "service", False)), "close", False), consent),
            )
        )
    )
    confirmedAtMs = binary("+", 1000000, binary("*", 8, 86400000))
    call(get(data, "setTime", False), confirmedAtMs)
    call(get(data, "failDisable", False), False)
    result = await resolve(
        call(
            get(call(get(data, "service", False), "admin"), "finish", False),
            obj({"uid": "customer"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(result, "restoreUntilMs", False),
        binary("+", confirmedAtMs, binary("*", 7, 86400000)),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(data, "records", False), "get", False),
                "accountClosures/customer",
            ),
            "closedAtMs",
            False,
        ),
        confirmedAtMs,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(data, "service", False), "admin"), "restore", False
                        ),
                        obj({"uid": "customer"}),
                    )
                )
            ),
            "restored",
            False,
        ),
        True,
    )
    return UNDEFINED


call(
    test,
    "an outage does not consume the seven-day restoration window before closure is actually confirmed",
    _fn38,
)
