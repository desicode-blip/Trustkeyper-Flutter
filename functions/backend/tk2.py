"""Python port of tk2.js; callable/data contracts preserved."""

from backend.compat import *


@async_function
async def readMetadata(file=UNDEFINED, *_extra):
    try:
        _v1 = await resolve(call(get(file, "getMetadata", False)))
        metadata = get(_v1, 0)
        return metadata
    except Exception as error:
        if truth(binary("!==", get(error, "code", False), 404)):
            raise as_exception(error)
        return None
    return UNDEFINED


def confirmPrivateFile(metadata=UNDEFINED, uid=UNDEFINED, *_extra):
    if truth(
        (
            _v2
            if truth(
                _v2 := binary(
                    "!==",
                    chain_end(get(get(metadata, "metadata", True), "sourceUid", True)),
                    uid,
                )
            )
            else get(
                get(metadata, "metadata", False), "firebaseStorageDownloadTokens", False
            )
        )
    ):
        raise as_exception(
            construct(
                Tk2Error,
                "failed-precondition",
                "The private file could not be confirmed.",
            )
        )
    return UNDEFINED


class Tk2Error(DomainError):
    pass


CODE_WINDOW_MS = binary("*", binary("*", binary("*", 24, 60), 60), 1000)
MAX_FAILED_CODES = 5
CODE_LOCK_MS = binary("*", binary("*", 15, 60), 1000)


def tk2CheckCode(_arg3=UNDEFINED, *_extra):
    _v4 = _arg3
    visit = get(_v4, "visit")
    secret = get(_v4, "secret")
    code = get(_v4, "code")
    nowMs = get(_v4, "nowMs")
    if truth(
        (
            _v8
            if truth(
                _v8 := (
                    _v6
                    if truth(
                        _v6 := (
                            _v5
                            if truth(_v5 := unary("!", visit))
                            else binary("!==", get(visit, "status", False), "booked")
                        )
                    )
                    else unary("!", secret)
                )
            )
            else binary(
                "!==",
                call(
                    get(
                        call(String, ("" if nullish(_v7 := code) else _v7)),
                        "trim",
                        False,
                    )
                ),
                get(secret, "code", False),
            )
        )
    ):
        return "wrong"
    if truth(
        binary(
            ">",
            call(get(Math, "abs", False), binary("-", nowMs, get(visit, "at", False))),
            CODE_WINDOW_MS,
        )
    ):
        return "window"
    return None
    return UNDEFINED


