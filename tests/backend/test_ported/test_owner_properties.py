"""Python port of test/owner-properties.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    @async_function
    async def saveThrough(last=UNDEFINED, *_extra):
        if last is UNDEFINED:
            last = 4
        value = UNDEFINED
        step = 0
        while truth(binary("<=", step, last)):
            (
                value := (
                    await resolve(
                        call(
                            get(call(service, "owner"), "save", False),
                            obj(
                                {"id": chain_end(get(value, "id", True))},
                                {
                                    "revision": (
                                        0
                                        if nullish(
                                            _v1 := chain_end(
                                                get(value, "revision", True)
                                            )
                                        )
                                        else _v1
                                    )
                                },
                                {
                                    "operationId": call(
                                        get(
                                            call(String, binary("+", step, 1)),
                                            "repeat",
                                            False,
                                        ),
                                        32,
                                    )
                                },
                                {"step": step},
                                {"input": get(steps, step, False)},
                            ),
                        )
                    )
                )
            )
            update_local(step, (step := binary("+", step, 1)))
        return value
        return UNDEFINED

    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/owner",
                        obj({"roles": array(["owner"])}, {"phone": "+911111111111"}),
                    ]
                ),
                array(
                    [
                        "users/other",
                        obj({"roles": array(["owner"])}, {"phone": "+912222222222"}),
                    ]
                ),
                array(["users/admin", obj({"roles": array(["admin"])})]),
            ]
        ),
    )
    clock = obj({"value": call(get(Date, "parse", False), "2026-10-10T06:00:00Z")})

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        nonlocal records
        next = call(structuredClone, records)
        wrote = False

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), wrote, False)
            return call(get(next, "get", False), path)
            return UNDEFINED

        @async_function
        async def _fn4(address=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), wrote, False)

            def _fn5(_arg6=UNDEFINED, *_extra):
                _v7 = _arg6
                path = get(_v7, 0)
                value = get(_v7, 1)
                return (
                    binary("===", get(value, "address", False), address)
                    if truth(_v8 := call(get(path, "startsWith", False), "properties/"))
                    else _v8
                )
                return UNDEFINED

            def _fn9(_arg10=UNDEFINED, *_extra):
                _v11 = _arg10
                path = get(_v11, 0)
                value = get(_v11, 1)
                return obj(
                    value, {"id": get(call(get(path, "split", False), "/"), 1, False)}
                )
                return UNDEFINED

            return call(
                get(
                    call(
                        get(
                            array([Spread(call(get(next, "entries", False)))]),
                            "filter",
                            False,
                        ),
                        _fn5,
                    ),
                    "map",
                    False,
                ),
                _fn9,
            )
            return UNDEFINED

        def _fn12(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(get(next, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn13(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, value)),
            )
            return UNDEFINED

        result = await resolve(
            call(
                handler,
                obj(
                    {"get": _fn3},
                    {"findAddress": _fn4},
                    {"set": _fn12},
                    {"update": _fn13},
                ),
            )
        )
        (records := next)
        return result
        return UNDEFINED

    @async_function
    async def _fn14(uid=UNDEFINED, *_extra):
        def _fn15(_arg16=UNDEFINED, *_extra):
            _v17 = _arg16
            path = get(_v17, 0)
            value = get(_v17, 1)
            return (
                (
                    _v18
                    if truth(_v18 := unary("!", uid))
                    else binary("===", uid, get(value, "ownerUid", False))
                )
                if truth(
                    _v19 := call(get(path, "startsWith", False), "ownerProperties/")
                )
                else _v19
            )
            return UNDEFINED

        def _fn20(_arg21=UNDEFINED, *_extra):
            _v22 = _arg21
            path = get(_v22, 0)
            value = get(_v22, 1)
            return obj(
                value, {"id": get(call(get(path, "split", False), "/"), 1, False)}
            )
            return UNDEFINED

        return call(
            get(
                call(
                    get(
                        array([Spread(call(get(records, "entries", False)))]),
                        "filter",
                        False,
                    ),
                    _fn15,
                ),
                "map",
                False,
            ),
            _fn20,
        )
        return UNDEFINED

    store = obj({"transaction": _fn2}, {"list": _fn14})
    state = obj({"failed": False}, {"snapshots": 0})

    @async_function
    async def _fn23(*_extra):
        return "TEST_PRIVATE_PHOTO"
        return UNDEFINED

    @async_function
    async def _fn24(*_extra):
        pass
        return UNDEFINED

    @async_function
    async def _fn25(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        if truth(get(state, "failed", False)):
            raise as_exception(construct(Error, "TEST offline"))
        update(state, "snapshots", 1, False)

        def _fn26(spec=UNDEFINED, index=UNDEFINED, *_extra):
            return obj(
                spec,
                {
                    "path": (
                        "ownerPropertyPhotos/"
                        + string(get(grant, "propertyId", False))
                        + "/"
                        + string(uploadId)
                        + "/"
                        + string(index)
                        + ""
                    )
                },
                {"generation": "123"},
            )
            return UNDEFINED

        return call(get(get(grant, "specs", False), "map", False), _fn26)
        return UNDEFINED

    files = obj({"read": _fn23}, {"cleanup": _fn24}, {"snapshot": _fn25})

    def _fn27(uid=UNDEFINED, token=UNDEFINED, *_extra):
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

        def _fn28(*_extra):
            return get(clock, "value", False)
            return UNDEFINED

        return call(
            createOwnerPropertyService,
            obj(
                {"auth": (obj({"uid": uid}, {"token": token}) if truth(uid) else None)},
                {"store": store},
                {"files": files},
                {"now": _fn28},
            ),
        )
        return UNDEFINED

    service = _fn27

    def _fn29(path=UNDEFINED, *_extra):
        return call(get(records, "get", False), path)
        return UNDEFINED

    def _fn30(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(records, "set", False), path, value)
        return UNDEFINED

    return obj(
        {"service": service},
        {"saveThrough": saveThrough},
        {"clock": clock},
        {"state": state},
        {"get": _fn29},
        {"set": _fn30},
    )
    return UNDEFINED


from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.domain.properties.owner_properties import createOwnerPropertyService, validateOwnerPropertyStep


def _fn31(*_extra):
    for _item32 in iterable(array(["", "rjh", "1", "402", "A", "22/B", "घर"])):
        address = _item32

        def _fn33(*_extra):
            return call(
                validateOwnerPropertyStep,
                0,
                obj({"address": address}, {"name": "A"}, {"homeType": "Apartment"}),
            )
            return UNDEFINED

        call(get(js_assert, "doesNotThrow", False), _fn33)

    def _fn34(*_extra):
        return call(
            validateOwnerPropertyStep,
            0,
            obj({"address": "402"}, {"name": ""}, {"homeType": "Apartment"}),
        )
        return UNDEFINED

    call(get(js_assert, "doesNotThrow", False), _fn34)

    def _fn35(*_extra):
        return call(
            validateOwnerPropertyStep,
            0,
            obj({"address": "   "}, {"name": "rjh"}, {"homeType": "Apartment"}),
        )
        return UNDEFINED

    call(get(js_assert, "doesNotThrow", False), _fn35)
    return UNDEFINED


call(test, "owner setup accepts empty labels and arbitrary optional flat names", _fn31)
steps = array(
    [
        obj(
            {"address": "TEST ONLY Flat 1, Example Road, Hyderabad"},
            {"name": "TEST home"},
            {"homeType": "Apartment"},
        ),
        obj(
            {"rooms": "2 BHK"},
            {"bathrooms": 2},
            {"balconies": 1},
            {"floor": 2},
            {"totalFloors": 5},
            {"sizeSqFt": 1000},
            {"furnishing": "Semi"},
        ),
        obj({"features": array(["AC", "Lift"])}, {"pets": "Ask me"}),
        obj(
            {"rentPaise": 2000000},
            {"maintenancePaise": 200000},
            {"depositPaise": 4000000},
            {"availableFrom": "2026-10-11"},
            {"whoCanStay": "Anyone"},
            {"negotiable": False},
        ),
        obj({"teamPhotos": True}),
    ]
)


@async_function
async def _fn36(*_extra):
    flow = call(fixture)
    owner = call(get(flow, "service", False), "owner")
    input = obj(
        {"revision": 0},
        {"operationId": call(get("1", "repeat", False), 32)},
        {"step": 0},
        {"input": get(steps, 0, False)},
    )
    first = await resolve(call(get(owner, "save", False), input))
    call(get(js_assert, "equal", False), get(first, "revision", False), 1)
    call(
        get(js_assert, "equal", False),
        call(
            get(flow, "get", False),
            ("properties/" + string(get(first, "id", False)) + ""),
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(owner, "save", False), input))),
        first,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(owner, "save", False),
                    obj(
                        input, {"input": obj(get(steps, 0, False), {"name": "changed"})}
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
                    get(owner, "save", False),
                    obj(
                        {"id": get(first, "id", False)},
                        {"revision": 0},
                        {"step": 1},
                        {"input": get(steps, 1, False)},
                        {"operationId": call(get("2", "repeat", False), 32)},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    complete = await resolve(call(get(flow, "saveThrough", False)))
    call(
        get(js_assert, "equal", False), get(complete, "status", False), "property_added"
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("properties/" + string(get(complete, "id", False)) + ""),
            ),
            "ownerUid",
            False,
        ),
        "owner",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("properties/" + string(get(complete, "id", False)) + ""),
            ),
            "activeAgreementId",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("ownerProperties/" + string(get(complete, "id", False)) + ""),
            ),
            "feeOffer",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get((await resolve(call(get(owner, "list", False)))), "properties", False),
            "length",
            False,
        ),
        1,
    )
    return UNDEFINED


call(
    test,
    "owner property saves each step, retries once and publishes only a completed real property",
    _fn36,
)


@async_function
async def _fn37(*_extra):
    def _fn38(*_extra):
        return call(
            validateOwnerPropertyStep, 3, obj(get(steps, 3, False), {"rentPaise": 1.5})
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn38, obj({"code": "invalid-argument"}))

    def _fn39(*_extra):
        return call(
            validateOwnerPropertyStep,
            3,
            obj(get(steps, 3, False), {"availableFrom": "2026-02-30"}),
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn39, obj({"code": "invalid-argument"}))

    def _fn40(*_extra):
        return call(
            validateOwnerPropertyStep, 1, obj(get(steps, 1, False), {"floor": 8})
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn40, obj({"code": "invalid-argument"}))

    def _fn41(*_extra):
        return call(
            validateOwnerPropertyStep,
            2,
            obj(get(steps, 2, False), {"features": array(["secret feature"])}),
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn41, obj({"code": "invalid-argument"}))
    flow = call(fixture)
    value = await resolve(call(get(flow, "saveThrough", False), 0))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "save", False),
                    obj(
                        {"id": get(value, "id", False)},
                        {"revision": get(value, "revision", False)},
                        {"step": 4},
                        {"operationId": call(get("f", "repeat", False), 32)},
                        {"input": get(steps, 4, False)},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "owner validation rejects invalid amounts, skipped steps, unknown features, impossible dates and floors",
    _fn37,
)


@async_function
async def _fn42(*_extra):
    flow = call(fixture)
    value = await resolve(call(get(flow, "saveThrough", False)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "other"), "read", False),
                    obj({"id": get(value, "id", False)}),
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
                    get(call(get(flow, "service", False), "other"), "read", False),
                    obj({"id": get(value, "id", False)}, {"admin": True}),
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
                    get(call(get(flow, "service", False), "admin"), "read", False),
                    obj({"id": get(value, "id", False)}),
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
                        call(get(flow, "service", False), "owner", obj()), "read", False
                    ),
                    obj({"id": get(value, "id", False)}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False), None), "list", False)),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "admin"), "read", False),
                        obj({"id": get(value, "id", False)}, {"admin": True}),
                    )
                )
            ),
            "id",
            False,
        ),
        get(value, "id", False),
    )
    call(
        get(flow, "set", False),
        "users/owner",
        obj({"roles": array(["owner"])}, {"phone": "+911111111111"}, {"paused": True}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(call(get(flow, "service", False), "owner"), "list", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "only the verified owner accesses private drafts, uploads and reads; admin cannot impersonate an owner",
    _fn42,
)


@async_function
async def _fn43(*_extra):
    flow = call(fixture)
    value = await resolve(call(get(flow, "saveThrough", False), 3))
    owner = call(get(flow, "service", False), "owner")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(owner, "save", False),
                    obj(
                        {"id": get(value, "id", False)},
                        {"revision": get(value, "revision", False)},
                        {"step": 4},
                        {"operationId": call(get("5", "repeat", False), 32)},
                        {"input": obj({"teamPhotos": False})},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    grant = await resolve(
        call(
            get(owner, "beginPhotos", False),
            obj(
                {"id": get(value, "id", False)},
                {"revision": get(value, "revision", False)},
                {"operationId": call(get("a", "repeat", False), 32)},
                {
                    "specs": array(
                        [
                            obj(
                                {"contentType": "image/jpeg"},
                                {"size": 100},
                                {"sha256": call(get("b", "repeat", False), 64)},
                            )
                        ]
                    )
                },
            ),
        )
    )
    assign(get(flow, "state", False), "failed", True, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(owner, "completePhotos", False),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("ownerProperties/" + string(get(value, "id", False)) + ""),
            ),
            "revision",
            False,
        ),
        get(value, "revision", False),
    )
    assign(get(flow, "state", False), "failed", False, "=")
    saved = await resolve(
        call(
            get(owner, "completePhotos", False),
            obj({"uploadId": get(grant, "uploadId", False)}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(saved, "photos", False), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(saved, "photos", False), 0, False), "path", False),
        UNDEFINED,
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(owner, "completePhotos", False),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                )
            )
        ),
        saved,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "state", False), "snapshots", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(owner, "readPhoto", False),
                        obj({"id": get(value, "id", False)}, {"index": 0}),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST_PRIVATE_PHOTO",
    )
    return UNDEFINED


call(
    test,
    "private photos survive retries, strip object paths and require team photos or received uploads",
    _fn43,
)


@async_function
async def _fn44(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), None), "completePhotos", False
                    ),
                    obj({"uploadId": call(get("0", "repeat", False), 64)}),
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "owner"),
                        "completePhotos",
                        False,
                    ),
                    obj({"uploadId": call(get("0", "repeat", False), 64)}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    property = await resolve(call(get(flow, "saveThrough", False), 3))
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "owner"), "beginPhotos", False),
            obj(
                {"id": get(property, "id", False)},
                {"revision": get(property, "revision", False)},
                {"operationId": call(get("a", "repeat", False), 32)},
                {
                    "specs": array(
                        [
                            obj(
                                {"contentType": "image/jpeg"},
                                {"size": 100},
                                {"sha256": call(get("b", "repeat", False), 64)},
                            )
                        ]
                    )
                },
            ),
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "other"),
                        "completePhotos",
                        False,
                    ),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "state", False), "snapshots", False),
        0,
    )
    return UNDEFINED


call(
    test,
    "photo completion rejects anonymous missing grants before private reads or file processing",
    _fn44,
)


@async_function
async def _fn45(*_extra):
    for _item46 in iterable(array(["", "rjh"])):
        name = _item46
        flow = call(fixture)
        call(
            get(flow, "set", False),
            "properties/unrelated",
            obj({"address": ""}, {"ownerUid": "other"}),
        )
        property = UNDEFINED
        step = 0
        while truth(binary("<", step, get(steps, "length", False))):
            (
                property := (
                    await resolve(
                        call(
                            get(
                                call(get(flow, "service", False), "owner"),
                                "save",
                                False,
                            ),
                            obj(
                                {"id": chain_end(get(property, "id", True))},
                                {
                                    "revision": (
                                        0
                                        if nullish(
                                            _v47 := chain_end(
                                                get(property, "revision", True)
                                            )
                                        )
                                        else _v47
                                    )
                                },
                                {"step": step},
                                {
                                    "operationId": call(
                                        get(
                                            call(String, binary("+", step, 1)),
                                            "padStart",
                                            False,
                                        ),
                                        32,
                                        "0",
                                    )
                                },
                                {
                                    "input": (
                                        obj(
                                            get(steps, 0, False),
                                            {"address": ""},
                                            {"name": name},
                                        )
                                        if truth(binary("===", step, 0))
                                        else get(steps, step, False)
                                    )
                                },
                            ),
                        )
                    )
                )
            )
            update_local(step, (step := binary("+", step, 1)))
        call(
            get(js_assert, "equal", False),
            get(property, "status", False),
            "property_added",
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(
                    get(flow, "get", False),
                    ("properties/" + string(get(property, "id", False)) + ""),
                ),
                "address",
                False,
            ),
            name,
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(
                    get(flow, "get", False),
                    ("properties/" + string(get(property, "id", False)) + ""),
                ),
                "name",
                False,
            ),
            name,
        )
        call(
            get(js_assert, "equal", False),
            get(get(property, "details", False), "address", False),
            "",
        )
    return UNDEFINED


call(
    test,
    "blank and name-only properties complete without label collision checks",
    _fn45,
)


@async_function
async def _fn48(*_extra):
    flow = call(fixture)
    id = call(get("b", "repeat", False), 64)
    call(
        get(flow, "set", False),
        ("properties/" + string(id) + ""),
        obj(
            {"ownerUid": "other"},
            {"participantUids": array(["other"])},
            {"address": ""},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "save", False),
                    obj(
                        {"id": id},
                        {"revision": 0},
                        {"step": 0},
                        {"operationId": call(get("c", "repeat", False), 32)},
                        {
                            "input": obj(
                                get(steps, 0, False), {"address": ""}, {"name": "rjh"}
                            )
                        },
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(flow, "get", False), ("properties/" + string(id) + "")),
            "ownerUid",
            False,
        ),
        "other",
    )
    return UNDEFINED


call(test, "arbitrary labels never permit claiming another account property ID", _fn48)


@async_function
async def _fn49(*_extra):
    flow = call(fixture)
    call(
        get(flow, "set", False),
        "properties/other",
        obj(
            {"address": get(get(steps, 0, False), "address", False)},
            {"ownerUid": "other"},
        ),
    )
    call(
        get(js_assert, "equal", False),
        get((await resolve(call(get(flow, "saveThrough", False)))), "status", False),
        "property_added",
    )
    safe = call(fixture)
    value = await resolve(call(get(safe, "saveThrough", False)))
    call(
        get(safe, "set", False),
        ("properties/" + string(get(value, "id", False)) + ""),
        obj({"ownerUid": "owner"}, {"activeAgreementId": "existing"}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(safe, "service", False), "owner"), "save", False),
                    obj(
                        {"id": get(value, "id", False)},
                        {"revision": get(value, "revision", False)},
                        {"operationId": call(get("c", "repeat", False), 32)},
                        {"step": 0},
                        {"input": get(steps, 0, False)},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "free-text duplicates are allowed while active tenancies stay protected",
    _fn49,
)


@async_function
async def _fn50(*_extra):
    flow = call(fixture)
    value = await resolve(call(get(flow, "saveThrough", False)))
    owner = call(get(flow, "service", False), "owner")
    admin = call(get(flow, "service", False), "admin")
    check = obj(
        {"id": get(value, "id", False)},
        {"revision": get(value, "revision", False)},
        {"plan": "diy"},
        {"method": "visit"},
        {"day": "2026-10-11"},
        {"slot": "10:00–12:00"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(owner, "requestPlan", False), obj(check, {"day": "2026-10-10"})
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    requested = await resolve(call(get(owner, "requestPlan", False), check))
    details = obj(
        {"id": get(value, "id", False)},
        {"revision": get(requested, "revision", False)},
        {"action": "confirm"},
        {"managerName": "TEST manager"},
        {"managerPhone": "+919999999999"},
        {"day": "2026-10-11"},
        {"slot": "10:00–12:00"},
        {"reference": "TEST calendar booking"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(owner, "recordCheck", False), details),
                obj({"code": "permission-denied"}),
            )
        )
    )
    booked = await resolve(call(get(admin, "recordCheck", False), details))
    offer = obj(
        {"id": get(value, "id", False)},
        {"revision": get(booked, "revision", False)},
        {"action": "offer_fee"},
        {"checkCompleted": True},
        {"reference": "TEST completed check"},
        {"feeBps": 800},
        {"effectiveFrom": "2026-10-12"},
        {"notes": "TEST evidence"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "recordCheck", False), offer),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    assign(
        get(flow, "clock", False),
        "value",
        call(get(Date, "parse", False), "2026-10-11T06:00:00Z"),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "recordCheck", False), obj(offer, {"feeBps": 499})),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(admin, "recordCheck", False),
                    obj(offer, {"effectiveFrom": "2026-10-10"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    offered = await resolve(call(get(admin, "recordCheck", False), offer))
    call(get(js_assert, "equal", False), get(offered, "status", False), "fee_offered")
    call(
        get(js_assert, "equal", False),
        get(get(offered, "feeOffer", False), "feeBps", False),
        800,
    )
    call(
        get(js_assert, "equal", False),
        get(get(offered, "feeOffer", False), "status", False),
        "offered",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("properties/" + string(get(value, "id", False)) + ""),
            ),
            "activeAgreementId",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "adminAuditLogs/owner-property-"
                    + string(get(value, "id", False))
                    + "-"
                    + string(get(offered, "revision", False))
                    + ""
                ),
            ),
            "action",
            False,
        ),
        "owner_fee_offered",
    )
    return UNDEFINED


call(
    test,
    "real appointment and versioned fee need admin evidence, a completed check, 5–20% and future effective date",
    _fn50,
)
