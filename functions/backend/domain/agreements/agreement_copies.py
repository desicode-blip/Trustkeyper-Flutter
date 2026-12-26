"""Python port of agreement-copies.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *
from backend.shared.crypto import createHash, randomUUID
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_approvals import (
    approvalDigest,
    approvalRoundId,
)
from backend.domain.agreements.agreement_review import reviewSnapshot


class AgreementCopyError(DomainError):
    pass


def _fn1(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), value)
        if truth(_v2 := binary("===", unary("typeof", value), "string"))
        else _v2
    )
    return UNDEFINED


safe = _fn1


def _fn3(value=UNDEFINED, *_extra):
    return call(
        get(
            call(get(call(createHash, "sha256"), "update", False), value),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


hash = _fn3


def _fn4(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(AgreementCopyError, code, message))
    return UNDEFINED


requireValue = _fn4


def createAgreementCopyService(_arg5=UNDEFINED, *_extra):
    _v6 = _arg5
    store = get(_v6, "store")
    files = get(_v6, "files")
    auth = get(_v6, "auth")
    _v7 = get(_v6, "now")
    if _v7 is UNDEFINED:
        _v7 = get(Date, "now", False)
    now = _v7
    _v8 = get(_v6, "eventId")
    if _v8 is UNDEFINED:
        _v8 = randomUUID
    eventId = _v8

    @async_function
    async def admin(transaction=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        profile = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                binary("!==", get(profile, "paused", False), True)
                if truth(
                    _v9 := chain_end(
                        call(
                            get(get(profile, "roles", True), "includes", True), "admin"
                        )
                    )
                )
                else _v9
            ),
            "Only the agreement team can publish a copy.",
            "permission-denied",
        )
        return UNDEFINED

    @async_function
    async def context(
        transaction=UNDEFINED, agreementId=UNDEFINED, revision=UNDEFINED, *_extra
    ):
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(agreementId) + ""),
            )
        )
        call(
            requireValue,
            (
                call(
                    get(array(["reviewed", "signed_copy_received"]), "includes", False),
                    get(agreement, "status", False),
                )
                if truth(
                    _v11 := (
                        binary("===", get(agreement, "revision", False), revision)
                        if truth(_v10 := agreement)
                        else _v10
                    )
                )
                else _v11
            ),
            "Review this exact agreement version before publishing a copy.",
        )
        snapshot = call(reviewSnapshot, agreement)
        digest = call(approvalDigest, snapshot)
        call(
            requireValue,
            (
                binary("===", get(agreement, "lastReviewRevision", False), revision)
                if truth(
                    _v12 := binary("===", get(agreement, "reviewDigest", False), digest)
                )
                else _v12
            ),
            "The reviewed terms changed. Request a new review.",
        )
        round = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "agreementApprovalRounds/"
                    + string(call(approvalRoundId, agreementId, revision))
                    + ""
                ),
            )
        )

        def _fn13(person=UNDEFINED, *_extra):
            return obj(person, {"role": "owner"})
            return UNDEFINED

        def _fn14(person=UNDEFINED, *_extra):
            return obj(person, {"role": "tenant"})
            return UNDEFINED

        people = array(
            [
                Spread(call(get(get(snapshot, "owners", False), "map", False), _fn13)),
                Spread(call(get(get(snapshot, "tenants", False), "map", False), _fn14)),
            ]
        )

        def _fn15(person=UNDEFINED, *_extra):
            reply = chain_end(
                get(get(round, "replies", False), get(person, "id", False), True)
            )
            return (
                call(safe, get(reply, "actorUid", False))
                if truth(
                    _v18 := (
                        binary("===", get(reply, "digest", False), digest)
                        if truth(
                            _v17 := (
                                binary("===", get(reply, "revision", False), revision)
                                if truth(
                                    _v16 := binary(
                                        "===",
                                        chain_end(get(reply, "status", True)),
                                        "agreed",
                                    )
                                )
                                else _v16
                            )
                        )
                        else _v17
                    )
                )
                else _v18
            )
            return UNDEFINED

        call(
            requireValue,
            (
                call(get(people, "every", False), _fn15)
                if truth(
                    _v19 := binary("===", chain_end(get(round, "digest", True)), digest)
                )
                else _v19
            ),
            "Every owner and tenant must reply to this exact version.",
        )

        def _fn20(person=UNDEFINED, *_extra):
            return obj(
                {"id": get(person, "id", False)},
                {"name": get(person, "name", False)},
                {"role": get(person, "role", False)},
                {"phone": get(person, "phone", False)},
                {
                    "uid": get(
                        get(
                            get(round, "replies", False),
                            get(person, "id", False),
                            False,
                        ),
                        "actorUid",
                        False,
                    )
                },
            )
            return UNDEFINED

        return obj(
            {"agreement": agreement},
            {"digest": digest},
            {"people": call(get(people, "map", False), _fn20)},
        )
        return UNDEFINED

    def audit(
        transaction=UNDEFINED,
        agreementId=UNDEFINED,
        revision=UNDEFINED,
        action=UNDEFINED,
        metadata=UNDEFINED,
        *_extra,
    ):
        id = call(eventId)
        record = obj(
            {"actorUid": get(auth, "uid", False)},
            {"revision": revision},
            {"action": action},
            {"createdAtMs": call(now)},
            metadata,
        )
        call(
            get(transaction, "set", False),
            ("agreements/" + string(agreementId) + "/events/" + string(id) + ""),
            record,
        )
        call(
            get(transaction, "set", False),
            ("adminAuditLogs/" + string(id) + ""),
            obj(record, {"targetPath": ("agreements/" + string(agreementId) + "")}),
        )
        return UNDEFINED

    def summary(copy=UNDEFINED, *_extra):
        return obj(
            {"agreementId": get(copy, "agreementId", False)},
            {"revision": get(copy, "revision", False)},
            {"mode": get(copy, "mode", False)},
            {
                "name": (
                    "Demo agreement copy.pdf"
                    if truth(binary("===", get(copy, "mode", False), "demo"))
                    else "Signed agreement.pdf"
                )
            },
            {"partyCount": get(get(copy, "people", False), "length", False)},
            {
                "startDateISO": (
                    None if nullish(_v21 := get(copy, "startDateISO", False)) else _v21
                )
            },
            {"size": get(get(copy, "file", False), "size", False)},
            {"sha256": get(get(copy, "file", False), "sha256", False)},
            {"ready": True},
        )
        return UNDEFINED

    @async_function
    async def _fn22(input=UNDEFINED, *_extra):
        _v23 = input
        agreementId = get(_v23, "agreementId")
        revision = get(_v23, "revision")
        operationId = get(_v23, "operationId")
        mode = get(_v23, "mode")
        sha256 = get(_v23, "sha256")
        size = get(_v23, "size")
        templateName = get(_v23, "templateName")
        call(
            requireValue,
            (
                binary("<=", size, binary("*", binary("*", 20, 1024), 1024))
                if truth(
                    _v32 := (
                        binary(">", size, 0)
                        if truth(
                            _v31 := (
                                call(get(Number, "isSafeInteger", False), size)
                                if truth(
                                    _v30 := (
                                        call(
                                            get(
                                                Regex("^[a-f0-9]{64}$", ""),
                                                "test",
                                                False,
                                            ),
                                            ("" if nullish(_v28 := sha256) else _v28),
                                        )
                                        if truth(
                                            _v29 := (
                                                call(
                                                    get(
                                                        array(
                                                            [
                                                                "demo",
                                                                "externally_signed",
                                                            ]
                                                        ),
                                                        "includes",
                                                        False,
                                                    ),
                                                    mode,
                                                )
                                                if truth(
                                                    _v27 := (
                                                        binary(">", revision, 0)
                                                        if truth(
                                                            _v26 := (
                                                                call(
                                                                    get(
                                                                        Number,
                                                                        "isSafeInteger",
                                                                        False,
                                                                    ),
                                                                    revision,
                                                                )
                                                                if truth(
                                                                    _v25 := (
                                                                        call(
                                                                            safe,
                                                                            operationId,
                                                                        )
                                                                        if truth(
                                                                            _v24
                                                                            := call(
                                                                                safe,
                                                                                agreementId,
                                                                            )
                                                                        )
                                                                        else _v24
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
                                        else _v29
                                    )
                                )
                                else _v30
                            )
                        )
                        else _v31
                    )
                )
                else _v32
            ),
            "Choose a PDF up to 20 MB and the saved version.",
            "invalid-argument",
        )
        if truth(binary("===", mode, "externally_signed")):
            call(
                requireValue,
                (
                    binary("===", get(input, "matchesReviewedTerms", False), True)
                    if truth(
                        _v38 := (
                            binary("===", get(input, "allPartiesSigned", False), True)
                            if truth(
                                _v37 := (
                                    binary(
                                        "===",
                                        get(input, "approvedOriginal", False),
                                        True,
                                    )
                                    if truth(
                                        _v36 := (
                                            unary(
                                                "!",
                                                call(
                                                    get(
                                                        Regex(
                                                            "demo|software.test", "i"
                                                        ),
                                                        "test",
                                                        False,
                                                    ),
                                                    templateName,
                                                ),
                                            )
                                            if truth(
                                                _v35 := (
                                                    binary(
                                                        "<=",
                                                        get(
                                                            templateName,
                                                            "length",
                                                            False,
                                                        ),
                                                        160,
                                                    )
                                                    if truth(
                                                        _v34 := (
                                                            binary(
                                                                ">=",
                                                                get(
                                                                    call(
                                                                        get(
                                                                            templateName,
                                                                            "trim",
                                                                            False,
                                                                        )
                                                                    ),
                                                                    "length",
                                                                    False,
                                                                ),
                                                                5,
                                                            )
                                                            if truth(
                                                                _v33 := binary(
                                                                    "===",
                                                                    unary(
                                                                        "typeof",
                                                                        templateName,
                                                                    ),
                                                                    "string",
                                                                )
                                                            )
                                                            else _v33
                                                        )
                                                    )
                                                    else _v34
                                                )
                                            )
                                            else _v35
                                        )
                                    )
                                    else _v36
                                )
                            )
                            else _v37
                        )
                    )
                    else _v38
                ),
                "Confirm the approved original, all external signatures and exact reviewed terms. Demo PDFs must use demo mode.",
                "invalid-argument",
            )
        id = call(
            hash,
            call(
                get(JSON, "stringify", False),
                array(
                    [
                        chain_end(get(auth, "uid", True)),
                        agreementId,
                        revision,
                        operationId,
                    ]
                ),
            ),
        )
        payloadHash = call(
            hash,
            call(
                get(JSON, "stringify", False),
                array(
                    [
                        mode,
                        sha256,
                        size,
                        (
                            ""
                            if nullish(
                                _v39 := chain_end(call(get(templateName, "trim", True)))
                            )
                            else _v39
                        ),
                        binary("===", get(input, "approvedOriginal", False), True),
                        binary("===", get(input, "allPartiesSigned", False), True),
                        binary("===", get(input, "matchesReviewedTerms", False), True),
                    ]
                ),
            ),
        )

        @async_function
        async def _fn40(transaction=UNDEFINED, *_extra):
            (await resolve(call(admin, transaction)))
            current = await resolve(call(context, transaction, agreementId, revision))
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementCopyUploads/" + string(id) + ""),
                )
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "payloadHash", False), payloadHash),
                    "Retry the same selected file and confirmations.",
                    "aborted",
                )
                call(
                    requireValue,
                    (
                        _v41
                        if truth(
                            _v41 := binary(
                                "===", get(previous, "status", False), "completed"
                            )
                        )
                        else binary(">", get(previous, "expiresAtMs", False), call(now))
                    ),
                    "This upload expired. Start again.",
                )
                return obj(
                    {"uploadId": id},
                    {"path": get(previous, "path", False)},
                    {
                        "completed": binary(
                            "===", get(previous, "status", False), "completed"
                        )
                    },
                )
            call(
                requireValue,
                (
                    _v43
                    if truth(
                        _v43 := unary(
                            "!",
                            get(
                                get(current, "agreement", False), "agreementCopy", False
                            ),
                        )
                    )
                    else (
                        binary("===", mode, "externally_signed")
                        if truth(
                            _v42 := binary(
                                "===",
                                get(
                                    get(
                                        get(current, "agreement", False),
                                        "agreementCopy",
                                        False,
                                    ),
                                    "mode",
                                    False,
                                ),
                                "demo",
                            )
                        )
                        else _v42
                    )
                ),
                "This version already has a published copy. A completed external copy cannot be overwritten.",
            )
            path = (
                "agreementCopyUploads/"
                + string(get(auth, "uid", False))
                + "/"
                + string(id)
                + "/agreement.pdf"
            )
            call(
                get(transaction, "set", False),
                ("agreementCopyUploads/" + string(id) + ""),
                obj(
                    {"agreementId": agreementId},
                    {"revision": revision},
                    {"adminUid": get(auth, "uid", False)},
                    {"mode": mode},
                    {"sha256": sha256},
                    {"size": size},
                    {
                        "templateName": (
                            ""
                            if nullish(
                                _v44 := chain_end(call(get(templateName, "trim", True)))
                            )
                            else _v44
                        )
                    },
                    {"digest": get(current, "digest", False)},
                    {"payloadHash": payloadHash},
                    {"status": "uploading"},
                    {"path": path},
                    {"createdAtMs": call(now)},
                    {"expiresAtMs": binary("+", call(now), binary("*", 15, 60000))},
                    {
                        "attestation": (
                            None
                            if truth(binary("===", mode, "demo"))
                            else obj(
                                {"approvedOriginal": True},
                                {"allPartiesSigned": True},
                                {"matchesReviewedTerms": True},
                            )
                        )
                    },
                ),
            )
            return obj({"uploadId": id}, {"path": path}, {"completed": False})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn40)
        return UNDEFINED

    @async_function
    async def _fn45(_arg46=UNDEFINED, *_extra):
        _v47 = _arg46
        uploadId = get(_v47, "uploadId")

        @async_function
        async def check(transaction=UNDEFINED, *_extra):
            (await resolve(call(admin, transaction)))
            upload = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementCopyUploads/" + string(uploadId) + ""),
                )
            )
            call(
                requireValue,
                binary(
                    "===",
                    chain_end(get(upload, "adminUid", True)),
                    get(auth, "uid", False),
                ),
                "This upload is unavailable.",
                "permission-denied",
            )
            current = await resolve(
                call(
                    context,
                    transaction,
                    get(upload, "agreementId", False),
                    get(upload, "revision", False),
                )
            )
            call(
                requireValue,
                binary(
                    "===", get(current, "digest", False), get(upload, "digest", False)
                ),
                "The agreement changed while uploading.",
            )
            if truth(binary("===", get(upload, "status", False), "completed")):
                call(
                    requireValue,
                    binary(
                        "===",
                        chain_end(
                            get(
                                get(
                                    get(current, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                                "uploadId",
                                True,
                            )
                        ),
                        uploadId,
                    ),
                    "This copy was superseded.",
                )
            else:
                call(
                    requireValue,
                    (
                        binary(">", get(upload, "expiresAtMs", False), call(now))
                        if truth(
                            _v48 := binary(
                                "===", get(upload, "status", False), "uploading"
                            )
                        )
                        else _v48
                    ),
                    "This upload expired. Start again.",
                )
                call(
                    requireValue,
                    (
                        _v50
                        if truth(
                            _v50 := unary(
                                "!",
                                get(
                                    get(current, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                            )
                        )
                        else (
                            binary(
                                "===", get(upload, "mode", False), "externally_signed"
                            )
                            if truth(
                                _v49 := binary(
                                    "===",
                                    get(
                                        get(
                                            get(current, "agreement", False),
                                            "agreementCopy",
                                            False,
                                        ),
                                        "mode",
                                        False,
                                    ),
                                    "demo",
                                )
                            )
                            else _v49
                        )
                    ),
                    "Another copy was published. Reopen the agreement.",
                )
            return obj({"upload": upload}, current)
            return UNDEFINED

        call(
            requireValue,
            call(
                get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                ("" if nullish(_v51 := uploadId) else _v51),
            ),
            "Invalid upload.",
            "invalid-argument",
        )
        initial = await resolve(call(get(store, "transaction", False), check))
        if truth(
            binary(
                "===", get(get(initial, "upload", False), "status", False), "completed"
            )
        ):
            return call(
                summary, get(get(initial, "agreement", False), "agreementCopy", False)
            )
        file = await resolve(
            call(get(files, "snapshot", False), get(initial, "upload", False), uploadId)
        )
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(file, "size", False),
                    get(get(initial, "upload", False), "size", False),
                )
                if truth(
                    _v52 := binary(
                        "===",
                        get(file, "sha256", False),
                        get(get(initial, "upload", False), "sha256", False),
                    )
                )
                else _v52
            ),
            "The selected PDF changed. Start again.",
        )

        @async_function
        async def _fn53(transaction=UNDEFINED, *_extra):
            current = await resolve(call(check, transaction))
            if truth(
                binary(
                    "===",
                    get(get(current, "upload", False), "status", False),
                    "completed",
                )
            ):
                return call(
                    summary,
                    get(get(current, "agreement", False), "agreementCopy", False),
                )
            copy = obj(
                {
                    "agreementId": get(
                        get(current, "upload", False), "agreementId", False
                    )
                },
                {"revision": get(get(current, "upload", False), "revision", False)},
                {"uploadId": uploadId},
                {"mode": get(get(current, "upload", False), "mode", False)},
                {"digest": get(current, "digest", False)},
                {"file": file},
                {"publishedAtMs": call(now)},
                {"receivedBy": get(auth, "uid", False)},
                {"source": "manual_external_portal"},
                {
                    "templateName": get(
                        get(current, "upload", False), "templateName", False
                    )
                },
                {
                    "attestation": get(
                        get(current, "upload", False), "attestation", False
                    )
                },
                {
                    "startDateISO": get(
                        get(current, "agreement", False), "startDateISO", False
                    )
                },
                {"people": get(current, "people", False)},
            )

            def _fn54(person=UNDEFINED, *_extra):
                return get(person, "uid", False)
                return UNDEFINED

            identities = array(
                [
                    Spread(
                        construct(
                            Set,
                            call(get(get(copy, "people", False), "map", False), _fn54),
                        )
                    )
                ]
            )

            def _fn55(uid=UNDEFINED, *_extra):
                return call(
                    get(transaction, "get", False), ("users/" + string(uid) + "")
                )
                return UNDEFINED

            profiles = (
                (
                    await resolve(
                        call(
                            get(Promise, "all", False),
                            call(get(identities, "map", False), _fn55),
                        )
                    )
                )
                if truth(binary("===", get(copy, "mode", False), "externally_signed"))
                else array([])
            )

            def _fn56(person=UNDEFINED, *_extra):
                return get(person, "uid", False)
                return UNDEFINED

            call(
                get(transaction, "update", False),
                ("agreements/" + string(get(copy, "agreementId", False)) + ""),
                obj(
                    {"agreementCopy": copy},
                    (
                        obj(
                            {"status": "signed_copy_received"},
                            {
                                "participantUids": array(
                                    [
                                        Spread(
                                            construct(
                                                Set,
                                                array(
                                                    [
                                                        get(
                                                            get(
                                                                current,
                                                                "agreement",
                                                                False,
                                                            ),
                                                            "brokerUid",
                                                            False,
                                                        ),
                                                        Spread(
                                                            call(
                                                                get(
                                                                    get(
                                                                        copy,
                                                                        "people",
                                                                        False,
                                                                    ),
                                                                    "map",
                                                                    False,
                                                                ),
                                                                _fn56,
                                                            )
                                                        ),
                                                    ]
                                                ),
                                            )
                                        )
                                    ]
                                )
                            },
                        )
                        if truth(
                            binary("===", get(copy, "mode", False), "externally_signed")
                        )
                        else obj()
                    ),
                    {"updatedAtMs": call(now)},
                ),
            )
            if truth(binary("===", get(copy, "mode", False), "externally_signed")):
                for _item57 in iterable(call(get(identities, "entries", False))):
                    _v58 = _item57
                    index = get(_v58, 0)
                    uid = get(_v58, 1)
                    profile = get(profiles, index, False)

                    def _fn59(person=UNDEFINED, *_extra):
                        return binary("===", get(person, "uid", False), uid)
                        return UNDEFINED

                    people = call(
                        get(get(copy, "people", False), "filter", False), _fn59
                    )

                    def _fn60(person=UNDEFINED, *_extra):
                        return get(person, "role", False)
                        return UNDEFINED

                    roles = call(get(people, "map", False), _fn60)
                    if truth(profile):
                        call(
                            get(transaction, "update", False),
                            ("users/" + string(uid) + ""),
                            obj(
                                {
                                    "roles": array(
                                        [
                                            Spread(
                                                construct(
                                                    Set,
                                                    array(
                                                        [
                                                            Spread(
                                                                (
                                                                    array([])
                                                                    if nullish(
                                                                        _v61 := get(
                                                                            profile,
                                                                            "roles",
                                                                            False,
                                                                        )
                                                                    )
                                                                    else _v61
                                                                )
                                                            ),
                                                            Spread(roles),
                                                        ]
                                                    ),
                                                )
                                            )
                                        ]
                                    )
                                },
                                {"updatedAtMs": call(now)},
                            ),
                        )
                    else:
                        call(
                            get(transaction, "set", False),
                            ("users/" + string(uid) + ""),
                            obj(
                                {"phone": get(get(people, 0, False), "phone", False)},
                                {
                                    "displayName": get(
                                        get(people, 0, False), "name", False
                                    )
                                },
                                {"email": ""},
                                {"roles": array([Spread(construct(Set, roles))])},
                                {"createdAtMs": call(now)},
                                {"updatedAtMs": call(now)},
                            ),
                        )
            call(
                get(transaction, "update", False),
                ("agreementCopyUploads/" + string(uploadId) + ""),
                obj({"status": "completed"}, {"completedAtMs": call(now)}),
            )
            call(
                audit,
                transaction,
                get(copy, "agreementId", False),
                get(copy, "revision", False),
                "agreement.copy_published",
                obj(
                    {"uploadId": uploadId},
                    {"mode": get(copy, "mode", False)},
                    {"sha256": get(file, "sha256", False)},
                    {"digest": get(current, "digest", False)},
                ),
            )
            return call(summary, copy)
            return UNDEFINED

        saved = await resolve(call(get(store, "transaction", False), _fn53))

        def _fn62(*_extra):
            pass
            return UNDEFINED

        (
            await resolve(
                call(
                    get(
                        call(
                            get(files, "cleanup", False), get(initial, "upload", False)
                        ),
                        "catch",
                        False,
                    ),
                    _fn62,
                )
            )
        )
        return saved
        return UNDEFINED

    @async_function
    async def _fn63(_arg64=UNDEFINED, *_extra):
        _v65 = _arg64
        agreementId = get(_v65, "agreementId")
        revision = get(_v65, "revision")

        @async_function
        async def authorized(transaction=UNDEFINED, *_extra):
            profile = await resolve(
                call(
                    get(transaction, "get", False),
                    ("users/" + string(get(auth, "uid", False)) + ""),
                )
            )
            call(
                requireValue,
                binary("!==", chain_end(get(profile, "paused", True)), True),
                "This account is paused.",
                "permission-denied",
            )
            agreement = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreements/" + string(agreementId) + ""),
                )
            )
            copy = chain_end(get(agreement, "agreementCopy", True))
            call(
                requireValue,
                (
                    binary("===", chain_end(get(copy, "revision", True)), revision)
                    if truth(
                        _v66 := binary(
                            "===", chain_end(get(agreement, "revision", True)), revision
                        )
                    )
                    else _v66
                ),
                "Your agreement copy is not ready yet.",
                "not-found",
            )

            def _fn70(person=UNDEFINED, *_extra):
                return (
                    binary(
                        "===", call(verifiedPhone, auth), get(person, "phone", False)
                    )
                    if truth(
                        _v71 := binary(
                            "===", get(person, "uid", False), get(auth, "uid", False)
                        )
                    )
                    else _v71
                )
                return UNDEFINED

            allowed = (
                _v72
                if truth(
                    _v72 := (
                        _v69
                        if truth(
                            _v69 := chain_end(
                                call(
                                    get(get(profile, "roles", True), "includes", True),
                                    "admin",
                                )
                            )
                        )
                        else (
                            await broker_approved(transaction, get(auth, "uid", False), profile)
                            if truth(
                                _v68 := (
                                    chain_end(
                                        call(
                                            get(
                                                get(profile, "roles", True),
                                                "includes",
                                                True,
                                            ),
                                            "broker",
                                        )
                                    )
                                    if truth(
                                        _v67 := binary(
                                            "===",
                                            get(auth, "uid", False),
                                            get(agreement, "brokerUid", False),
                                        )
                                    )
                                    else _v67
                                )
                            )
                            else _v68
                        )
                    )
                )
                else call(get(get(copy, "people", False), "some", False), _fn70)
            )
            call(
                requireValue,
                allowed,
                "This private agreement belongs to its verified participants.",
                "permission-denied",
            )
            return copy
            return UNDEFINED

        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                call(get(Number, "isSafeInteger", False), revision)
                if truth(_v73 := call(safe, agreementId))
                else _v73
            ),
            "Open a saved agreement.",
            "invalid-argument",
        )
        copy = await resolve(call(get(store, "transaction", False), authorized))
        base64 = await resolve(
            call(get(files, "read", False), get(copy, "file", False))
        )
        current = await resolve(call(get(store, "transaction", False), authorized))
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(get(current, "file", False), "sha256", False),
                    get(get(copy, "file", False), "sha256", False),
                )
                if truth(
                    _v75 := (
                        binary(
                            "===",
                            get(get(current, "file", False), "generation", False),
                            get(get(copy, "file", False), "generation", False),
                        )
                        if truth(
                            _v74 := binary(
                                "===",
                                get(current, "uploadId", False),
                                get(copy, "uploadId", False),
                            )
                        )
                        else _v74
                    )
                )
                else _v75
            ),
            "The agreement copy changed. Reopen it.",
            "aborted",
        )
        return obj(call(summary, copy), {"base64": base64})
        return UNDEFINED

    return obj({"begin": _fn22}, {"complete": _fn45}, {"read": _fn63})
    return UNDEFINED
