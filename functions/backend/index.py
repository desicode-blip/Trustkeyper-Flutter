"""Python port of index.js; callable/data contracts preserved."""

from backend.compat import *


def accountStore(*_extra):
    database = call(getFirestore)

    def _fn1(handler=UNDEFINED, *_extra):
        def _fn2(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn3(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn4(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn5(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            @async_function
            async def _fn6(
                collection=UNDEFINED,
                field=UNDEFINED,
                uid=UNDEFINED,
                array=UNDEFINED,
                *_extra,
            ):
                query = call(
                    get(
                        call(
                            get(
                                call(get(database, "collection", False), collection),
                                "where",
                                False,
                            ),
                            field,
                            ("array-contains" if truth(array) else "=="),
                            uid,
                        ),
                        "limit",
                        False,
                    ),
                    1001,
                )
                snapshot = await resolve(call(get(transaction, "get", False), query))
                if truth(binary(">", get(snapshot, "size", False), 1000)):
                    raise as_exception(
                        construct(
                            AccountClosureError,
                            "failed-precondition",
                            "The team must review this account history before closure.",
                        )
                    )

                def _fn7(document=UNDEFINED, *_extra):
                    return call(get(document, "data", False))
                    return UNDEFINED

                return call(get(get(snapshot, "docs", False), "map", False), _fn7)
                return UNDEFINED

            return call(
                handler,
                obj({"get": _fn3}, {"set": _fn4}, {"update": _fn5}, {"related": _fn6}),
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn2)
        return UNDEFINED

    @async_function
    async def _fn8(*_extra):
        def _fn9(document=UNDEFINED, *_extra):
            return obj(
                {"uid": get(document, "id", False)}, call(get(document, "data", False))
            )
            return UNDEFINED

        return call(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(
                                        get(
                                            call(
                                                get(
                                                    call(
                                                        get(
                                                            database,
                                                            "collection",
                                                            False,
                                                        ),
                                                        "accountClosures",
                                                    ),
                                                    "where",
                                                    False,
                                                ),
                                                "status",
                                                "in",
                                                array(
                                                    ["closing", "closed", "restoring"]
                                                ),
                                            ),
                                            "limit",
                                            False,
                                        ),
                                        100,
                                    ),
                                    "get",
                                    False,
                                )
                            )
                        )
                    ),
                    "docs",
                    False,
                ),
                "map",
                False,
            ),
            _fn9,
        )
        return UNDEFINED

    return obj({"transaction": _fn1}, {"pending": _fn8})
    return UNDEFINED


@async_function
async def accountAction(request=UNDEFINED, type=UNDEFINED, action=UNDEFINED, *_extra):
    try:
        create = (
            createAccountProfileService
            if truth(binary("===", type, "profile"))
            else createAccountClosureService
        )
        return await resolve(
            call(
                get(
                    call(
                        create,
                        obj(
                            {"auth": get(request, "auth", False)},
                            {"store": call(accountStore)},
                            {"identity": accountIdentity},
                        ),
                    ),
                    action,
                    False,
                ),
                (obj() if nullish(_v10 := get(request, "data", False)) else _v10),
            )
        )
    except Exception as error:
        if truth(
            (
                _v11
                if truth(_v11 := binary("instanceof", error, AccountProfileError))
                else binary("instanceof", error, AccountClosureError)
            )
        ):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Your account request could not be confirmed. Please retry.",
            )
        )
    return UNDEFINED


def tenantSetup(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn12(handler=UNDEFINED, *_extra):
        def _fn13(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn14(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn15(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn16(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn14}, {"set": _fn15}, {"update": _fn16}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn13)
        return UNDEFINED

    @async_function
    async def _fn17(*_extra):
        def _fn18(document=UNDEFINED, *_extra):
            return obj(
                {"id": get(document, "id", False)}, call(get(document, "data", False))
            )
            return UNDEFINED

        return call(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(
                                        get(
                                            call(
                                                get(
                                                    call(
                                                        get(
                                                            database,
                                                            "collection",
                                                            False,
                                                        ),
                                                        "tenantSetups",
                                                    ),
                                                    "where",
                                                    False,
                                                ),
                                                "request.status",
                                                "==",
                                                "pending",
                                            ),
                                            "limit",
                                            False,
                                        ),
                                        100,
                                    ),
                                    "get",
                                    False,
                                )
                            )
                        )
                    ),
                    "docs",
                    False,
                ),
                "map",
                False,
            ),
            _fn18,
        )
        return UNDEFINED

    return call(
        createTenantSetupService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": obj({"transaction": _fn12}, {"pending": _fn17})},
        ),
    )
    return UNDEFINED


@async_function
async def executeTenantSetup(request=UNDEFINED, action=UNDEFINED, *_extra):
    try:
        return await resolve(
            call(
                get(call(tenantSetup, request), action, False),
                (obj() if nullish(_v19 := get(request, "data", False)) else _v19),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, TenantSetupError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Your confirmation could not be saved. Please try again.",
            )
        )
    return UNDEFINED


