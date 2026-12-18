"""Python port of test/agreement-imports.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/broker",
                        obj(
                            {"roles": array(["broker"])},
                            {"approvalStatus": "approved"},
                            {"phone": "+919999999999"},
                        ),
                    ]
                ),
                array(["users/admin", obj({"roles": array(["admin"])})]),
                array(
                    [
                        "users/other",
                        obj(
                            {"roles": array(["broker"])},
                            {"approvalStatus": "approved"},
                            {"phone": "+918888888888"},
                        ),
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
    clock = obj({"value": 1000})
    state = obj(
        {"snapshots": 0},
        {"signedHash": call(get("b", "repeat", False), 64)},
        {"fail": False},
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        nonlocal records
        next = call(structuredClone, records)
        wrote = False

        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                wrote,
                False,
                "All reads must precede writes",
            )
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(get(next, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, value)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}))
        )
        (records := next)
        return result
        return UNDEFINED

    @async_function
    async def _fn5(collection=UNDEFINED, uid=UNDEFINED, *_extra):
        def _fn6(_arg7=UNDEFINED, *_extra):
            _v8 = _arg7
            path = get(_v8, 0)
            value = get(_v8, 1)
            return (
                (
                    _v10
                    if truth(_v10 := unary("!", uid))
                    else binary("===", get(value, "brokerUid", False), uid)
                )
                if truth(
                    _v11 := (
                        unary(
                            "!",
                            call(
                                get(
                                    call(
                                        get(path, "slice", False),
                                        binary(
                                            "+", get(collection, "length", False), 1
                                        ),
                                    ),
                                    "includes",
                                    False,
                                ),
                                "/",
                            ),
                        )
                        if truth(
                            _v9 := call(
                                get(path, "startsWith", False),
                                ("" + string(collection) + "/"),
                            )
                        )
                        else _v9
                    )
                )
                else _v11
            )
            return UNDEFINED

        def _fn12(_arg13=UNDEFINED, *_extra):
            _v14 = _arg13
            path = get(_v14, 0)
            value = get(_v14, 1)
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
                    _fn6,
                ),
                "map",
                False,
            ),
            _fn12,
        )
        return UNDEFINED

    store = obj({"transaction": _fn1}, {"list": _fn5})

    @async_function
    async def _fn15(*_extra):
        return "PRIVATE-TEST-PDF"
        return UNDEFINED

    @async_function
    async def _fn16(*_extra):
        pass
        return UNDEFINED

    @async_function
    async def _fn17(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        if truth(get(state, "fail", False)):
            raise as_exception(construct(Error, "TEST failed snapshot"))
        update(state, "snapshots", 1, False)
        return obj(
            {
                "path": (
                    "agreementImportFiles/"
                    + string(get(grant, "requestId", False))
                    + "/"
                    + string(get(grant, "kind", False))
                    + "/"
                    + string(uploadId)
                    + ".pdf"
                )
            },
            {"generation": "123"},
            {"size": 100},
            {
                "sha256": (
                    get(state, "signedHash", False)
                    if truth(binary("===", get(grant, "kind", False), "signed"))
                    else call(get("a", "repeat", False), 64)
                )
            },
            {"pageCount": 2},
        )
        return UNDEFINED

    files = obj({"read": _fn15}, {"cleanup": _fn16}, {"snapshot": _fn17})
    input = obj(
        {"operationId": call(get("a", "repeat", False), 32)},
        {"pagesReviewed": True},
        {
            "files": array(
                [
                    obj(
                        {"sha256": call(get("a", "repeat", False), 64)},
                        {"size": 100},
                        {"contentType": "application/pdf"},
                    )
                ]
            )
        },
        {
            "signers": array(
                [
                    obj(
                        {"name": "TEST Owner"},
                        {"phone": "+911111111111"},
                        {"role": "owner"},
                    ),
                    obj(
                        {"name": "TEST Tenant"},
                        {"phone": "+912222222222"},
                        {"role": "tenant"},
                    ),
                ]
            )
        },
    )

    def _fn18(path=UNDEFINED, *_extra):
        return call(get(records, "get", False), path)
        return UNDEFINED

    def _fn19(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(records, "set", False), path, value)
        return UNDEFINED

    def _fn20(*_extra):
        return get(records, "size", False)
        return UNDEFINED

    def _fn21(uid=UNDEFINED, token=UNDEFINED, *_extra):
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

        def _fn22(*_extra):
            return get(clock, "value", False)
            return UNDEFINED

        return call(
            createAgreementImportService,
            obj(
                {"auth": (obj({"uid": uid}, {"token": token}) if truth(uid) else None)},
                {"store": store},
                {"files": files},
                {"now": _fn22},
            ),
        )
        return UNDEFINED

    return obj(
        {"input": input},
        {"state": state},
        {"clock": clock},
        {"get": _fn18},
        {"set": _fn19},
        {"size": _fn20},
        {"service": _fn21},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.infrastructure.files.pdf import PDFDocument
from backend.domain.agreements.agreement_imports import createAgreementImportService, validateImportFiles, validateImportSigners
from backend.infrastructure.files.agreement_import_files import validateImportedPages


@async_function
async def _fn23(*_extra):
    flow = call(fixture)
    broker = call(get(flow, "service", False), "broker")
    grant = await resolve(call(get(broker, "begin", False), get(flow, "input", False)))
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
            ),
            "status",
            False,
        ),
        "uploading",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get((await resolve(call(get(broker, "list", False)))), "requests", False),
            "length",
            False,
        ),
        0,
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(broker, "complete", False),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                )
            )
        ),
        obj({"requestId": get(grant, "requestId", False)}, {"ready": True}),
    )
    size = call(get(flow, "size", False))
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(broker, "begin", False), get(flow, "input", False))
                )
            ),
            "completed",
            False,
        ),
        True,
    )
    (
        await resolve(
            call(
                get(broker, "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "state", False), "snapshots", False),
        1,
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    request = call(
        get(flow, "get", False),
        ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
    )
    call(get(js_assert, "equal", False), get(request, "status", False), "received")
    call(get(js_assert, "equal", False), get(request, "pageCount", False), 2)
    call(
        get(js_assert, "deepEqual", False),
        get(request, "signers", False),
        get(get(flow, "input", False), "signers", False),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "adminAuditLogs/import-"
                    + string(get(grant, "requestId", False))
                    + "-2"
                ),
            ),
            "action",
            False,
        ),
        "signing_pages_received",
    )
    visible = get(
        get((await resolve(call(get(broker, "list", False)))), "requests", False),
        0,
        False,
    )
    call(get(js_assert, "equal", False), get(visible, "sourceFile", False), UNDEFINED)
    call(
        get(js_assert, "equal", False), get(visible, "payloadDigest", False), UNDEFINED
    )
    call(get(js_assert, "equal", False), get(visible, "hasSource", False), True)
    return UNDEFINED


call(
    test,
    "sign-only sends immutable reviewed pages once, retains people and private audit",
    _fn23,
)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "begin", False),
            get(flow, "input", False),
        )
    )
    for _item25 in iterable(array([None, "tenant", "missing"])):
        uid = _item25
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "begin", False),
                        get(flow, "input", False),
                    ),
                )
            )
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "broker", obj()),
                        "begin",
                        False,
                    ),
                    get(flow, "input", False),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    for _item26 in iterable(
        array([obj({"paused": True}), obj({"approvalStatus": "pending"})])
    ):
        update = _item26
        previous = call(get(flow, "get", False), "users/broker")
        call(get(flow, "set", False), "users/broker", obj(previous, update))
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "begin", False
                        ),
                        get(flow, "input", False),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
        call(get(flow, "set", False), "users/broker", previous)
    for _item27 in iterable(array(["other", "tenant"])):
        uid = _item27
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "read", False),
                        obj({"requestId": get(grant, "requestId", False)}),
                    ),
                )
            )
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "complete", False),
                        obj({"uploadId": get(grant, "uploadId", False)}),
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
                                    call(get(flow, "service", False), "other"),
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
    return UNDEFINED


call(
    test,
    "anonymous, unverified, unrelated, paused and unapproved accounts cannot send or read imports",
    _fn24,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "begin", False),
            get(flow, "input", False),
        )
    )

    def _fn29(person=UNDEFINED, *_extra):
        return obj(
            person, {"name": ("" + string(get(person, "name", False)) + " changed")}
        )
        return UNDEFINED

    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(
                        get(flow, "input", False),
                        {
                            "signers": call(
                                get(
                                    get(get(flow, "input", False), "signers", False),
                                    "map",
                                    False,
                                ),
                                _fn29,
                            )
                        },
                    ),
                ),
                obj({"code": "already-exists"}),
            )
        )
    )
    for _item30 in iterable(
        array(
            [
                array([]),
                array(
                    [
                        get(get(get(flow, "input", False), "files", False), 0, False),
                        get(get(get(flow, "input", False), "files", False), 0, False),
                    ]
                ),
                array(
                    [
                        obj(
                            get(
                                get(get(flow, "input", False), "files", False), 0, False
                            ),
                            {"size": 21000000},
                        )
                    ]
                ),
                array(
                    [
                        obj(
                            get(
                                get(get(flow, "input", False), "files", False), 0, False
                            ),
                            {"contentType": "text/plain"},
                        )
                    ]
                ),
                array(
                    [
                        obj(
                            get(
                                get(get(flow, "input", False), "files", False), 0, False
                            ),
                            {"sha256": "wrong"},
                        )
                    ]
                ),
            ]
        )
    ):
        value = _item30

        def _fn31(*_extra):
            return call(validateImportFiles, value)
            return UNDEFINED

        call(get(js_assert, "throws", False), _fn31, obj({"code": "invalid-argument"}))

    def _fn33(person=UNDEFINED, *_extra):
        return obj(person, {"phone": "+911111111111"})
        return UNDEFINED

    def _fn34(person=UNDEFINED, *_extra):
        return obj(person, {"role": "witness"})
        return UNDEFINED

    for _item32 in iterable(
        array(
            [
                array([]),
                array(
                    [get(get(get(flow, "input", False), "signers", False), 0, False)]
                ),
                call(
                    get(get(get(flow, "input", False), "signers", False), "map", False),
                    _fn33,
                ),
                call(
                    get(get(get(flow, "input", False), "signers", False), "map", False),
                    _fn34,
                ),
            ]
        )
    ):
        value = _item32

        def _fn35(*_extra):
            return call(validateImportSigners, value)
            return UNDEFINED

        call(get(js_assert, "throws", False), _fn35, obj({"code": "invalid-argument"}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    obj(get(flow, "input", False), {"pagesReviewed": False}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    assign(get(flow, "clock", False), "value", 3600001, "+=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "complete", False),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "begin", False),
                    get(flow, "input", False),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "duplicate or changed pages, missing consent and invalid signer details are rejected",
    _fn28,
)


@async_function
async def _fn36(*_extra):
    flow = call(fixture)
    broker = call(get(flow, "service", False), "broker")
    grant = await resolve(call(get(broker, "begin", False), get(flow, "input", False)))
    assign(get(flow, "state", False), "fail", True, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(broker, "complete", False),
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
                ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
            ),
            "status",
            False,
        ),
        "uploading",
    )
    assign(get(flow, "state", False), "fail", False, "=")
    (
        await resolve(
            call(
                get(broker, "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
            ),
            "status",
            False,
        ),
        "received",
    )
    return UNDEFINED


call(
    test,
    "failed upload keeps an unsigned request and can retry the exact same pages",
    _fn36,
)


@async_function
async def _fn37(*_extra):
    flow = call(fixture)
    broker = call(get(flow, "service", False), "broker")
    admin = call(get(flow, "service", False), "admin")
    grant = await resolve(call(get(broker, "begin", False), get(flow, "input", False)))
    (
        await resolve(
            call(
                get(broker, "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )

    def _fn38(revision=UNDEFINED, status=UNDEFINED, *_extra):
        return obj(
            {"requestId": get(grant, "requestId", False)},
            {"revision": revision},
            {"status": status},
            {"reference": "TEST portal reference"},
            {"note": "TEST actual processing"},
        )
        return UNDEFINED

    action = _fn38
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(broker, "record", False), call(action, 2, "stamp_preparing")),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "record", False), call(action, 2, "signing")),
            )
        )
    )
    (
        await resolve(
            call(get(admin, "record", False), call(action, 2, "stamp_preparing"))
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "record", False), call(action, 2, "ready_to_sign")),
                obj({"code": "aborted"}),
            )
        )
    )
    (await resolve(call(get(admin, "record", False), call(action, 3, "ready_to_sign"))))
    (await resolve(call(get(admin, "record", False), call(action, 4, "signing"))))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "record", False), call(action, 5, "completed")),
            )
        )
    )
    signedInput = obj(
        {"requestId": get(grant, "requestId", False)},
        {"revision": 5},
        {"operationId": call(get("b", "repeat", False), 32)},
        {
            "file": obj(
                {"contentType": "application/pdf"},
                {"size": 100},
                {"sha256": call(get("b", "repeat", False), 64)},
            )
        },
        {"originalChecked": True},
        {"allPartiesSigned": True},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(broker, "beginSigned", False), signedInput),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(admin, "beginSigned", False),
                    obj(signedInput, {"allPartiesSigned": False}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    signedGrant = await resolve(call(get(admin, "beginSigned", False), signedInput))
    assign(
        get(flow, "state", False),
        "signedHash",
        call(get("a", "repeat", False), 64),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(admin, "complete", False),
                    obj({"uploadId": get(signedGrant, "uploadId", False)}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    assign(
        get(flow, "state", False),
        "signedHash",
        call(get("b", "repeat", False), 64),
        "=",
    )
    (
        await resolve(
            call(
                get(admin, "complete", False),
                obj({"uploadId": get(signedGrant, "uploadId", False)}),
            )
        )
    )
    snapshots = get(get(flow, "state", False), "snapshots", False)
    call(
        get(js_assert, "equal", False),
        get(
            (await resolve(call(get(admin, "beginSigned", False), signedInput))),
            "completed",
            False,
        ),
        True,
    )
    (
        await resolve(
            call(
                get(admin, "complete", False),
                obj({"uploadId": get(signedGrant, "uploadId", False)}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "state", False), "snapshots", False),
        snapshots,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
            ),
            "status",
            False,
        ),
        "completed",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(broker, "read", False),
                        obj(
                            {"requestId": get(grant, "requestId", False)},
                            {"signed": True},
                        ),
                    )
                )
            ),
            "base64",
            False,
        ),
        "PRIVATE-TEST-PDF",
    )
    return UNDEFINED


call(
    test,
    "only actual sequential admin stages and a different signed original can complete signing",
    _fn37,
)


@async_function
async def _fn39(*_extra):
    document = await resolve(call(get(PDFDocument, "create", False)))
    call(get(document, "addPage", False))
    call(get(document, "addPage", False))
    bytes = call(
        get(Buffer, "from", False), (await resolve(call(get(document, "save", False))))
    )
    call(
        get(js_assert, "equal", False),
        get(
            (await resolve(call(validateImportedPages, bytes, "application/pdf"))),
            "pageCount",
            False,
        ),
        2,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    validateImportedPages,
                    call(get(Buffer, "from", False), "%PDF-1.4\nnot a PDF\n%%EOF"),
                    "application/pdf",
                ),
            )
        )
    )
    tooMany = await resolve(call(get(PDFDocument, "create", False)))
    index = 0
    while truth(binary("<", index, 41)):
        call(get(tooMany, "addPage", False))
        update_local(index, (index := binary("+", index, 1)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    validateImportedPages,
                    call(
                        get(Buffer, "from", False),
                        (await resolve(call(get(tooMany, "save", False)))),
                    ),
                    "application/pdf",
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    validateImportedPages,
                    call(get(Buffer, "from", False), "not a photo"),
                    "image/jpeg",
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "real PDF parser counts all pages and rejects fake headers, empty, oversized page sets and unreadable images",
    _fn39,
)
