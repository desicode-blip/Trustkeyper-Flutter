"""Python port of repair-report-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.repairs.repair_reports import RepairError


def repairReportFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def _fn1(photo=UNDEFINED, *_extra):
        if truth(
            (
                _v6
                if truth(
                    _v6 := (
                        _v5
                        if truth(
                            _v5 := (
                                _v4
                                if truth(
                                    _v4 := (
                                        _v3
                                        if truth(
                                            _v3 := (
                                                _v2
                                                if truth(
                                                    _v2 := unary(
                                                        "!",
                                                        call(
                                                            get(
                                                                Regex(
                                                                    "^issues\\/[a-f0-9]{32}\\/photos\\/[0-3]$",
                                                                    "",
                                                                ),
                                                                "test",
                                                                False,
                                                            ),
                                                            get(photo, "path", False),
                                                        ),
                                                    )
                                                )
                                                else unary(
                                                    "!",
                                                    call(
                                                        get(
                                                            Regex("^\\d+$", ""),
                                                            "test",
                                                            False,
                                                        ),
                                                        get(photo, "generation", False),
                                                    ),
                                                )
                                            )
                                        )
                                        else unary(
                                            "!",
                                            call(
                                                get(
                                                    array(["image/jpeg", "image/png"]),
                                                    "includes",
                                                    False,
                                                ),
                                                get(photo, "contentType", False),
                                            ),
                                        )
                                    )
                                )
                                else unary(
                                    "!",
                                    call(
                                        get(Number, "isSafeInteger", False),
                                        get(photo, "size", False),
                                    ),
                                )
                            )
                        )
                        else binary("<=", get(photo, "size", False), 0)
                    )
                )
                else binary(
                    ">",
                    get(photo, "size", False),
                    binary("*", binary("*", 10, 1024), 1024),
                )
            )
        ):
            raise as_exception(
                construct(RepairError, "not-found", "This report photo is unavailable.")
            )
        version = call(
            get(bucket, "file", False),
            get(photo, "path", False),
            obj({"generation": get(photo, "generation", False)}),
        )
        try:
            _v7 = await resolve(call(get(version, "getMetadata", False)))
            metadata = get(_v7, 0)
            if truth(
                (
                    _v12
                    if truth(
                        _v12 := (
                            _v11
                            if truth(
                                _v11 := (
                                    _v10
                                    if truth(
                                        _v10 := (
                                            _v9
                                            if truth(
                                                _v9 := (
                                                    _v8
                                                    if truth(
                                                        _v8 := binary(
                                                            "!==",
                                                            call(
                                                                String,
                                                                get(
                                                                    metadata,
                                                                    "generation",
                                                                    False,
                                                                ),
                                                            ),
                                                            get(
                                                                photo,
                                                                "generation",
                                                                False,
                                                            ),
                                                        )
                                                    )
                                                    else binary(
                                                        "!==",
                                                        get(
                                                            metadata,
                                                            "contentType",
                                                            False,
                                                        ),
                                                        get(
                                                            photo, "contentType", False
                                                        ),
                                                    )
                                                )
                                            )
                                            else binary(
                                                "!==",
                                                call(
                                                    Number, get(metadata, "size", False)
                                                ),
                                                get(photo, "size", False),
                                            )
                                        )
                                    )
                                    else unary("!", get(photo, "md5Hash", False))
                                )
                            )
                            else binary(
                                "!==",
                                get(metadata, "md5Hash", False),
                                get(photo, "md5Hash", False),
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
                        RepairError,
                        "not-found",
                        "This private photo could not be confirmed.",
                    )
                )
            _v13 = await resolve(
                call(
                    get(version, "download", False),
                    obj(
                        {"start": 0}, {"end": binary("-", get(photo, "size", False), 1)}
                    ),
                )
            )
            bytes = get(_v13, 0)
            if truth(
                (
                    _v14
                    if truth(
                        _v14 := binary(
                            "!==",
                            get(bytes, "length", False),
                            get(photo, "size", False),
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
                        get(photo, "md5Hash", False),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        RepairError,
                        "internal",
                        "This photo could not be verified. Try again.",
                    )
                )
            return obj(
                {"path": get(photo, "path", False)},
                {"contentType": get(photo, "contentType", False)},
                {"size": get(photo, "size", False)},
                {"base64": call(get(bytes, "toString", False), "base64")},
            )
        except Exception as error:
            if truth(binary("===", get(error, "code", False), 404)):
                raise as_exception(
                    construct(
                        RepairError, "not-found", "This report photo is unavailable."
                    )
                )
            raise as_exception(error)
        return UNDEFINED

    @async_function
    async def _fn15(uid=UNDEFINED, reportId=UNDEFINED, *_extra):
        def _fn16(_=UNDEFINED, index=UNDEFINED, *_extra):
            return call(
                get(
                    call(
                        get(bucket, "file", False),
                        (
                            "repairUploads/"
                            + string(uid)
                            + "/"
                            + string(reportId)
                            + "/"
                            + string(index)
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
                    call(get(Array, "from", False), obj({"length": 4}), _fn16),
                )
            )
        )
        return UNDEFINED

    @async_function
    async def _fn17(uid=UNDEFINED, reportId=UNDEFINED, count=UNDEFINED, *_extra):
        photos = array([])
        index = 0
        while truth(binary("<", index, count)):
            destination = call(
                get(bucket, "file", False),
                ("issues/" + string(reportId) + "/photos/" + string(index) + ""),
            )
            metadata = UNDEFINED
            try:
                _v18 = await resolve(call(get(destination, "getMetadata", False)))
                _v19 = _v18
                metadata = get(_v19, 0)
                _v18
            except Exception as error:
                if truth(binary("!==", get(error, "code", False), 404)):
                    raise as_exception(error)
            if truth(unary("!", metadata)):
                upload = call(
                    get(bucket, "file", False),
                    (
                        "repairUploads/"
                        + string(uid)
                        + "/"
                        + string(reportId)
                        + "/"
                        + string(index)
                        + ""
                    ),
                )
                original = UNDEFINED
                try:
                    _v20 = await resolve(call(get(upload, "getMetadata", False)))
                    _v21 = _v20
                    original = get(_v21, 0)
                    _v20
                except Exception as error:
                    if truth(binary("===", get(error, "code", False), 404)):
                        raise as_exception(
                            construct(
                                RepairError,
                                "invalid-argument",
                                "A photo has not finished uploading. Retry sending.",
                            )
                        )
                    raise as_exception(error)
                if truth(
                    (
                        _v23
                        if truth(
                            _v23 := (
                                _v22
                                if truth(
                                    _v22 := unary(
                                        "!",
                                        call(
                                            get(
                                                array(["image/jpeg", "image/png"]),
                                                "includes",
                                                False,
                                            ),
                                            get(original, "contentType", False),
                                        ),
                                    )
                                )
                                else binary(
                                    "<=", call(Number, get(original, "size", False)), 0
                                )
                            )
                        )
                        else binary(
                            ">",
                            call(Number, get(original, "size", False)),
                            binary("*", binary("*", 10, 1024), 1024),
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            RepairError,
                            "invalid-argument",
                            "Choose JPG or PNG photos up to 10 MB.",
                        )
                    )
                version = call(
                    get(bucket, "file", False),
                    get(upload, "name", False),
                    obj({"generation": get(original, "generation", False)}),
                )
                _v24 = await resolve(
                    call(
                        get(version, "download", False), obj({"start": 0}, {"end": 15})
                    )
                )
                header = get(_v24, 0)
                valid = (
                    call(
                        get(
                            call(get(header, "subarray", False), 0, 8), "equals", False
                        ),
                        call(
                            get(Buffer, "from", False),
                            array([137, 80, 78, 71, 13, 10, 26, 10]),
                        ),
                    )
                    if truth(
                        binary("===", get(original, "contentType", False), "image/png")
                    )
                    else call(
                        get(
                            call(get(header, "subarray", False), 0, 3), "equals", False
                        ),
                        call(get(Buffer, "from", False), array([255, 216, 255])),
                    )
                )
                if truth(unary("!", valid)):
                    raise as_exception(
                        construct(
                            RepairError,
                            "invalid-argument",
                            "The photo type does not match its contents.",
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
                                                "displayName": (
                                                    "Repair photo "
                                                    + string(binary("+", index, 1))
                                                    + ""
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
                _v25 = await resolve(call(get(destination, "getMetadata", False)))
                _v26 = _v25
                metadata = get(_v26, 0)
                _v25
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
                                                _v27 := unary(
                                                    "!",
                                                    call(
                                                        get(
                                                            array(
                                                                [
                                                                    "image/jpeg",
                                                                    "image/png",
                                                                ]
                                                            ),
                                                            "includes",
                                                            False,
                                                        ),
                                                        get(
                                                            metadata,
                                                            "contentType",
                                                            False,
                                                        ),
                                                    ),
                                                )
                                            )
                                            else unary(
                                                "!",
                                                chain_end(
                                                    get(
                                                        get(
                                                            metadata, "metadata", False
                                                        ),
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
                        RepairError,
                        "internal",
                        "The private photo could not be confirmed. Retry sending.",
                    )
                )
            call(
                get(photos, "push", False),
                obj(
                    {"path": get(destination, "name", False)},
                    {"name": ("Repair photo " + string(binary("+", index, 1)) + "")},
                    {"contentType": get(metadata, "contentType", False)},
                    {"size": call(Number, get(metadata, "size", False))},
                    {"generation": call(String, get(metadata, "generation", False))},
                    {
                        "md5Hash": (
                            ""
                            if nullish(_v31 := get(metadata, "md5Hash", False))
                            else _v31
                        )
                    },
                ),
            )
            update_local(index, (index := binary("+", index, 1)))
        return photos
        return UNDEFINED

    return obj({"read": _fn1}, {"cleanup": _fn15}, {"snapshot": _fn17})
    return UNDEFINED