def reviewService(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn20(handler=UNDEFINED, *_extra):
        def _fn21(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn22(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn23(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn24(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    obj(
                        data,
                        {"updatedAt": call(get(FieldValue, "serverTimestamp", False))},
                    ),
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn22}, {"set": _fn23}, {"update": _fn24}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn21)
        return UNDEFINED

    return call(
        createAgreementReviewService,
        obj(
            {"uid": chain_end(get(get(request, "auth", False), "uid", True))},
            {"store": obj({"transaction": _fn20})},
        ),
    )
    return UNDEFINED


@async_function
async def executeReview(operation=UNDEFINED, *_extra):
    try:
        return await resolve(call(operation))
    except Exception as error:
        if truth(binary("instanceof", error, ReviewError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Review could not be saved. Reopen the record and try again.",
            )
        )
    return UNDEFINED


def documents(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn25(handler=UNDEFINED, *_extra):
        def _fn26(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn27(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn28(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn29(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn27}, {"set": _fn28}, {"update": _fn29}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn26)
        return UNDEFINED

    return call(
        createDocumentRequestService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    documentRequestFiles,
                    database,
                    call(get(call(getStorage), "bucket", False)),
                )
            },
            {"store": obj({"transaction": _fn25})},
        ),
    )
    return UNDEFINED


@async_function
async def executeDocuments(request=UNDEFINED, action=UNDEFINED, *_extra):
    try:
        return await resolve(
            call(
                get(call(documents, request), action, False),
                (obj() if nullish(_v30 := get(request, "data", False)) else _v30),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, DocumentRequestError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )

        def _fn35(js_match=UNDEFINED, *_extra):
            return get(js_match, 1, False)
            return UNDEFINED

        call(
            get(console, "error", False),
            call(
                get(JSON, "stringify", False),
                obj(
                    {"operation": action},
                    {
                        "code": (
                            get(error, "code", False)
                            if truth(
                                (
                                    _v32
                                    if truth(
                                        _v32 := call(
                                            get(Number, "isSafeInteger", False),
                                            get(error, "code", False),
                                        )
                                    )
                                    else (
                                        call(
                                            get(
                                                Regex("^[\\w/-]{1,80}$", ""),
                                                "test",
                                                False,
                                            ),
                                            get(error, "code", False),
                                        )
                                        if truth(
                                            _v31 := binary(
                                                "===",
                                                unary(
                                                    "typeof", get(error, "code", False)
                                                ),
                                                "string",
                                            )
                                        )
                                        else _v31
                                    )
                                )
                            )
                            else "internal"
                        )
                    },
                    {
                        "name": (
                            get(error, "name", False)
                            if truth(
                                (
                                    call(
                                        get(Regex("^[\\w-]{1,80}$", ""), "test", False),
                                        get(error, "name", False),
                                    )
                                    if truth(
                                        _v33 := binary(
                                            "===",
                                            unary("typeof", get(error, "name", False)),
                                            "string",
                                        )
                                    )
                                    else _v33
                                )
                            )
                            else "redacted"
                        )
                    },
                    {
                        "locations": call(
                            get(
                                call(
                                    get(
                                        array(
                                            [
                                                Spread(
                                                    call(
                                                        get(
                                                            call(
                                                                String,
                                                                (
                                                                    ""
                                                                    if nullish(
                                                                        _v34 := get(
                                                                            error,
                                                                            "stack",
                                                                            False,
                                                                        )
                                                                    )
                                                                    else _v34
                                                                ),
                                                            ),
                                                            "matchAll",
                                                            False,
                                                        ),
                                                        Regex(
                                                            "\\/workspace\\/([\\w@./-]+:\\d+:\\d+)",
                                                            "g",
                                                        ),
                                                    )
                                                )
                                            ]
                                        ),
                                        "slice",
                                        False,
                                    ),
                                    0,
                                    4,
                                ),
                                "map",
                                False,
                            ),
                            _fn35,
                        )
                    },
                    {
                        "reason": (
                            get(
                                get(get(error, "errors", False), 0, False),
                                "reason",
                                False,
                            )
                            if truth(
                                (
                                    call(
                                        get(Regex("^[\\w-]{1,80}$", ""), "test", False),
                                        get(
                                            get(get(error, "errors", False), 0, False),
                                            "reason",
                                            False,
                                        ),
                                    )
                                    if truth(
                                        _v36 := binary(
                                            "===",
                                            unary(
                                                "typeof",
                                                chain_end(
                                                    get(
                                                        get(
                                                            get(error, "errors", False),
                                                            0,
                                                            True,
                                                        ),
                                                        "reason",
                                                        True,
                                                    )
                                                ),
                                            ),
                                            "string",
                                        )
                                    )
                                    else _v36
                                )
                            )
                            else "redacted"
                        )
                    },
                ),
            ),
        )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Document request failed. Check your connection and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeAgreementImport(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    @async_function
    async def _fn37(
        collection=UNDEFINED, brokerUid=UNDEFINED, limit=UNDEFINED, *_extra
    ):
        query = call(get(database, "collection", False), collection)
        if truth(brokerUid):
            (query := call(get(query, "where", False), "brokerUid", "==", brokerUid))
        result = await resolve(
            call(
                get(
                    call(
                        get(
                            call(get(query, "orderBy", False), "createdAtMs", "desc"),
                            "limit",
                            False,
                        ),
                        limit,
                    ),
                    "get",
                    False,
                )
            )
        )

        def _fn38(document=UNDEFINED, *_extra):
            return obj(
                call(get(document, "data", False)), {"id": get(document, "id", False)}
            )
            return UNDEFINED

        return call(get(get(result, "docs", False), "map", False), _fn38)
        return UNDEFINED

    def _fn39(handler=UNDEFINED, *_extra):
        def _fn40(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn41(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn42(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn43(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn41}, {"set": _fn42}, {"update": _fn43}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn40)
        return UNDEFINED

    service = call(
        createAgreementImportService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    agreementImportFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"list": _fn37}, {"transaction": _fn39})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v44 := get(request, "data", False)) else _v44),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, AgreementImportError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This agreement could not be processed. Keep the selected pages and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeOwnerProperty(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    @async_function
    async def _fn45(ownerUid=UNDEFINED, limit=UNDEFINED, *_extra):
        query = call(get(database, "collection", False), "ownerProperties")
        if truth(ownerUid):
            (query := call(get(query, "where", False), "ownerUid", "==", ownerUid))

        def _fn46(document=UNDEFINED, *_extra):
            return obj(
                call(get(document, "data", False)), {"id": get(document, "id", False)}
            )
            return UNDEFINED

        return call(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(
                                        get(
                                            call(
                                                get(query, "orderBy", False),
                                                "updatedAtMs",
                                                "desc",
                                            ),
                                            "limit",
                                            False,
                                        ),
                                        limit,
                                    ),
                                    "get",
                                    False,
                                )
                            )
                        )
                    ),
                    "docs",
                    False,
                ),
                "map",
                False,
            ),
            _fn46,
        )
        return UNDEFINED

    def _fn47(handler=UNDEFINED, *_extra):
        def _fn48(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn49(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            @async_function
            async def _fn50(address=UNDEFINED, *_extra):
                def _fn51(document=UNDEFINED, *_extra):
                    return obj(
                        call(get(document, "data", False)),
                        {"id": get(document, "id", False)},
                    )
                    return UNDEFINED

                return call(
                    get(
                        get(
                            (
                                await resolve(
                                    call(
                                        get(transaction, "get", False),
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        call(
                                                            get(
                                                                database,
                                                                "collection",
                                                                False,
                                                            ),
                                                            "properties",
                                                        ),
                                                        "where",
                                                        False,
                                                    ),
                                                    "address",
                                                    "==",
                                                    address,
                                                ),
                                                "limit",
                                                False,
                                            ),
                                            2,
                                        ),
                                    )
                                )
                            ),
                            "docs",
                            False,
                        ),
                        "map",
                        False,
                    ),
                    _fn51,
                )
                return UNDEFINED

            def _fn52(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn53(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler,
                obj(
                    {"get": _fn49},
                    {"findAddress": _fn50},
                    {"set": _fn52},
                    {"update": _fn53},
                ),
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn48)
        return UNDEFINED

    service = call(
        createOwnerPropertyService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    ownerPropertyFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"list": _fn45}, {"transaction": _fn47})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v54 := get(request, "data", False)) else _v54),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, OwnerPropertyError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Your property could not be saved. Keep this form open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeOwnerLifecycle(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)
    bucket = call(get(call(getStorage), "bucket", False))

    def _fn55(handler=UNDEFINED, *_extra):
        def _fn56(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn57(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn58(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn59(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn57}, {"set": _fn58}, {"update": _fn59}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn56)
        return UNDEFINED

    service = call(
        createOwnerLifecycleService,
        obj(
            {"auth": get(request, "auth", False)},
            {"files": call(ownerContractFiles, bucket)},
            {"photos": call(ownerPropertyFiles, bucket)},
            {"store": obj({"transaction": _fn55})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v60 := get(request, "data", False)) else _v60),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, OwnerPropertyError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This property action was not confirmed. Refresh and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeTenancy(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn61(handler=UNDEFINED, *_extra):
        def _fn62(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn63(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            @async_function
            async def _fn64(path=UNDEFINED, limit=UNDEFINED, *_extra):
                def _fn65(document=UNDEFINED, *_extra):
                    return obj(
                        call(get(document, "data", False)),
                        {"id": get(document, "id", False)},
                    )
                    return UNDEFINED

                return call(
                    get(
                        get(
                            (
                                await resolve(
                                    call(
                                        get(transaction, "get", False),
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        call(
                                                            get(
                                                                database,
                                                                "collection",
                                                                False,
                                                            ),
                                                            path,
                                                        ),
                                                        "orderBy",
                                                        False,
                                                    ),
                                                    "createdAt",
                                                    "desc",
                                                ),
                                                "limit",
                                                False,
                                            ),
                                            limit,
                                        ),
                                    )
                                )
                            ),
                            "docs",
                            False,
                        ),
                        "map",
                        False,
                    ),
                    _fn65,
                )
                return UNDEFINED

            def _fn66(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn67(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler,
                obj({"get": _fn63}, {"list": _fn64}, {"set": _fn66}, {"update": _fn67}),
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn62)
        return UNDEFINED

    service = call(
        createTenancyService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": obj({"transaction": _fn61})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v68 := get(request, "data", False)) else _v68),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, TenancyError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This home could not be updated. Keep the form open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeMoveOut(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn69(handler=UNDEFINED, *_extra):
        def _fn70(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn71(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn72(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn73(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn71}, {"set": _fn72}, {"update": _fn73}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn70)
        return UNDEFINED

    store = obj({"transaction": _fn69})
    service = call(
        createMoveOutService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": store},
            {
                "tenancy": call(
                    createTenancyService,
                    obj({"auth": get(request, "auth", False)}, {"store": store}),
                )
            },
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v74 := get(request, "data", False)) else _v74),
            )
        )
    except Exception as error:
        if truth(
            (
                _v75
                if truth(_v75 := binary("instanceof", error, MoveOutError))
                else binary("instanceof", error, TenancyError)
            )
        ):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Move-out could not be updated. Keep this form open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeInspection(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn76(*_extra):
        return call(get(FieldValue, "serverTimestamp", False))
        return UNDEFINED

    def _fn77(handler=UNDEFINED, *_extra):
        def _fn78(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn79(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            @async_function
            async def _fn80(path=UNDEFINED, limit=UNDEFINED, *_extra):
                def _fn81(document=UNDEFINED, *_extra):
                    return obj(
                        call(get(document, "data", False)),
                        {"id": get(document, "id", False)},
                    )
                    return UNDEFINED

                return call(
                    get(
                        get(
                            (
                                await resolve(
                                    call(
                                        get(transaction, "get", False),
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        call(
                                                            get(
                                                                database,
                                                                "collection",
                                                                False,
                                                            ),
                                                            path,
                                                        ),
                                                        "orderBy",
                                                        False,
                                                    ),
                                                    "createdAt",
                                                    "desc",
                                                ),
                                                "limit",
                                                False,
                                            ),
                                            limit,
                                        ),
                                    )
                                )
                            ),
                            "docs",
                            False,
                        ),
                        "map",
                        False,
                    ),
                    _fn81,
                )
                return UNDEFINED

            def _fn82(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn83(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler,
                obj({"get": _fn79}, {"list": _fn80}, {"set": _fn82}, {"update": _fn83}),
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn78)
        return UNDEFINED

    service = call(
        createInspectionService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    inspectionFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"timestamp": _fn76}, {"transaction": _fn77})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v84 := get(request, "data", False)) else _v84),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, InspectionError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Photo check could not be completed. Keep this screen open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeRepair(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn85(*_extra):
        return call(get(FieldValue, "serverTimestamp", False))
        return UNDEFINED

    def _fn86(handler=UNDEFINED, *_extra):
        def _fn87(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn88(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn89(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn90(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn88}, {"set": _fn89}, {"update": _fn90}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn87)
        return UNDEFINED

    service = call(
        createRepairReportService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    repairReportFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"timestamp": _fn85}, {"transaction": _fn86})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v91 := get(request, "data", False)) else _v91),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, RepairError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                (
                    "This private photo could not be opened. Try again."
                    if truth(binary("===", action, "readPhoto"))
                    else "Report could not be saved. Keep this form open and retry."
                ),
            )
        )
    return UNDEFINED


