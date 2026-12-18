"""Python port of agreement-copy-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.agreements.agreement_copies import AgreementCopyError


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


checksum = _fn1


def agreementCopyFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def read(file=UNDEFINED, *_extra):
        if truth(
            (
                _v7
                if truth(
                    _v7 := (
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
                                                                    "^agreementCopies\\/[\\w-]{1,128}\\/\\d+\\/[a-f0-9]{64}\\.pdf$",
                                                                    "",
                                                                ),
                                                                "test",
                                                                False,
                                                            ),
                                                            get(file, "path", False),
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
                                                        get(file, "generation", False),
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
                        else binary(
                            ">",
                            get(file, "size", False),
                            binary("*", binary("*", 20, 1024), 1024),
                        )
                    )
                )
                else unary(
                    "!",
                    call(
                        get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                        ("" if nullish(_v6 := get(file, "sha256", False)) else _v6),
                    ),
                )
            )
        ):
            raise as_exception(
                construct(
                    AgreementCopyError,
                    "not-found",
                    "This agreement copy is unavailable.",
                )
            )
        version = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        _v8 = await resolve(call(get(version, "getMetadata", False)))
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
                    AgreementCopyError,
                    "not-found",
                    "This private copy could not be confirmed.",
                )
            )
        _v12 = await resolve(
            call(
                get(version, "download", False),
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
                else binary("!==", call(checksum, bytes), get(file, "sha256", False))
            )
        ):
            raise as_exception(
                construct(
                    AgreementCopyError,
                    "internal",
                    "This PDF could not be verified. Retry.",
                )
            )
        return call(get(bytes, "toString", False), "base64")
        return UNDEFINED

    def _fn14(upload=UNDEFINED, *_extra):
        return call(
            get(
                call(get(bucket, "file", False), get(upload, "path", False)),
                "delete",
                False,
            ),
            obj({"ignoreNotFound": True}),
        )
        return UNDEFINED

    @async_function
    async def _fn15(upload=UNDEFINED, uploadId=UNDEFINED, *_extra):
        destination = call(
            get(bucket, "file", False),
            (
                "agreementCopies/"
                + string(get(upload, "agreementId", False))
                + "/"
                + string(get(upload, "revision", False))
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
            source = call(get(bucket, "file", False), get(upload, "path", False))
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
                            AgreementCopyError,
                            "invalid-argument",
                            "The PDF has not finished uploading. Retry.",
                        )
                    )
                raise as_exception(error)
            if truth(
                (
                    _v21
                    if truth(
                        _v21 := (
                            _v20
                            if truth(
                                _v20 := binary(
                                    "!==",
                                    get(original, "contentType", False),
                                    "application/pdf",
                                )
                            )
                            else binary(
                                "!==",
                                call(Number, get(original, "size", False)),
                                get(upload, "size", False),
                            )
                        )
                    )
                    else binary(
                        ">",
                        get(upload, "size", False),
                        binary("*", binary("*", 20, 1024), 1024),
                    )
                )
            ):
                raise as_exception(
                    construct(
                        AgreementCopyError,
                        "invalid-argument",
                        "Choose a PDF up to 20 MB.",
                    )
                )
            version = call(
                get(bucket, "file", False),
                get(upload, "path", False),
                obj({"generation": get(original, "generation", False)}),
            )
            _v22 = await resolve(
                call(
                    get(version, "download", False),
                    obj(
                        {"start": 0},
                        {"end": binary("-", get(upload, "size", False), 1)},
                    ),
                )
            )
            bytes = get(_v22, 0)
            if truth(
                (
                    _v25
                    if truth(
                        _v25 := (
                            _v24
                            if truth(
                                _v24 := (
                                    _v23
                                    if truth(
                                        _v23 := binary(
                                            "!==",
                                            get(bytes, "length", False),
                                            get(upload, "size", False),
                                        )
                                    )
                                    else binary(
                                        "!==",
                                        call(
                                            get(
                                                call(
                                                    get(bytes, "subarray", False), 0, 5
                                                ),
                                                "toString",
                                                False,
                                            )
                                        ),
                                        "%PDF-",
                                    )
                                )
                            )
                            else unary(
                                "!",
                                call(
                                    get(
                                        call(
                                            get(bytes, "subarray", False),
                                            call(
                                                get(Math, "max", False),
                                                0,
                                                binary(
                                                    "-",
                                                    get(bytes, "length", False),
                                                    1024,
                                                ),
                                            ),
                                        ),
                                        "includes",
                                        False,
                                    ),
                                    call(get(Buffer, "from", False), "%%EOF"),
                                ),
                            )
                        )
                    )
                    else binary(
                        "!==", call(checksum, bytes), get(upload, "sha256", False)
                    )
                )
            ):
                raise as_exception(
                    construct(
                        AgreementCopyError,
                        "invalid-argument",
                        "The PDF contents do not match the reviewed file.",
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
                                {"contentType": "application/pdf"},
                                {"cacheControl": "private, no-store"},
                                {
                                    "metadata": obj(
                                        {
                                            "sourceGeneration": call(
                                                String,
                                                get(original, "generation", False),
                                            )
                                        },
                                        {"sha256": get(upload, "sha256", False)},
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
            _v26 = await resolve(call(get(destination, "getMetadata", False)))
            _v27 = _v26
            metadata = get(_v27, 0)
            _v26
        file = obj(
            {"path": get(destination, "name", False)},
            {"generation": call(String, get(metadata, "generation", False))},
            {"size": call(Number, get(metadata, "size", False))},
            {"sha256": get(upload, "sha256", False)},
        )
        (await resolve(call(read, file)))
        return file
        return UNDEFINED

    return obj({"read": read}, {"cleanup": _fn14}, {"snapshot": _fn15})
    return UNDEFINED