def createTk2Service(_arg9=UNDEFINED, *_extra):
    _v10 = _arg9
    store = get(_v10, "store")
    _v11 = get(_v10, "now")

    def _fn12(*_extra):
        return call(get(Date, "now", False))
        return UNDEFINED

    if _v11 is UNDEFINED:
        _v11 = _fn12
    now = _v11

    @async_function
    async def confirmVisit(auth=UNDEFINED, data=UNDEFINED, *_extra):
        uid = chain_end(get(auth, "uid", True))
        visitId = chain_end(get(data, "visitId", True))
        if truth(unary("!", uid)):
            raise as_exception(construct(Tk2Error, "unauthenticated", "Log in again."))
        if truth(
            (
                _v13
                if truth(_v13 := binary("!==", unary("typeof", visitId), "string"))
                else unary(
                    "!",
                    call(
                        get(Regex("^[A-Za-z0-9_-]{1,64}$", ""), "test", False), visitId
                    ),
                )
            )
        ):
            raise as_exception(
                construct(Tk2Error, "invalid-argument", "Unknown visit.")
            )
        code = (
            call(get(get(data, "code", False), "trim", False))
            if truth(
                binary(
                    "===", unary("typeof", chain_end(get(data, "code", True))), "string"
                )
            )
            else ""
        )
        if truth(unary("!", call(get(Regex("^[0-9]{4}$", ""), "test", False), code))):
            raise as_exception(
                construct(
                    Tk2Error, "invalid-argument", "Enter the four-digit visit code."
                )
            )

        @async_function
        async def _fn14(tx=UNDEFINED, *_extra):
            visitPath = "tk2Visits/" + string(visitId) + ""
            visit = await resolve(call(get(tx, "get", False), visitPath))
            if truth(
                (
                    _v15
                    if truth(_v15 := unary("!", visit))
                    else binary("!==", get(visit, "brokerUid", False), uid)
                )
            ):
                raise as_exception(
                    construct(Tk2Error, "permission-denied", "This is not your visit.")
                )
            nowMs = call(now)
            if truth(binary("===", get(visit, "status", False), "done")):
                return obj({"result": "done"})
            if truth(binary("!==", get(visit, "status", False), "booked")):
                return obj({"result": "wrong"})
            if truth(
                (
                    _v17
                    if truth(
                        _v17 := (
                            _v16
                            if truth(
                                _v16 := binary(
                                    "!==",
                                    unary("typeof", get(visit, "at", False)),
                                    "number",
                                )
                            )
                            else unary(
                                "!",
                                call(
                                    get(Number, "isFinite", False),
                                    get(visit, "at", False),
                                ),
                            )
                        )
                    )
                    else binary(
                        ">",
                        call(
                            get(Math, "abs", False),
                            binary("-", nowMs, get(visit, "at", False)),
                        ),
                        CODE_WINDOW_MS,
                    )
                )
            ):
                return obj({"result": "window"})
            if truth(
                binary(
                    ">",
                    (
                        0
                        if nullish(_v18 := get(visit, "codeLockUntil", False))
                        else _v18
                    ),
                    nowMs,
                )
            ):
                return obj({"result": "locked"})
            secret = await resolve(
                call(get(tx, "get", False), ("" + string(visitPath) + "/secret/code"))
            )
            result = call(
                tk2CheckCode,
                obj(
                    {"visit": visit},
                    {"secret": secret},
                    {"code": code},
                    {"nowMs": nowMs},
                ),
            )
            if truth(binary("===", result, None)):
                call(
                    get(tx, "update", False),
                    visitPath,
                    obj(
                        {"status": "done"},
                        {"doneAt": nowMs},
                        {"failedCodes": 0},
                        {"codeLockUntil": 0},
                    ),
                )
            else:
                if truth(binary("===", result, "wrong")):
                    failedCodes = (
                        1
                        if truth(get(visit, "codeLockUntil", False))
                        else binary(
                            "+",
                            (
                                0
                                if nullish(_v19 := get(visit, "failedCodes", False))
                                else _v19
                            ),
                            1,
                        )
                    )
                    codeLockUntil = (
                        binary("+", nowMs, CODE_LOCK_MS)
                        if truth(binary(">=", failedCodes, MAX_FAILED_CODES))
                        else 0
                    )
                    call(
                        get(tx, "update", False),
                        visitPath,
                        obj(
                            {"failedCodes": failedCodes},
                            {"codeLockUntil": codeLockUntil},
                        ),
                    )
                    if truth(codeLockUntil):
                        return obj({"result": "locked"})
            return obj({"result": ("done" if nullish(_v20 := result) else _v20)})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn14)
        return UNDEFINED

    return obj({"confirmVisit": confirmVisit})
    return UNDEFINED


