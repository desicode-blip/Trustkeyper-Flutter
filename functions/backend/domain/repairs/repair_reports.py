"""Python port of repair-reports.js; callable/data contracts preserved."""

from backend.shared.compat import *


def requireValue(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(RepairError, code, message))
    return UNDEFINED


from backend.shared.crypto import createHash


class RepairError(DomainError):
    pass


def createRepairReportService(_arg1=UNDEFINED, *_extra):
    _v2 = _arg1
    auth = get(_v2, "auth")
    store = get(_v2, "store")
    files = get(_v2, "files")
    _v3 = get(_v2, "now")
    if _v3 is UNDEFINED:
        _v3 = get(Date, "now", False)
    now = _v3

    def identity(profile=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("!==", get(profile, "paused", False), True)
                if truth(
                    _v5 := (
                        profile
                        if truth(_v4 := chain_end(get(auth, "uid", True)))
                        else _v4
                    )
                )
                else _v5
            ),
            "Sign in to an enabled account before sending a report.",
            "permission-denied",
        )
        return UNDEFINED

    def identifier(value=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), value)
                if truth(_v6 := binary("===", unary("typeof", value), "string"))
                else _v6
            ),
            "Reopen the report and try again.",
            "invalid-argument",
        )
        return value
        return UNDEFINED

    @async_function
    async def context(transaction=UNDEFINED, reportId=UNDEFINED, *_extra):
        profile = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "users/"
                    + string(
                        (
                            "_anonymous"
                            if nullish(_v7 := chain_end(get(auth, "uid", True)))
                            else _v7
                        )
                    )
                    + ""
                ),
            )
        )
        call(identity, profile)
        draft = await resolve(
            call(
                get(transaction, "get", False),
                ("repairReportUploads/" + string(reportId) + ""),
            )
        )
        call(
            requireValue,
            (
                binary("===", get(draft, "createdBy", False), get(auth, "uid", False))
                if truth(_v8 := draft)
                else _v8
            ),
            "This report is not yours.",
            "permission-denied",
        )
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(get(draft, "agreementId", False)) + ""),
            )
        )
        call(
            requireValue,
            chain_end(
                call(
                    get(get(agreement, "participantUids", True), "includes", True),
                    get(auth, "uid", False),
                )
            ),
            "This home is no longer linked to your account.",
            "permission-denied",
        )
        return obj({"draft": draft}, {"agreement": agreement})
        return UNDEFINED

    @async_function
    async def photoContext(
        transaction=UNDEFINED, reportId=UNDEFINED, index=UNDEFINED, *_extra
    ):
        profile = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "users/"
                    + string(
                        (
                            "_anonymous"
                            if nullish(_v9 := chain_end(get(auth, "uid", True)))
                            else _v9
                        )
                    )
                    + ""
                ),
            )
        )
        call(identity, profile)
        issue = await resolve(
            call(get(transaction, "get", False), ("issues/" + string(reportId) + ""))
        )
        agreement = (
            (
                await resolve(
                    call(
                        get(transaction, "get", False),
                        ("agreements/" + string(get(issue, "agreementId", False)) + ""),
                    )
                )
            )
            if truth(_v10 := issue)
            else _v10
        )
        call(
            requireValue,
            (
                _v12
                if truth(
                    _v12 := chain_end(
                        call(
                            get(get(profile, "roles", False), "includes", True), "admin"
                        )
                    )
                )
                else (
                    chain_end(
                        call(
                            get(
                                get(agreement, "participantUids", True),
                                "includes",
                                True,
                            ),
                            get(auth, "uid", False),
                        )
                    )
                    if truth(
                        _v11 := chain_end(
                            call(
                                get(
                                    get(issue, "participantUids", True),
                                    "includes",
                                    True,
                                ),
                                get(auth, "uid", False),
                            )
                        )
                    )
                    else _v11
                )
            ),
            "This photo is not available to your account.",
            "permission-denied",
        )
        photo = chain_end(get(get(issue, "photos", True), index, True))
        call(
            requireValue,
            binary(
                "===",
                chain_end(get(photo, "path", True)),
                ("issues/" + string(reportId) + "/photos/" + string(index) + ""),
            ),
            "This report photo is unavailable.",
            "not-found",
        )
        return photo
        return UNDEFINED

    @async_function
    async def _fn13(input=UNDEFINED, *_extra):
        reportId = call(identifier, get(input, "reportId", False))
        call(
            requireValue,
            (
                binary("<", get(input, "index", False), 4)
                if truth(
                    _v15 := (
                        binary(">=", get(input, "index", False), 0)
                        if truth(
                            _v14 := call(
                                get(Number, "isSafeInteger", False),
                                get(input, "index", False),
                            )
                        )
                        else _v14
                    )
                )
                else _v15
            ),
            "Choose a report photo.",
            "invalid-argument",
        )

        def _fn16(transaction=UNDEFINED, *_extra):
            return call(photoContext, transaction, reportId, get(input, "index", False))
            return UNDEFINED

        photo = await resolve(call(get(store, "transaction", False), _fn16))
        result = await resolve(call(get(files, "read", False), photo))

        @async_function
        async def _fn17(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(photoContext, transaction, reportId, get(input, "index", False))
            )
            call(
                requireValue,
                binary(
                    "===",
                    get(current, "generation", False),
                    get(photo, "generation", False),
                ),
                "This report photo changed. Try again.",
            )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn17)))
        return result
        return UNDEFINED

    @async_function
    async def _fn18(input=UNDEFINED, *_extra):
        reportId = call(identifier, get(input, "reportId", False))
        call(
            requireValue,
            (
                call(
                    get(Regex("^[\\w-]{1,150}$", ""), "test", False),
                    get(input, "agreementId", False),
                )
                if truth(
                    _v19 := binary(
                        "===",
                        unary("typeof", get(input, "agreementId", False)),
                        "string",
                    )
                )
                else _v19
            ),
            "Choose a linked home.",
            "invalid-argument",
        )

        @async_function
        async def _fn20(transaction=UNDEFINED, *_extra):
            call(
                identity,
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "users/"
                                + string(
                                    (
                                        "_anonymous"
                                        if nullish(
                                            _v21 := chain_end(get(auth, "uid", True))
                                        )
                                        else _v21
                                    )
                                )
                                + ""
                            ),
                        )
                    )
                ),
            )
            draft = await resolve(
                call(
                    get(transaction, "get", False),
                    ("repairReportUploads/" + string(reportId) + ""),
                )
            )
            agreement = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreements/" + string(get(input, "agreementId", False)) + ""),
                )
            )
            limitPath = "repairUploadLimits/" + string(get(auth, "uid", False)) + ""
            limit = await resolve(call(get(transaction, "get", False), limitPath))
            call(
                requireValue,
                chain_end(
                    call(
                        get(get(agreement, "participantUids", True), "includes", True),
                        get(auth, "uid", False),
                    )
                ),
                "Choose a home linked to your account.",
                "permission-denied",
            )
            if truth(draft):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(draft, "agreementId", False),
                            get(input, "agreementId", False),
                        )
                        if truth(
                            _v22 := binary(
                                "===",
                                get(draft, "createdBy", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v22
                    ),
                    "This report cannot be changed. Reopen the issue form.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    (
                        _v23
                        if truth(
                            _v23 := binary(
                                "===", get(draft, "status", False), "submitted"
                            )
                        )
                        else binary(">", get(draft, "expiresAtMs", False), call(now))
                    ),
                    "This upload expired. Reopen the issue form.",
                )
                return obj(
                    {"reportId": reportId},
                    {
                        "submitted": binary(
                            "===", get(draft, "status", False), "submitted"
                        )
                    },
                )
            windowStart = binary(
                "*",
                call(get(Math, "floor", False), binary("/", call(now), 3600000)),
                3600000,
            )
            count = (
                get(limit, "count", False)
                if truth(
                    binary(
                        "===", chain_end(get(limit, "windowStart", True)), windowStart
                    )
                )
                else 0
            )
            call(
                requireValue,
                binary("<", count, 20),
                "Too many reports. Wait before trying again.",
                "resource-exhausted",
            )
            call(
                get(transaction, "set", False),
                limitPath,
                obj({"windowStart": windowStart}, {"count": binary("+", count, 1)}),
            )
            call(
                get(transaction, "set", False),
                ("repairReportUploads/" + string(reportId) + ""),
                obj(
                    {"agreementId": get(input, "agreementId", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {"status": "uploading"},
                    {"createdAtMs": call(now)},
                    {"expiresAtMs": binary("+", call(now), 3600000)},
                ),
            )
            return obj({"reportId": reportId}, {"submitted": False})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn20)
        return UNDEFINED

    @async_function
    async def _fn24(input=UNDEFINED, *_extra):
        reportId = call(identifier, get(input, "reportId", False))
        call(
            requireValue,
            (
                binary("<=", get(input, "photoCount", False), 4)
                if truth(
                    _v30 := (
                        binary(">=", get(input, "photoCount", False), 0)
                        if truth(
                            _v29 := (
                                call(
                                    get(Number, "isSafeInteger", False),
                                    get(input, "photoCount", False),
                                )
                                if truth(
                                    _v28 := (
                                        binary(
                                            "<=",
                                            get(
                                                call(
                                                    get(
                                                        get(
                                                            input, "description", False
                                                        ),
                                                        "trim",
                                                        False,
                                                    )
                                                ),
                                                "length",
                                                False,
                                            ),
                                            2000,
                                        )
                                        if truth(
                                            _v27 := (
                                                binary(
                                                    ">=",
                                                    get(
                                                        call(
                                                            get(
                                                                get(
                                                                    input,
                                                                    "description",
                                                                    False,
                                                                ),
                                                                "trim",
                                                                False,
                                                            )
                                                        ),
                                                        "length",
                                                        False,
                                                    ),
                                                    10,
                                                )
                                                if truth(
                                                    _v26 := (
                                                        binary(
                                                            "===",
                                                            unary(
                                                                "typeof",
                                                                get(
                                                                    input,
                                                                    "description",
                                                                    False,
                                                                ),
                                                            ),
                                                            "string",
                                                        )
                                                        if truth(
                                                            _v25 := call(
                                                                get(
                                                                    array(
                                                                        [
                                                                            "Water",
                                                                            "Electric",
                                                                            "Appliance",
                                                                            "Door / lock",
                                                                            "Other",
                                                                        ]
                                                                    ),
                                                                    "includes",
                                                                    False,
                                                                ),
                                                                get(
                                                                    input,
                                                                    "category",
                                                                    False,
                                                                ),
                                                            )
                                                        )
                                                        else _v25
                                                    )
                                                )
                                                else _v26
                                            )
                                        )
                                        else _v27
                                    )
                                )
                                else _v28
                            )
                        )
                        else _v29
                    )
                )
                else _v30
            ),
            "Choose a category, describe the problem and add up to four photos.",
            "invalid-argument",
        )
        description = call(get(get(input, "description", False), "trim", False))
        payloadHash = call(
            get(
                call(
                    get(call(createHash, "sha256"), "update", False),
                    call(
                        get(JSON, "stringify", False),
                        array(
                            [
                                get(input, "category", False),
                                description,
                                get(input, "photoCount", False),
                            ]
                        ),
                    ),
                ),
                "digest",
                False,
            ),
            "hex",
        )

        @async_function
        async def _fn31(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, reportId))
            issue = await resolve(
                call(
                    get(transaction, "get", False), ("issues/" + string(reportId) + "")
                )
            )
            if truth(issue):
                call(
                    requireValue,
                    (
                        binary("===", get(issue, "payloadHash", False), payloadHash)
                        if truth(
                            _v32 := binary(
                                "===",
                                get(issue, "createdBy", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v32
                    ),
                    "This report was already sent with different details.",
                )
                return obj({"submitted": True})
            call(
                requireValue,
                (
                    binary(
                        ">",
                        get(get(current, "draft", False), "expiresAtMs", False),
                        call(now),
                    )
                    if truth(
                        _v33 := binary(
                            "===",
                            get(get(current, "draft", False), "status", False),
                            "uploading",
                        )
                    )
                    else _v33
                ),
                "This upload expired. Reopen the issue form.",
            )
            call(
                requireValue,
                (
                    _v34
                    if truth(
                        _v34 := unary(
                            "!", get(get(current, "draft", False), "payloadHash", False)
                        )
                    )
                    else binary(
                        "===",
                        get(get(current, "draft", False), "payloadHash", False),
                        payloadHash,
                    )
                ),
                "Retry this report with the same details.",
            )
            if truth(
                unary("!", get(get(current, "draft", False), "payloadHash", False))
            ):
                call(
                    get(transaction, "update", False),
                    ("repairReportUploads/" + string(reportId) + ""),
                    obj({"payloadHash": payloadHash}),
                )
            return obj({"submitted": False})
            return UNDEFINED

        initial = await resolve(call(get(store, "transaction", False), _fn31))
        if truth(get(initial, "submitted", False)):
            return obj({"reportId": reportId}, {"submitted": True})
        photos = await resolve(
            call(
                get(files, "snapshot", False),
                get(auth, "uid", False),
                reportId,
                get(input, "photoCount", False),
            )
        )

        @async_function
        async def _fn35(transaction=UNDEFINED, *_extra):
            _v36 = await resolve(call(context, transaction, reportId))
            draft = get(_v36, "draft")
            agreement = get(_v36, "agreement")
            issue = await resolve(
                call(
                    get(transaction, "get", False), ("issues/" + string(reportId) + "")
                )
            )
            if truth(issue):
                call(
                    requireValue,
                    (
                        binary("===", get(issue, "payloadHash", False), payloadHash)
                        if truth(
                            _v37 := binary(
                                "===",
                                get(issue, "createdBy", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v37
                    ),
                    "This report was already sent with different details.",
                )
                return UNDEFINED
            call(
                requireValue,
                (
                    binary(">", get(draft, "expiresAtMs", False), call(now))
                    if truth(
                        _v38 := binary("===", get(draft, "status", False), "uploading")
                    )
                    else _v38
                ),
                "This upload expired. Reopen the issue form.",
            )
            call(
                requireValue,
                binary("===", get(draft, "payloadHash", False), payloadHash),
                "Retry this report with the same details.",
            )
            call(
                get(transaction, "set", False),
                ("issues/" + string(reportId) + ""),
                obj(
                    {"agreementId": get(draft, "agreementId", False)},
                    {"propertyAddress": get(agreement, "propertyAddress", False)},
                    {"participantUids": get(agreement, "participantUids", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {"category": get(input, "category", False)},
                    {
                        "title": (
                            "" + string(get(input, "category", False)) + " problem"
                        )
                    },
                    {"description": description},
                    {"photos": photos},
                    {"payloadHash": payloadHash},
                    {"status": "open"},
                    {"createdAtMs": call(now)},
                    {"createdAt": call(get(store, "timestamp", False))},
                    {"updatedAt": call(get(store, "timestamp", False))},
                ),
            )
            call(
                get(transaction, "update", False),
                ("repairReportUploads/" + string(reportId) + ""),
                obj({"status": "submitted"}, {"submittedAtMs": call(now)}),
            )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn35)))
        try:
            (
                await resolve(
                    call(
                        get(files, "cleanup", False), get(auth, "uid", False), reportId
                    )
                )
            )
        except Exception as _error39:
            pass
        return obj({"reportId": reportId}, {"submitted": True})
        return UNDEFINED

    return obj({"readPhoto": _fn13}, {"begin": _fn18}, {"submit": _fn24})
    return UNDEFINED
