"""Python port of test/property-inspections.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    records = construct(
        Map,
        call(
            get(Object, "entries", False),
            obj(
                {
                    "users/broker": obj(
                        {"roles": array(["broker"])},
                        {"approvalStatus": "approved"},
                        {"displayName": "Test Broker"},
                    )
                },
                {
                    "users/owner": obj(
                        {"roles": array(["owner"])}, {"displayName": "Test Owner"}
                    )
                },
                {"users/tenant": obj({"roles": array(["tenant"])})},
                {"users/outsider": obj({"roles": array(["tenant"])})},
                {"users/admin": obj({"roles": array(["admin"])})},
                {
                    "properties/flat": obj(
                        {"brokerUid": "broker"},
                        {"address": "Test Property"},
                        {"agreementId": "home"},
                        {"participantUids": array(["outsider"])},
                    )
                },
                {
                    "agreements/home": obj(
                        {"propertyId": "flat"},
                        {"revision": 1},
                        {"participantUids": array(["broker", "owner", "tenant"])},
                        {
                            "agreementCopy": obj(
                                {"mode": "externally_signed"},
                                {"revision": 1},
                                {
                                    "people": array(
                                        [
                                            obj({"uid": "owner"}, {"role": "owner"}),
                                            obj({"uid": "tenant"}, {"role": "tenant"}),
                                        ]
                                    )
                                },
                            )
                        },
                    )
                },
            ),
        ),
    )

    def _fn1(*_extra):
        return "SERVER"
        return UNDEFINED

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        wrote = False
        writes = array([])

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), wrote, False)
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        @async_function
        async def _fn4(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), wrote, False)

            def _fn5(_arg6=UNDEFINED, *_extra):
                _v7 = _arg6
                key = get(_v7, 0)
                return call(get(key, "startsWith", False), ("" + string(path) + "/"))
                return UNDEFINED

            def _fn8(_arg9=UNDEFINED, *_extra):
                _v10 = _arg9
                key = get(_v10, 0)
                value = get(_v10, 1)
                return obj(
                    call(structuredClone, value),
                    {
                        "id": call(
                            get(call(get(key, "split", False), "/"), "at", False),
                            unary("-", 1),
                        )
                    },
                )
                return UNDEFINED

            return call(
                get(
                    call(get(array([Spread(records)]), "filter", False), _fn5),
                    "map",
                    False,
                ),
                _fn8,
            )
            return UNDEFINED

        def _fn11(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn12(*_extra):
                return call(
                    get(records, "set", False), path, call(structuredClone, value)
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn12)
            return UNDEFINED

        def _fn13(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn14(*_extra):
                return call(
                    get(records, "set", False),
                    path,
                    obj(
                        call(get(records, "get", False), path),
                        call(structuredClone, value),
                    ),
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn14)
            return UNDEFINED

        result = await resolve(
            call(
                handler,
                obj({"get": _fn3}, {"list": _fn4}, {"set": _fn11}, {"update": _fn13}),
            )
        )

        def _fn15(write=UNDEFINED, *_extra):
            return call(write)
            return UNDEFINED

        call(get(writes, "forEach", False), _fn15)
        return result
        return UNDEFINED

    store = obj({"timestamp": _fn1}, {"transaction": _fn2})
    currentTime = time

    @async_function
    async def _fn16(uid=UNDEFINED, id=UNDEFINED, *_extra):
        return obj(
            {"path": ("inspectionPhotos/" + string(id) + "/photo")},
            {"generation": "1"},
            {"size": 10},
            {"source": uid},
        )
        return UNDEFINED

    @async_function
    async def _fn17(*_extra):
        return obj({"size": 10}, {"base64": "TEST"})
        return UNDEFINED

    @async_function
    async def _fn18(*_extra):
        pass
        return UNDEFINED

    files = obj({"snapshot": _fn16}, {"read": _fn17}, {"cleanup": _fn18})

    def _fn19(uid=UNDEFINED, *_extra):
        def _fn20(*_extra):
            return currentTime
            return UNDEFINED

        return call(
            createInspectionService,
            obj(
                {"auth": (obj({"uid": uid}) if truth(uid) else obj())},
                {"store": store},
                {"files": files},
                {"now": _fn20},
            ),
        )
        return UNDEFINED

    service = _fn19

    def _fn21(*_extra):
        nonlocal currentTime
        (
            currentTime := binary(
                "+", currentTime, binary("*", binary("*", 16, 60), 1000)
            )
        )
        return UNDEFINED

    return obj(
        {"records": records}, {"service": service}, {"files": files}, {"advance": _fn21}
    )
    return UNDEFINED


from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.domain.inspections.property_inspections import createInspectionService
from backend.domain.tenancy.move_in_plan import moveInPlan

time = call(get(Date, "parse", False), "2026-10-10T12:00:00+05:30")
input = obj(
    {"propertyId": "flat"},
    {"agreementId": "home"},
    {"role": "broker"},
    {"room": "Kitchen"},
    {"title": "Sink tap"},
    {"note": "A small leak under the sink."},
    {"source": "camera"},
    {"operationId": call(get("a", "repeat", False), 32)},
)


@async_function
async def _fn22(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), input)
    )
    call(get(js_assert, "equal", False), get(grant, "actorName", False), "Test Broker")
    call(get(js_assert, "equal", False), get(grant, "startedAtMs", False), time)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "begin", False
                        ),
                        input,
                    )
                )
            ),
            "checkId",
            False,
        ),
        get(grant, "checkId", False),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "submit", False
                        ),
                        grant,
                    )
                )
            ),
            "submitted",
            False,
        ),
        True,
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )
    list = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "list", False),
            obj({"propertyId": "flat"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(list, "checks", False), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(list, "checks", False), 0, False), "receivedAtMs", False),
        time,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(list, "checks", False), 0, False), "status", False),
        "submitted",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "owner"),
                            "readPhoto",
                            False,
                        ),
                        obj(
                            {"propertyId": "flat"},
                            {"checkId": get(grant, "checkId", False)},
                        ),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST",
    )
    review = obj(
        {"propertyId": "flat"},
        {"checkId": get(grant, "checkId", False)},
        {"version": 1},
        {"operationId": call(get("b", "repeat", False), 32)},
        {"status": "approved"},
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "review", False), review
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "review", False), review
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(flow, "service", False), "broker"),
                                    "list",
                                    False,
                                ),
                                obj({"propertyId": "flat"}),
                            )
                        )
                    ),
                    "checks",
                    False,
                ),
                0,
                False,
            ),
            "status",
            False,
        ),
        "approved",
    )

    def _fn23(path=UNDEFINED, *_extra):
        return call(get(path, "startsWith", False), "adminAuditLogs/")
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
                _fn23,
            ),
            "length",
            False,
        ),
        1,
    )

    def _fn24(path=UNDEFINED, *_extra):
        return (
            _v25
            if truth(_v25 := call(get(path, "startsWith", False), "payouts/"))
            else call(get(path, "startsWith", False), "payments/")
        )
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        call(
            get(
                array([Spread(call(get(get(flow, "records", False), "keys", False)))]),
                "some",
                False,
            ),
            _fn24,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "camera upload, private snapshot, timeline and versioned admin review are authoritative and idempotent",
    _fn22,
)


@async_function
async def _fn26(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), input)
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )
    for _item27 in iterable(array(["list", "readPhoto"])):
        operation = _item27
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "outsider"),
                            operation,
                            False,
                        ),
                        obj(
                            {"propertyId": "flat"},
                            {"checkId": get(grant, "checkId", False)},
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
                    get(call(get(flow, "service", False), "tenant"), "begin", False),
                    input,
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
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(input, {"role": "admin"}),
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
                    get(call(get(flow, "service", False), None), "list", False),
                    obj({"propertyId": "flat"}),
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "forged property participant arrays and self-declared customer roles cannot access photos",
    _fn26,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    call(
        get(
            get(
                call(get(get(flow, "records", False), "get", False), "users/broker"),
                "roles",
                False,
            ),
            "push",
            False,
        ),
        "owner",
    )
    call(
        get(
            get(
                get(
                    call(
                        get(get(flow, "records", False), "get", False),
                        "agreements/home",
                    ),
                    "agreementCopy",
                    False,
                ),
                "people",
                False,
            ),
            "push",
            False,
        ),
        obj({"uid": "broker"}, {"role": "owner"}),
    )
    listed = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "list", False),
            obj({"propertyId": "flat"}, {"agreementId": "home"}, {"role": "owner"}),
        )
    )
    call(get(js_assert, "equal", False), get(listed, "actorRole", False), "owner")
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "begin", False
                        ),
                        obj(input, {"role": "owner"}),
                    )
                )
            ),
            "actorRole",
            False,
        ),
        "owner",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "broker"), "list", False),
                        obj({"propertyId": "flat"}, {"role": "broker"}),
                    )
                )
            ),
            "actorRole",
            False,
        ),
        "broker",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "users/broker"),
            "activeRole",
            False,
        ),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "a multi-role account captures under its selected linked role without changing another device session",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "owner"), "begin", False),
                        obj(input, {"role": "owner"}),
                    )
                )
            ),
            "actorRole",
            False,
        ),
        "owner",
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "revision",
        2,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "list", False),
                    obj({"propertyId": "flat"}),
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
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(input, {"agreementId": "other-home"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "owners and tenants are bound to the current external original, property and revision",
    _fn29,
)


@async_function
async def _fn30(*_extra):
    flow = call(fixture)
    delete(
        call(get(get(flow, "records", False), "get", False), "properties/flat"),
        "agreementId",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "tenant"), "list", False),
                        obj({"propertyId": "flat"}, {"agreementId": "home"}),
                    )
                )
            ),
            "canCapture",
            False,
        ),
        True,
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "begin", False),
            obj(input, {"role": "tenant"}),
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "tenant"), "submit", False), grant
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "owner"),
                            "readPhoto",
                            False,
                        ),
                        obj(
                            {"propertyId": "flat"},
                            {"checkId": get(grant, "checkId", False)},
                        ),
                    )
                )
            ),
            "size",
            False,
        ),
        10,
    )
    return UNDEFINED


call(
    test,
    "an explicitly selected linked agreement works without an unmaintained property agreement pointer",
    _fn30,
)


@async_function
async def _fn31(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), input)
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "submit", False),
                    grant,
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
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(input, {"title": "Other item"}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    for _item32 in iterable(
        array(
            [
                obj({"source": "gallery"}),
                obj({"title": "x"}),
                obj({"room": "invented"}),
                obj({"operationId": "unsafe/path"}),
                obj({"note": call(get("x", "repeat", False), 1001)}),
            ]
        )
    ):
        invalid = _item32
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "begin", False
                        ),
                        obj(input, invalid),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    call(get(flow, "advance", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    grant,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "upload ownership, expiry, payload binding, camera-only source and item limits are enforced",
    _fn31,
)


@async_function
async def _fn33(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "begin", False), input
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False),
        "agreements/other-home",
        call(
            structuredClone,
            call(get(get(flow, "records", False), "get", False), "agreements/home"),
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(input, {"agreementId": "other-home"}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "begin", False
                        ),
                        input,
                    )
                )
            ),
            "submitted",
            False,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "retry IDs cannot reuse a photo grant under a different linked agreement",
    _fn33,
)


@async_function
async def _fn34(*_extra):
    flow = call(fixture)
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "propertyDetails",
        obj({"rooms": "2 BHK"}),
        "=",
    )
    item = get(
        get(
            get(
                call(
                    moveInPlan,
                    call(
                        get(get(flow, "records", False), "get", False),
                        "agreements/home",
                    ),
                ),
                0,
                False,
            ),
            "items",
            False,
        ),
        0,
        False,
    )
    request = obj(
        input,
        {"room": "Living room"},
        {"title": get(item, "title", False)},
        {"itemId": get(item, "id", False)},
        {"purpose": "move_in"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    request,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False),
        "tenancies/home",
        obj(
            {"version": 1},
            {"phase": "preparing"},
            {"revision": 1},
            {"digest": UNDEFINED},
            {
                "roomConfiguration": obj(
                    {"bedrooms": 2}, {"washrooms": 2}, {"balcony": True}
                )
            },
            {"photoSlots": obj()},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "tenant"), "begin", False),
                    obj(request, {"role": "tenant"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), request)
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(get(get(flow, "records", False), "get", False), "tenancies/home"),
                "photoSlots",
                False,
            ),
            ("move_in:" + string(get(item, "id", False)) + ""),
            False,
        ),
        get(grant, "checkId", False),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "tenancies/home"),
            "version",
            False,
        ),
        2,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "tenancies/home"),
            "phase",
            False,
        ),
        "preparing",
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "tenancies/home"),
        "phase",
        "active",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(request, {"operationId": call(get("b", "repeat", False), 32)}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "official move-in photos require a confirmed room layout and atomically update the item index without releasing keys",
    _fn34,
)


@async_function
async def _fn35(*_extra):
    flow = call(fixture)
    call(
        get(get(flow, "records", False), "set", False),
        "tenancies/home",
        obj(
            {"version": 1},
            {"phase": "preparing"},
            {"revision": 1},
            {
                "roomConfiguration": obj(
                    {"bedrooms": 2}, {"washrooms": 2}, {"balcony": True}
                )
            },
            {"photoSlots": obj()},
        ),
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "begin", False),
            obj(
                input,
                {"room": "Fixtures & fittings"},
                {"itemId": "electricity"},
                {"purpose": "move_in_meter"},
            ),
        )
    )

    @async_function
    async def _fn36(*_extra):
        assign(
            call(get(get(flow, "records", False), "get", False), "tenancies/home"),
            "phase",
            "active",
            "=",
        )
        return obj({"generation": "1"})
        return UNDEFINED

    assign(get(flow, "files", False), "snapshot", _fn36, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    grant,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            call(get(get(flow, "records", False), "get", False), "tenancies/home"),
            "photoSlots",
            False,
        ),
        obj(),
    )
    return UNDEFINED


call(
    test,
    "official meter and room evidence cannot be published after the handover finishes during storage IO",
    _fn35,
)


@async_function
async def _fn37(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "begin", False),
            obj(input, {"role": "tenant"}),
        )
    )

    @async_function
    async def _fn38(*_extra):
        assign(
            call(get(get(flow, "records", False), "get", False), "agreements/home"),
            "participantUids",
            array(["broker", "owner"]),
            "=",
        )
        return obj({"generation": "1"})
        return UNDEFINED

    assign(get(flow, "files", False), "snapshot", _fn38, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "tenant"), "submit", False),
                    grant,
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )

    def _fn39(path=UNDEFINED, *_extra):
        return call(get(path, "includes", False), "/photoChecks/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        call(
            get(
                array([Spread(call(get(get(flow, "records", False), "keys", False)))]),
                "some",
                False,
            ),
            _fn39,
        ),
        False,
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/broker"),
        "paused",
        True,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "list", False),
                    obj({"propertyId": "flat"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "role revocation during snapshotting prevents publication; paused users cannot see private history",
    _fn37,
)


@async_function
async def _fn40(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), input)
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )
    review = obj(
        {"propertyId": "flat"},
        {"checkId": get(grant, "checkId", False)},
        {"version": 1},
        {"operationId": call(get("b", "repeat", False), 32)},
        {"status": "flagged"},
        {"note": "The pipe appears cracked."},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "review", False),
                    review,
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
                    get(call(get(flow, "service", False), "admin"), "review", False),
                    obj(review, {"note": "x"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "review", False), review
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "review", False),
                    obj(
                        review,
                        {"operationId": call(get("c", "repeat", False), 32)},
                        {"status": "approved"},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "review", False),
                    obj(review, {"status": "approved"}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "admin review requires actual private evidence, current version and an explanation for repair flags",
    _fn40,
)


@async_function
async def _fn41(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(get(call(get(flow, "service", False), "broker"), "begin", False), input)
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), grant
            )
        )
    )

    @async_function
    async def _fn42(*_extra):
        assign(
            call(get(get(flow, "records", False), "get", False), "agreements/home"),
            "participantUids",
            array(["broker", "owner"]),
            "=",
        )
        return obj({"base64": "PRIVATE"})
        return UNDEFINED

    assign(get(flow, "files", False), "read", _fn42, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "tenant"), "readPhoto", False
                    ),
                    obj(
                        {"propertyId": "flat"},
                        {"checkId": get(grant, "checkId", False)},
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False),
        "properties/flat/photoChecks/old",
        obj({"agreementId": "previous-home"}),
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(get(flow, "service", False), "owner"),
                                "list",
                                False,
                            ),
                            obj({"propertyId": "flat"}),
                        )
                    )
                ),
                "checks",
                False,
            ),
            "length",
            False,
        ),
        1,
    )
    return UNDEFINED


call(
    test,
    "a removed participant cannot receive a download after storage returns; old tenant checks stay private",
    _fn41,
)
