"""Python port of inspection-files.js; callable/data contracts preserved."""

from backend.shared.compat import *


def validate(metadata=UNDEFINED, *_extra):
    size = call(Number, get(metadata, "size", False))
    if truth(
        (
            _v3
            if truth(
                _v3 := (
                    _v2
                    if truth(
                        _v2 := (
                            _v1
                            if truth(
                                _v1 := unary(
                                    "!",
                                    call(
                                        get(
                                            array(["image/jpeg", "image/png"]),
                                            "includes",
                                            False,
                                        ),
                                        get(metadata, "contentType", False),
                                    ),
                                )
                            )
                            else unary(
                                "!", call(get(Number, "isSafeInteger", False), size)
                            )
                        )
                    )
                    else binary("<=", size, 0)
                )
            )
            else binary(">", size, binary("*", binary("*", 10, 1024), 1024))
        )
    ):
        raise as_exception(
            construct(
                InspectionError,
                "invalid-argument",
                "Take a JPG or PNG photo up to 10 MB.",
            )
        )
    return UNDEFINED


def validHeader(bytes=UNDEFINED, type=UNDEFINED, *_extra):
    return (
        call(
            get(call(get(bytes, "subarray", False), 0, 8), "equals", False),
            call(get(Buffer, "from", False), array([137, 80, 78, 71, 13, 10, 26, 10])),
        )
        if truth(binary("===", type, "image/png"))
        else call(
            get(call(get(bytes, "subarray", False), 0, 3), "equals", False),
            call(get(Buffer, "from", False), array([255, 216, 255])),
        )
    )
    return UNDEFINED


from backend.shared.crypto import createHash
from backend.domain.inspections.property_inspections import InspectionError


def inspectionFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def _fn4(uid=UNDEFINED, checkId=UNDEFINED, *_extra):
        destination = call(
            get(bucket, "file", False),
            ("inspectionPhotos/" + string(checkId) + "/photo"),
        )
        metadata = UNDEFINED
        try:
            _v5 = await resolve(call(get(destination, "getMetadata", False)))
            _v6 = _v5
            metadata = get(_v6, 0)
            _v5
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), 404)):
                raise as_exception(error)
        if truth(unary("!", metadata)):
            source = call(
                get(bucket, "file", False),
                ("inspectionUploads/" + string(uid) + "/" + string(checkId) + "/photo"),
            )
            original = UNDEFINED
            try:
                _v7 = await resolve(call(get(source, "getMetadata", False)))
                _v8 = _v7
                original = get(_v8, 0)
                _v7
            except Exception as error:
                if truth(binary("===", get(error, "code", False), 404)):
                    raise as_exception(
                        construct(
                            InspectionError,
                            "invalid-argument",
                            "The photo has not finished uploading. Retry saving.",
                        )
                    )
                raise as_exception(error)
            call(validate, original)
            version = call(
                get(bucket, "file", False),
                get(source, "name", False),
                obj({"generation": get(original, "generation", False)}),
            )
            _v9 = await resolve(
                call(get(version, "download", False), obj({"start": 0}, {"end": 15}))
            )
            header = get(_v9, 0)
            if truth(
                unary(
                    "!", call(validHeader, header, get(original, "contentType", False))
                )
            ):
                raise as_exception(
                    construct(
                        InspectionError,
                        "invalid-argument",
                        "This is not a valid camera photo.",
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
                                {"contentType": get(original, "contentType", False)},
                                {"cacheControl": "private, no-store"},
                                {
                                    "metadata": obj(
                                        {"sourceUid": uid},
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
            _v10 = await resolve(call(get(destination, "getMetadata", False)))
            _v11 = _v10
            metadata = get(_v11, 0)
            _v10
        call(validate, metadata)
        if truth(
            (
                _v14
                if truth(
                    _v14 := (
                        _v13
                        if truth(
                            _v13 := (
                                _v12
                                if truth(
                                    _v12 := binary(
                                        "!==",
                                        chain_end(
                                            get(
                                                get(metadata, "metadata", False),
                                                "sourceUid",
                                                True,
                                            )
                                        ),
                                        uid,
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
                )
                else unary("!", get(metadata, "md5Hash", False))
            )
        ):
            raise as_exception(
                construct(
                    InspectionError,
                    "internal",
                    "The private photo could not be confirmed.",
                )
            )
        return obj(
            {"path": get(destination, "name", False)},
            {"generation": call(String, get(metadata, "generation", False))},
            {"contentType": get(metadata, "contentType", False)},
            {"size": call(Number, get(metadata, "size", False))},
            {"md5Hash": get(metadata, "md5Hash", False)},
        )
        return UNDEFINED

    @async_function
    async def _fn15(checkId=UNDEFINED, file=UNDEFINED, *_extra):
        if truth(
            (
                _v17
                if truth(
                    _v17 := binary(
                        "!==",
                        get(file, "path", False),
                        ("inspectionPhotos/" + string(checkId) + "/photo"),
                    )
                )
                else unary(
                    "!",
                    call(
                        get(Regex("^\\d+$", ""), "test", False),
                        (
                            ""
                            if nullish(_v16 := get(file, "generation", False))
                            else _v16
                        ),
                    ),
                )
            )
        ):
            raise as_exception(
                construct(InspectionError, "not-found", "This photo is unavailable.")
            )
        call(validate, file)
        version = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        try:
            _v18 = await resolve(call(get(version, "getMetadata", False)))
            metadata = get(_v18, 0)
            if truth(
                (
                    _v22
                    if truth(
                        _v22 := (
                            _v21
                            if truth(
                                _v21 := (
                                    _v20
                                    if truth(
                                        _v20 := (
                                            _v19
                                            if truth(
                                                _v19 := chain_end(
                                                    get(
                                                        get(
                                                            metadata, "metadata", False
                                                        ),
                                                        "firebaseStorageDownloadTokens",
                                                        True,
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
                                        call(
                                            String, get(metadata, "generation", False)
                                        ),
                                        get(file, "generation", False),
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
                    else binary(
                        "!==",
                        get(metadata, "md5Hash", False),
                        get(file, "md5Hash", False),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        InspectionError,
                        "not-found",
                        "The private photo could not be confirmed.",
                    )
                )
            _v23 = await resolve(
                call(
                    get(version, "download", False),
                    obj(
                        {"start": 0}, {"end": binary("-", get(file, "size", False), 1)}
                    ),
                )
            )
            bytes = get(_v23, 0)
            if truth(
                (
                    _v25
                    if truth(
                        _v25 := (
                            _v24
                            if truth(
                                _v24 := binary(
                                    "!==",
                                    get(bytes, "length", False),
                                    get(file, "size", False),
                                )
                            )
                            else unary(
                                "!",
                                call(
                                    validHeader, bytes, get(file, "contentType", False)
                                ),
                            )
                        )
                    )
                    else binary(
                        "!==",
                        call(
                            get(
                                call(
                                    get(call(createHash, "md5"), "update", False), bytes
                                ),
                                "digest",
                                False,
                            ),
                            "base64",
                        ),
                        get(file, "md5Hash", False),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        InspectionError, "internal", "The photo could not be verified."
                    )
                )
            return obj(
                {"contentType": get(file, "contentType", False)},
                {"size": get(file, "size", False)},
                {"base64": call(get(bytes, "toString", False), "base64")},
            )
        except Exception as error:
            if truth(binary("===", get(error, "code", False), 404)):
                raise as_exception(
                    construct(
                        InspectionError, "not-found", "This photo is unavailable."
                    )
                )
            raise as_exception(error)
        return UNDEFINED

    @async_function
    async def _fn26(uid=UNDEFINED, checkId=UNDEFINED, *_extra):
        (
            await resolve(
                call(
                    get(
                        call(
                            get(bucket, "file", False),
                            (
                                "inspectionUploads/"
                                + string(uid)
                                + "/"
                                + string(checkId)
                                + "/photo"
                            ),
                        ),
                        "delete",
                        False,
                    ),
                    obj({"ignoreNotFound": True}),
                )
            )
        )
        return UNDEFINED

    return obj({"snapshot": _fn4}, {"read": _fn15}, {"cleanup": _fn26})
    return UNDEFINED