@async_function
async def executeRepairWorkflow(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn92(*_extra):
        return call(get(FieldValue, "serverTimestamp", False))
        return UNDEFINED

    def _fn93(handler=UNDEFINED, *_extra):
        def _fn94(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn95(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn96(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn97(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn95}, {"set": _fn96}, {"update": _fn97}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn94)
        return UNDEFINED

    service = call(
        createRepairWorkflowService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    repairCompletionFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"timestamp": _fn92}, {"transaction": _fn93})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v98 := get(request, "data", False)) else _v98),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, RepairWorkflowError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This repair could not be saved. Keep the page open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeAccountRole(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn99(handler=UNDEFINED, *_extra):
        def _fn100(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn101(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn102(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn103(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn101}, {"set": _fn102}, {"update": _fn103})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn100)
        return UNDEFINED

    service = call(
        createAccountRoleService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": obj({"transaction": _fn99})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v104 := get(request, "data", False)) else _v104),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, AccountRoleError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This role could not be opened. Retry without logging out.",
            )
        )
    return UNDEFINED


@async_function
async def executeManagerCallback(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    @async_function
    async def _fn105(uid=UNDEFINED, *_extra):
        return (
            None
            if nullish(
                _v106 := get(
                    (await resolve(call(get(call(getAuth), "getUser", False), uid))),
                    "phoneNumber",
                    False,
                )
            )
            else _v106
        )
        return UNDEFINED

    def _fn107(handler=UNDEFINED, *_extra):
        def _fn108(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn109(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            @async_function
            async def _fn110(path=UNDEFINED, limit=UNDEFINED, *_extra):
                def _fn111(document=UNDEFINED, *_extra):
                    return obj(
                        call(get(document, "data", False)),
                        {"id": get(document, "id", False)},
                    )
                    return UNDEFINED

                return call(
                    get(
                        get(
                            (
                                await resolve(
                                    call(
                                        get(transaction, "get", False),
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        call(
                                                            get(
                                                                database,
                                                                "collection",
                                                                False,
                                                            ),
                                                            path,
                                                        ),
                                                        "orderBy",
                                                        False,
                                                    ),
                                                    "updatedAtMs",
                                                    "desc",
                                                ),
                                                "limit",
                                                False,
                                            ),
                                            limit,
                                        ),
                                    )
                                )
                            ),
                            "docs",
                            False,
                        ),
                        "map",
                        False,
                    ),
                    _fn111,
                )
                return UNDEFINED

            def _fn112(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn109}, {"list": _fn110}, {"set": _fn112})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn108)
        return UNDEFINED

    service = call(
        createManagerCallbackService,
        obj(
            {"auth": get(request, "auth", False)},
            {"phoneForUser": _fn105},
            {"store": obj({"transaction": _fn107})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v113 := get(request, "data", False)) else _v113),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, ManagerCallbackError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "The callback could not be saved. Keep the page open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeApproval(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn114(handler=UNDEFINED, *_extra):
        def _fn115(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn116(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn117(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn118(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn116}, {"set": _fn117}, {"update": _fn118})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn115)
        return UNDEFINED

    service = call(
        createAgreementApprovalService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": obj({"transaction": _fn114})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v119 := get(request, "data", False)) else _v119),
            )
        )
    except Exception as error:
        if truth(
            (
                _v120
                if truth(_v120 := binary("instanceof", error, ApprovalError))
                else binary("instanceof", error, ReviewError)
            )
        ):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This reply could not be confirmed. Keep the page open and retry.",
            )
        )
    return UNDEFINED