def createTk2FileFinalizer(_arg21=UNDEFINED, *_extra):
    _v22 = _arg21
    getRecord = get(_v22, "getRecord")
    bucket = get(_v22, "bucket")

    @async_function
    async def _fn23(auth=UNDEFINED, path=UNDEFINED, *_extra):
        uid = chain_end(get(auth, "uid", True))
        if truth(unary("!", uid)):
            raise as_exception(construct(Tk2Error, "unauthenticated", "Log in again."))
        js_match = (
            call(
                get(
                    Regex(
                        "^tk2\\/(visits|deals)\\/([A-Za-z0-9_-]{1,128})\\/([A-Za-z0-9_-]{1,64}\\.[A-Za-z0-9]{1,16})$",
                        "",
                    ),
                    "exec",
                    False,
                ),
                path,
            )
            if truth(_v24 := binary("===", unary("typeof", path), "string"))
            else _v24
        )
        if truth(unary("!", js_match)):
            raise as_exception(construct(Tk2Error, "invalid-argument", "Unknown file."))
        _v25 = js_match
        kind = get(_v25, 1)
        id = get(_v25, 2)
        visit = binary("===", kind, "visits")
        record = await resolve(
            call(
                getRecord,
                (
                    ("tk2Visits/" + string(id) + "")
                    if truth(visit)
                    else ("tk2Deals/" + string(id) + "")
                ),
            )
        )
        if truth(
            (
                _v26
                if truth(_v26 := unary("!", record))
                else unary(
                    "!",
                    (
                        binary("===", get(record, "brokerUid", False), uid)
                        if truth(visit)
                        else call(
                            get(
                                array(
                                    [
                                        get(record, "brokerUid", False),
                                        get(record, "tenantUid", False),
                                        get(record, "verifiedOwnerUid", False),
                                    ]
                                ),
                                "includes",
                                False,
                            ),
                            uid,
                        )
                    ),
                )
            )
        ):
            raise as_exception(
                construct(Tk2Error, "permission-denied", "You cannot add a file here.")
            )
        source = call(
            get(bucket, "file", False),
            ("tk2Uploads/" + string(uid) + "/" + string(path) + ""),
        )
        destination = call(get(bucket, "file", False), path)
        existing = await resolve(call(readMetadata, destination))
        if truth(existing):
            call(confirmPrivateFile, existing, uid)
            (
                await resolve(
                    call(get(source, "delete", False), obj({"ignoreNotFound": True}))
                )
            )
            return obj({"path": path})
        original = await resolve(call(readMetadata, source))
        if truth(unary("!", original)):
            raise as_exception(
                construct(Tk2Error, "not-found", "The upload has not finished.")
            )
        size = call(Number, get(original, "size", False))
        type = get(original, "contentType", False)
        document = call(
            get(Regex("^image\\/(jpeg|png)$|^application\\/pdf$", ""), "test", False),
            type,
        )
        dealImage = (
            call(get(Regex("^image\\/(webp|heic)$", ""), "test", False), type)
            if truth(_v27 := unary("!", visit))
            else _v27
        )
        video = (
            call(get(Regex("^video\\/[A-Za-z0-9.+-]+$", ""), "test", False), type)
            if truth(_v28 := unary("!", visit))
            else _v28
        )
        if truth(
            (
                _v33
                if truth(
                    _v33 := (
                        _v32
                        if truth(
                            _v32 := (
                                _v29
                                if truth(
                                    _v29 := unary(
                                        "!",
                                        call(get(Number, "isSafeInteger", False), size),
                                    )
                                )
                                else binary("<=", size, 0)
                            )
                        )
                        else unary(
                            "!",
                            (
                                _v31
                                if truth(
                                    _v31 := (
                                        _v30 if truth(_v30 := document) else dealImage
                                    )
                                )
                                else video
                            ),
                        )
                    )
                )
                else binary(
                    ">",
                    size,
                    binary("*", binary("*", (200 if truth(video) else 10), 1024), 1024),
                )
            )
        ):
            raise as_exception(
                construct(
                    Tk2Error,
                    "invalid-argument",
                    "The uploaded file type or size is not allowed.",
                )
            )
        try:
            (
                await resolve(
                    call(
                        get(
                            call(
                                get(bucket, "file", False),
                                get(source, "name", False),
                                obj({"generation": get(original, "generation", False)}),
                            ),
                            "copy",
                            False,
                        ),
                        destination,
                        obj(
                            {"preconditionOpts": obj({"ifGenerationMatch": 0})},
                            {"contentType": type},
                            {"cacheControl": "private, no-store"},
                            {
                                "metadata": obj(
                                    {"sourceUid": uid},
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
        call(confirmPrivateFile, (await resolve(call(readMetadata, destination))), uid)
        (
            await resolve(
                call(get(source, "delete", False), obj({"ignoreNotFound": True}))
            )
        )
        return obj({"path": path})
        return UNDEFINED

    return _fn23
    return UNDEFINED


def _fn34(value=UNDEFINED, *_extra):
    def _fn36(ch=UNDEFINED, *_extra):
        return get(
            obj(
                {"&": "&amp;"},
                {"<": "&lt;"},
                {">": "&gt;"},
                {'"': "&quot;"},
                {"'": "&#39;"},
            ),
            ch,
            False,
        )
        return UNDEFINED

    return call(
        get(call(String, ("" if nullish(_v35 := value) else _v35)), "replace", False),
        Regex("[&<>\"']", "g"),
        _fn36,
    )
    return UNDEFINED


escapeHtml = _fn34


def _fn37(n=UNDEFINED, *_extra):
    return (
        "₹" + string(call(get(call(Number, n), "toLocaleString", False), "en-IN")) + ""
    )
    return UNDEFINED


rupees = _fn37


def tk2PreviewId(path=UNDEFINED, *_extra):
    js_match = call(
        get(
            Regex("^\\/p\\/([A-Za-z0-9]{4,40})(?:\\/[0-9a-z]{1,12})?\\/?$", ""),
            "exec",
            False,
        ),
        call(String, ("" if nullish(_v38 := path) else _v38)),
    )
    return get(js_match, 1, False) if truth(js_match) else None
    return UNDEFINED


def tk2Headline(listing=UNDEFINED, *_extra):
    place = call(
        get(
            call(
                String,
                ("" if nullish(_v39 := chain_end(get(listing, "t", True))) else _v39),
            ),
            "trim",
            False,
        )
    )
    return call(
        get(
            call(
                get(
                    array(
                        [
                            (
                                _v40
                                if truth(_v40 := chain_end(get(listing, "r", True)))
                                else "Home"
                            ),
                            (
                                (
                                    "for "
                                    + string(call(rupees, get(listing, "rent", False)))
                                    + ""
                                )
                                if truth(
                                    binary(
                                        ">",
                                        call(
                                            Number,
                                            chain_end(get(listing, "rent", True)),
                                        ),
                                        0,
                                    )
                                )
                                else ""
                            ),
                            (("in " + string(place) + "") if truth(place) else ""),
                        ]
                    ),
                    "filter",
                    False,
                ),
                Boolean,
            ),
            "join",
            False,
        ),
        " ",
    )
    return UNDEFINED


def tk2PreviewTags(listing=UNDEFINED, url=UNDEFINED, *_extra):
    live = (
        binary("!==", get(listing, "active", False), False)
        if truth(_v41 := listing)
        else _v41
    )
    title = call(tk2Headline, listing) if truth(live) else "TrustKeyper"

    def _fn43(p=UNDEFINED, *_extra):
        return (
            call(get(p, "startsWith", False), "https://")
            if truth(_v44 := binary("===", unary("typeof", p), "string"))
            else _v44
        )
        return UNDEFINED

    photo = (
        call(get(get(listing, "ph", False), "find", False), _fn43)
        if truth(
            (
                call(get(Array, "isArray", False), get(listing, "ph", False))
                if truth(_v42 := live)
                else _v42
            )
        )
        else None
    )
    return call(
        get(
            array(
                [
                    ('<meta property="og:type" content="website">'),
                    (
                        '<meta property="og:title" content="'
                        + string(call(escapeHtml, title))
                        + '">'
                    ),
                    Spread(
                        (
                            array([])
                            if truth(live)
                            else array(
                                [
                                    (
                                        '<meta property="og:description" content="Homes shared by your broker on TrustKeyper.">'
                                    )
                                ]
                            )
                        )
                    ),
                    (
                        '<meta property="og:url" content="'
                        + string(call(escapeHtml, url))
                        + '">'
                    ),
                    Spread(
                        (
                            array(
                                [
                                    (
                                        '<meta property="og:image" content="'
                                        + string(call(escapeHtml, photo))
                                        + '">'
                                    ),
                                    (
                                        '<meta name="twitter:card" content="summary_large_image">'
                                    ),
                                ]
                            )
                            if truth(photo)
                            else array([])
                        )
                    ),
                ]
            ),
            "join",
            False,
        ),
        "\n    ",
    )
    return UNDEFINED


def tk2PreviewPage(indexHtml=UNDEFINED, tags=UNDEFINED, *_extra):
    cleaned = call(
        get(call(String, indexHtml), "replace", False),
        Regex('\\s*<meta[^>]+(?:property="og:[^"]*"|name="description")[^>]*>', "g"),
        "",
    )
    return call(
        get(cleaned, "replace", False),
        Regex("<head>", "i"),
        ("<head>\n    " + string(tags) + ""),
    )
    return UNDEFINED
