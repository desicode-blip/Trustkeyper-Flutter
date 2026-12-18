"""Python port of test/repair-completion-files.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    upload = obj(
        {"issueId": "repair-test"},
        {"adminUid": "admin"},
        {"uploadId": call(get("a", "repeat", False), 64)},
        {"includeBefore": True},
    )
    objects = construct(Map)
    for _item1 in iterable(array(["bill", "before", "after"])):
        slot = _item1
        bytes = (
            call(get(Buffer, "from", False), "%PDF-1.4\nTEST BILL\n%%EOF")
            if truth(binary("===", slot, "bill"))
            else call(
                get(Buffer, "from", False),
                array([137, 80, 78, 71, 13, 10, 26, 10, 0, 0]),
            )
        )
        call(
            get(objects, "set", False),
            (
                "repairCompletionUploads/admin/"
                + string(get(upload, "uploadId", False))
                + "/"
                + string(slot)
                + ""
            ),
            obj(
                {"bytes": bytes},
                {"generation": "123"},
                {"size": call(String, get(bytes, "length", False))},
                {
                    "contentType": (
                        "application/pdf"
                        if truth(binary("===", slot, "bill"))
                        else "image/png"
                    )
                },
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
                {"metadata": obj({"firebaseStorageDownloadTokens": "PRIVATE-TEST"})},
            ),
        )
    copies = array([])

    def _fn2(name=UNDEFINED, options=UNDEFINED, *_extra):
        if options is UNDEFINED:
            options = obj()

        @async_function
        async def _fn3(*_extra):
            value = call(get(objects, "get", False), name)
            if truth(unary("!", value)):
                raise as_exception(
                    call(
                        get(Object, "assign", False),
                        construct(Error, "Missing"),
                        obj({"code": 404}),
                    )
                )
            if truth(get(options, "generation", False)):
                call(
                    get(js_assert, "equal", False),
                    call(String, get(options, "generation", False)),
                    get(value, "generation", False),
                )
            return array([value])
            return UNDEFINED

        @async_function
        async def _fn4(range=UNDEFINED, *_extra):
            value = call(get(objects, "get", False), name)
            call(
                get(js_assert, "equal", False),
                call(String, get(options, "generation", False)),
                get(value, "generation", False),
            )
            return array(
                [
                    call(
                        get(get(value, "bytes", False), "subarray", False),
                        get(range, "start", False),
                        binary("+", get(range, "end", False), 1),
                    )
                ]
            )
            return UNDEFINED

        @async_function
        async def _fn5(destination=UNDEFINED, settings=UNDEFINED, *_extra):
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
            if truth(call(get(objects, "has", False), get(destination, "name", False))):
                raise as_exception(
                    call(
                        get(Object, "assign", False),
                        construct(Error, "Exists"),
                        obj({"code": 412}),
                    )
                )
            call(get(copies, "push", False), get(destination, "name", False))
            call(
                get(objects, "set", False),
                get(destination, "name", False),
                obj(
                    call(get(objects, "get", False), name),
                    {"generation": "456"},
                    {"contentType": get(settings, "contentType", False)},
                    {
                        "metadata": obj(
                            {
                                "sourceGeneration": get(
                                    get(settings, "metadata", False),
                                    "sourceGeneration",
                                    False,
                                )
                            }
                        )
                    },
                ),
            )
            return UNDEFINED

        @async_function
        async def _fn6(*_extra):
            return call(get(objects, "delete", False), name)
            return UNDEFINED

        return obj(
            {"name": name},
            {"getMetadata": _fn3},
            {"download": _fn4},
            {"copy": _fn5},
            {"delete": _fn6},
        )
        return UNDEFINED

    bucket = obj({"file": _fn2})
    return obj(
        {"upload": upload},
        {"objects": objects},
        {"copies": copies},
        {"files": call(repairCompletionFiles, bucket)},
    )
    return UNDEFINED


from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHash
from test_ported.support import test
from backend.infrastructure.files.repair_completion_files import repairCompletionFiles


@async_function
async def _fn7(*_extra):
    flow = call(fixture)
    evidence = await resolve(
        call(
            get(get(flow, "files", False), "snapshot", False),
            get(flow, "upload", False),
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        call(get(Object, "keys", False), evidence),
        array(["bill", "before", "after"]),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "files", False), "snapshot", False),
                    get(flow, "upload", False),
                )
            )
        ),
        evidence,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "copies", False), "length", False),
        3,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(flow, "files", False), "read", False),
                        get(evidence, "bill", False),
                    )
                )
            ),
            "base64",
            False,
        ),
        call(
            get(
                get(
                    call(
                        get(get(flow, "objects", False), "get", False),
                        get(get(evidence, "bill", False), "path", False),
                    ),
                    "bytes",
                    False,
                ),
                "toString",
                False,
            ),
            "base64",
        ),
    )
    (
        await resolve(
            call(
                get(get(flow, "files", False), "cleanup", False),
                get(flow, "upload", False),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "objects", False), "size", False),
        3,
    )
    for _item8 in iterable(call(get(get(flow, "objects", False), "values", False))):
        value = _item8
        call(
            get(js_assert, "equal", False),
            get(get(value, "metadata", False), "firebaseStorageDownloadTokens", False),
            UNDEFINED,
        )
    return UNDEFINED


call(
    test,
    "repair evidence copies fixed generations privately; retries preserve originals and cleanup only staging",
    _fn7,
)


@async_function
async def _fn9(*_extra):
    for _item10 in iterable(
        array(["missing", "mime", "header", "size", "fraction", "generation", "md5"])
    ):
        reason = _item10
        flow = call(fixture)
        path = (
            "repairCompletionUploads/admin/"
            + string(get(get(flow, "upload", False), "uploadId", False))
            + "/bill"
        )
        value = call(get(get(flow, "objects", False), "get", False), path)
        if truth(binary("===", reason, "missing")):
            call(get(get(flow, "objects", False), "delete", False), path)
        if truth(binary("===", reason, "mime")):
            assign(value, "contentType", "text/html", "=")
        if truth(binary("===", reason, "header")):
            assign(value, "bytes", call(get(Buffer, "from", False), "NOT A PDF"), "=")
        if truth(binary("===", reason, "size")):
            assign(
                value,
                "size",
                call(String, binary("+", binary("*", binary("*", 10, 1024), 1024), 1)),
                "=",
            )
        if truth(binary("===", reason, "fraction")):
            assign(value, "size", "1.5", "=")
        if truth(binary("===", reason, "generation")):
            assign(value, "generation", "bad", "=")
        if truth(binary("===", reason, "md5")):
            delete(value, "md5Hash")
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "files", False), "snapshot", False),
                        get(flow, "upload", False),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(get(flow, "copies", False), "length", False),
            0,
        )
    return UNDEFINED


call(
    test,
    "missing files, bogus MIME, disguised content, oversized or fractional files cannot become repair evidence",
    _fn9,
)


@async_function
async def _fn11(*_extra):
    flow = call(fixture)
    photo = call(
        get(get(flow, "objects", False), "get", False),
        (
            "repairCompletionUploads/admin/"
            + string(get(get(flow, "upload", False), "uploadId", False))
            + "/before"
        ),
    )
    assign(photo, "contentType", "application/pdf", "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "files", False), "snapshot", False),
                    get(flow, "upload", False),
                ),
            )
        )
    )
    assign(photo, "contentType", "image/png", "=")
    evidence = await resolve(
        call(
            get(get(flow, "files", False), "snapshot", False),
            get(flow, "upload", False),
        )
    )
    for _item12 in iterable(
        array(
            [
                obj({"path": "../secret"}),
                obj({"generation": "invalid"}),
                obj({"size": 0}),
                obj({"size": 1.5}),
                obj({"md5Hash": "wrong"}),
            ]
        )
    ):
        change = _item12
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "files", False), "read", False),
                        obj(get(evidence, "bill", False), change),
                    ),
                )
            )
        )
    value = call(
        get(get(flow, "objects", False), "get", False),
        get(get(evidence, "bill", False), "path", False),
    )
    assign(
        get(value, "metadata", False),
        "firebaseStorageDownloadTokens",
        "NOT-PRIVATE",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "files", False), "read", False),
                    get(evidence, "bill", False),
                ),
            )
        )
    )
    delete(get(value, "metadata", False), "firebaseStorageDownloadTokens")
    assign(
        value,
        "bytes",
        call(
            get(Buffer, "alloc", False),
            get(get(value, "bytes", False), "length", False),
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "files", False), "read", False),
                    get(evidence, "bill", False),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "photos reject PDF and private evidence reads reject public tokens, checksum changes or arbitrary paths",
    _fn11,
)