@async_function
async def executeAgreementCopy(request=UNDEFINED, action=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn121(handler=UNDEFINED, *_extra):
        def _fn122(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn123(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn124(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn125(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn123}, {"set": _fn124}, {"update": _fn125})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn122)
        return UNDEFINED

    service = call(
        createAgreementCopyService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "files": call(
                    agreementCopyFiles, call(get(call(getStorage), "bucket", False))
                )
            },
            {"store": obj({"transaction": _fn121})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, action, False),
                (obj() if nullish(_v126 := get(request, "data", False)) else _v126),
            )
        )
    except Exception as error:
        if truth(
            (
                _v127
                if truth(_v127 := binary("instanceof", error, AgreementCopyError))
                else binary("instanceof", error, ReviewError)
            )
        ):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "This agreement copy could not be confirmed. Keep the file selected and retry.",
            )
        )
    return UNDEFINED


def payments(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn128(handler=UNDEFINED, *_extra):
        def _fn129(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn130(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn131(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn132(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn130}, {"set": _fn131}, {"update": _fn132})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn129)
        return UNDEFINED

    return call(
        createRentPaymentService,
        obj(
            {"auth": get(request, "auth", False)},
            {
                "provider": call(
                    razorpayTestProvider,
                    call(get(razorpayTestId, "value", False)),
                    call(get(razorpayTestSecret, "value", False)),
                )
            },
            {"store": obj({"transaction": _fn128})},
        ),
    )
    return UNDEFINED


@async_function
async def executePayment(request=UNDEFINED, action=UNDEFINED, *_extra):
    try:
        return await resolve(
            call(
                get(call(payments, request), action, False),
                (obj() if nullish(_v133 := get(request, "data", False)) else _v133),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, PaymentError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "unavailable",
                "Payment status could not be confirmed. Check status before trying another payment.",
            )
        )
    return UNDEFINED


from backend.firebase_bridge import initializeApp
from backend.firebase_bridge import getAuth
from backend.firebase_bridge import FieldValue, getFirestore
from backend.firebase_bridge import HttpsError, onCall, onRequest
from backend.firebase_bridge import defineSecret
from backend.rent_payments import createRentPaymentService, PaymentError
from backend.razorpay_test_provider import razorpayTestProvider
from backend.agreement_review import createAgreementReviewService, ReviewError
from backend.firebase_bridge import getStorage
from backend.document_requests import createDocumentRequestService, DocumentRequestError
from backend.document_request_files import documentRequestFiles
from backend.firebase_bridge import getMessaging
from backend.firebase_bridge import onDocumentCreated
from backend.broker_updates import deliverBrokerUpdate
from backend.repair_reports import createRepairReportService, RepairError
from backend.repair_report_files import repairReportFiles
from backend.repair_workflow import createRepairWorkflowService, RepairWorkflowError
from backend.repair_completion_files import repairCompletionFiles
from backend.account_roles import createAccountRoleService, AccountRoleError
from backend.manager_callbacks import createManagerCallbackService, ManagerCallbackError
from backend.property_inspections import createInspectionService, InspectionError
from backend.inspection_files import inspectionFiles
from backend.tenancy_workflow import createTenancyService, TenancyError
from backend.move_out_workflow import createMoveOutService, MoveOutError
from backend.agreement_renewals import createAgreementRenewalService, RenewalError
from backend.agreement_approvals import createAgreementApprovalService, ApprovalError
from backend.agreement_copies import createAgreementCopyService, AgreementCopyError
from backend.agreement_copy_files import agreementCopyFiles
from backend.agreement_imports import createAgreementImportService, AgreementImportError
from backend.agreement_import_files import agreementImportFiles
from backend.owner_properties import createOwnerPropertyService, OwnerPropertyError
from backend.owner_lifecycle import createOwnerLifecycleService
from backend.owner_contract_files import ownerContractFiles
from backend.owner_property_files import ownerPropertyFiles
from backend.tenant_setup import createTenantSetupService, TenantSetupError
from backend.account_profile import createAccountProfileService, AccountProfileError
from backend.account_closure import createAccountClosureService, AccountClosureError

call(initializeApp)


def _fn134(uid=UNDEFINED, *_extra):
    return call(get(call(getAuth), "getUser", False), uid)
    return UNDEFINED


def _fn135(uid=UNDEFINED, displayName=UNDEFINED, *_extra):
    return call(
        get(call(getAuth), "updateUser", False), uid, obj({"displayName": displayName})
    )
    return UNDEFINED


def _fn136(uid=UNDEFINED, *_extra):
    return call(get(call(getAuth), "updateUser", False), uid, obj({"disabled": True}))
    return UNDEFINED


def _fn137(uid=UNDEFINED, *_extra):
    return call(get(call(getAuth), "updateUser", False), uid, obj({"disabled": False}))
    return UNDEFINED


def _fn138(uid=UNDEFINED, *_extra):
    return call(get(call(getAuth), "revokeRefreshTokens", False), uid)
    return UNDEFINED


accountIdentity = obj(
    {"read": _fn134},
    {"updateName": _fn135},
    {"disable": _fn136},
    {"enable": _fn137},
    {"revoke": _fn138},
)
accountOptions = obj(
    {"region": "asia-south1"},
    {"invoker": "public"},
    {"maxInstances": 3},
    {"timeoutSeconds": 30},
)


def _fn139(request=UNDEFINED, *_extra):
    return call(accountAction, request, "profile", "read")
    return UNDEFINED


readAccountProfile = call(onCall, accountOptions, _fn139)


def _fn140(request=UNDEFINED, *_extra):
    return call(accountAction, request, "profile", "save")
    return UNDEFINED


saveAccountProfile = call(onCall, accountOptions, _fn140)


def _fn141(request=UNDEFINED, *_extra):
    return call(accountAction, request, "closure", "read")
    return UNDEFINED


readAccountClosure = call(onCall, accountOptions, _fn141)


def _fn142(request=UNDEFINED, *_extra):
    return call(accountAction, request, "closure", "close")
    return UNDEFINED


closeAccount = call(onCall, accountOptions, _fn142)


def _fn143(request=UNDEFINED, *_extra):
    return call(accountAction, request, "closure", "list")
    return UNDEFINED


listAccountClosures = call(onCall, accountOptions, _fn143)


def _fn144(request=UNDEFINED, *_extra):
    return call(accountAction, request, "closure", "finish")
    return UNDEFINED


finishAccountClosure = call(onCall, accountOptions, _fn144)


def _fn145(request=UNDEFINED, *_extra):
    return call(accountAction, request, "closure", "restore")
    return UNDEFINED


restoreClosedAccount = call(onCall, accountOptions, _fn145)
tenantSetupOptions = obj(
    {"region": "asia-south1"},
    {"invoker": "public"},
    {"maxInstances": 3},
    {"timeoutSeconds": 30},
)


def _fn146(request=UNDEFINED, *_extra):
    return call(executeTenantSetup, request, "read")
    return UNDEFINED


readTenantSetup = call(onCall, tenantSetupOptions, _fn146)


def _fn147(request=UNDEFINED, *_extra):
    return call(executeTenantSetup, request, "record")
    return UNDEFINED


recordTenantSetup = call(onCall, tenantSetupOptions, _fn147)


def _fn148(request=UNDEFINED, *_extra):
    return call(executeTenantSetup, request, "list")
    return UNDEFINED


listTenantSetupRequests = call(onCall, tenantSetupOptions, _fn148)


def _fn149(request=UNDEFINED, *_extra):
    return call(executeTenantSetup, request, "resolve")
    return UNDEFINED


resolveTenantSetupRequest = call(onCall, tenantSetupOptions, _fn149)
reviewOptions = obj(
    {"region": "asia-south1"},
    {"invoker": "public"},
    {"maxInstances": 3},
    {"timeoutSeconds": 30},
)


def _fn150(request=UNDEFINED, *_extra):
    def _fn151(*_extra):
        return call(
            get(call(reviewService, request), "submit", False),
            (obj() if nullish(_v152 := get(request, "data", False)) else _v152),
        )
        return UNDEFINED

    return call(executeReview, _fn151)
    return UNDEFINED


requestAgreementReview = call(onCall, reviewOptions, _fn150)


def _fn153(request=UNDEFINED, *_extra):
    def _fn154(*_extra):
        return call(
            get(call(reviewService, request), "record", False),
            (obj() if nullish(_v155 := get(request, "data", False)) else _v155),
        )
        return UNDEFINED

    return call(executeReview, _fn154)
    return UNDEFINED


recordAgreementReview = call(onCall, reviewOptions, _fn153)
documentOptions = obj(reviewOptions, {"timeoutSeconds": 120}, {"memory": "256MiB"})


@async_function
async def _fn156(event=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn157(handler=UNDEFINED, *_extra):
        def _fn158(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn159(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn160(path=UNDEFINED, values=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    values,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn159}, {"update": _fn160}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn158)
        return UNDEFINED

    @async_function
    async def _fn161(uid=UNDEFINED, *_extra):
        def _fn162(document=UNDEFINED, *_extra):
            return obj(
                call(get(document, "data", False)),
                {"id": get(document, "id", False)},
                {
                    "updatedAtMs": (
                        0
                        if nullish(
                            _v163 := chain_end(
                                call(
                                    get(
                                        get(
                                            call(get(document, "data", False)),
                                            "updatedAt",
                                            False,
                                        ),
                                        "toMillis",
                                        True,
                                    )
                                )
                            )
                        )
                        else _v163
                    )
                },
            )
            return UNDEFINED

        return call(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(
                                        get(
                                            call(
                                                get(
                                                    call(
                                                        get(
                                                            database,
                                                            "collection",
                                                            False,
                                                        ),
                                                        (
                                                            "users/"
                                                            + string(uid)
                                                            + "/pushDevices"
                                                        ),
                                                    ),
                                                    "orderBy",
                                                    False,
                                                ),
                                                "updatedAt",
                                                "desc",
                                            ),
                                            "limit",
                                            False,
                                        ),
                                        100,
                                    ),
                                    "get",
                                    False,
                                )
                            )
                        )
                    ),
                    "docs",
                    False,
                ),
                "map",
                False,
            ),
            _fn162,
        )
        return UNDEFINED

    def _fn164(path=UNDEFINED, values=UNDEFINED, *_extra):
        return call(
            get(call(get(database, "doc", False), path), "update", False), values
        )
        return UNDEFINED

    def _fn165(uid=UNDEFINED, id=UNDEFINED, *_extra):
        return call(
            get(
                call(
                    get(database, "doc", False),
                    ("users/" + string(uid) + "/pushDevices/" + string(id) + ""),
                ),
                "update",
                False,
            ),
            obj({"enabled": False}),
        )
        return UNDEFINED

    (
        await resolve(
            call(
                deliverBrokerUpdate,
                obj(
                    {"messaging": call(getMessaging)},
                    {
                        "store": obj(
                            {"transaction": _fn157},
                            {"devices": _fn161},
                            {"update": _fn164},
                            {"disableDevice": _fn165},
                        )
                    },
                ),
                get(get(event, "params", False), "brokerUid", False),
                get(get(event, "params", False), "updateId", False),
            )
        )
    )
    return UNDEFINED


