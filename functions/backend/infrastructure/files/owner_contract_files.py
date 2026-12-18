"""Python port of owner-contract-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.properties.owner_properties import OwnerPropertyError
from backend.infrastructure.files.agreement_import_files import validateImportedPages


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


def ownerContractFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def read(file=UNDEFINED, *_extra):
        if truth(
            (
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
                                                            "^ownerContractFiles\\/[a-f0-9]{64}\\/(source|signed)\\/[a-f0-9]{64}\\.pdf$",
                                                            "",
                                                        ),
                                                        "test",
                                                        False,
                                                    ),
                                                    (
                                                        ""
                                                        if nullish(
                                                            _v2 := get(
                                                                file, "path", False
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
                                                get(Regex("^\\d+$", ""), "test", False),
                                                (
                                                    ""
                                                    if nullish(
                                                        _v3 := get(
                                                            file, "generation", False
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
                                        get(Number, "isSafeInteger", False),
                                        get(file, "size", False),
                                    ),
                                )
                            )
                        )
                        else binary("<", get(file, "size", False), 1)
                    )
                )
                else binary(">", get(file, "size", False), 20971520)
            )
        ):
            raise as_exception(
                construct(
                    OwnerPropertyError,
                    "not-found",
                    "This private contract is unavailable.",
                )
            )
        object = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        _v8 = await resolve(call(get(object, "getMetadata", False)))
        metadata = get(_v8, 0)
        if truth(
            (
                _v11
                if truth(
                    _v11 := (
                        _v10
                        if truth(
                            _v10 := (
                                _v9
                                if truth(
                                    _v9 := binary(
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
                            "application/pdf",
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
                    "The private contract cannot be confirmed.",
                )
            )
        _v12 = await resolve(
            call(
                get(object, "download", False),
                obj({"start": 0}, {"end": binary("-", get(file, "size", False), 1)}),
            )
        )
        bytes = get(_v12, 0)
        if truth(
            (
                _v13
                if truth(
                    _v13 := binary(
                        "!==", get(bytes, "length", False), get(file, "size", False)
                    )
                )
                else binary("!==", call(hash, bytes), get(file, "sha256", False))
            )
        ):
            raise as_exception(
                construct(
                    OwnerPropertyError, "internal", "Contract integrity check failed."
                )
            )
        return call(get(bytes, "toString", False), "base64")
        return UNDEFINED

    def _fn14(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        return call(
            get(
                call(
                    get(bucket, "file", False),
                    (
                        "ownerContractUploads/"
                        + string(get(grant, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/contract.pdf"
                    ),
                ),
                "delete",
                False,
            ),
            obj({"ignoreNotFound": True}),
        )
        return UNDEFINED

    @async_function
    async def _fn15(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        destination = call(
            get(bucket, "file", False),
            (
                "ownerContractFiles/"
                + string(get(grant, "propertyId", False))
                + "/"
                + string(get(grant, "kind", False))
                + "/"
                + string(uploadId)
                + ".pdf"
            ),
        )
        metadata = UNDEFINED
        try:
            _v16 = await resolve(call(get(destination, "getMetadata", False)))
            _v17 = _v16
            metadata = get(_v17, 0)
            _v16
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), 404)):
                raise as_exception(error)
        if truth(unary("!", metadata)):
            source = call(
                get(bucket, "file", False),
                (
                    "ownerContractUploads/"
                    + string(get(grant, "uid", False))
                    + "/"
                    + string(uploadId)
                    + "/contract.pdf"
                ),
            )
            original = UNDEFINED
            try:
                _v18 = await resolve(call(get(source, "getMetadata", False)))
                _v19 = _v18
                original = get(_v19, 0)
                _v18
            except Exception as error:
                if truth(binary("===", get(error, "code", False), 404)):
                    raise as_exception(
                        construct(
                            OwnerPropertyError,
                            "invalid-argument",
                            "The PDF has not uploaded. Retry.",
                        )
                    )
                raise as_exception(error)
            if truth(
                (
                    _v20
                    if truth(
                        _v20 := binary(
                            "!==",
                            call(Number, get(original, "size", False)),
                            get(get(grant, "spec", False), "size", False),
                        )
                    )
                    else binary(
                        "!==", get(original, "contentType", False), "application/pdf"
                    )
                )
            ):
                raise as_exception(
                    construct(
                        OwnerPropertyError,
                        "invalid-argument",
                        "The PDF changed during upload.",
                    )
                )
            version = call(
                get(bucket, "file", False),
                get(source, "name", False),
                obj({"generation": get(original, "generation", False)}),
            )
            _v21 = await resolve(
                call(
                    get(version, "download", False),
                    obj(
                        {"start": 0},
                        {
                            "end": binary(
                                "-", get(get(grant, "spec", False), "size", False), 1
                            )
                        },
                    ),
                )
            )
            bytes = get(_v21, 0)
            if truth(
                (
                    _v22
                    if truth(
                        _v22 := binary(
                            "!==",
                            get(bytes, "length", False),
                            get(get(grant, "spec", False), "size", False),
                        )
                    )
                    else binary(
                        "!==",
                        call(hash, bytes),
                        get(get(grant, "spec", False), "sha256", False),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        OwnerPropertyError,
                        "invalid-argument",
                        "The PDF integrity check failed.",
                    )
                )
            validated = UNDEFINED
            try:
                (
                    validated := (
                        await resolve(
                            call(validateImportedPages, bytes, "application/pdf")
                        )
                    )
                )
            except Exception as _error23:
                raise as_exception(
                    construct(
                        OwnerPropertyError,
                        "invalid-argument",
                        "Use an unlocked PDF with 1–40 readable pages.",
                    )
                )

            def _fn24(error=UNDEFINED, *_extra):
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
                                    {"preconditionOpts": obj({"ifGenerationMatch": 0})},
                                    {"contentType": "application/pdf"},
                                    {"cacheControl": "private, no-store"},
                                    {
                                        "metadata": obj(
                                            {
                                                "sha256": get(
                                                    get(grant, "spec", False),
                                                    "sha256",
                                                    False,
                                                )
                                            },
                                            {
                                                "pageCount": call(
                                                    String,
                                                    get(validated, "pageCount", False),
                                                )
                                            },
                                            {"firebaseStorageDownloadTokens": None},
                                        )
                                    },
                                ),
                            ),
                            "catch",
                            False,
                        ),
                        _fn24,
                    )
                )
            )
            _v25 = await resolve(call(get(destination, "getMetadata", False)))
            _v26 = _v25
            metadata = get(_v26, 0)
            _v25
        file = obj(
            {"path": get(destination, "name", False)},
            {"generation": call(String, get(metadata, "generation", False))},
            {"size": call(Number, get(metadata, "size", False))},
            {
                "sha256": chain_end(
                    get(get(metadata, "metadata", False), "sha256", True)
                )
            },
            {
                "pageCount": call(
                    Number,
                    chain_end(get(get(metadata, "metadata", False), "pageCount", True)),
                )
            },
        )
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
                                                get(file, "sha256", False),
                                                get(
                                                    get(grant, "spec", False),
                                                    "sha256",
                                                    False,
                                                ),
                                            )
                                        )
                                        else binary(
                                            "!==",
                                            get(file, "size", False),
                                            get(
                                                get(grant, "spec", False), "size", False
                                            ),
                                        )
                                    )
                                )
                                else unary(
                                    "!",
                                    call(
                                        get(Number, "isSafeInteger", False),
                                        get(file, "pageCount", False),
                                    ),
                                )
                            )
                        )
                        else binary("<", get(file, "pageCount", False), 1)
                    )
                )
                else binary(">", get(file, "pageCount", False), 40)
            )
        ):
            raise as_exception(
                construct(
                    OwnerPropertyError,
                    "internal",
                    "The saved contract does not match the reviewed PDF.",
                )
            )
        (await resolve(call(read, file)))
        return file
        return UNDEFINED

    return obj({"read": read}, {"cleanup": _fn14}, {"snapshot": _fn15})
    return UNDEFINED
