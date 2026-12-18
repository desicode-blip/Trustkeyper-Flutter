"""Python port of owner-property-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.infrastructure.files.agreement_import_files import validateImportedPages
from backend.domain.properties.owner_properties import OwnerPropertyError


def _fn1(bytes=UNDEFINED, *_extra):
    return call(
        get(
            call(get(call(createHash, "sha256"), "update", False), bytes),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


hash = _fn1


def ownerPropertyFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def read(file=UNDEFINED, *_extra):
        if truth(
            (
                _v8
                if truth(
                    _v8 := (
                        _v7
                        if truth(
                            _v7 := (
                                _v6
                                if truth(
                                    _v6 := (
                                        _v5
                                        if truth(
                                            _v5 := (
                                                _v4
                                                if truth(
                                                    _v4 := unary(
                                                        "!",
                                                        call(
                                                            get(
                                                                Regex(
                                                                    "^ownerPropertyPhotos\\/[a-f0-9]{64}\\/[a-f0-9]{64}\\/[0-4]$",
                                                                    "",
                                                                ),
                                                                "test",
                                                                False,
                                                            ),
                                                            (
                                                                ""
                                                                if nullish(
                                                                    _v2 := get(
                                                                        file,
                                                                        "path",
                                                                        False,
                                                                    )
                                                                )
                                                                else _v2
                                                            ),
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
                                                        (
                                                            ""
                                                            if nullish(
                                                                _v3 := get(
                                                                    file,
                                                                    "generation",
                                                                    False,
                                                                )
                                                            )
                                                            else _v3
                                                        ),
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
                                                get(file, "contentType", False),
                                            ),
                                        )
                                    )
                                )
                                else unary(
                                    "!",
                                    call(
                                        get(Number, "isSafeInteger", False),
                                        get(file, "size", False),
                                    ),
                                )
                            )
                        )
                        else binary("<=", get(file, "size", False), 0)
                    )
                )
                else binary(">", get(file, "size", False), 10485760)
            )
        ):
            raise as_exception(
                construct(
                    OwnerPropertyError,
                    "not-found",
                    "This private photo is unavailable.",
                )
            )
        version = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        _v9 = await resolve(call(get(version, "getMetadata", False)))
        metadata = get(_v9, 0)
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
                                    _v10 := binary(
                                        "!==",
                                        call(
                                            String, get(metadata, "generation", False)
                                        ),
                                        get(file, "generation", False),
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
                            get(metadata, "contentType", False),
                            get(file, "contentType", False),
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
                    OwnerPropertyError,
                    "not-found",
                    "This private photo cannot be confirmed.",
                )
            )
        _v13 = await resolve(
            call(
                get(version, "download", False),
                obj({"start": 0}, {"end": binary("-", get(file, "size", False), 1)}),
            )
        )
        bytes = get(_v13, 0)
        if truth(
            (
                _v14
                if truth(
                    _v14 := binary(
                        "!==", get(bytes, "length", False), get(file, "size", False)
                    )
                )
                else binary("!==", call(hash, bytes), get(file, "sha256", False))
            )
        ):
            raise as_exception(
                construct(
                    OwnerPropertyError, "internal", "Photo integrity check failed."
                )
            )
        return call(get(bytes, "toString", False), "base64")
        return UNDEFINED

    def _fn15(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        def _fn16(_=UNDEFINED, index=UNDEFINED, *_extra):
            return call(
                get(
                    call(
                        get(bucket, "file", False),
                        (
                            "ownerPropertyUploads/"
                            + string(get(grant, "uid", False))
                            + "/"
                            + string(uploadId)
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

        return call(
            get(Promise, "all", False),
            call(get(get(grant, "specs", False), "map", False), _fn16),
        )
        return UNDEFINED

    @async_function
    async def _fn17(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        result = array([])
        for _item18 in iterable(
            call(get(get(grant, "specs", False), "entries", False))
        ):
            _v19 = _item18
            index = get(_v19, 0)
            spec = get(_v19, 1)
            destination = call(
                get(bucket, "file", False),
                (
                    "ownerPropertyPhotos/"
                    + string(get(grant, "propertyId", False))
                    + "/"
                    + string(uploadId)
                    + "/"
                    + string(index)
                    + ""
                ),
            )
            metadata = UNDEFINED
            try:
                _v20 = await resolve(call(get(destination, "getMetadata", False)))
                _v21 = _v20
                metadata = get(_v21, 0)
                _v20
            except Exception as error:
                if truth(binary("!==", get(error, "code", False), 404)):
                    raise as_exception(error)
            if truth(unary("!", metadata)):
                source = call(
                    get(bucket, "file", False),
                    (
                        "ownerPropertyUploads/"
                        + string(get(grant, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/"
                        + string(index)
                        + ""
                    ),
                )
                original = UNDEFINED
                try:
                    _v22 = await resolve(call(get(source, "getMetadata", False)))
                    _v23 = _v22
                    original = get(_v23, 0)
                    _v22
                except Exception as error:
                    if truth(binary("===", get(error, "code", False), 404)):
                        raise as_exception(
                            construct(
                                OwnerPropertyError,
                                "invalid-argument",
                                "A photo has not uploaded. Retry.",
                            )
                        )
                    raise as_exception(error)
                if truth(
                    (
                        _v24
                        if truth(
                            _v24 := binary(
                                "!==",
                                call(Number, get(original, "size", False)),
                                get(spec, "size", False),
                            )
                        )
                        else binary(
                            "!==",
                            get(original, "contentType", False),
                            get(spec, "contentType", False),
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            OwnerPropertyError,
                            "invalid-argument",
                            "An uploaded photo changed. Retry the original photos.",
                        )
                    )
                version = call(
                    get(bucket, "file", False),
                    get(source, "name", False),
                    obj({"generation": get(original, "generation", False)}),
                )
                _v25 = await resolve(
                    call(
                        get(version, "download", False),
                        obj(
                            {"start": 0},
                            {"end": binary("-", get(spec, "size", False), 1)},
                        ),
                    )
                )
                bytes = get(_v25, 0)
                if truth(
                    (
                        _v26
                        if truth(
                            _v26 := binary(
                                "!==",
                                get(bytes, "length", False),
                                get(spec, "size", False),
                            )
                        )
                        else binary(
                            "!==", call(hash, bytes), get(spec, "sha256", False)
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            OwnerPropertyError,
                            "invalid-argument",
                            "Photo integrity check failed.",
                        )
                    )
                try:
                    (
                        await resolve(
                            call(
                                validateImportedPages,
                                bytes,
                                get(spec, "contentType", False),
                            )
                        )
                    )
                except Exception as _error27:
                    raise as_exception(
                        construct(
                            OwnerPropertyError,
                            "invalid-argument",
                            "A photo cannot be opened or is too small. Take a clear photo again.",
                        )
                    )

                def _fn28(error=UNDEFINED, *_extra):
                    if truth(binary("!==", get(error, "code", False), 412)):
                        raise as_exception(error)
                    return UNDEFINED

                (
                    await resolve(
                        call(
                            get(
                                call(
                                    get(version, "copy", False),
                                    destination,
                                    obj(
                                        {
                                            "preconditionOpts": obj(
                                                {"ifGenerationMatch": 0}
                                            )
                                        },
                                        {
                                            "contentType": get(
                                                spec, "contentType", False
                                            )
                                        },
                                        {"cacheControl": "private, no-store"},
                                        {
                                            "metadata": obj(
                                                {"sha256": get(spec, "sha256", False)},
                                                {"firebaseStorageDownloadTokens": None},
                                            )
                                        },
                                    ),
                                ),
                                "catch",
                                False,
                            ),
                            _fn28,
                        )
                    )
                )
                _v29 = await resolve(call(get(destination, "getMetadata", False)))
                _v30 = _v29
                metadata = get(_v30, 0)
                _v29
            file = obj(
                {"path": get(destination, "name", False)},
                {"generation": call(String, get(metadata, "generation", False))},
                {"contentType": get(spec, "contentType", False)},
                {"size": get(spec, "size", False)},
                {"sha256": get(spec, "sha256", False)},
            )
            (await resolve(call(read, file)))
            call(get(result, "push", False), file)
        return result
        return UNDEFINED

    return obj({"read": read}, {"cleanup": _fn15}, {"snapshot": _fn17})
    return UNDEFINED