sendBrokerUpdatePush = call(
    onDocumentCreated,
    obj(
        {"document": "users/{brokerUid}/updates/{updateId}"},
        {"region": "asia-south1"},
        {"retry": True},
        {"maxInstances": 3},
        {"timeoutSeconds": 120},
    ),
    _fn156,
)
importOptions = obj(
    documentOptions, {"cpu": "gcf_gen1"}, {"memory": "512MiB"}, {"concurrency": 1}
)


def _fn166(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "begin")
    return UNDEFINED


beginAgreementImport = call(onCall, importOptions, _fn166)


def _fn167(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "complete")
    return UNDEFINED


completeAgreementImport = call(onCall, importOptions, _fn167)


def _fn168(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "list")
    return UNDEFINED


listAgreementImports = call(onCall, importOptions, _fn168)


def _fn169(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "read")
    return UNDEFINED


readAgreementImport = call(onCall, importOptions, _fn169)


def _fn170(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "record")
    return UNDEFINED


recordAgreementImport = call(onCall, importOptions, _fn170)


def _fn171(request=UNDEFINED, *_extra):
    return call(executeAgreementImport, request, "beginSigned")
    return UNDEFINED


beginSignedAgreementImport = call(onCall, importOptions, _fn171)


def _fn172(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "list")
    return UNDEFINED


