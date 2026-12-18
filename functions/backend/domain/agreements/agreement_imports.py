"""Python port of agreement-imports.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.accounts.verified_phone import verifiedPhone


class AgreementImportError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(AgreementImportError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), value)
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


safe = _fn2


def _fn4(value=UNDEFINED, *_extra):
    return call(
        get(
            call(
                get(call(createHash, "sha256"), "update", False),
                call(get(JSON, "stringify", False), value),
            ),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


digest = _fn4
maxBytes = binary("*", binary("*", 20, 1024), 1024)
stages = array(["received", "stamp_preparing", "ready_to_sign", "signing", "completed"])


def validateImportFiles(value=UNDEFINED, *_extra):
    call(
        requireValue,
        (
            binary("<=", get(value, "length", False), 40)
            if truth(
                _v6 := (
                    binary(">", get(value, "length", False), 0)
                    if truth(_v5 := call(get(Array, "isArray", False), value))
                    else _v5
                )
            )
            else _v6
        ),
        "Add one PDF or one photo for each page.",
        "invalid-argument",
    )

    def _fn7(file=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(safe, get(file, "sha256", False))
                if truth(
                    _v12 := (
                        binary("<=", get(file, "size", False), maxBytes)
                        if truth(
                            _v11 := (
                                binary(">", get(file, "size", False), 0)
                                if truth(
                                    _v10 := (
                                        call(
                                            get(Number, "isSafeInteger", False),
                                            get(file, "size", False),
                                        )
                                        if truth(
                                            _v9 := (
                                                call(
                                                    get(
                                                        array(
                                                            [
                                                                "application/pdf",
                                                                "image/jpeg",
                                                                "image/png",
                                                            ]
                                                        ),
                                                        "includes",
                                                        False,
                                                    ),
                                                    get(file, "contentType", False),
                                                )
                                                if truth(_v8 := file)
                                                else _v8
                                            )
                                        )
                                        else _v9
                                    )
                                )
                                else _v10
                            )
                        )
                        else _v11
                    )
                )
                else _v12
            ),
            "Choose readable JPG, PNG or PDF pages up to 20 MB in total.",
            "invalid-argument",
        )
        return obj(
            {"contentType": get(file, "contentType", False)},
            {"size": get(file, "size", False)},
            {"sha256": get(file, "sha256", False)},
        )
        return UNDEFINED

    files = call(get(value, "map", False), _fn7)

    def _fn13(total=UNDEFINED, file=UNDEFINED, *_extra):
        return binary("+", total, get(file, "size", False))
        return UNDEFINED

    def _fn14(file=UNDEFINED, *_extra):
        return binary("===", get(file, "contentType", False), "application/pdf")
        return UNDEFINED

    call(
        requireValue,
        (
            (
                _v15
                if truth(_v15 := unary("!", call(get(files, "some", False), _fn14)))
                else binary("===", get(files, "length", False), 1)
            )
            if truth(
                _v16 := binary(
                    "<=", call(get(files, "reduce", False), _fn13, 0), maxBytes
                )
            )
            else _v16
        ),
        "Use a single PDF, or photos only. Keep the total within 20 MB.",
        "invalid-argument",
    )

    def _fn17(file=UNDEFINED, *_extra):
        return get(file, "sha256", False)
        return UNDEFINED

    call(
        requireValue,
        binary(
            "===",
            get(construct(Set, call(get(files, "map", False), _fn17)), "size", False),
            get(files, "length", False),
        ),
        "The same page was added twice. Remove the duplicate.",
        "invalid-argument",
    )
    return files
    return UNDEFINED


def validateImportSigners(value=UNDEFINED, *_extra):
    call(
        requireValue,
        (
            binary("<=", get(value, "length", False), 40)
            if truth(
                _v19 := (
                    binary(">=", get(value, "length", False), 2)
                    if truth(_v18 := call(get(Array, "isArray", False), value))
                    else _v18
                )
            )
            else _v19
        ),
        "Add everyone who will sign, including an owner and a tenant.",
        "invalid-argument",
    )

    def _fn20(person=UNDEFINED, *_extra):
        name = (
            call(get(get(person, "name", False), "trim", False))
            if truth(
                binary(
                    "===",
                    unary("typeof", chain_end(get(person, "name", True))),
                    "string",
                )
            )
            else ""
        )
        phone = (
            call(
                get(get(person, "phone", False), "replace", False),
                Regex("[\\s()-]", "g"),
                "",
            )
            if truth(
                binary(
                    "===",
                    unary("typeof", chain_end(get(person, "phone", True))),
                    "string",
                )
            )
            else ""
        )
        call(
            requireValue,
            (
                call(
                    get(array(["owner", "tenant", "witness"]), "includes", False),
                    get(person, "role", False),
                )
                if truth(
                    _v23 := (
                        call(
                            get(Regex("^\\+[1-9]\\d{7,14}$", ""), "test", False), phone
                        )
                        if truth(
                            _v22 := (
                                binary("<=", get(name, "length", False), 100)
                                if truth(
                                    _v21 := binary(">=", get(name, "length", False), 2)
                                )
                                else _v21
                            )
                        )
                        else _v22
                    )
                )
                else _v23
            ),
            "Give each signer a name, role and complete mobile number.",
            "invalid-argument",
        )
        return obj(
            {"name": name}, {"phone": phone}, {"role": get(person, "role", False)}
        )
        return UNDEFINED

    signers = call(get(value, "map", False), _fn20)

    def _fn24(person=UNDEFINED, *_extra):
        return binary("===", get(person, "role", False), "owner")
        return UNDEFINED

    def _fn25(person=UNDEFINED, *_extra):
        return binary("===", get(person, "role", False), "tenant")
        return UNDEFINED

    def _fn27(person=UNDEFINED, *_extra):
        return get(person, "phone", False)
        return UNDEFINED

    call(
        requireValue,
        (
            binary(
                "===",
                get(
                    construct(Set, call(get(signers, "map", False), _fn27)),
                    "size",
                    False,
                ),
                get(signers, "length", False),
            )
            if truth(
                _v28 := (
                    call(get(signers, "some", False), _fn25)
                    if truth(_v26 := call(get(signers, "some", False), _fn24))
                    else _v26
                )
            )
            else _v28
        ),
        "Add at least one owner and tenant, with a different number for each signer.",
        "invalid-argument",
    )
    return signers
    return UNDEFINED


def createAgreementImportService(_arg29=UNDEFINED, *_extra):
    _v30 = _arg29
    auth = get(_v30, "auth")
    store = get(_v30, "store")
    files = get(_v30, "files")
    _v31 = get(_v30, "now")
    if _v31 is UNDEFINED:
        _v31 = get(Date, "now", False)
    now = _v31

    @async_function
    async def profile(transaction=UNDEFINED, admin=UNDEFINED, *_extra):
        if admin is UNDEFINED:
            admin = False
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        person = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                (
                    chain_end(
                        call(
                            get(get(person, "roles", False), "includes", True), "admin"
                        )
                    )
                    if truth(admin)
                    else (
                        binary(
                            "===",
                            call(verifiedPhone, auth),
                            get(person, "phone", False),
                        )
                        if truth(
                            _v34 := (
                                binary(
                                    "===",
                                    get(person, "approvalStatus", False),
                                    "approved",
                                )
                                if truth(
                                    _v33 := chain_end(
                                        call(
                                            get(
                                                get(person, "roles", False),
                                                "includes",
                                                True,
                                            ),
                                            "broker",
                                        )
                                    )
                                )
                                else _v33
                            )
                        )
                        else _v34
                    )
                )
                if truth(
                    _v35 := (
                        binary("!==", get(person, "paused", False), True)
                        if truth(_v32 := person)
                        else _v32
                    )
                )
                else _v35
            ),
            (
                "Only the active TrustKeyper team can update signing progress."
                if truth(admin)
                else "An approved, phone-verified broker is required."
            ),
            "permission-denied",
        )
        return person
        return UNDEFINED

    @async_function
    async def access(
        transaction=UNDEFINED, requestId=UNDEFINED, admin=UNDEFINED, *_extra
    ):
        if admin is UNDEFINED:
            admin = False
        call(
            requireValue,
            call(safe, requestId),
            "Choose a saved signing request.",
            "invalid-argument",
        )
        person = await resolve(call(profile, transaction, admin))
        request = await resolve(
            call(
                get(transaction, "get", False),
                ("agreementImports/" + string(requestId) + ""),
            )
        )
        call(
            requireValue,
            (
                (
                    _v36
                    if truth(
                        _v36 := call(
                            get(get(person, "roles", False), "includes", False), "admin"
                        )
                    )
                    else binary(
                        "===", get(request, "brokerUid", False), get(auth, "uid", False)
                    )
                )
                if truth(_v37 := request)
                else _v37
            ),
            "This private agreement is not available to this account.",
            "permission-denied",
        )
        return request
        return UNDEFINED

    def event(
        transaction=UNDEFINED,
        requestId=UNDEFINED,
        revision=UNDEFINED,
        action=UNDEFINED,
        detail=UNDEFINED,
        *_extra,
    ):
        if detail is UNDEFINED:
            detail = obj()
        value = obj(
            {"actorUid": get(auth, "uid", False)},
            {"action": action},
            {"revision": revision},
            detail,
            {"createdAtMs": call(now)},
        )
        call(
            get(transaction, "set", False),
            (
                "agreementImports/"
                + string(requestId)
                + "/events/"
                + string(revision)
                + ""
            ),
            value,
        )
        call(
            get(transaction, "set", False),
            (
                "adminAuditLogs/import-"
                + string(requestId)
                + "-"
                + string(revision)
                + ""
            ),
            value,
        )
        return UNDEFINED

    @async_function
    async def _fn38(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                    get(input, "operationId", False),
                )
                if truth(
                    _v39 := binary(
                        "===",
                        unary("typeof", get(input, "operationId", False)),
                        "string",
                    )
                )
                else _v39
            ),
            "Keep this form open and retry.",
            "invalid-argument",
        )
        specs = call(validateImportFiles, get(input, "files", False))
        signers = call(validateImportSigners, get(input, "signers", False))
        call(
            requireValue,
            binary("===", get(input, "pagesReviewed", False), True),
            "Review every page before sending.",
            "invalid-argument",
        )
        requestId = call(
            digest,
            array(
                [chain_end(get(auth, "uid", True)), get(input, "operationId", False)]
            ),
        )
        uploadId = call(digest, array([requestId, "source"]))
        payloadDigest = call(digest, array([specs, signers, True]))

        @async_function
        async def _fn40(transaction=UNDEFINED, *_extra):
            (await resolve(call(profile, transaction)))
            existing = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImports/" + string(requestId) + ""),
                )
            )
            grant = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImportUploads/" + string(uploadId) + ""),
                )
            )
            if truth(existing):
                call(
                    requireValue,
                    (
                        binary(
                            "===", get(existing, "payloadDigest", False), payloadDigest
                        )
                        if truth(
                            _v41 := binary(
                                "===",
                                get(existing, "brokerUid", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v41
                    ),
                    "This send attempt belongs to different pages or people. Reopen it.",
                    "already-exists",
                )
                call(
                    requireValue,
                    (
                        _v42
                        if truth(
                            _v42 := binary(
                                "!==", get(existing, "status", False), "uploading"
                            )
                        )
                        else binary(
                            ">", chain_end(get(grant, "expiresAtMs", True)), call(now)
                        )
                    ),
                    "The upload expired. Start a new send attempt.",
                )

                def _fn43(_=UNDEFINED, index=UNDEFINED, *_extra):
                    return (
                        "agreementImportUploads/"
                        + string(get(auth, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/"
                        + string(index)
                        + ""
                    )
                    return UNDEFINED

                return obj(
                    {"requestId": requestId},
                    {"uploadId": uploadId},
                    {
                        "completed": binary(
                            "!==", get(existing, "status", False), "uploading"
                        )
                    },
                    {"paths": call(get(specs, "map", False), _fn43)},
                )
            limits = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImportLimits/" + string(get(auth, "uid", False)) + ""),
                )
            )
            count = (
                get(limits, "count", False)
                if truth(
                    binary(
                        ">", chain_end(get(limits, "windowEndsAtMs", True)), call(now)
                    )
                )
                else 0
            )
            call(
                requireValue,
                binary("<", count, 20),
                "Too many agreement requests. Try again in an hour.",
                "resource-exhausted",
            )
            call(
                get(transaction, "set", False),
                ("agreementImportLimits/" + string(get(auth, "uid", False)) + ""),
                obj(
                    {"count": binary("+", count, 1)},
                    {
                        "windowEndsAtMs": (
                            get(limits, "windowEndsAtMs", False)
                            if truth(
                                binary(
                                    ">",
                                    chain_end(get(limits, "windowEndsAtMs", True)),
                                    call(now),
                                )
                            )
                            else binary("+", call(now), 3600000)
                        )
                    },
                ),
            )
            call(
                get(transaction, "set", False),
                ("agreementImports/" + string(requestId) + ""),
                obj(
                    {"brokerUid": get(auth, "uid", False)},
                    {"purpose": "sign_only"},
                    {"signers": signers},
                    {"payloadDigest": payloadDigest},
                    {"status": "uploading"},
                    {"revision": 1},
                    {"createdAtMs": call(now)},
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                ("agreementImportUploads/" + string(uploadId) + ""),
                obj(
                    {"uid": get(auth, "uid", False)},
                    {"requestId": requestId},
                    {"kind": "source"},
                    {"specs": specs},
                    {"status": "uploading"},
                    {"expiresAtMs": binary("+", call(now), 3600000)},
                    {"payloadDigest": payloadDigest},
                ),
            )

            def _fn44(_=UNDEFINED, index=UNDEFINED, *_extra):
                return (
                    "agreementImportUploads/"
                    + string(get(auth, "uid", False))
                    + "/"
                    + string(uploadId)
                    + "/"
                    + string(index)
                    + ""
                )
                return UNDEFINED

            return obj(
                {"requestId": requestId},
                {"uploadId": uploadId},
                {"completed": False},
                {"paths": call(get(specs, "map", False), _fn44)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn40)
        return UNDEFINED

    @async_function
    async def _fn45(_arg46=UNDEFINED, *_extra):
        _v47 = _arg46
        uploadId = get(_v47, "uploadId")
        call(
            requireValue,
            call(safe, uploadId),
            "Choose the current upload.",
            "invalid-argument",
        )

        @async_function
        async def _fn48(transaction=UNDEFINED, *_extra):
            call(
                requireValue,
                chain_end(get(auth, "uid", True)),
                "Log in again.",
                "unauthenticated",
            )
            grant = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImportUploads/" + string(uploadId) + ""),
                )
            )
            call(
                requireValue,
                binary(
                    "===", chain_end(get(grant, "uid", True)), get(auth, "uid", False)
                ),
                "This upload belongs to another account.",
                "permission-denied",
            )
            request = await resolve(
                call(
                    access,
                    transaction,
                    get(grant, "requestId", False),
                    binary("===", get(grant, "kind", False), "signed"),
                )
            )
            if truth(binary("===", get(grant, "status", False), "completed")):
                return obj({"grant": grant}, {"request": request}, {"completed": True})
            call(
                requireValue,
                (
                    binary(">", get(grant, "expiresAtMs", False), call(now))
                    if truth(
                        _v49 := binary("===", get(grant, "status", False), "uploading")
                    )
                    else _v49
                ),
                "This upload expired. Reopen the request.",
            )
            call(
                requireValue,
                (
                    binary("===", get(request, "status", False), "uploading")
                    if truth(binary("===", get(grant, "kind", False), "source"))
                    else (
                        binary(
                            "===",
                            get(request, "revision", False),
                            get(grant, "requestRevision", False),
                        )
                        if truth(
                            _v50 := binary(
                                "===", get(request, "status", False), "signing"
                            )
                        )
                        else _v50
                    )
                ),
                "Signing progress changed. Refresh before uploading.",
                "aborted",
            )
            return obj({"grant": grant}, {"request": request}, {"completed": False})
            return UNDEFINED

        context = await resolve(call(get(store, "transaction", False), _fn48))
        if truth(get(context, "completed", False)):
            return obj(
                {"requestId": get(get(context, "grant", False), "requestId", False)},
                {"ready": True},
            )
        file = await resolve(
            call(get(files, "snapshot", False), get(context, "grant", False), uploadId)
        )

        @async_function
        async def _fn51(transaction=UNDEFINED, *_extra):
            grant = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImportUploads/" + string(uploadId) + ""),
                )
            )
            request = await resolve(
                call(
                    access,
                    transaction,
                    get(get(context, "grant", False), "requestId", False),
                    binary(
                        "===",
                        get(get(context, "grant", False), "kind", False),
                        "signed",
                    ),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(grant, "payloadDigest", False),
                        get(get(context, "grant", False), "payloadDigest", False),
                    )
                    if truth(
                        _v52 := binary(
                            "===",
                            chain_end(get(grant, "uid", True)),
                            get(auth, "uid", False),
                        )
                    )
                    else _v52
                ),
                "This upload changed. Reopen it.",
                "aborted",
            )
            if truth(binary("===", get(grant, "status", False), "completed")):
                return obj(
                    {"requestId": get(grant, "requestId", False)}, {"ready": True}
                )
            call(
                requireValue,
                (
                    (
                        binary("===", get(request, "status", False), "uploading")
                        if truth(binary("===", get(grant, "kind", False), "source"))
                        else (
                            binary(
                                "===",
                                get(request, "revision", False),
                                get(grant, "requestRevision", False),
                            )
                            if truth(
                                _v53 := binary(
                                    "===", get(request, "status", False), "signing"
                                )
                            )
                            else _v53
                        )
                    )
                    if truth(
                        _v54 := binary(">", get(grant, "expiresAtMs", False), call(now))
                    )
                    else _v54
                ),
                "Signing progress changed. Refresh before uploading.",
                "aborted",
            )
            call(
                requireValue,
                (
                    _v55
                    if truth(_v55 := binary("!==", get(grant, "kind", False), "signed"))
                    else binary(
                        "!==",
                        get(file, "sha256", False),
                        get(get(request, "sourceFile", False), "sha256", False),
                    )
                ),
                "The original uploaded pages are not a completed signed agreement.",
                "invalid-argument",
            )
            revision = binary("+", get(request, "revision", False), 1)
            call(
                get(transaction, "update", False),
                ("agreementImports/" + string(get(grant, "requestId", False)) + ""),
                obj(
                    {"revision": revision},
                    {
                        "status": (
                            "received"
                            if truth(binary("===", get(grant, "kind", False), "source"))
                            else "completed"
                        )
                    },
                    {
                        (
                            "sourceFile"
                            if truth(binary("===", get(grant, "kind", False), "source"))
                            else "signedFile"
                        ): file
                    },
                    (
                        obj({"pageCount": get(file, "pageCount", False)})
                        if truth(binary("===", get(grant, "kind", False), "source"))
                        else obj({"completedAtMs": call(now)})
                    ),
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "update", False),
                ("agreementImportUploads/" + string(uploadId) + ""),
                obj({"status": "completed"}),
            )
            call(
                event,
                transaction,
                get(grant, "requestId", False),
                revision,
                (
                    "signing_pages_received"
                    if truth(binary("===", get(grant, "kind", False), "source"))
                    else "signed_original_published"
                ),
                obj(
                    {"sha256": get(file, "sha256", False)},
                    {"pageCount": get(file, "pageCount", False)},
                    (
                        obj(
                            {"originalChecked": True},
                            {"allPartiesSigned": True},
                            {"checkedByUid": get(grant, "uid", False)},
                        )
                        if truth(binary("===", get(grant, "kind", False), "signed"))
                        else obj()
                    ),
                ),
            )
            return obj({"requestId": get(grant, "requestId", False)}, {"ready": True})
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn51))

        def _fn56(*_extra):
            pass
            return UNDEFINED

        (
            await resolve(
                call(
                    get(
                        call(
                            get(files, "cleanup", False),
                            get(context, "grant", False),
                            uploadId,
                        ),
                        "catch",
                        False,
                    ),
                    _fn56,
                )
            )
        )
        return result
        return UNDEFINED

    @async_function
    async def _fn57(*_extra):
        def _fn58(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn59(error=UNDEFINED, *_extra):
                if truth(binary("!==", get(error, "code", False), "permission-denied")):
                    raise as_exception(error)
                return call(profile, transaction)
                return UNDEFINED

            return call(get(call(profile, transaction, True), "catch", False), _fn59)
            return UNDEFINED

        person = await resolve(call(get(store, "transaction", False), _fn58))
        result = await resolve(
            call(
                get(store, "list", False),
                "agreementImports",
                (
                    None
                    if truth(
                        call(
                            get(get(person, "roles", False), "includes", False), "admin"
                        )
                    )
                    else get(auth, "uid", False)
                ),
                100,
            )
        )

        def _fn60(item=UNDEFINED, *_extra):
            return binary("!==", get(item, "status", False), "uploading")
            return UNDEFINED

        def _fn61(_arg62=UNDEFINED, *_extra):
            _v63 = _arg62
            sourceFile = get(_v63, "sourceFile")
            signedFile = get(_v63, "signedFile")
            payloadDigest = get(_v63, "payloadDigest")
            item = object_without(_v63, ["sourceFile", "signedFile", "payloadDigest"])
            return obj(
                item,
                {"hasSource": unary("!", unary("!", sourceFile))},
                {"hasSigned": unary("!", unary("!", signedFile))},
            )
            return UNDEFINED

        return obj(
            {
                "requests": call(
                    get(call(get(result, "filter", False), _fn60), "map", False), _fn61
                )
            }
        )
        return UNDEFINED

    @async_function
    async def _fn64(_arg65=UNDEFINED, *_extra):
        _v66 = _arg65
        requestId = get(_v66, "requestId")
        _v67 = get(_v66, "signed")
        if _v67 is UNDEFINED:
            _v67 = False
        signed = _v67

        @async_function
        async def _fn68(transaction=UNDEFINED, *_extra):
            call(
                requireValue,
                chain_end(get(auth, "uid", True)),
                "Log in again.",
                "unauthenticated",
            )
            person = await resolve(
                call(
                    get(transaction, "get", False),
                    ("users/" + string(get(auth, "uid", False)) + ""),
                )
            )
            return call(
                access,
                transaction,
                requestId,
                binary(
                    "===",
                    chain_end(
                        call(get(get(person, "roles", True), "includes", True), "admin")
                    ),
                    True,
                ),
            )
            return UNDEFINED

        request = await resolve(call(get(store, "transaction", False), _fn68))
        file = (
            get(request, "signedFile", False)
            if truth(signed)
            else get(request, "sourceFile", False)
        )
        call(
            requireValue,
            (
                (
                    _v69
                    if truth(_v69 := unary("!", signed))
                    else binary("===", get(request, "status", False), "completed")
                )
                if truth(_v70 := file)
                else _v70
            ),
            "This copy is not ready.",
            "not-found",
        )
        return obj(
            {"requestId": requestId},
            {"signed": signed},
            file,
            {"base64": (await resolve(call(get(files, "read", False), file)))},
        )
        return UNDEFINED

    @async_function
    async def _fn71(_arg72=UNDEFINED, *_extra):
        _v73 = _arg72
        requestId = get(_v73, "requestId")
        revision = get(_v73, "revision")
        status = get(_v73, "status")
        reference = get(_v73, "reference")
        note = get(_v73, "note")
        call(
            requireValue,
            (
                binary("<=", get(note, "length", False), 1000)
                if truth(
                    _v78 := (
                        binary("===", unary("typeof", note), "string")
                        if truth(
                            _v77 := (
                                binary("<=", get(reference, "length", False), 200)
                                if truth(
                                    _v76 := (
                                        binary(
                                            ">=",
                                            get(
                                                call(get(reference, "trim", False)),
                                                "length",
                                                False,
                                            ),
                                            3,
                                        )
                                        if truth(
                                            _v75 := (
                                                binary(
                                                    "===",
                                                    unary("typeof", reference),
                                                    "string",
                                                )
                                                if truth(
                                                    _v74 := call(
                                                        get(
                                                            Number,
                                                            "isSafeInteger",
                                                            False,
                                                        ),
                                                        revision,
                                                    )
                                                )
                                                else _v74
                                            )
                                        )
                                        else _v75
                                    )
                                )
                                else _v76
                            )
                        )
                        else _v77
                    )
                )
                else _v78
            ),
            "Record the actual processing reference and a short note.",
            "invalid-argument",
        )

        @async_function
        async def _fn79(transaction=UNDEFINED, *_extra):
            request = await resolve(call(access, transaction, requestId, True))
            call(
                requireValue,
                binary("===", get(request, "revision", False), revision),
                "Another team member updated this request. Refresh.",
                "aborted",
            )
            current = call(get(stages, "indexOf", False), get(request, "status", False))
            call(
                requireValue,
                (
                    binary("===", get(stages, binary("+", current, 1), False), status)
                    if truth(
                        _v81 := (
                            binary("<", current, 3)
                            if truth(_v80 := binary(">=", current, 0))
                            else _v80
                        )
                    )
                    else _v81
                ),
                "Record the next actual stage. A signed original is required to finish.",
            )
            call(
                get(transaction, "update", False),
                ("agreementImports/" + string(requestId) + ""),
                obj(
                    {"status": status},
                    {"revision": binary("+", revision, 1)},
                    {"processingReference": call(get(reference, "trim", False))},
                    {"teamNote": call(get(note, "trim", False))},
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                event,
                transaction,
                requestId,
                binary("+", revision, 1),
                status,
                obj(
                    {"reference": call(get(reference, "trim", False))},
                    {"note": call(get(note, "trim", False))},
                ),
            )
            return obj(
                {"requestId": requestId},
                {"revision": binary("+", revision, 1)},
                {"status": status},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn79)
        return UNDEFINED

    @async_function
    async def _fn82(_arg83=UNDEFINED, *_extra):
        _v84 = _arg83
        requestId = get(_v84, "requestId")
        revision = get(_v84, "revision")
        operationId = get(_v84, "operationId")
        file = get(_v84, "file")
        allPartiesSigned = get(_v84, "allPartiesSigned")
        originalChecked = get(_v84, "originalChecked")
        specs = call(validateImportFiles, array([file]))
        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), operationId)
                if truth(
                    _v88 := (
                        binary("===", unary("typeof", operationId), "string")
                        if truth(
                            _v87 := (
                                binary("===", originalChecked, True)
                                if truth(
                                    _v86 := (
                                        binary("===", allPartiesSigned, True)
                                        if truth(
                                            _v85 := binary(
                                                "===",
                                                get(
                                                    get(specs, 0, False),
                                                    "contentType",
                                                    False,
                                                ),
                                                "application/pdf",
                                            )
                                        )
                                        else _v85
                                    )
                                )
                                else _v86
                            )
                        )
                        else _v87
                    )
                )
                else _v88
            ),
            "Review the genuine externally signed PDF and confirm all signatures and stamp details.",
            "invalid-argument",
        )
        uploadId = call(
            digest,
            array(
                [requestId, chain_end(get(auth, "uid", True)), operationId, "signed"]
            ),
        )
        payloadDigest = call(digest, array([specs, requestId, revision]))

        @async_function
        async def _fn89(transaction=UNDEFINED, *_extra):
            request = await resolve(call(access, transaction, requestId, True))
            existing = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementImportUploads/" + string(uploadId) + ""),
                )
            )
            if truth(existing):
                call(
                    requireValue,
                    (
                        binary(
                            "===", get(existing, "payloadDigest", False), payloadDigest
                        )
                        if truth(
                            _v90 := binary(
                                "===",
                                get(existing, "uid", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v90
                    ),
                    "Use the same PDF for this retry.",
                    "already-exists",
                )
                call(
                    requireValue,
                    (
                        _v91
                        if truth(
                            _v91 := binary(
                                "===", get(existing, "status", False), "completed"
                            )
                        )
                        else binary(">", get(existing, "expiresAtMs", False), call(now))
                    ),
                    "This upload expired.",
                )
                return obj(
                    {"uploadId": uploadId},
                    {
                        "completed": binary(
                            "===", get(existing, "status", False), "completed"
                        )
                    },
                    {
                        "paths": array(
                            [
                                (
                                    "agreementImportUploads/"
                                    + string(get(auth, "uid", False))
                                    + "/"
                                    + string(uploadId)
                                    + "/0"
                                )
                            ]
                        )
                    },
                )
            call(
                requireValue,
                (
                    binary("===", get(request, "revision", False), revision)
                    if truth(
                        _v92 := binary("===", get(request, "status", False), "signing")
                    )
                    else _v92
                ),
                "Complete actual signing before publishing the original.",
                "aborted",
            )
            call(
                requireValue,
                binary(
                    "!==",
                    get(get(specs, 0, False), "sha256", False),
                    get(get(request, "sourceFile", False), "sha256", False),
                ),
                "Select the completed signed original, not the originally submitted pages.",
                "invalid-argument",
            )
            call(
                get(transaction, "set", False),
                ("agreementImportUploads/" + string(uploadId) + ""),
                obj(
                    {"uid": get(auth, "uid", False)},
                    {"requestId": requestId},
                    {"kind": "signed"},
                    {"specs": specs},
                    {"requestRevision": revision},
                    {"status": "uploading"},
                    {"expiresAtMs": binary("+", call(now), 3600000)},
                    {"payloadDigest": payloadDigest},
                ),
            )
            return obj(
                {"uploadId": uploadId},
                {"completed": False},
                {
                    "paths": array(
                        [
                            (
                                "agreementImportUploads/"
                                + string(get(auth, "uid", False))
                                + "/"
                                + string(uploadId)
                                + "/0"
                            )
                        ]
                    )
                },
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn89)
        return UNDEFINED

    return obj(
        {"begin": _fn38},
        {"complete": _fn45},
        {"list": _fn57},
        {"read": _fn64},
        {"record": _fn71},
        {"beginSigned": _fn82},
    )
    return UNDEFINED
