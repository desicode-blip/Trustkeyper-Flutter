"""Python port of agreement-import-files.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.agreements.agreement_imports import AgreementImportError
from backend.infrastructure.files.camera_orientation import (
    cameraOrientation,
    cameraPageLayout,
)


def pdf_module():
    from backend.infrastructure.files import pdf

    return {
        name: getattr(pdf, name)
        for name in [
            "PDFDocument",
            "pushGraphicsState",
            "popGraphicsState",
            "concatTransformationMatrix",
        ]
    }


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
maximum = binary("*", binary("*", 20, 1024), 1024)


@async_function
async def validateImportedPages(bytes=UNDEFINED, contentType=UNDEFINED, *_extra):
    try:
        _v2 = await resolve(Promise.resolve(pdf_module()))
        PDFDocument = get(_v2, "PDFDocument")
        pushGraphicsState = get(_v2, "pushGraphicsState")
        concatTransformationMatrix = get(_v2, "concatTransformationMatrix")
        popGraphicsState = get(_v2, "popGraphicsState")
        if truth(binary("===", contentType, "application/pdf")):
            if truth(
                (
                    _v3
                    if truth(
                        _v3 := binary(
                            "!==",
                            call(
                                get(
                                    call(get(bytes, "subarray", False), 0, 5),
                                    "toString",
                                    False,
                                )
                            ),
                            "%PDF-",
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
                                        binary("-", get(bytes, "length", False), 1024),
                                    ),
                                ),
                                "includes",
                                False,
                            ),
                            call(get(Buffer, "from", False), "%%EOF"),
                        ),
                    )
                )
            ):
                raise as_exception(construct(Error))
            document = await resolve(call(get(PDFDocument, "load", False), bytes))
            if truth(
                (
                    _v5
                    if truth(
                        _v5 := (
                            _v4
                            if truth(_v4 := get(document, "isEncrypted", False))
                            else binary(
                                "<", call(get(document, "getPageCount", False)), 1
                            )
                        )
                    )
                    else binary(">", call(get(document, "getPageCount", False)), 40)
                )
            ):
                raise as_exception(construct(Error))
            return obj(
                {"pageCount": call(get(document, "getPageCount", False))},
                {"bytes": bytes},
            )
        document = await resolve(call(get(PDFDocument, "create", False)))
        imageBytes = call(get(Uint8Array, "from", False), bytes)
        image = (
            (await resolve(call(get(document, "embedPng", False), imageBytes)))
            if truth(binary("===", contentType, "image/png"))
            else (await resolve(call(get(document, "embedJpg", False), imageBytes)))
        )
        if truth(
            (
                _v7
                if truth(
                    _v7 := (
                        _v6
                        if truth(_v6 := binary("<", get(image, "width", False), 300))
                        else binary("<", get(image, "height", False), 300)
                    )
                )
                else binary(
                    ">",
                    binary(
                        "*", get(image, "width", False), get(image, "height", False)
                    ),
                    50000000,
                )
            )
        ):
            raise as_exception(construct(Error))
        layout = call(
            cameraPageLayout,
            (
                call(cameraOrientation, bytes)
                if truth(binary("===", contentType, "image/jpeg"))
                else 1
            ),
            get(image, "width", False),
            get(image, "height", False),
        )
        page = call(
            get(document, "addPage", False),
            array([get(layout, "width", False), get(layout, "height", False)]),
        )
        call(
            get(page, "pushOperators", False),
            call(pushGraphicsState),
            call(concatTransformationMatrix, *iterable(get(layout, "matrix", False))),
        )
        call(
            get(page, "drawImage", False),
            image,
            obj(
                {"x": 0},
                {"y": 0},
                {"width": get(image, "width", False)},
                {"height": get(image, "height", False)},
            ),
        )
        call(get(page, "pushOperators", False), call(popGraphicsState))
        return obj(
            {"pageCount": 1},
            {
                "bytes": call(
                    get(Buffer, "from", False),
                    (await resolve(call(get(document, "save", False)))),
                )
            },
        )
    except Exception as _error8:
        raise as_exception(
            construct(
                AgreementImportError,
                "invalid-argument",
                "A page cannot be opened. Use an unlocked PDF (1–40 pages) or clear JPG/PNG photos.",
            )
        )
    return UNDEFINED


def agreementImportFiles(bucket=UNDEFINED, *_extra):
    @async_function
    async def read(file=UNDEFINED, *_extra):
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
                                    _v12 := (
                                        _v11
                                        if truth(
                                            _v11 := unary(
                                                "!",
                                                call(
                                                    get(
                                                        Regex(
                                                            "^agreementImportFiles\\/[a-f0-9]{64}\\/(source|signed)\\/[a-f0-9]{64}\\.pdf$",
                                                            "",
                                                        ),
                                                        "test",
                                                        False,
                                                    ),
                                                    (
                                                        ""
                                                        if nullish(
                                                            _v9 := get(
                                                                file, "path", False
                                                            )
                                                        )
                                                        else _v9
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
                                                        _v10 := get(
                                                            file, "generation", False
                                                        )
                                                    )
                                                    else _v10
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
                        else binary("<=", get(file, "size", False), 0)
                    )
                )
                else binary(">", get(file, "size", False), maximum)
            )
        ):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "not-found",
                    "This private PDF is unavailable.",
                )
            )
        version = call(
            get(bucket, "file", False),
            get(file, "path", False),
            obj({"generation": get(file, "generation", False)}),
        )
        _v15 = await resolve(call(get(version, "getMetadata", False)))
        metadata = get(_v15, 0)
        if truth(
            binary(
                "!==",
                call(String, get(metadata, "generation", False)),
                get(file, "generation", False),
            )
        ):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "not-found",
                    "The private PDF version cannot be confirmed.",
                )
            )
        if truth(
            binary(
                "!==",
                call(Number, get(metadata, "size", False)),
                get(file, "size", False),
            )
        ):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "not-found",
                    "The private PDF size cannot be confirmed.",
                )
            )
        if truth(binary("!==", get(metadata, "contentType", False), "application/pdf")):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "not-found",
                    "The private PDF file type cannot be confirmed.",
                )
            )
        if truth(
            chain_end(
                get(
                    get(metadata, "metadata", False),
                    "firebaseStorageDownloadTokens",
                    True,
                )
            )
        ):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "not-found",
                    "The private PDF access settings cannot be confirmed.",
                )
            )
        _v16 = await resolve(
            call(
                get(version, "download", False),
                obj({"start": 0}, {"end": binary("-", get(file, "size", False), 1)}),
            )
        )
        bytes = get(_v16, 0)
        if truth(
            (
                _v17
                if truth(
                    _v17 := binary(
                        "!==", get(bytes, "length", False), get(file, "size", False)
                    )
                )
                else binary("!==", call(hash, bytes), get(file, "sha256", False))
            )
        ):
            raise as_exception(
                construct(
                    AgreementImportError,
                    "internal",
                    "PDF integrity check failed. Retry.",
                )
            )
        return call(get(bytes, "toString", False), "base64")
        return UNDEFINED

    def _fn18(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        def _fn19(_=UNDEFINED, index=UNDEFINED, *_extra):
            return call(
                get(
                    call(
                        get(bucket, "file", False),
                        (
                            "agreementImportUploads/"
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
            call(get(get(grant, "specs", False), "map", False), _fn19),
        )
        return UNDEFINED

    @async_function
    async def _fn20(grant=UNDEFINED, uploadId=UNDEFINED, *_extra):
        destination = call(
            get(bucket, "file", False),
            (
                "agreementImportFiles/"
                + string(get(grant, "requestId", False))
                + "/"
                + string(get(grant, "kind", False))
                + "/"
                + string(uploadId)
                + ".pdf"
            ),
        )
        metadata = UNDEFINED
        try:
            _v21 = await resolve(call(get(destination, "getMetadata", False)))
            _v22 = _v21
            metadata = get(_v22, 0)
            _v21
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), 404)):
                raise as_exception(error)
        if truth(unary("!", metadata)):
            _v23 = await resolve(Promise.resolve(pdf_module()))
            PDFDocument = get(_v23, "PDFDocument")
            output = await resolve(call(get(PDFDocument, "create", False)))
            single = UNDEFINED
            for _item24 in iterable(
                call(get(get(grant, "specs", False), "entries", False))
            ):
                _v25 = _item24
                index = get(_v25, 0)
                spec = get(_v25, 1)
                source = call(
                    get(bucket, "file", False),
                    (
                        "agreementImportUploads/"
                        + string(get(grant, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/"
                        + string(index)
                        + ""
                    ),
                )
                sourceMetadata = UNDEFINED
                try:
                    _v26 = await resolve(call(get(source, "getMetadata", False)))
                    _v27 = _v26
                    sourceMetadata = get(_v27, 0)
                    _v26
                except Exception as error:
                    if truth(binary("===", get(error, "code", False), 404)):
                        raise as_exception(
                            construct(
                                AgreementImportError,
                                "invalid-argument",
                                "A page has not uploaded. Retry the same send.",
                            )
                        )
                    raise as_exception(error)
                if truth(
                    (
                        _v28
                        if truth(
                            _v28 := binary(
                                "!==",
                                call(Number, get(sourceMetadata, "size", False)),
                                get(spec, "size", False),
                            )
                        )
                        else binary(
                            "!==",
                            get(sourceMetadata, "contentType", False),
                            get(spec, "contentType", False),
                        )
                    )
                ):
                    raise as_exception(
                        construct(
                            AgreementImportError,
                            "invalid-argument",
                            "An uploaded page does not match your selection.",
                        )
                    )
                _v29 = await resolve(
                    call(
                        get(
                            call(
                                get(bucket, "file", False),
                                get(source, "name", False),
                                obj(
                                    {
                                        "generation": get(
                                            sourceMetadata, "generation", False
                                        )
                                    }
                                ),
                            ),
                            "download",
                            False,
                        ),
                        obj(
                            {"start": 0},
                            {"end": binary("-", get(spec, "size", False), 1)},
                        ),
                    )
                )
                bytes = get(_v29, 0)
                if truth(
                    (
                        _v30
                        if truth(
                            _v30 := binary(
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
                            AgreementImportError,
                            "invalid-argument",
                            "The uploaded pages changed. Retry the original files.",
                        )
                    )
                validated = await resolve(
                    call(validateImportedPages, bytes, get(spec, "contentType", False))
                )
                if truth(
                    binary("===", get(spec, "contentType", False), "application/pdf")
                ):
                    (single := validated)
                else:
                    document = await resolve(
                        call(
                            get(PDFDocument, "load", False),
                            get(validated, "bytes", False),
                        )
                    )
                    for _item31 in iterable(
                        (
                            await resolve(
                                call(
                                    get(output, "copyPages", False),
                                    document,
                                    array([0]),
                                )
                            )
                        )
                    ):
                        page = _item31
                        call(get(output, "addPage", False), page)
            result = (
                obj(
                    {"pageCount": call(get(output, "getPageCount", False))},
                    {
                        "bytes": call(
                            get(Buffer, "from", False),
                            (await resolve(call(get(output, "save", False)))),
                        )
                    },
                )
                if nullish(_v32 := single)
                else _v32
            )
            if truth(
                binary(">", get(get(result, "bytes", False), "length", False), maximum)
            ):
                raise as_exception(
                    construct(
                        AgreementImportError,
                        "invalid-argument",
                        "Combined pages exceed 20 MB. Use smaller clear photos.",
                    )
                )

            def _fn33(error=UNDEFINED, *_extra):
                if truth(binary("!==", get(error, "code", False), 412)):
                    raise as_exception(error)
                return UNDEFINED

            (
                await resolve(
                    call(
                        get(
                            call(
                                get(destination, "save", False),
                                get(result, "bytes", False),
                                obj(
                                    {"resumable": False},
                                    {"preconditionOpts": obj({"ifGenerationMatch": 0})},
                                    {"contentType": "application/pdf"},
                                    {
                                        "metadata": obj(
                                            {"cacheControl": "private, no-store"},
                                            {
                                                "metadata": obj(
                                                    {
                                                        "sha256": call(
                                                            hash,
                                                            get(result, "bytes", False),
                                                        )
                                                    },
                                                    {
                                                        "pageCount": call(
                                                            String,
                                                            get(
                                                                result,
                                                                "pageCount",
                                                                False,
                                                            ),
                                                        )
                                                    },
                                                    {
                                                        "firebaseStorageDownloadTokens": ""
                                                    },
                                                )
                                            },
                                        )
                                    },
                                ),
                            ),
                            "catch",
                            False,
                        ),
                        _fn33,
                    )
                )
            )
            _v34 = await resolve(call(get(destination, "getMetadata", False)))
            _v35 = _v34
            metadata = get(_v35, 0)
            _v34
        if truth(
            chain_end(
                get(
                    get(metadata, "metadata", False),
                    "firebaseStorageDownloadTokens",
                    True,
                )
            )
        ):
            _v36 = await resolve(
                call(
                    get(destination, "setMetadata", False),
                    obj({"metadata": obj({"firebaseStorageDownloadTokens": None})}),
                    obj(
                        {
                            "preconditionOpts": obj(
                                {
                                    "ifMetagenerationMatch": get(
                                        metadata, "metageneration", False
                                    )
                                }
                            )
                        }
                    ),
                )
            )
            _v37 = _v36
            metadata = get(_v37, 0)
            _v36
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
                _v41
                if truth(
                    _v41 := (
                        _v40
                        if truth(
                            _v40 := (
                                _v39
                                if truth(
                                    _v39 := unary(
                                        "!",
                                        call(
                                            get(
                                                Regex("^[a-f0-9]{64}$", ""),
                                                "test",
                                                False,
                                            ),
                                            (
                                                ""
                                                if nullish(
                                                    _v38 := get(file, "sha256", False)
                                                )
                                                else _v38
                                            ),
                                        ),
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
                    AgreementImportError,
                    "internal",
                    "The saved pages could not be confirmed.",
                )
            )
        (await resolve(call(read, file)))
        return file
        return UNDEFINED

    return obj({"read": read}, {"cleanup": _fn18}, {"snapshot": _fn20})
    return UNDEFINED
