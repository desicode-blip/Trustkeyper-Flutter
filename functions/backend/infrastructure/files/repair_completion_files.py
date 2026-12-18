"""Python port of repair-completion-files.js; callable/data contracts preserved."""

from backend.shared.compat import *


def validHeader(type=UNDEFINED, bytes=UNDEFINED, *_extra):
    return (
        call(
            get(call(get(bytes, "subarray", False), 0, 5), "equals", False),
            call(get(Buffer, "from", False), "%PDF-"),
        )
        if truth(binary("===", type, "application/pdf"))
        else (
            call(
                get(call(get(bytes, "subarray", False), 0, 8), "equals", False),
                call(
                    get(Buffer, "from", False), array([137, 80, 78, 71, 13, 10, 26, 10])
                ),
            )
            if truth(binary("===", type, "image/png"))
            else call(
                get(call(get(bytes, "subarray", False), 0, 3), "equals", False),
                call(get(Buffer, "from", False), array([255, 216, 255])),
            )
        )
    )
    return UNDEFINED


def metadataValid(metadata=UNDEFINED, slot=UNDEFINED, *_extra):
    return (
        binary("<=", call(Number, get(metadata, "size", False)), maximum)
        if truth(
            _v5 := (
                binary(">", call(Number, get(metadata, "size", False)), 0)
                if truth(
                    _v4 := (
                        call(
                            get(Number, "isSafeInteger", False),
                            call(Number, get(metadata, "size", False)),
                        )
                        if truth(
                            _v3 := (
                                (
                                    _v1
                                    if truth(_v1 := binary("===", slot, "bill"))
                                    else binary(
                                        "!==",
                                        get(metadata, "contentType", False),
                                        "application/pdf",
                                    )
                                )
                                if truth(
                                    _v2 := call(
                                        get(allowed, "includes", False),
                                        get(metadata, "contentType", False),
                                    )
                                )
                                else _v2
                            )
                        )
                        else _v3
                    )
                )
                else _v4
            )
        )
        else _v5
    )
    return UNDEFINED


from backend.shared.crypto import createHash
from backend.domain.repairs.repair_workflow import RepairWorkflowError

maximum = binary("*", binary("*", 10, 1024), 1024)
allowed = array(["image/jpeg", "image/png", "application/pdf"])


def repairCompletionFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def _fn6(upload=UNDEFINED, *_extra):
        evidence = obj()
        for _item7 in iterable(
            (
                array(["bill", "before", "after"])
                if truth(get(upload, "includeBefore", False))
                else array(["bill", "after"])
            )
        ):
            slot = _item7
            destination = call(
                get(bucket, "file", False),
                (
                    "issues/"
                    + string(get(upload, "issueId", False))
                    + "/evidence/"
                    + string(get(upload, "uploadId", False))
                    + "/"
                    + string(slot)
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
                source = call(
                    get(bucket, "file", False),
                    (
                        "repairCompletionUploads/"
                        + string(get(upload, "adminUid", False))
                        + "/"
                        + string(get(upload, "uploadId", False))
                        + "/"
                        + string(slot)
                        + ""
                    ),
                )
                original = UNDEFINED
                try:
                    _v10 = await resolve(call(get(source, "getMetadata", False)))
                    _v11 = _v10
                    original = get(_v11, 0)
                    _v10
                except Exception as error:
                    if truth(binary("===", get(error, "code", False), 404)):
                        raise as_exception(
                            construct(
                                RepairWorkflowError,
                                "failed-precondition",
                                (
                                    "Upload the "
                                    + string(slot)
                                    + " before marking fixed."
                                ),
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
                                    _v12 := unary(
                                        "!", call(metadataValid, original, slot)
                                    )
                                )
                                else unary(
                                    "!",
                                    call(
                                        get(Regex("^\\d+$", ""), "test", False),
                                        call(
                                            String, get(original, "generation", False)
                                        ),
                                    ),
                                )
                            )
                        )
                        else unary("!", get(original, "md5Hash", False))
                    )
                ):
                    raise as_exception(
                        construct(
                            RepairWorkflowError,
                            "invalid-argument",
                            "Choose a PDF bill and JPG/PNG photos up to 10 MB.",
                        )
                    )
                version = call(
                    get(bucket, "file", False),
                    get(source, "name", False),
                    obj({"generation": get(original, "generation", False)}),
                )
                _v14 = await resolve(
                    call(
                        get(version, "download", False), obj({"start": 0}, {"end": 15})
                    )
                )
                header = get(_v14, 0)
                if truth(
                    unary(
                        "!",
                        call(validHeader, get(original, "contentType", False), header),
                    )
                ):
                    raise as_exception(
                        construct(
                            RepairWorkflowError,
                            "invalid-argument",
                            "The file contents do not match its type.",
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
                _v15 = await resolve(call(get(destination, "getMetadata", False)))
                _v16 = _v15
                metadata = get(_v16, 0)
                _v15
                if truth(
                    (
                        _v17
                        if truth(
                            _v17 := binary(
                                "!==",
                                get(metadata, "md5Hash", False),
                                get(original, "md5Hash", False),
                            )
                        )
                        else binary(
                            "!==",
                            call(Number, get(metadata, "size", False)),
                            call(Number, get(original, "size", False)),
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            RepairWorkflowError,
                            "internal",
                            "The evidence copy could not be verified. Retry.",
                        )
                    )
            if truth(
                (
                    _v20
                    if truth(
                        _v20 := (
                            _v19
                            if truth(
                                _v19 := (
                                    _v18
                                    if truth(
                                        _v18 := unary(
                                            "!", call(metadataValid, metadata, slot)
                                        )
                                    )
                                    else unary("!", get(metadata, "md5Hash", False))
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
                    )
                    else chain_end(
                        get(
                            get(metadata, "metadata", False),
                            "firebaseStorageDownloadTokens",
                            True,
                        )
                    )
                )
            ):
                raise as_exception(
                    construct(
                        RepairWorkflowError,
                        "internal",
                        "Private evidence could not be confirmed. Retry.",
                    )
                )
            assign(
                evidence,
                slot,
                obj(
                    {"path": get(destination, "name", False)},
                    {"contentType": get(metadata, "contentType", False)},
                    {"size": call(Number, get(metadata, "size", False))},
                    {"generation": call(String, get(metadata, "generation", False))},
                    {"md5Hash": get(metadata, "md5Hash", False)},
                ),
                "=",
            )
        return evidence
        return UNDEFINED

    @async_function
    async def _fn21(file=UNDEFINED, *_extra):
        if truth(
            (
                _v25
                if truth(
                    _v25 := (
                        _v24
                        if truth(
                            _v24 := unary(
                                "!",
                                call(
                                    get(
                                        Regex(
                                            "^issues\\/[\\w-]{1,150}\\/evidence\\/[a-f0-9]{64}\\/(bill|before|after)$",
                                            "",
                                        ),
                                        "test",
                                        False,
                                    ),
                                    (
                                        ""
                                        if nullish(_v22 := get(file, "path", False))
                                        else _v22
                                    ),
                                ),
                            )
                        )
                        else unary(
                            "!",
                            call(
                                get(Regex("^\\d+$", ""), "test", False),
                                (
                                    ""
                                    if nullish(_v23 := get(file, "generation", False))
                                    else _v23
                                ),
                            ),
                        )
                    )
                )
                else unary(
                    "!",
                    call(
                        metadataValid,
                        file,
                        call(
                            get(
                                call(
                                    get(get(file, "path", False), "split", False), "/"
                                ),
                                "at",
                                False,
                            ),
                            unary("-", 1),
                        ),
                    ),
                )
            )
        ):
            raise as_exception(
                construct(
                    RepairWorkflowError, "not-found", "This evidence is unavailable."
                )
            )
        version = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        _v26 = await resolve(call(get(version, "getMetadata", False)))
        metadata = get(_v26, 0)
        if truth(
            (
                _v30
                if truth(
                    _v30 := (
                        _v29
                        if truth(
                            _v29 := (
                                _v28
                                if truth(
                                    _v28 := (
                                        _v27
                                        if truth(
                                            _v27 := binary(
                                                "!==",
                                                call(
                                                    String,
                                                    get(metadata, "generation", False),
                                                ),
                                                get(file, "generation", False),
                                            )
                                        )
                                        else binary(
                                            "!==",
                                            get(metadata, "md5Hash", False),
                                            get(file, "md5Hash", False),
                                        )
                                    )
                                )
                                else binary(
                                    "!==",
                                    get(metadata, "contentType", False),
                                    get(file, "contentType", False),
                                )
                            )
                        )
                        else binary(
                            "!==",
                            call(Number, get(metadata, "size", False)),
                            get(file, "size", False),
                        )
                    )
                )
                else chain_end(
                    get(
                        get(metadata, "metadata", False),
                        "firebaseStorageDownloadTokens",
                        True,
                    )
                )
            )
        ):
            raise as_exception(
                construct(
                    RepairWorkflowError,
                    "not-found",
                    "This private file could not be confirmed.",
                )
            )
        _v31 = await resolve(
            call(
                get(version, "download", False),
                obj({"start": 0}, {"end": binary("-", get(file, "size", False), 1)}),
            )
        )
        bytes = get(_v31, 0)
        if truth(
            (
                _v33
                if truth(
                    _v33 := (
                        _v32
                        if truth(
                            _v32 := binary(
                                "!==",
                                get(bytes, "length", False),
                                get(file, "size", False),
                            )
                        )
                        else binary(
                            "!==",
                            call(
                                get(
                                    call(
                                        get(call(createHash, "md5"), "update", False),
                                        bytes,
                                    ),
                                    "digest",
                                    False,
                                ),
                                "base64",
                            ),
                            get(file, "md5Hash", False),
                        )
                    )
                )
                else unary(
                    "!", call(validHeader, get(file, "contentType", False), bytes)
                )
            )
        ):
            raise as_exception(
                construct(
                    RepairWorkflowError,
                    "internal",
                    "This evidence could not be verified.",
                )
            )
        return obj(
            {"contentType": get(file, "contentType", False)},
            {"size": get(file, "size", False)},
            {"base64": call(get(bytes, "toString", False), "base64")},
        )
        return UNDEFINED

    @async_function
    async def _fn34(upload=UNDEFINED, *_extra):
        def _fn35(slot=UNDEFINED, *_extra):
            return call(
                get(
                    call(
                        get(bucket, "file", False),
                        (
                            "repairCompletionUploads/"
                            + string(get(upload, "adminUid", False))
                            + "/"
                            + string(get(upload, "uploadId", False))
                            + "/"
                            + string(slot)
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
                    call(get(array(["bill", "before", "after"]), "map", False), _fn35),
                )
            )
        )
        return UNDEFINED

    return obj({"snapshot": _fn6}, {"read": _fn21}, {"cleanup": _fn34})
    return UNDEFINED
