"""Python port of test/agreement-copy-files.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    bytes = call(get(Buffer, "from", False), "%PDF-1.4\nPRIVATE TEST COPY\n%%EOF")
    digest = call(
        get(
            call(get(call(createHash, "sha256"), "update", False), bytes),
            "digest",
            False,
        ),
        "hex",
    )
    id = call(get("a", "repeat", False), 64)
    path = "agreementCopies/test/1/" + string(id) + ".pdf"
    sourcePath = "agreementCopyUploads/admin/" + string(id) + "/agreement.pdf"
    objects = construct(
        Map,
        array(
            [
                array(
                    [
                        sourcePath,
                        obj(
                            {"bytes": bytes},
                            {"generation": "123"},
                            {"size": call(String, get(bytes, "length", False))},
                            {"contentType": "application/pdf"},
                            {
                                "metadata": obj(
                                    {"firebaseStorageDownloadTokens": "NEVER-PUBLISH"}
                                )
                            },
                        ),
                    ]
                )
            ]
        ),
    )
    calls = array([])

    def _fn1(name=UNDEFINED, options=UNDEFINED, *_extra):
        if options is UNDEFINED:
            options = obj()

        @async_function
        async def _fn2(*_extra):
            object = call(get(objects, "get", False), name)
            if truth(unary("!", object)):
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
                    get(object, "generation", False),
                )
            return array([object])
            return UNDEFINED

        @async_function
        async def _fn3(range=UNDEFINED, *_extra):
            object = call(get(objects, "get", False), name)
            call(
                get(js_assert, "equal", False),
                call(String, get(options, "generation", False)),
                get(object, "generation", False),
            )
            call(
                get(js_assert, "deepEqual", False),
                range,
                obj(
                    {"start": 0},
                    {"end": binary("-", call(Number, get(object, "size", False)), 1)},
                ),
            )
            return array([get(object, "bytes", False)])
            return UNDEFINED

        @async_function
        async def _fn4(destination=UNDEFINED, settings=UNDEFINED, *_extra):
            call(get(calls, "push", False), settings)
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
            call(
                get(objects, "set", False),
                get(destination, "name", False),
                obj(
                    call(get(objects, "get", False), name),
                    {"generation": "456"},
                    {"contentType": get(settings, "contentType", False)},
                    {"cacheControl": get(settings, "cacheControl", False)},
                    {"metadata": obj({"sha256": digest})},
                ),
            )
            return UNDEFINED

        @async_function
        async def _fn5(*_extra):
            call(get(objects, "delete", False), name)
            return UNDEFINED

        return obj(
            {"name": name},
            {"getMetadata": _fn2},
            {"download": _fn3},
            {"copy": _fn4},
            {"delete": _fn5},
        )
        return UNDEFINED

    bucket = obj({"file": _fn1})
    return obj(
        {"bytes": bytes},
        {"digest": digest},
        {"id": id},
        {"path": path},
        {"sourcePath": sourcePath},
        {"objects": objects},
        {"calls": calls},
        {"files": call(agreementCopyFiles, bucket)},
        {
            "upload": obj(
                {"path": sourcePath},
                {"agreementId": "test"},
                {"revision": 1},
                {"size": get(bytes, "length", False)},
                {"sha256": digest},
            )
        },
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHash
from backend.infrastructure.files.agreement_copy_files import agreementCopyFiles


@async_function
async def _fn6(*_extra):
    flow = call(fixture)
    copy = await resolve(
        call(
            get(get(flow, "files", False), "snapshot", False),
            get(flow, "upload", False),
            get(flow, "id", False),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(copy, "path", False),
        get(flow, "path", False),
    )
    call(get(js_assert, "equal", False), get(copy, "generation", False), "456")
    call(
        get(js_assert, "equal", False),
        (await resolve(call(get(get(flow, "files", False), "read", False), copy))),
        call(get(get(flow, "bytes", False), "toString", False), "base64"),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "files", False), "snapshot", False),
                    get(flow, "upload", False),
                    get(flow, "id", False),
                )
            )
        ),
        copy,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "calls", False), "length", False),
        1,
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
        call(
            get(get(flow, "objects", False), "has", False),
            get(flow, "sourcePath", False),
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        call(get(get(flow, "objects", False), "has", False), get(flow, "path", False)),
        True,
    )
    return UNDEFINED


call(
    test,
    "PDF copy is generation-bound, checksum-verified, immutable and strips public download tokens",
    _fn6,
)


@async_function
async def _fn7(*_extra):
    for _item8 in iterable(
        array(["missing", "mime", "header", "eof", "checksum", "oversize"])
    ):
        reason = _item8
        flow = call(fixture)
        object = call(
            get(get(flow, "objects", False), "get", False),
            get(flow, "sourcePath", False),
        )
        if truth(binary("===", reason, "missing")):
            call(
                get(get(flow, "objects", False), "delete", False),
                get(flow, "sourcePath", False),
            )
        if truth(binary("===", reason, "mime")):
            assign(object, "contentType", "text/html", "=")
        if truth(binary("===", reason, "header")):
            assign(
                object,
                "bytes",
                call(get(Buffer, "from", False), "xxxxx1.4\nPRIVATE TEST COPY\n%%EOF"),
                "=",
            )
        if truth(binary("===", reason, "eof")):
            assign(
                object,
                "bytes",
                call(get(Buffer, "from", False), "%PDF-1.4\nPRIVATE TEST COPY\nxxxxx"),
                "=",
            )
        if truth(binary("===", reason, "checksum")):
            assign(
                get(flow, "upload", False),
                "sha256",
                call(get("b", "repeat", False), 64),
                "=",
            )
        if truth(binary("===", reason, "oversize")):
            assign(
                get(flow, "upload", False),
                "size",
                binary("*", binary("*", 21, 1024), 1024),
                "=",
            )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "files", False), "snapshot", False),
                        get(flow, "upload", False),
                        get(flow, "id", False),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            call(
                get(get(flow, "objects", False), "has", False), get(flow, "path", False)
            ),
            False,
        )
    return UNDEFINED


call(
    test,
    "missing, wrong-MIME, non-PDF, wrong-checksum or unbounded files cannot be published",
    _fn7,
)


@async_function
async def _fn9(*_extra):
    flow = call(fixture)
    copy = await resolve(
        call(
            get(get(flow, "files", False), "snapshot", False),
            get(flow, "upload", False),
            get(flow, "id", False),
        )
    )
    for _item10 in iterable(
        array(
            [
                obj({"path": "../private"}),
                obj({"generation": "abc"}),
                obj({"size": 1.5}),
                obj({"size": 0}),
                obj({"sha256": "bad"}),
            ]
        )
    ):
        patch = _item10
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "files", False), "read", False), obj(copy, patch)
                    ),
                )
            )
        )
    object = call(
        get(get(flow, "objects", False), "get", False), get(flow, "path", False)
    )
    assign(
        get(object, "metadata", False),
        "firebaseStorageDownloadTokens",
        "NOT-PRIVATE",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(flow, "files", False), "read", False), copy),
            )
        )
    )
    delete(get(object, "metadata", False), "firebaseStorageDownloadTokens")
    assign(
        object,
        "bytes",
        call(
            get(Buffer, "alloc", False), get(get(flow, "bytes", False), "length", False)
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(flow, "files", False), "read", False), copy),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "reads reject public-token metadata, changed generations/bytes and forged file references",
    _fn9,
)
