"""Python port of test/repair-reports.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
MODULE_URL = {"url": "file:///test/placeholder"}


def fixture(options=UNDEFINED, *_extra):
    if options is UNDEFINED:
        options = obj()
    records = construct(
        Map,
        call(
            get(Object, "entries", False),
            obj(
                {"users/tenant": obj({"roles": array(["tenant"])})},
                {
                    "agreements/home": obj(
                        {"participantUids": array(["tenant", "owner"])},
                        {"propertyAddress": "TEST home"},
                    )
                },
                get(options, "records", False),
            ),
        ),
    )
    snapshots = 0
    cleanup = 0

    def _fn1(*_extra):
        return "SERVER_TIMESTAMP"
        return UNDEFINED

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        writes = array([])

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            def _fn5(*_extra):
                return call(
                    get(records, "set", False), path, call(structuredClone, value)
                )
                return UNDEFINED

            return call(get(writes, "push", False), _fn5)
            return UNDEFINED

        def _fn6(path=UNDEFINED, value=UNDEFINED, *_extra):
            def _fn7(*_extra):
                return call(
                    get(records, "set", False),
                    path,
                    obj(
                        call(get(records, "get", False), path),
                        call(structuredClone, value),
                    ),
                )
                return UNDEFINED

            return call(get(writes, "push", False), _fn7)
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn3}, {"set": _fn4}, {"update": _fn6}))
        )

        def _fn8(write=UNDEFINED, *_extra):
            return call(write)
            return UNDEFINED

        call(get(writes, "forEach", False), _fn8)
        return result
        return UNDEFINED

    store = obj({"timestamp": _fn1}, {"transaction": _fn2})

    @async_function
    async def _fn9(photo=UNDEFINED, *_extra):
        if truth(get(options, "afterRead", False)):
            call(get(options, "afterRead", False), records)
        return obj({"path": get(photo, "path", False)}, {"base64": "TEST"})
        return UNDEFINED

    @async_function
    async def _fn10(uid=UNDEFINED, identifier=UNDEFINED, count=UNDEFINED, *_extra):
        nonlocal snapshots
        update_local(snapshots, (snapshots := binary("+", snapshots, 1)))
        if truth(get(options, "failSnapshot", False)):
            raise as_exception(construct(Error, "upload interrupted"))

        def _fn11(_=UNDEFINED, index=UNDEFINED, *_extra):
            return obj(
                {
                    "path": (
                        "issues/" + string(identifier) + "/photos/" + string(index) + ""
                    )
                }
            )
            return UNDEFINED

        return call(get(Array, "from", False), obj({"length": count}), _fn11)
        return UNDEFINED

    @async_function
    async def _fn12(*_extra):
        nonlocal cleanup
        update_local(cleanup, (cleanup := binary("+", cleanup, 1)))
        if truth(get(options, "failCleanup", False)):
            raise as_exception(construct(Error, "cleanup delayed"))
        return UNDEFINED

    files = obj({"read": _fn9}, {"snapshot": _fn10}, {"cleanup": _fn12})

    def _fn14(*_extra):
        return 100 if nullish(_v15 := get(options, "time", False)) else _v15
        return UNDEFINED

    service = call(
        createRepairReportService,
        obj(
            {
                "auth": (
                    obj({"uid": "tenant"})
                    if nullish(_v13 := get(options, "auth", False))
                    else _v13
                )
            },
            {"store": store},
            {"files": files},
            {"now": _fn14},
        ),
    )

    def _fn16(*_extra):
        return snapshots
        return UNDEFINED

    def _fn17(*_extra):
        return cleanup
        return UNDEFINED

    return obj(
        {"service": service},
        {"records": records},
        {"snapshots": _fn16},
        {"cleanup": _fn17},
    )
    return UNDEFINED


def photoFixture(_arg18=UNDEFINED, *_extra):
    if _arg18 is UNDEFINED:
        _arg18 = obj()
    _v19 = _arg18
    _v20 = get(_v19, "contentType")
    if _v20 is UNDEFINED:
        _v20 = "image/png"
    contentType = _v20
    _v21 = get(_v19, "size")
    if _v21 is UNDEFINED:
        _v21 = 20
    size = _v21
    _v22 = get(_v19, "header")
    if _v22 is UNDEFINED:
        _v22 = call(
            get(Buffer, "from", False), array([137, 80, 78, 71, 13, 10, 26, 10])
        )
    header = _v22
    existing = get(_v19, "existing")
    canonical = existing
    copies = 0

    def _fn23(name=UNDEFINED, options=UNDEFINED, *_extra):
        @async_function
        async def _fn24(*_extra):
            if truth(call(get(name, "startsWith", False), "issues/")):
                if truth(unary("!", canonical)):
                    raise as_exception(
                        call(
                            get(Object, "assign", False),
                            construct(Error, "missing"),
                            obj({"code": 404}),
                        )
                    )
                return array([canonical])
            return array(
                [
                    obj(
                        {"contentType": contentType},
                        {"size": size},
                        {"generation": "123"},
                        {
                            "metadata": obj(
                                {"firebaseStorageDownloadTokens": "temporary"}
                            )
                        },
                    )
                ]
            )
            return UNDEFINED

        @async_function
        async def _fn25(*_extra):
            call(
                get(js_assert, "equal", False), get(options, "generation", False), "123"
            )
            return array([header])
            return UNDEFINED

        @async_function
        async def _fn26(destination=UNDEFINED, settings=UNDEFINED, *_extra):
            nonlocal canonical, copies
            call(
                get(js_assert, "equal", False), get(options, "generation", False), "123"
            )
            call(
                get(js_assert, "equal", False),
                get(
                    get(settings, "preconditionOpts", False), "ifGenerationMatch", False
                ),
                0,
            )
            call(
                get(js_assert, "equal", False),
                get(
                    get(settings, "metadata", False),
                    "firebaseStorageDownloadTokens",
                    False,
                ),
                None,
            )
            (
                canonical := obj(
                    {"contentType": contentType},
                    {"size": size},
                    {"generation": "456"},
                    {"metadata": get(settings, "metadata", False)},
                )
            )
            update_local(copies, (copies := binary("+", copies, 1)))
            return UNDEFINED

        return obj(
            {"name": name}, {"getMetadata": _fn24}, {"download": _fn25}, {"copy": _fn26}
        )
        return UNDEFINED

    bucket = obj({"file": _fn23})

    def _fn27(*_extra):
        return copies
        return UNDEFINED

    return obj({"files": call(repairReportFiles, bucket)}, {"copies": _fn27})
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHash
from test_ported.support import readFileSync
from backend.domain.repairs.repair_reports import createRepairReportService
from backend.infrastructure.files.repair_report_files import repairReportFiles

reportId = call(get("a", "repeat", False), 32)
input = obj(
    {"reportId": reportId},
    {"category": "Water"},
    {"description": "The kitchen tap is leaking."},
    {"photoCount": 1},
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(get(flow, "service", False), "begin", False),
                obj({"reportId": reportId}, {"agreementId": "home"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "service", False), "begin", False),
                obj({"reportId": reportId}, {"agreementId": "home"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "repairUploadLimits/tenant",
            ),
            "count",
            False,
        ),
        1,
    )
    (
        await resolve(
            call(
                get(get(flow, "service", False), "submit", False),
                obj(
                    input,
                    {"participantUids": array(["stranger"])},
                    {"propertyAddress": "forged"},
                    {"status": "approved"},
                ),
            )
        )
    )
    issue = call(
        get(get(flow, "records", False), "get", False),
        ("issues/" + string(reportId) + ""),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(issue, "participantUids", False),
        array(["tenant", "owner"]),
    )
    call(
        get(js_assert, "equal", False),
        get(issue, "propertyAddress", False),
        "TEST home",
    )
    call(get(js_assert, "equal", False), get(issue, "status", False), "open")
    call(
        get(js_assert, "equal", False),
        get(issue, "createdAt", False),
        "SERVER_TIMESTAMP",
    )
    call(
        get(js_assert, "equal", False),
        get(get(issue, "photos", False), "length", False),
        1,
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(get(flow, "service", False), "submit", False), input))),
        obj({"reportId": reportId}, {"submitted": True}),
    )
    call(get(js_assert, "equal", False), call(get(flow, "snapshots", False)), 1)
    call(get(js_assert, "equal", False), call(get(flow, "cleanup", False)), 1)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "service", False), "submit", False),
                    obj(input, {"description": "Changed after submission."}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "repair submission is server-bound, timestamped, photo-aware and idempotent",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    for _item30 in iterable(
        array(
            [
                obj({"auth": obj()}),
                obj({"records": obj({"users/tenant": UNDEFINED})}),
                obj({"records": obj({"users/tenant": obj({"paused": True})})}),
                obj(
                    {
                        "records": obj(
                            {
                                "agreements/home": obj(
                                    {"participantUids": array(["owner"])}
                                )
                            }
                        )
                    }
                ),
            ]
        )
    ):
        options = _item30
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            get(call(fixture, options), "service", False),
                            "begin",
                            False,
                        ),
                        obj({"reportId": reportId}, {"agreementId": "home"}),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    for _item31 in iterable(
        array(["", "../home", call(get("a", "repeat", False), 151)])
    ):
        value = _item31
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(call(fixture), "service", False), "begin", False),
                        obj({"reportId": reportId}, {"agreementId": value}),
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
                    get(get(call(fixture), "service", False), "begin", False),
                    obj({"reportId": "../other"}, {"agreementId": "home"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "invalid inputs, paused, anonymous, missing and unlinked accounts cannot start uploads",
    _fn29,
)


@async_function
async def _fn32(*_extra):
    for _item33 in iterable(
        array([obj({"createdBy": "owner"}), obj({"agreementId": "other"})])
    ):
        change = _item33
        flow = call(
            fixture,
            obj(
                {
                    "records": obj(
                        {
                            ("repairReportUploads/" + string(reportId) + ""): obj(
                                {"agreementId": "home"},
                                {"createdBy": "tenant"},
                                {"status": "uploading"},
                                {"expiresAtMs": 200},
                                change,
                            )
                        }
                    )
                }
            ),
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "service", False), "begin", False),
                        obj({"reportId": reportId}, {"agreementId": "home"}),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    expired = call(
        fixture,
        obj(
            {
                "records": obj(
                    {
                        ("repairReportUploads/" + string(reportId) + ""): obj(
                            {"agreementId": "home"},
                            {"createdBy": "tenant"},
                            {"status": "uploading"},
                            {"expiresAtMs": 99},
                        )
                    }
                )
            }
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(expired, "service", False), "submit", False), input),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    limited = call(
        fixture,
        obj(
            {
                "records": obj(
                    {
                        "repairUploadLimits/tenant": obj(
                            {"windowStart": 0}, {"count": 20}
                        )
                    }
                )
            }
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(limited, "service", False), "begin", False),
                    obj({"reportId": reportId}, {"agreementId": "home"}),
                ),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "upload context belongs to its actor/home and respects expiry and rate limits",
    _fn32,
)


@async_function
async def _fn34(*_extra):
    flow = call(fixture, obj({"failSnapshot": True}))
    (
        await resolve(
            call(
                get(get(flow, "service", False), "begin", False),
                obj({"reportId": reportId}, {"agreementId": "home"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(flow, "service", False), "submit", False), input),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(get(flow, "records", False), "has", False),
            ("issues/" + string(reportId) + ""),
        ),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "service", False), "submit", False),
                    obj(input, {"photoCount": 0}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                ("repairReportUploads/" + string(reportId) + ""),
            ),
            "status",
            False,
        ),
        "uploading",
    )
    return UNDEFINED


call(
    test,
    "failed photo snapshot never publishes an issue and freezes retries to the original report",
    _fn34,
)


@async_function
async def _fn35(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(get(flow, "service", False), "begin", False),
                obj({"reportId": reportId}, {"agreementId": "home"}),
            )
        )
    )
    for _item36 in iterable(
        array(
            [
                obj({"category": "Unknown"}),
                obj({"description": "short"}),
                obj({"description": call(get("a", "repeat", False), 2001)}),
                obj({"photoCount": unary("-", 1)}),
                obj({"photoCount": 5}),
                obj({"photoCount": 1.5}),
            ]
        )
    ):
        change = _item36
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "service", False), "submit", False),
                        obj(input, change),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "participantUids",
        array(["owner"]),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(flow, "service", False), "submit", False), input),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(get(js_assert, "equal", False), call(get(flow, "snapshots", False)), 0)
    return UNDEFINED


call(
    test,
    "membership is rechecked at submission and malformed category/description/count rejected",
    _fn35,
)


@async_function
async def _fn37(*_extra):
    flow = call(fixture, obj({"failCleanup": True}))
    (
        await resolve(
            call(
                get(get(flow, "service", False), "begin", False),
                obj({"reportId": reportId}, {"agreementId": "home"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "service", False), "submit", False),
                obj(input, {"photoCount": 0}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                ("issues/" + string(reportId) + ""),
            ),
            "photos",
            False,
        ),
        array([]),
    )
    return UNDEFINED


call(
    test,
    "successful no-photo report remains successful if temporary cleanup is delayed",
    _fn37,
)


@async_function
async def _fn38(*_extra):
    records = obj(
        {
            ("issues/" + string(reportId) + ""): obj(
                {"agreementId": "home"},
                {"participantUids": array(["tenant", "owner"])},
                {
                    "photos": array(
                        [
                            obj(
                                {"path": ("issues/" + string(reportId) + "/photos/0")},
                                {"generation": "123"},
                            )
                        ]
                    )
                },
            )
        }
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            get(
                                call(fixture, obj({"records": records})),
                                "service",
                                False,
                            ),
                            "readPhoto",
                            False,
                        ),
                        obj({"reportId": reportId}, {"index": 0}),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST",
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
                                        {"auth": obj({"uid": "admin"})},
                                        {
                                            "records": obj(
                                                records,
                                                {
                                                    "users/admin": obj(
                                                        {"roles": array(["admin"])}
                                                    )
                                                },
                                            )
                                        },
                                    ),
                                ),
                                "service",
                                False,
                            ),
                            "readPhoto",
                            False,
                        ),
                        obj({"reportId": reportId}, {"index": 0}),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST",
    )
    for _item39 in iterable(
        array(
            [
                obj({"users/tenant": obj({"paused": True})}),
                obj({"users/tenant": UNDEFINED}),
                obj({"agreements/home": obj({"participantUids": array(["owner"])})}),
                obj(
                    {
                        ("issues/" + string(reportId) + ""): obj(
                            get(records, ("issues/" + string(reportId) + ""), False),
                            {"participantUids": array(["owner"])},
                        )
                    }
                ),
            ]
        )
    ):
        changes = _item39
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            get(
                                call(fixture, obj({"records": obj(records, changes)})),
                                "service",
                                False,
                            ),
                            "readPhoto",
                            False,
                        ),
                        obj({"reportId": reportId}, {"index": 0}),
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
                        get(call(fixture, obj({"records": records})), "service", False),
                        "readPhoto",
                        False,
                    ),
                    obj({"reportId": reportId}, {"index": 1}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        get(call(fixture, obj({"records": records})), "service", False),
                        "readPhoto",
                        False,
                    ),
                    obj({"reportId": reportId}, {"index": 4}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "private photo viewing requires current membership or an enabled admin, not a forged path",
    _fn38,
)


@async_function
async def _fn40(*_extra):
    def _fn42(records=UNDEFINED, *_extra):
        return assign(
            call(get(records, "get", False), "users/tenant"), "paused", True, "="
        )
        return UNDEFINED

    def _fn43(records=UNDEFINED, *_extra):
        return assign(
            call(get(records, "get", False), "agreements/home"),
            "participantUids",
            array(["owner"]),
            "=",
        )
        return UNDEFINED

    for _item41 in iterable(array([_fn42, _fn43])):
        afterRead = _item41
        flow = call(
            fixture,
            obj(
                {"afterRead": afterRead},
                {
                    "records": obj(
                        {
                            ("issues/" + string(reportId) + ""): obj(
                                {"agreementId": "home"},
                                {"participantUids": array(["tenant"])},
                                {
                                    "photos": array(
                                        [
                                            obj(
                                                {
                                                    "path": (
                                                        "issues/"
                                                        + string(reportId)
                                                        + "/photos/0"
                                                    )
                                                },
                                                {"generation": "123"},
                                            )
                                        ]
                                    )
                                },
                            )
                        }
                    )
                },
            ),
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "service", False), "readPhoto", False),
                        obj({"reportId": reportId}, {"index": 0}),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "private photo viewing rechecks paused status and membership after downloading",
    _fn40,
)


@async_function
async def _fn44(*_extra):
    bytes = call(get(Buffer, "from", False), array([137, 80, 78, 71, 13, 10, 26, 10]))
    photo = obj(
        {"path": ("issues/" + string(reportId) + "/photos/0")},
        {"contentType": "image/png"},
        {"size": get(bytes, "length", False)},
        {"generation": "123"},
        {
            "md5Hash": call(
                get(
                    call(get(call(createHash, "md5"), "update", False), bytes),
                    "digest",
                    False,
                ),
                "base64",
            )
        },
    )
    metadata = obj(photo, {"metadata": obj()})

    def _fn45(path=UNDEFINED, options=UNDEFINED, *_extra):
        call(get(js_assert, "equal", False), path, get(photo, "path", False))
        call(
            get(js_assert, "equal", False),
            get(options, "generation", False),
            get(photo, "generation", False),
        )

        @async_function
        async def _fn46(*_extra):
            return array([metadata])
            return UNDEFINED

        @async_function
        async def _fn47(*_extra):
            return array([bytes])
            return UNDEFINED

        return obj({"getMetadata": _fn46}, {"download": _fn47})
        return UNDEFINED

    files = call(repairReportFiles, obj({"file": _fn45}))
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(files, "read", False), photo))),
        obj(
            {"path": get(photo, "path", False)},
            {"contentType": "image/png"},
            {"size": get(bytes, "length", False)},
            {"base64": call(get(bytes, "toString", False), "base64")},
        ),
    )
    for _item48 in iterable(
        array(
            [
                obj({"generation": "456"}),
                obj({"md5Hash": "wrong"}),
                obj({"size": 10485761}),
                obj({"metadata": obj({"firebaseStorageDownloadTokens": "unsafe"})}),
            ]
        )
    ):
        change = _item48
        (metadata := obj(photo, {"metadata": obj()}, change))
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(files, "read", False), photo),
                    obj({"code": "not-found"}),
                )
            )
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(files, "read", False),
                    obj(photo, {"path": "users/other/document"}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "private photo delivery is generation-bound, byte-checked and never exposes a download URL",
    _fn44,
)


def _fn49(*_extra):
    source = call(
        readFileSync,
        construct(URL, "../../storage.rules", get(MODULE_URL, "url", False)),
        "utf8",
    )
    repairRules = get(
        call(
            get(
                get(
                    call(get(source, "split", False), "match /repairUploads/"), 1, False
                ),
                "split",
                False,
            ),
            "match /issues/",
        ),
        0,
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            array(
                [
                    Spread(
                        call(
                            get(repairRules, "matchAll", False),
                            Regex("firestore\\.get\\(", "g"),
                        )
                    )
                ]
            ),
            "length",
            False,
        ),
        2,
    )
    call(
        get(js_assert, "equal", False),
        call(get(repairRules, "includes", False), "isAgreementParticipant("),
        False,
    )
    return UNDEFINED


call(
    test,
    "repair storage upload rules stay within the production two-document access limit",
    _fn49,
)


@async_function
async def _fn50(*_extra):
    flow = call(photoFixture)
    photos = await resolve(
        call(get(get(flow, "files", False), "snapshot", False), "tenant", reportId, 1)
    )
    call(
        get(js_assert, "equal", False),
        get(get(photos, 0, False), "path", False),
        ("issues/" + string(reportId) + "/photos/0"),
    )
    call(
        get(js_assert, "equal", False),
        get(get(photos, 0, False), "generation", False),
        "456",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "files", False), "snapshot", False),
                    "tenant",
                    reportId,
                    1,
                )
            )
        ),
        photos,
    )
    call(get(js_assert, "equal", False), call(get(flow, "copies", False)), 1)
    return UNDEFINED


call(
    test,
    "repair photos freeze source generation into a private create-only snapshot",
    _fn50,
)


@async_function
async def _fn51(*_extra):
    for _item52 in iterable(
        array(
            [
                obj({"size": 0}),
                obj({"size": 10485761}),
                obj({"contentType": "application/pdf"}),
                obj({"header": call(get(Buffer, "from", False), "not a PNG")}),
                obj(
                    {"contentType": "image/jpeg"},
                    {"header": call(get(Buffer, "from", False), "not a JPEG")},
                ),
            ]
        )
    ):
        options = _item52
        flow = call(photoFixture, options)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "files", False), "snapshot", False),
                        "tenant",
                        reportId,
                        1,
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "copies", False)), 0)
    for _item53 in iterable(
        array(
            [
                obj(),
                obj(
                    {"sourceGeneration": "123"},
                    {"firebaseStorageDownloadTokens": "unsafe"},
                ),
            ]
        )
    ):
        metadata = _item53
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            get(
                                call(
                                    photoFixture,
                                    obj(
                                        {
                                            "existing": obj(
                                                {"contentType": "image/png"},
                                                {"size": 20},
                                                {"generation": "456"},
                                                {"metadata": metadata},
                                            )
                                        }
                                    ),
                                ),
                                "files",
                                False,
                            ),
                            "snapshot",
                            False,
                        ),
                        "tenant",
                        reportId,
                        1,
                    ),
                    obj({"code": "internal"}),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "invalid or unsafe photo content/metadata cannot become a received snapshot",
    _fn51,
)
