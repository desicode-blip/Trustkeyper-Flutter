"""Python port of test/document-request-files.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(_arg1=UNDEFINED, *_extra):
    if _arg1 is UNDEFINED:
        _arg1 = obj()
    _v2 = _arg1
    _v3 = get(_v2, "contentType")
    if _v3 is UNDEFINED:
        _v3 = "application/pdf"
    contentType = _v3
    _v4 = get(_v2, "body")
    if _v4 is UNDEFINED:
        _v4 = "%PDF-1.4 TEST"
    body = _v4
    _v5 = get(_v2, "size")
    if _v5 is UNDEFINED:
        _v5 = 20
    size = _v5
    existing = get(_v2, "existing")
    _v6 = get(_v2, "request")
    if _v6 is UNDEFINED:
        _v6 = obj({"type": "pan"})
    request = _v6
    canonical = existing
    copies = 0

    def _fn7(*_extra):
        @async_function
        async def _fn8(*_extra):
            def _fn9(*_extra):
                return request
                return UNDEFINED

            return obj({"data": _fn9})
            return UNDEFINED

        return obj({"get": _fn8})
        return UNDEFINED

    database = obj({"doc": _fn7})

    def _fn10(name=UNDEFINED, options=UNDEFINED, *_extra):
        @async_function
        async def _fn11(*_extra):
            if truth(call(get(name, "includes", False), "/submissions/")):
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
                                {"displayName": "TEST.pdf"},
                                {"firebaseStorageDownloadTokens": "temporary"},
                            )
                        },
                    )
                ]
            )
            return UNDEFINED

        @async_function
        async def _fn12(*_extra):
            call(
                get(js_assert, "equal", False), get(options, "generation", False), "123"
            )
            return array([call(get(Buffer, "from", False), body)])
            return UNDEFINED

        @async_function
        async def _fn13(destination=UNDEFINED, copyOptions=UNDEFINED, *_extra):
            nonlocal canonical, copies
            call(
                get(js_assert, "equal", False), get(options, "generation", False), "123"
            )
            call(
                get(js_assert, "equal", False),
                get(
                    get(copyOptions, "preconditionOpts", False),
                    "ifGenerationMatch",
                    False,
                ),
                0,
            )
            call(
                get(js_assert, "equal", False),
                get(
                    get(copyOptions, "metadata", False),
                    "firebaseStorageDownloadTokens",
                    False,
                ),
                None,
            )
            call(
                get(js_assert, "equal", False),
                get(copyOptions, "contentType", False),
                contentType,
            )
            (
                canonical := obj(
                    {"contentType": get(copyOptions, "contentType", False)},
                    {"size": size},
                    {"generation": "456"},
                    {"metadata": get(copyOptions, "metadata", False)},
                )
            )
            update_local(copies, (copies := binary("+", copies, 1)))
            return UNDEFINED

        return obj(
            {"name": name}, {"getMetadata": _fn11}, {"download": _fn12}, {"copy": _fn13}
        )
        return UNDEFINED

    bucket = obj({"file": _fn10})

    def _fn14(*_extra):
        return copies
        return UNDEFINED

    return obj(
        {"service": call(documentRequestFiles, database, bucket)}, {"copies": _fn14}
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.infrastructure.files.document_request_files import documentRequestFiles


@async_function
async def _fn15(*_extra):
    flow = call(fixture)
    result = await resolve(
        call(get(get(flow, "service", False), "snapshot", False), "request", "upload")
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "pan", False), "path", False),
        "brokerDocumentRequests/request/submissions/upload/pan",
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "pan", False), "generation", False),
        "456",
    )
    call(get(js_assert, "equal", False), call(get(flow, "copies", False)), 1)
    call(
        get(js_assert, "equal", False),
        get(get(result, "pan", False), "contentType", False),
        "application/pdf",
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, "pan", False), "name", False),
        "TEST.pdf",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "service", False), "snapshot", False),
                    "request",
                    "upload",
                )
            )
        ),
        result,
    )
    call(get(js_assert, "equal", False), call(get(flow, "copies", False)), 1)
    return UNDEFINED


call(
    test,
    "copies exact source generation into create-only private snapshot and removes download capability atomically",
    _fn15,
)


@async_function
async def _fn16(*_extra):
    flow = call(
        fixture,
        obj(
            {
                "request": obj(
                    {"type": "all"},
                    {"uploadSlots": array(["aadhaarFront", "aadhaarBack", "pan"])},
                )
            }
        ),
    )
    result = await resolve(
        call(get(get(flow, "service", False), "snapshot", False), "bundle", "attempt")
    )
    call(
        get(js_assert, "deepEqual", False),
        call(get(Object, "keys", False), result),
        array(["aadhaarFront", "aadhaarBack", "pan"]),
    )
    call(get(js_assert, "equal", False), get(result, "bankProof", False), UNDEFINED)
    typed = call(
        fixture, obj({"request": obj({"type": "bank"}, {"uploadSlots": array([])})})
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(typed, "service", False), "snapshot", False),
                    "bank",
                    "attempt",
                )
            )
        ),
        obj(),
    )
    call(get(js_assert, "equal", False), call(get(typed, "copies", False)), 0)
    return UNDEFINED


call(
    test,
    "snapshot follows server-granted bundle slots and typed-bank requests require no file",
    _fn16,
)


@async_function
async def _fn17(*_extra):
    existing = obj(
        {"contentType": "application/pdf"},
        {"size": 20},
        {"generation": "456"},
        {"metadata": obj({"sourceGeneration": "123"}, {"displayName": "TEST.pdf"})},
    )
    for _item18 in iterable(
        array(
            [
                obj({"contentType": UNDEFINED}),
                obj({"contentType": "text/html"}),
                obj({"size": 0}),
                obj({"size": binary("+", binary("*", binary("*", 10, 1024), 1024), 1)}),
                obj({"metadata": obj({"sourceGeneration": "123"})}),
            ]
        )
    ):
        change = _item18
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            get(
                                call(fixture, obj({"existing": obj(existing, change)})),
                                "service",
                                False,
                            ),
                            "snapshot",
                            False,
                        ),
                        "request",
                        "upload",
                    ),
                    obj({"code": "internal"}),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "received metadata must include supported MIME, bounded size and a display name",
    _fn17,
)


@async_function
async def _fn19(*_extra):
    for _item20 in iterable(
        array(
            [
                obj({"size": 0}),
                obj({"size": binary("+", binary("*", binary("*", 10, 1024), 1024), 1)}),
                obj({"contentType": "text/html"}),
                obj({"body": "not a PDF"}),
                obj({"contentType": "image/png"}),
                obj({"contentType": "image/jpeg"}),
            ]
        )
    ):
        options = _item20
        flow = call(fixture, options)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "service", False), "snapshot", False),
                        "request",
                        "upload",
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "copies", False)), 0)
    return UNDEFINED


call(
    test,
    "invalid file size, MIME and mismatched contents never produce a received snapshot",
    _fn19,
)


@async_function
async def _fn21(*_extra):
    for _item22 in iterable(
        array(
            [
                obj(
                    {"sourceGeneration": "123"},
                    {"firebaseStorageDownloadTokens": "unsafe"},
                ),
                obj(),
            ]
        )
    ):
        metadata = _item22
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            get(
                                call(
                                    fixture,
                                    obj({"existing": obj({"metadata": metadata})}),
                                ),
                                "service",
                                False,
                            ),
                            "snapshot",
                            False,
                        ),
                        "request",
                        "upload",
                    ),
                    obj({"code": "internal"}),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "received snapshots retaining download tokens or lacking source evidence are rejected",
    _fn21,
)