listOwnerProperties = call(onCall, importOptions, _fn172)


def _fn173(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "read")
    return UNDEFINED


readOwnerProperty = call(onCall, importOptions, _fn173)


def _fn174(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "save")
    return UNDEFINED


saveOwnerPropertyStep = call(onCall, importOptions, _fn174)


def _fn175(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "beginPhotos")
    return UNDEFINED


beginOwnerPropertyPhotos = call(onCall, importOptions, _fn175)


def _fn176(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "completePhotos")
    return UNDEFINED


completeOwnerPropertyPhotos = call(onCall, importOptions, _fn176)


def _fn177(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "readPhoto")
    return UNDEFINED


readOwnerPropertyPhoto = call(onCall, importOptions, _fn177)


def _fn178(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "requestPlan")
    return UNDEFINED


requestOwnerPropertyPlan = call(onCall, importOptions, _fn178)


def _fn179(request=UNDEFINED, *_extra):
    return call(executeOwnerProperty, request, "recordCheck")
    return UNDEFINED


recordOwnerPropertyCheck = call(onCall, importOptions, _fn179)


def _fn180(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "beginContract")
    return UNDEFINED


beginOwnerContractUpload = call(onCall, importOptions, _fn180)


def _fn181(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "completeContract")
    return UNDEFINED


completeOwnerContractUpload = call(onCall, importOptions, _fn181)


def _fn182(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "readContract")
    return UNDEFINED


readOwnerContract = call(onCall, importOptions, _fn182)


def _fn183(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "change")
    return UNDEFINED


