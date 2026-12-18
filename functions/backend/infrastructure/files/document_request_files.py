"""Python port of document-request-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.documents.document_requests import DocumentRequestError

slots = obj(
    {"aadhaar": array(["aadhaarFront", "aadhaarBack"])},
    {"pan": array(["pan"])},
    {"bank": array(["bankProof"])},
    {"linkedin": array([])},
    {"all": array(["aadhaarFront", "aadhaarBack", "pan", "bankProof"])},
)


def documentRequestFiles(database=UNDEFINED, bucket=UNDEFINED, *_extra):
    @async_function
    async def _fn1(id=UNDEFINED, uploadId=UNDEFINED, *_extra):
        request = call(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(
                                    get(database, "doc", False),
                                    ("brokerDocumentRequests/" + string(id) + ""),
                                ),
                                "get",
                                False,
                            )
                        )
                    )
                ),
                "data",
                False,
            )
        )
        if truth(
            (
                _v2
                if truth(_v2 := unary("!", request))
                else unary("!", get(slots, get(request, "type", False), False))
            )
        ):
            return UNDEFINED

        def _fn3(kind=UNDEFINED, *_extra):
            return call(
                get(
                    call(
                        get(bucket, "file", False),
                        (
                            "brokerDocumentRequests/"
                            + string(id)
                            + "/uploads/"
                            + string(uploadId)
                            + "/"
                            + string(kind)
                            + ""
                        ),
                    ),
                    "delete",
                    False,
                ),
                obj({"ignoreNotFound": True}),
            )
            return UNDEFINED

        (
            await resolve(
                call(
                    get(Promise, "all", False),
                    call(
                        get(
                            get(slots, get(request, "type", False), False), "map", False
                        ),
                        _fn3,
                    ),
                )
            )
        )
        return UNDEFINED

    @async_function
    async def _fn4(id=UNDEFINED, uploadId=UNDEFINED, *_extra):
        request = call(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(
                                    get(database, "doc", False),
                                    ("brokerDocumentRequests/" + string(id) + ""),
                                ),
                                "get",
                                False,
                            )
                        )
                    )
                ),
                "data",
                False,
            )
        )
        if truth(
            (
                _v5
                if truth(_v5 := unary("!", request))
                else unary("!", get(slots, get(request, "type", False), False))
            )
        ):
            raise as_exception(
                construct(
                    DocumentRequestError,
                    "failed-precondition",
                    "Document request unavailable.",
                )
            )
        result = obj()
        for _item6 in iterable(
            (
                get(slots, get(request, "type", False), False)
                if nullish(_v7 := get(request, "uploadSlots", False))
                else _v7
            )
        ):
            kind = _item6
            destination = call(
                get(bucket, "file", False),
                (
                    "brokerDocumentRequests/"
                    + string(id)
                    + "/submissions/"
                    + string(uploadId)
                    + "/"
                    + string(kind)
                    + ""
                ),
            )
            metadata = UNDEFINED
            try:
                _v8 = await resolve(call(get(destination, "getMetadata", False)))
                _v9 = _v8
                metadata = get(_v9, 0)
                _v8
            except Exception as error:
                if truth(binary("!==", get(error, "code", False), 404)):
                    raise as_exception(error)
            if truth(unary("!", metadata)):
                upload = call(
                    get(bucket, "file", False),
                    (
                        "brokerDocumentRequests/"
                        + string(id)
                        + "/uploads/"
                        + string(uploadId)
                        + "/"
                        + string(kind)
                        + ""
                    ),
                )
                original = UNDEFINED
                try:
                    _v10 = await resolve(call(get(upload, "getMetadata", False)))
                    _v11 = _v10
                    original = get(_v11, 0)
                    _v10
                except Exception as error:
                    if truth(binary("===", get(error, "code", False), 404)):
                        raise as_exception(
                            construct(
                                DocumentRequestError,
                                "invalid-argument",
                                "Add every required page before sending.",
                            )
                        )
                    raise as_exception(error)
                if truth(
                    (
                        _v13
                        if truth(
                            _v13 := (
                                _v12
                                if truth(
                                    _v12 := binary(
                                        "<=",
                                        call(Number, get(original, "size", False)),
                                        0,
                                    )
                                )
                                else binary(
                                    ">",
                                    call(Number, get(original, "size", False)),
                                    binary("*", binary("*", 10, 1024), 1024),
                                )
                            )
                        )
                        else unary(
                            "!",
                            call(
                                get(
                                    array(
                                        ["application/pdf", "image/jpeg", "image/png"]
                                    ),
                                    "includes",
                                    False,
                                ),
                                get(original, "contentType", False),
                            ),
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            DocumentRequestError,
                            "invalid-argument",
                            "Choose JPG, PNG or PDF files up to 10 MB.",
                        )
                    )
                version = call(
                    get(bucket, "file", False),
                    get(upload, "name", False),
                    obj({"generation": get(original, "generation", False)}),
                )
                _v14 = await resolve(
                    call(
                        get(version, "download", False), obj({"start": 0}, {"end": 15})
                    )
                )
                header = get(_v14, 0)
                valid = (
                    binary(
                        "===",
                        call(
                            get(
                                call(get(header, "subarray", False), 0, 5),
                                "toString",
                                False,
                            )
                        ),
                        "%PDF-",
                    )
                    if truth(
                        binary(
                            "===",
                            get(original, "contentType", False),
                            "application/pdf",
                        )
                    )
                    else (
                        call(
                            get(
                                call(get(header, "subarray", False), 0, 8),
                                "equals",
                                False,
                            ),
                            call(
                                get(Buffer, "from", False),
                                array([137, 80, 78, 71, 13, 10, 26, 10]),
                            ),
                        )
                        if truth(
                            binary(
                                "===", get(original, "contentType", False), "image/png"
                            )
                        )
                        else call(
                            get(
                                call(get(header, "subarray", False), 0, 3),
                                "equals",
                                False,
                            ),
                            call(get(Buffer, "from", False), array([255, 216, 255])),
                        )
                    )
                )
                if truth(unary("!", valid)):
                    raise as_exception(
                        construct(
                            DocumentRequestError,
                            "invalid-argument",
                            "The file type does not match its contents.",
                        )
                    )
                try:
                    (
                        await resolve(
                            call(
                                get(version, "copy", False),
                                destination,
                                obj(
                                    {"preconditionOpts": obj({"ifGenerationMatch": 0})},
                                    {
                                        "contentType": get(
                                            original, "contentType", False
                                        )
                                    },
                                    {"cacheControl": "private, no-store"},
                                    {
                                        "metadata": obj(
                                            {
                                                "displayName": call(
                                                    get(
                                                        call(
                                                            String,
                                                            (
                                                                "Document"
                                                                if nullish(
                                                                    _v15 := chain_end(
                                                                        get(
                                                                            get(
                                                                                original,
                                                                                "metadata",
                                                                                False,
                                                                            ),
                                                                            "displayName",
                                                                            True,
                                                                        )
                                                                    )
                                                                )
                                                                else _v15
                                                            ),
                                                        ),
                                                        "slice",
                                                        False,
                                                    ),
                                                    0,
                                                    200,
                                                )
                                            },
                                            {
                                                "sourceGeneration": call(
                                                    String,
                                                    get(original, "generation", False),
                                                )
                                            },
                                            {"firebaseStorageDownloadTokens": None},
                                        )
                                    },
                                ),
                            )
                        )
                    )
                except Exception as error:
                    if truth(binary("!==", get(error, "code", False), 412)):
                        raise as_exception(error)
                _v16 = await resolve(call(get(destination, "getMetadata", False)))
                _v17 = _v16
                metadata = get(_v17, 0)
                _v16
            if truth(
                (
                    _v18
                    if truth(
                        _v18 := chain_end(
                            get(
                                get(metadata, "metadata", False),
                                "firebaseStorageDownloadTokens",
                                True,
                            )
                        )
                    )
                    else unary(
                        "!",
                        chain_end(
                            get(
                                get(metadata, "metadata", False),
                                "sourceGeneration",
                                True,
                            )
                        ),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        DocumentRequestError,
                        "internal",
                        "The private document snapshot could not be confirmed. Retry sending.",
                    )
                )
            if truth(
                (
                    _v21
                    if truth(
                        _v21 := (
                            _v20
                            if truth(
                                _v20 := (
                                    _v19
                                    if truth(
                                        _v19 := unary(
                                            "!",
                                            call(
                                                get(
                                                    array(
                                                        [
                                                            "application/pdf",
                                                            "image/jpeg",
                                                            "image/png",
                                                        ]
                                                    ),
                                                    "includes",
                                                    False,
                                                ),
                                                get(metadata, "contentType", False),
                                            ),
                                        )
                                    )
                                    else binary(
                                        "!==",
                                        unary(
                                            "typeof",
                                            chain_end(
                                                get(
                                                    get(metadata, "metadata", False),
                                                    "displayName",
                                                    True,
                                                )
                                            ),
                                        ),
                                        "string",
                                    )
                                )
                            )
                            else binary(
                                "<=", call(Number, get(metadata, "size", False)), 0
                            )
                        )
                    )
                    else binary(
                        ">",
                        call(Number, get(metadata, "size", False)),
                        binary("*", binary("*", 10, 1024), 1024),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        DocumentRequestError,
                        "internal",
                        "The private document metadata could not be confirmed. Retry sending.",
                    )
                )
            assign(
                result,
                kind,
                obj(
                    {"path": get(destination, "name", False)},
                    {
                        "name": get(
                            get(metadata, "metadata", False), "displayName", False
                        )
                    },
                    {"contentType": get(metadata, "contentType", False)},
                    {"size": call(Number, get(metadata, "size", False))},
                    {"generation": call(String, get(metadata, "generation", False))},
                    {
                        "md5Hash": (
                            ""
                            if nullish(_v22 := get(metadata, "md5Hash", False))
                            else _v22
                        )
                    },
                ),
                "=",
            )
        return result
        return UNDEFINED

    return obj({"cleanup": _fn1}, {"snapshot": _fn4})
    return UNDEFINED