changeOwnerPropertyLifecycle = call(onCall, importOptions, _fn183)


def _fn184(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "readPublic")
    return UNDEFINED


readPublicOwnerListing = call(onCall, importOptions, _fn184)


def _fn185(request=UNDEFINED, *_extra):
    return call(executeOwnerLifecycle, request, "enquire")
    return UNDEFINED


enquireOwnerListing = call(onCall, importOptions, _fn185)


def _fn186(request=UNDEFINED, *_extra):
    return call(executeTenancy, request, "read")
    return UNDEFINED


readTenancy = call(onCall, documentOptions, _fn186)


def _fn187(request=UNDEFINED, *_extra):
    return call(executeTenancy, request, "record")
    return UNDEFINED


recordTenancyAction = call(onCall, documentOptions, _fn187)


def _fn188(request=UNDEFINED, *_extra):
    return call(executeTenancy, request, "issueCode")
    return UNDEFINED


issueKeyConfirmationCode = call(onCall, reviewOptions, _fn188)


def _fn189(request=UNDEFINED, *_extra):
    return call(executeMoveOut, request, "read")
    return UNDEFINED


readMoveOut = call(onCall, documentOptions, _fn189)


def _fn190(request=UNDEFINED, *_extra):
    return call(executeMoveOut, request, "record")
    return UNDEFINED


recordMoveOutAction = call(onCall, documentOptions, _fn190)


def _fn191(request=UNDEFINED, *_extra):
    return call(executeMoveOut, request, "issueCode")
    return UNDEFINED


issueKeyReturnCode = call(
    onCall,
    obj(reviewOptions, {"cpu": "gcf_gen1"}, {"concurrency": 1}, {"memory": "256MiB"}),
    _fn191,
)


@async_function
async def _fn192(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    def _fn193(*_extra):
        return call(get(FieldValue, "serverTimestamp", False))
        return UNDEFINED

    def _fn194(handler=UNDEFINED, *_extra):
        def _fn195(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn196(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn197(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            def _fn198(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(
                handler, obj({"get": _fn196}, {"set": _fn197}, {"update": _fn198})
            )
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn195)
        return UNDEFINED

    service = call(
        createAgreementRenewalService,
        obj(
            {"auth": get(request, "auth", False)},
            {"store": obj({"timestamp": _fn193}, {"transaction": _fn194})},
        ),
    )
    try:
        return await resolve(
            call(
                get(service, "create", False),
                (obj() if nullish(_v199 := get(request, "data", False)) else _v199),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, RenewalError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Renewal could not be saved. Keep this page open and retry.",
            )
        )
    return UNDEFINED


createAgreementRenewal = call(onCall, reviewOptions, _fn192)


def _fn200(request=UNDEFINED, *_extra):
    return call(executeInspection, request, "list")
    return UNDEFINED


listPropertyInspections = call(onCall, documentOptions, _fn200)


def _fn201(request=UNDEFINED, *_extra):
    return call(executeInspection, request, "begin")
    return UNDEFINED


beginPropertyInspection = call(onCall, documentOptions, _fn201)


def _fn202(request=UNDEFINED, *_extra):
    return call(executeInspection, request, "submit")
    return UNDEFINED


submitPropertyInspection = call(onCall, documentOptions, _fn202)


def _fn203(request=UNDEFINED, *_extra):
    return call(executeInspection, request, "readPhoto")
    return UNDEFINED


readPropertyInspectionPhoto = call(onCall, documentOptions, _fn203)


def _fn204(request=UNDEFINED, *_extra):
    return call(executeInspection, request, "review")
    return UNDEFINED


reviewPropertyInspection = call(onCall, documentOptions, _fn204)


def _fn205(request=UNDEFINED, *_extra):
    return call(executeDocuments, request, "create")
    return UNDEFINED


createDocumentRequest = call(onCall, documentOptions, _fn205)


def _fn206(request=UNDEFINED, *_extra):
    return call(executeDocuments, request, "read")
    return UNDEFINED


readDocumentRequest = call(onCall, documentOptions, _fn206)


def _fn207(request=UNDEFINED, *_extra):
    return call(executeDocuments, request, "record")
    return UNDEFINED


recordDocumentRequest = call(onCall, documentOptions, _fn207)


def _fn208(request=UNDEFINED, *_extra):
    return call(executeDocuments, request, "begin")
    return UNDEFINED


beginDocumentUpload = call(onCall, documentOptions, _fn208)


def _fn209(request=UNDEFINED, *_extra):
    return call(executeDocuments, request, "complete")
    return UNDEFINED


completeDocumentUpload = call(onCall, documentOptions, _fn209)


def _fn210(request=UNDEFINED, *_extra):
    return call(executeRepair, request, "begin")
    return UNDEFINED


beginRepairReport = call(onCall, documentOptions, _fn210)


def _fn211(request=UNDEFINED, *_extra):
    return call(executeRepair, request, "submit")
    return UNDEFINED


submitRepairReport = call(onCall, documentOptions, _fn211)


def _fn212(request=UNDEFINED, *_extra):
    return call(executeRepair, request, "readPhoto")
    return UNDEFINED


readRepairPhoto = call(onCall, obj(documentOptions, {"concurrency": 1}), _fn212)


def _fn213(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "read")
    return UNDEFINED


readRepair = call(onCall, documentOptions, _fn213)


def _fn214(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "fromPhoto")
    return UNDEFINED


createInspectionRepair = call(onCall, documentOptions, _fn214)


def _fn215(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "quote")
    return UNDEFINED


recordRepairQuote = call(onCall, documentOptions, _fn215)


def _fn216(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "approve")
    return UNDEFINED


approveRepairQuote = call(onCall, documentOptions, _fn216)


def _fn217(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "schedule")
    return UNDEFINED


scheduleRepairVisit = call(onCall, documentOptions, _fn217)


def _fn218(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "beginCompletion")
    return UNDEFINED


beginRepairCompletion = call(onCall, documentOptions, _fn218)


def _fn219(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "complete")
    return UNDEFINED


completeRepair = call(onCall, obj(documentOptions, {"concurrency": 1}), _fn219)


def _fn220(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "confirm")
    return UNDEFINED


confirmRepairOutcome = call(onCall, documentOptions, _fn220)


def _fn221(request=UNDEFINED, *_extra):
    return call(executeRepairWorkflow, request, "readFile")
    return UNDEFINED


readRepairEvidence = call(onCall, obj(documentOptions, {"concurrency": 1}), _fn221)


def _fn222(request=UNDEFINED, *_extra):
    return call(executeAccountRole, request, "read")
    return UNDEFINED


readAccountRoles = call(onCall, reviewOptions, _fn222)


def _fn223(request=UNDEFINED, *_extra):
    return call(executeAccountRole, request, "select")
    return UNDEFINED


selectAccountRole = call(onCall, reviewOptions, _fn223)


def _fn224(request=UNDEFINED, *_extra):
    return call(executeAccountRole, request, "add")
    return UNDEFINED


addAccountRole = call(onCall, reviewOptions, _fn224)


def _fn225(request=UNDEFINED, *_extra):
    return call(executeManagerCallback, request, "read")
    return UNDEFINED


readManagerCallback = call(onCall, reviewOptions, _fn225)


def _fn226(request=UNDEFINED, *_extra):
    return call(executeManagerCallback, request, "list")
    return UNDEFINED


listManagerCallbacks = call(onCall, reviewOptions, _fn226)


def _fn227(request=UNDEFINED, *_extra):
    return call(executeManagerCallback, request, "record")
    return UNDEFINED


recordManagerCallback = call(onCall, reviewOptions, _fn227)


def _fn228(request=UNDEFINED, *_extra):
    return call(executeApproval, request, "prepare")
    return UNDEFINED


prepareAgreementApproval = call(onCall, reviewOptions, _fn228)


def _fn229(request=UNDEFINED, *_extra):
    return call(executeApproval, request, "read")
    return UNDEFINED


readAgreementApproval = call(onCall, reviewOptions, _fn229)


def _fn230(request=UNDEFINED, *_extra):
    return call(executeApproval, request, "reply")
    return UNDEFINED


replyToAgreementApproval = call(onCall, reviewOptions, _fn230)
agreementCopyOptions = obj(documentOptions, {"memory": "512MiB"}, {"concurrency": 1})


def _fn231(request=UNDEFINED, *_extra):
    return call(executeAgreementCopy, request, "begin")
    return UNDEFINED


beginAgreementCopyUpload = call(onCall, agreementCopyOptions, _fn231)


def _fn232(request=UNDEFINED, *_extra):
    return call(executeAgreementCopy, request, "complete")
    return UNDEFINED


completeAgreementCopyUpload = call(onCall, agreementCopyOptions, _fn232)


def _fn233(request=UNDEFINED, *_extra):
    return call(executeAgreementCopy, request, "read")
    return UNDEFINED


readAgreementCopy = call(onCall, agreementCopyOptions, _fn233)
razorpayTestId = call(defineSecret, "RAZORPAY_TEST_KEY_ID")
razorpayTestSecret = call(defineSecret, "RAZORPAY_TEST_KEY_SECRET")
razorpayWebhookSecret = call(defineSecret, "RAZORPAY_TEST_WEBHOOK_SECRET")
paymentOptions = obj(
    documentOptions, {"secrets": array([razorpayTestId, razorpayTestSecret])}
)


def _fn234(request=UNDEFINED, *_extra):
    return call(executePayment, request, "quote")
    return UNDEFINED


quoteRentPayment = call(onCall, paymentOptions, _fn234)


def _fn235(request=UNDEFINED, *_extra):
    return call(executePayment, request, "begin")
    return UNDEFINED


beginRentPayment = call(onCall, paymentOptions, _fn235)


def _fn236(request=UNDEFINED, *_extra):
    return call(executePayment, request, "confirm")
    return UNDEFINED


confirmRentPayment = call(onCall, paymentOptions, _fn236)


def _fn237(request=UNDEFINED, *_extra):
    return call(executePayment, request, "reconcile")
    return UNDEFINED


reconcileRentPayment = call(onCall, paymentOptions, _fn237)


@async_function
async def _fn238(request=UNDEFINED, response=UNDEFINED, *_extra):
    if truth(binary("!==", get(request, "method", False), "POST")):
        call(
            get(call(get(response, "status", False), 405), "send", False),
            "POST required",
        )
        return UNDEFINED
    try:
        result = await resolve(
            call(
                get(call(payments, request), "webhook", False),
                get(request, "rawBody", False),
                call(get(request, "get", False), "x-razorpay-signature"),
                call(get(razorpayWebhookSecret, "value", False)),
                call(get(request, "get", False), "x-razorpay-event-id"),
            )
        )
        call(get(call(get(response, "status", False), 200), "json", False), result)
    except Exception as error:
        call(
            get(
                call(
                    get(response, "status", False),
                    (
                        400
                        if truth(
                            (
                                call(
                                    get(
                                        array(
                                            ["permission-denied", "invalid-argument"]
                                        ),
                                        "includes",
                                        False,
                                    ),
                                    get(error, "code", False),
                                )
                                if truth(
                                    _v239 := binary("instanceof", error, PaymentError)
                                )
                                else _v239
                            )
                        )
                        else 503
                    ),
                ),
                "json",
                False,
            ),
            obj({"error": "Webhook not confirmed"}),
        )
    return UNDEFINED


razorpayTestWebhook = call(
    onRequest,
    obj(
        paymentOptions,
        {
            "secrets": array(
                [Spread(get(paymentOptions, "secrets", False)), razorpayWebhookSecret]
            )
        },
    ),
    _fn238,
)
from backend.email_functions import (
    requestEmailOtp,
    verifyEmailOtp,
    requestProfileEmailOtp,
    verifyProfileEmailOtp,
    requestAccountEmailOtp,
    verifyAccountEmailOtp,
)
from backend.tk2_callables import tk2ConfirmVisit, tk2FinalizeFile, tk2Preview
