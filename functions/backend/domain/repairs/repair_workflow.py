"""Python port of repair-workflow.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash


class RepairWorkflowError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(RepairWorkflowError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,150}$", ""), "test", False), value)
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


safe = _fn2


def _fn4(value=UNDEFINED, *_extra):
    return (
        binary("<=", value, 100000000)
        if truth(
            _v6 := (
                binary(">", value, 0)
                if truth(_v5 := call(get(Number, "isSafeInteger", False), value))
                else _v5
            )
        )
        else _v6
    )
    return UNDEFINED


money = _fn4


def _fn7(value=UNDEFINED, min=UNDEFINED, max=UNDEFINED, *_extra):
    return (
        binary("<=", get(value, "length", False), max)
        if truth(
            _v9 := (
                binary(">=", get(call(get(value, "trim", False)), "length", False), min)
                if truth(_v8 := binary("===", unary("typeof", value), "string"))
                else _v8
            )
        )
        else _v9
    )
    return UNDEFINED


text = _fn7


def _fn10(value=UNDEFINED, *_extra):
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


hash = _fn10


def _fn11(issue=UNDEFINED, actor=UNDEFINED, *_extra):
    return obj(
        issue,
        {"actorRole": get(actor, "role", False)},
        {"actorUid": get(actor, "uid", False)},
        {
            "canApprove": (
                unary(
                    "!",
                    chain_end(
                        get(
                            get(issue, "ownerApprovals", False),
                            get(actor, "uid", False),
                            True,
                        )
                    ),
                )
                if truth(
                    _v13 := (
                        binary("===", get(issue, "status", False), "waiting_owner")
                        if truth(
                            _v12 := binary("===", get(actor, "role", False), "owner")
                        )
                        else _v12
                    )
                )
                else _v13
            )
        },
        {
            "canConfirm": (
                call(
                    get(
                        array(["resolved", "closed", "needs_attention"]),
                        "includes",
                        False,
                    ),
                    get(issue, "status", False),
                )
                if truth(_v14 := binary("===", get(actor, "role", False), "tenant"))
                else _v14
            )
        },
    )
    return UNDEFINED


summary = _fn11


def createRepairWorkflowService(_arg15=UNDEFINED, *_extra):
    _v16 = _arg15
    auth = get(_v16, "auth")
    store = get(_v16, "store")
    files = get(_v16, "files")
    _v17 = get(_v16, "now")
    if _v17 is UNDEFINED:
        _v17 = get(Date, "now", False)
    now = _v17

    @async_function
    async def context(
        transaction=UNDEFINED, issueId=UNDEFINED, adminOnly=UNDEFINED, *_extra
    ):
        if adminOnly is UNDEFINED:
            adminOnly = False
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Sign in again.",
            "unauthenticated",
        )
        call(requireValue, call(safe, issueId), "Choose a repair.", "invalid-argument")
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
                if truth(_v18 := profile)
                else _v18
            ),
            "This account is unavailable.",
            "permission-denied",
        )
        issue = await resolve(
            call(get(transaction, "get", False), ("issues/" + string(issueId) + ""))
        )
        call(
            requireValue,
            (
                call(safe, get(issue, "agreementId", False))
                if truth(_v19 := issue)
                else _v19
            ),
            "This repair has no linked agreement. Contact support.",
            "not-found",
        )
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(get(issue, "agreementId", False)) + ""),
            )
        )
        call(requireValue, agreement, "This home is unavailable.", "not-found")
        role = UNDEFINED
        if truth(
            chain_end(
                call(get(get(profile, "roles", False), "includes", True), "admin")
            )
        ):
            (role := "admin")
        else:
            call(
                requireValue,
                (
                    chain_end(
                        call(
                            get(
                                get(agreement, "participantUids", False),
                                "includes",
                                True,
                            ),
                            get(auth, "uid", False),
                        )
                    )
                    if truth(
                        _v21 := (
                            chain_end(
                                call(
                                    get(
                                        get(issue, "participantUids", False),
                                        "includes",
                                        True,
                                    ),
                                    get(auth, "uid", False),
                                )
                            )
                            if truth(_v20 := unary("!", adminOnly))
                            else _v20
                        )
                    )
                    else _v21
                ),
                "This repair is not linked to your account.",
                "permission-denied",
            )
            people = (
                get(get(agreement, "agreementCopy", False), "people", False)
                if truth(
                    binary(
                        "===",
                        chain_end(
                            get(get(agreement, "agreementCopy", False), "mode", True)
                        ),
                        "externally_signed",
                    )
                )
                else array([])
            )

            def _fn23(person=UNDEFINED, *_extra):
                return binary("===", get(person, "uid", False), get(auth, "uid", False))
                return UNDEFINED

            matches = call(
                get((array([]) if nullish(_v22 := people) else _v22), "filter", False),
                _fn23,
            )

            def _fn24(person=UNDEFINED, *_extra):
                return binary("===", get(person, "role", False), "owner")
                return UNDEFINED

            def _fn25(person=UNDEFINED, *_extra):
                return binary("===", get(person, "role", False), "tenant")
                return UNDEFINED

            (
                role := (
                    "owner"
                    if truth(call(get(matches, "some", False), _fn24))
                    else (
                        "tenant"
                        if truth(call(get(matches, "some", False), _fn25))
                        else (
                            "broker"
                            if truth(
                                binary(
                                    "===",
                                    get(agreement, "brokerUid", False),
                                    get(auth, "uid", False),
                                )
                            )
                            else "participant"
                        )
                    )
                )
            )
        call(
            requireValue,
            (
                _v26
                if truth(_v26 := unary("!", adminOnly))
                else binary("===", role, "admin")
            ),
            "Only the support team can manage repairs.",
            "permission-denied",
        )
        return obj(
            {"issue": issue},
            {"agreement": agreement},
            {"actor": obj({"uid": get(auth, "uid", False)}, {"role": role})},
        )
        return UNDEFINED

    def version(issue=UNDEFINED, input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(input, "version", False),
                    (
                        0
                        if nullish(_v27 := get(issue, "workflowVersion", False))
                        else _v27
                    ),
                )
                if truth(
                    _v28 := call(
                        get(Number, "isSafeInteger", False),
                        get(input, "version", False),
                    )
                )
                else _v28
            ),
            "This repair changed on another device. Reopen it before saving.",
            "aborted",
        )
        return UNDEFINED

    def owners(agreement=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(get(agreement, "agreementCopy", False), "revision", False),
                    get(agreement, "revision", False),
                )
                if truth(
                    _v29 := binary(
                        "===",
                        chain_end(
                            get(get(agreement, "agreementCopy", False), "mode", True)
                        ),
                        "externally_signed",
                    )
                )
                else _v29
            ),
            "Publish the current signed agreement before authorising repair costs.",
        )

        def _fn30(person=UNDEFINED, *_extra):
            return binary("===", get(person, "role", False), "owner")
            return UNDEFINED

        people = chain_end(
            call(
                get(
                    get(get(agreement, "agreementCopy", False), "people", False),
                    "filter",
                    True,
                ),
                _fn30,
            )
        )

        def _fn31(person=UNDEFINED, *_extra):
            return (
                chain_end(
                    call(
                        get(get(agreement, "participantUids", False), "includes", True),
                        get(person, "uid", False),
                    )
                )
                if truth(_v32 := call(safe, get(person, "uid", False)))
                else _v32
            )
            return UNDEFINED

        call(
            requireValue,
            (
                call(get(people, "every", False), _fn31)
                if truth(_v33 := binary(">", chain_end(get(people, "length", True)), 0))
                else _v33
            ),
            "Verified owners are missing. Fix the agreement links first.",
        )

        def _fn34(person=UNDEFINED, *_extra):
            return get(person, "uid", False)
            return UNDEFINED

        return call(
            get(
                array([Spread(construct(Set, call(get(people, "map", False), _fn34)))]),
                "sort",
                False,
            )
        )
        return UNDEFINED

    @async_function
    async def mutate(
        input=UNDEFINED,
        action=UNDEFINED,
        adminOnly=UNDEFINED,
        handler=UNDEFINED,
        *_extra,
    ):
        call(
            requireValue,
            call(
                get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                ("" if nullish(_v35 := get(input, "operationId", False)) else _v35),
            ),
            "Reopen this repair and try again.",
            "invalid-argument",
        )

        @async_function
        async def _fn36(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(context, transaction, get(input, "issueId", False), adminOnly)
            )
            operation = call(
                hash,
                array(
                    [
                        get(auth, "uid", False),
                        get(input, "issueId", False),
                        get(input, "operationId", False),
                    ]
                ),
            )
            fingerprint = call(hash, array([action, input]))
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("repairOperations/" + string(operation) + ""),
                )
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "fingerprint", False), fingerprint),
                    "Retry the same details or reopen the repair.",
                    "aborted",
                )
                return get(previous, "result", False)
            call(version, get(current, "issue", False), input)
            changes = await resolve(call(handler, transaction, current))
            nextVersion = binary(
                "+",
                (
                    0
                    if nullish(
                        _v37 := get(
                            get(current, "issue", False), "workflowVersion", False
                        )
                    )
                    else _v37
                ),
                1,
            )
            call(
                get(transaction, "update", False),
                ("issues/" + string(get(input, "issueId", False)) + ""),
                obj(
                    changes,
                    {"workflowVersion": nextVersion},
                    {"updatedAtMs": call(now)},
                    {"updatedAt": call(get(store, "timestamp", False))},
                ),
            )
            result = obj(
                {"issueId": get(input, "issueId", False)},
                {"version": nextVersion},
                {
                    "status": (
                        get(get(current, "issue", False), "status", False)
                        if nullish(_v38 := get(changes, "status", False))
                        else _v38
                    )
                },
            )
            event = obj(
                {"action": action},
                {"actorUid": get(auth, "uid", False)},
                {"actorRole": get(get(current, "actor", False), "role", False)},
                {"createdAtMs": call(now)},
                {
                    "previousVersion": (
                        0
                        if nullish(
                            _v39 := get(
                                get(current, "issue", False), "workflowVersion", False
                            )
                        )
                        else _v39
                    )
                },
                {"version": nextVersion},
                {"changes": changes},
            )
            call(
                get(transaction, "set", False),
                (
                    "issues/"
                    + string(get(input, "issueId", False))
                    + "/events/"
                    + string(operation)
                    + ""
                ),
                event,
            )
            call(
                get(transaction, "set", False),
                ("adminAuditLogs/" + string(operation) + ""),
                obj(
                    event,
                    {
                        "targetPath": (
                            "issues/" + string(get(input, "issueId", False)) + ""
                        )
                    },
                ),
            )
            call(
                get(transaction, "set", False),
                ("repairOperations/" + string(operation) + ""),
                obj(
                    {"fingerprint": fingerprint},
                    {"actorUid": get(auth, "uid", False)},
                    {"result": result},
                    {"createdAtMs": call(now)},
                ),
            )
            return result
            return UNDEFINED

        return call(get(store, "transaction", False), _fn36)
        return UNDEFINED

    def ready(issue=UNDEFINED, agreement=UNDEFINED, *_extra):
        currentOwners = call(owners, agreement)
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(issue, "agreementRevision", False),
                    get(agreement, "revision", False),
                )
                if truth(
                    _v40 := binary(
                        "===",
                        call(get(JSON, "stringify", False), currentOwners),
                        call(
                            get(JSON, "stringify", False),
                            get(issue, "ownerUids", False),
                        ),
                    )
                )
                else _v40
            ),
            "The owners or agreement changed. Get a new quote.",
        )

        def _fn41(uid=UNDEFINED, *_extra):
            return binary(
                "===",
                chain_end(
                    get(
                        get(get(issue, "ownerApprovals", False), uid, True),
                        "quoteVersion",
                        True,
                    )
                ),
                get(get(issue, "quote", False), "version", False),
            )
            return UNDEFINED

        call(
            requireValue,
            (
                (
                    _v42
                    if truth(
                        _v42 := unary(
                            "!", get(get(issue, "quote", False), "needsApproval", False)
                        )
                    )
                    else call(get(currentOwners, "every", False), _fn41)
                )
                if truth(_v43 := get(issue, "quote", False))
                else _v43
            ),
            "Every owner must approve this quote first.",
        )
        return UNDEFINED

    @async_function
    async def _fn44(input=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Sign in again.",
            "unauthenticated",
        )
        call(
            requireValue,
            call(
                get(
                    Regex(
                        "^properties\\/[\\w-]{1,150}\\/photoChecks\\/[\\w-]{1,150}$", ""
                    ),
                    "test",
                    False,
                ),
                ("" if nullish(_v45 := get(input, "photoPath", False)) else _v45),
            ),
            "Choose a property photo check.",
            "invalid-argument",
        )

        @async_function
        async def _fn46(transaction=UNDEFINED, *_extra):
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
                        _v47 := chain_end(
                            call(
                                get(get(profile, "roles", True), "includes", True),
                                "admin",
                            )
                        )
                    )
                    else _v47
                ),
                "Only the support team can create repairs from inspections.",
                "permission-denied",
            )
            photo = await resolve(
                call(get(transaction, "get", False), get(input, "photoPath", False))
            )
            propertyId = get(
                call(get(get(input, "photoPath", False), "split", False), "/"), 1, False
            )
            property = await resolve(
                call(
                    get(transaction, "get", False),
                    ("properties/" + string(propertyId) + ""),
                )
            )
            agreementId = (
                chain_end(get(property, "agreementId", True))
                if nullish(_v48 := chain_end(get(photo, "agreementId", True)))
                else _v48
            )
            call(
                requireValue,
                (
                    call(safe, agreementId)
                    if truth(_v50 := (property if truth(_v49 := photo) else _v49))
                    else _v50
                ),
                "Link this inspection to its agreement before creating a repair.",
            )
            agreement = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreements/" + string(agreementId) + ""),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        ">",
                        chain_end(
                            get(
                                get(agreement, "participantUids", False), "length", True
                            )
                        ),
                        0,
                    )
                    if truth(
                        _v52 := (
                            binary(
                                "===", get(agreement, "propertyId", False), propertyId
                            )
                            if truth(_v51 := agreement)
                            else _v51
                        )
                    )
                    else _v52
                ),
                "This inspection and agreement do not belong to the same home.",
            )
            issueId = call(
                get(
                    call(
                        hash,
                        array(["inspection-repair", get(input, "photoPath", False)]),
                    ),
                    "slice",
                    False,
                ),
                0,
                32,
            )
            previous = await resolve(
                call(get(transaction, "get", False), ("issues/" + string(issueId) + ""))
            )
            if truth(previous):
                call(
                    requireValue,
                    (
                        binary("===", get(previous, "agreementId", False), agreementId)
                        if truth(
                            _v53 := binary(
                                "===",
                                get(previous, "sourcePhotoPath", False),
                                get(input, "photoPath", False),
                            )
                        )
                        else _v53
                    ),
                    "The inspection repair link changed. Contact support.",
                    "aborted",
                )
                return obj(
                    {"issueId": issueId}, {"status": get(previous, "status", False)}
                )
            call(
                requireValue,
                (
                    call(
                        get(
                            array(
                                [
                                    "submitted",
                                    "pending",
                                    "needs_review",
                                    "rejected",
                                    "flagged",
                                    "needs_repair",
                                    "damaged",
                                    "open",
                                ]
                            ),
                            "includes",
                            False,
                        ),
                        get(photo, "status", False),
                    )
                    if truth(_v54 := unary("!", get(photo, "issueId", False)))
                    else _v54
                ),
                "This photo check already has a repair or is not awaiting review.",
            )
            timestamp = call(get(store, "timestamp", False))
            call(
                get(transaction, "set", False),
                ("issues/" + string(issueId) + ""),
                obj(
                    {"agreementId": agreementId},
                    {"propertyId": propertyId},
                    {"participantUids": get(agreement, "participantUids", False)},
                    {
                        "propertyAddress": (
                            ""
                            if nullish(
                                _v56 := (
                                    get(property, "propertyAddress", False)
                                    if nullish(
                                        _v55 := get(agreement, "propertyAddress", False)
                                    )
                                    else _v55
                                )
                            )
                            else _v56
                        )
                    },
                    {"title": "Inspection repair"},
                    {
                        "description": "Support flagged a property inspection photo for repair. Review the inspection before quoting."
                    },
                    {"category": "Other"},
                    {"status": "open"},
                    {"photos": array([])},
                    {"workflowVersion": 0},
                    {"sourcePhotoPath": get(input, "photoPath", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                    {"createdAt": timestamp},
                    {"updatedAt": timestamp},
                ),
            )
            call(
                get(transaction, "update", False),
                get(input, "photoPath", False),
                obj(
                    {"status": "repair_created"},
                    {"issueId": issueId},
                    {"reviewedAt": timestamp},
                ),
            )
            call(
                get(transaction, "set", False),
                (
                    "adminAuditLogs/"
                    + string(call(hash, array(["inspection-repair-created", issueId])))
                    + ""
                ),
                obj(
                    {"action": "photo_check.repair_created"},
                    {"actorUid": get(auth, "uid", False)},
                    {"targetPath": get(input, "photoPath", False)},
                    {"issueId": issueId},
                    {"agreementId": agreementId},
                    {"createdAtMs": call(now)},
                ),
            )
            return obj({"issueId": issueId}, {"status": "open"})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn46)
        return UNDEFINED

    @async_function
    async def _fn57(input=UNDEFINED, *_extra):
        @async_function
        async def _fn58(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(context, transaction, get(input, "issueId", False))
            )
            return obj(
                {"issueId": get(input, "issueId", False)},
                call(
                    summary, get(current, "issue", False), get(current, "actor", False)
                ),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn58)
        return UNDEFINED

    @async_function
    async def _fn59(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(text, get(input, "description", False), 10, 2000)
                if truth(
                    _v63 := (
                        call(
                            get(Regex("^\\+?[\\d ]+$", ""), "test", False),
                            get(input, "vendorPhone", False),
                        )
                        if truth(
                            _v62 := (
                                call(text, get(input, "vendorPhone", False), 10, 16)
                                if truth(
                                    _v61 := (
                                        call(
                                            text,
                                            get(input, "vendorName", False),
                                            2,
                                            120,
                                        )
                                        if truth(
                                            _v60 := call(
                                                money, get(input, "amountPaise", False)
                                            )
                                        )
                                        else _v60
                                    )
                                )
                                else _v61
                            )
                        )
                        else _v62
                    )
                )
                else _v63
            ),
            "Add the vendor, phone, work description and a valid quote.",
            "invalid-argument",
        )

        @async_function
        async def _fn64(transaction=UNDEFINED, _arg65=UNDEFINED, *_extra):
            _v66 = _arg65
            issue = get(_v66, "issue")
            agreement = get(_v66, "agreement")
            call(
                requireValue,
                (
                    unary("!", get(issue, "completion", False))
                    if truth(
                        _v67 := call(
                            get(
                                array(
                                    [
                                        "open",
                                        "waiting_owner",
                                        "approved",
                                        "assigned",
                                        "in_progress",
                                    ]
                                ),
                                "includes",
                                False,
                            ),
                            get(issue, "status", False),
                        )
                    )
                    else _v67
                ),
                "Completed repairs cannot be requoted. Open a new issue for new work.",
            )
            ownerUids = call(owners, agreement)
            quoteVersion = binary(
                "+",
                (
                    0
                    if nullish(
                        _v68 := chain_end(
                            get(get(issue, "quote", False), "version", True)
                        )
                    )
                    else _v68
                ),
                1,
            )
            return obj(
                {
                    "status": (
                        "waiting_owner"
                        if truth(binary(">", get(input, "amountPaise", False), 200000))
                        else "approved"
                    )
                },
                {"ownerUids": ownerUids},
                {"agreementRevision": get(agreement, "revision", False)},
                {"estimatePaise": get(input, "amountPaise", False)},
                {"ownerApprovals": obj()},
                {"visit": None},
                {
                    "quote": obj(
                        {"version": quoteVersion},
                        {"amountPaise": get(input, "amountPaise", False)},
                        {
                            "needsApproval": binary(
                                ">", get(input, "amountPaise", False), 200000
                            )
                        },
                        {
                            "vendorName": call(
                                get(get(input, "vendorName", False), "trim", False)
                            )
                        },
                        {
                            "vendorPhone": call(
                                get(get(input, "vendorPhone", False), "trim", False)
                            )
                        },
                        {
                            "description": call(
                                get(get(input, "description", False), "trim", False)
                            )
                        },
                        {"recordedBy": get(auth, "uid", False)},
                        {"recordedAtMs": call(now)},
                    )
                },
            )
            return UNDEFINED

        return call(mutate, input, "repair.quote", True, _fn64)
        return UNDEFINED

    @async_function
    async def _fn69(input=UNDEFINED, *_extra):
        @async_function
        async def _fn70(transaction=UNDEFINED, _arg71=UNDEFINED, *_extra):
            _v72 = _arg71
            issue = get(_v72, "issue")
            agreement = get(_v72, "agreement")
            actor = get(_v72, "actor")
            call(
                requireValue,
                (
                    call(
                        get(call(owners, agreement), "includes", False),
                        get(actor, "uid", False),
                    )
                    if truth(_v73 := binary("===", get(actor, "role", False), "owner"))
                    else _v73
                ),
                "Only a verified owner of this home can approve.",
                "permission-denied",
            )
            call(
                requireValue,
                (
                    binary(
                        "===",
                        call(get(JSON, "stringify", False), call(owners, agreement)),
                        call(
                            get(JSON, "stringify", False),
                            get(issue, "ownerUids", False),
                        ),
                    )
                    if truth(
                        _v76 := (
                            binary(
                                "===",
                                get(issue, "agreementRevision", False),
                                get(agreement, "revision", False),
                            )
                            if truth(
                                _v75 := (
                                    binary(
                                        "===",
                                        chain_end(
                                            get(
                                                get(issue, "quote", False),
                                                "version",
                                                True,
                                            )
                                        ),
                                        get(input, "quoteVersion", False),
                                    )
                                    if truth(
                                        _v74 := binary(
                                            "===",
                                            get(issue, "status", False),
                                            "waiting_owner",
                                        )
                                    )
                                    else _v74
                                )
                            )
                            else _v75
                        )
                    )
                    else _v76
                ),
                "The quote or owners changed. Read the latest quote before approving.",
                "aborted",
            )
            approvals = obj(
                get(issue, "ownerApprovals", False),
                {
                    get(actor, "uid", False): obj(
                        {"quoteVersion": get(input, "quoteVersion", False)},
                        {"approvedAtMs": call(now)},
                    )
                },
            )

            def _fn77(uid=UNDEFINED, *_extra):
                return binary(
                    "===",
                    chain_end(get(get(approvals, uid, False), "quoteVersion", True)),
                    get(input, "quoteVersion", False),
                )
                return UNDEFINED

            return obj(
                {"ownerApprovals": approvals},
                {
                    "status": (
                        "approved"
                        if truth(
                            call(
                                get(get(issue, "ownerUids", False), "every", False),
                                _fn77,
                            )
                        )
                        else "waiting_owner"
                    )
                },
            )
            return UNDEFINED

        return call(mutate, input, "repair.owner_approved", False, _fn70)
        return UNDEFINED

    @async_function
    async def _fn78(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(
                    "<=",
                    binary(
                        "-",
                        get(input, "endsAtMs", False),
                        get(input, "startsAtMs", False),
                    ),
                    binary("*", 8, 3600000),
                )
                if truth(
                    _v83 := (
                        binary(
                            ">",
                            get(input, "endsAtMs", False),
                            get(input, "startsAtMs", False),
                        )
                        if truth(
                            _v82 := (
                                binary(
                                    "<=",
                                    get(input, "startsAtMs", False),
                                    binary("+", call(now), binary("*", 90, 86400000)),
                                )
                                if truth(
                                    _v81 := (
                                        binary(
                                            ">=",
                                            get(input, "startsAtMs", False),
                                            binary("-", call(now), 300000),
                                        )
                                        if truth(
                                            _v80 := (
                                                call(
                                                    get(Number, "isSafeInteger", False),
                                                    get(input, "endsAtMs", False),
                                                )
                                                if truth(
                                                    _v79 := call(
                                                        get(
                                                            Number,
                                                            "isSafeInteger",
                                                            False,
                                                        ),
                                                        get(input, "startsAtMs", False),
                                                    )
                                                )
                                                else _v79
                                            )
                                        )
                                        else _v80
                                    )
                                )
                                else _v81
                            )
                        )
                        else _v82
                    )
                )
                else _v83
            ),
            "Choose a future visit of up to eight hours within 90 days.",
            "invalid-argument",
        )

        @async_function
        async def _fn84(transaction=UNDEFINED, _arg85=UNDEFINED, *_extra):
            _v86 = _arg85
            issue = get(_v86, "issue")
            agreement = get(_v86, "agreement")
            call(
                requireValue,
                call(
                    get(
                        array(["approved", "assigned", "in_progress"]),
                        "includes",
                        False,
                    ),
                    get(issue, "status", False),
                ),
                "Approve the quote before scheduling.",
            )
            call(ready, issue, agreement)
            return obj(
                {"status": "assigned"},
                {
                    "visit": obj(
                        {"startsAtMs": get(input, "startsAtMs", False)},
                        {"endsAtMs": get(input, "endsAtMs", False)},
                        {
                            "vendorName": get(
                                get(issue, "quote", False), "vendorName", False
                            )
                        },
                        {
                            "vendorPhone": get(
                                get(issue, "quote", False), "vendorPhone", False
                            )
                        },
                    )
                },
            )
            return UNDEFINED

        return call(mutate, input, "repair.visit_scheduled", True, _fn84)
        return UNDEFINED

    @async_function
    async def _fn87(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("===", get(input, "visitDone", False), True)
                if truth(
                    _v94 := (
                        binary(
                            "===",
                            unary("typeof", get(input, "includeBefore", False)),
                            "boolean",
                        )
                        if truth(
                            _v93 := (
                                call(
                                    get(
                                        Regex("^\\d{4}-\\d{2}-\\d{2}$", ""),
                                        "test",
                                        False,
                                    ),
                                    (
                                        ""
                                        if nullish(
                                            _v91 := get(input, "payoutDateISO", False)
                                        )
                                        else _v91
                                    ),
                                )
                                if truth(
                                    _v92 := (
                                        call(
                                            text,
                                            get(input, "invoiceNumber", False),
                                            1,
                                            80,
                                        )
                                        if truth(
                                            _v90 := (
                                                call(
                                                    money,
                                                    get(input, "amountPaise", False),
                                                )
                                                if truth(
                                                    _v89 := call(
                                                        get(
                                                            Regex("^[a-f0-9]{32}$", ""),
                                                            "test",
                                                            False,
                                                        ),
                                                        (
                                                            ""
                                                            if nullish(
                                                                _v88 := get(
                                                                    input,
                                                                    "operationId",
                                                                    False,
                                                                )
                                                            )
                                                            else _v88
                                                        ),
                                                    )
                                                )
                                                else _v89
                                            )
                                        )
                                        else _v90
                                    )
                                )
                                else _v92
                            )
                        )
                        else _v93
                    )
                )
                else _v94
            ),
            "Choose a bill amount, invoice, payout date and confirm the visit is done.",
            "invalid-argument",
        )
        date = call(
            get(Date, "parse", False),
            ("" + string(get(input, "payoutDateISO", False)) + "T00:00:00+05:30"),
        )
        call(
            requireValue,
            (
                call(get(get(input, "payoutDateISO", False), "endsWith", False), "-07")
                if truth(
                    _v98 := (
                        binary(
                            "<",
                            date,
                            binary("+", call(now), binary("*", 180, 86400000)),
                        )
                        if truth(
                            _v97 := (
                                binary(">=", date, binary("-", call(now), 86400000))
                                if truth(
                                    _v96 := (
                                        binary(
                                            "===",
                                            call(
                                                get(
                                                    call(
                                                        get(
                                                            construct(
                                                                Date,
                                                                binary(
                                                                    "+", date, 19800000
                                                                ),
                                                            ),
                                                            "toISOString",
                                                            False,
                                                        )
                                                    ),
                                                    "slice",
                                                    False,
                                                ),
                                                0,
                                                10,
                                            ),
                                            get(input, "payoutDateISO", False),
                                        )
                                        if truth(
                                            _v95 := call(
                                                get(Number, "isFinite", False), date
                                            )
                                        )
                                        else _v95
                                    )
                                )
                                else _v96
                            )
                        )
                        else _v97
                    )
                )
                else _v98
            ),
            "Choose the intended owner payout on the 7th, within six months.",
            "invalid-argument",
        )
        uploadId = call(
            hash,
            array(
                [
                    chain_end(get(auth, "uid", True)),
                    get(input, "issueId", False),
                    get(input, "operationId", False),
                ]
            ),
        )
        fingerprint = call(hash, input)

        @async_function
        async def _fn99(transaction=UNDEFINED, *_extra):
            _v100 = await resolve(
                call(context, transaction, get(input, "issueId", False), True)
            )
            issue = get(_v100, "issue")
            agreement = get(_v100, "agreement")
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("repairCompletionUploads/" + string(uploadId) + ""),
                )
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "fingerprint", False), fingerprint),
                    "Retry the same selected bill and details.",
                    "aborted",
                )
                call(
                    requireValue,
                    (
                        _v101
                        if truth(
                            _v101 := binary(
                                "===", get(previous, "status", False), "completed"
                            )
                        )
                        else binary(">", get(previous, "expiresAtMs", False), call(now))
                    ),
                    "This upload expired. Start again.",
                )
                return obj(
                    {"uploadId": uploadId},
                    {
                        "completed": binary(
                            "===", get(previous, "status", False), "completed"
                        )
                    },
                    {
                        "path": (
                            "repairCompletionUploads/"
                            + string(get(auth, "uid", False))
                            + "/"
                            + string(uploadId)
                            + ""
                        )
                    },
                )
            call(version, issue, input)
            call(ready, issue, agreement)
            call(
                requireValue,
                (
                    unary("!", get(issue, "completion", False))
                    if truth(
                        _v103 := (
                            get(issue, "visit", False)
                            if truth(
                                _v102 := call(
                                    get(
                                        array(["assigned", "in_progress"]),
                                        "includes",
                                        False,
                                    ),
                                    get(issue, "status", False),
                                )
                            )
                            else _v102
                        )
                    )
                    else _v103
                ),
                "Schedule the approved visit before recording completion.",
            )
            call(
                requireValue,
                binary(
                    "<=",
                    get(get(issue, "visit", False), "startsAtMs", False),
                    call(now),
                ),
                "The scheduled visit has not started yet. Update the visit first.",
            )
            call(
                requireValue,
                binary(
                    "<=",
                    get(input, "amountPaise", False),
                    get(get(issue, "quote", False), "amountPaise", False),
                ),
                "The bill exceeds the approved quote. Get a new quote and approval first.",
            )
            call(
                requireValue,
                (
                    _v104
                    if truth(_v104 := get(input, "includeBefore", False))
                    else binary(
                        ">",
                        chain_end(get(get(issue, "photos", False), "length", True)),
                        0,
                    )
                ),
                "Add a before photo as well as the after photo and bill.",
            )
            call(
                get(transaction, "set", False),
                ("repairCompletionUploads/" + string(uploadId) + ""),
                obj(
                    input,
                    {"uploadId": uploadId},
                    {"fingerprint": fingerprint},
                    {"adminUid": get(auth, "uid", False)},
                    {"quoteVersion": get(get(issue, "quote", False), "version", False)},
                    {"status": "uploading"},
                    {"createdAtMs": call(now)},
                    {"expiresAtMs": binary("+", call(now), binary("*", 15, 60000))},
                ),
            )
            return obj(
                {"uploadId": uploadId},
                {"completed": False},
                {
                    "path": (
                        "repairCompletionUploads/"
                        + string(get(auth, "uid", False))
                        + "/"
                        + string(uploadId)
                        + ""
                    )
                },
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn99)
        return UNDEFINED

    @async_function
    async def _fn105(input=UNDEFINED, *_extra):
        @async_function
        async def check(transaction=UNDEFINED, *_extra):
            call(
                requireValue,
                chain_end(get(auth, "uid", True)),
                "Sign in again.",
                "unauthenticated",
            )
            upload = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "repairCompletionUploads/"
                        + string(get(input, "uploadId", False))
                        + ""
                    ),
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
                call(context, transaction, get(upload, "issueId", False), True)
            )
            if truth(binary("===", get(upload, "status", False), "completed")):
                call(
                    requireValue,
                    binary(
                        "===",
                        chain_end(
                            get(
                                get(get(current, "issue", False), "completion", False),
                                "uploadId",
                                True,
                            )
                        ),
                        get(input, "uploadId", False),
                    ),
                    "This completion was superseded.",
                )
                return obj({"upload": upload}, current)
            call(
                requireValue,
                (
                    binary(">", get(upload, "expiresAtMs", False), call(now))
                    if truth(
                        _v106 := binary(
                            "===", get(upload, "status", False), "uploading"
                        )
                    )
                    else _v106
                ),
                "This upload expired. Start again.",
            )
            call(version, get(current, "issue", False), upload)
            call(ready, get(current, "issue", False), get(current, "agreement", False))
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(
                            get(get(current, "issue", False), "quote", False),
                            "version",
                            False,
                        ),
                        get(upload, "quoteVersion", False),
                    )
                    if truth(
                        _v108 := (
                            unary(
                                "!",
                                get(get(current, "issue", False), "completion", False),
                            )
                            if truth(
                                _v107 := call(
                                    get(
                                        array(["assigned", "in_progress"]),
                                        "includes",
                                        False,
                                    ),
                                    get(get(current, "issue", False), "status", False),
                                )
                            )
                            else _v107
                        )
                    )
                    else _v108
                ),
                "The repair changed while uploading. Reopen it.",
                "aborted",
            )
            return obj({"upload": upload}, current)
            return UNDEFINED

        call(
            requireValue,
            call(
                get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                ("" if nullish(_v109 := get(input, "uploadId", False)) else _v109),
            ),
            "Choose the completion upload.",
            "invalid-argument",
        )
        initial = await resolve(call(get(store, "transaction", False), check))
        if truth(
            binary(
                "===", get(get(initial, "upload", False), "status", False), "completed"
            )
        ):
            return obj(
                {"issueId": get(get(initial, "upload", False), "issueId", False)},
                {"status": get(get(initial, "issue", False), "status", False)},
            )
        evidence = await resolve(
            call(get(files, "snapshot", False), get(initial, "upload", False))
        )

        @async_function
        async def _fn110(transaction=UNDEFINED, *_extra):
            _v111 = await resolve(call(check, transaction))
            upload = get(_v111, "upload")
            issue = get(_v111, "issue")
            agreement = get(_v111, "agreement")
            if truth(binary("===", get(upload, "status", False), "completed")):
                return obj(
                    {"issueId": get(upload, "issueId", False)},
                    {"status": get(issue, "status", False)},
                )
            eventId = call(hash, array([get(input, "uploadId", False), "complete"]))
            completion = obj(
                {"uploadId": get(input, "uploadId", False)},
                {"amountPaise": get(upload, "amountPaise", False)},
                {"invoiceNumber": get(upload, "invoiceNumber", False)},
                {"payoutDateISO": get(upload, "payoutDateISO", False)},
                {"vendorName": get(get(issue, "quote", False), "vendorName", False)},
                {"quoteVersion": get(get(issue, "quote", False), "version", False)},
                {"evidence": evidence},
                {"completedAtMs": call(now)},
                {"recordedBy": get(auth, "uid", False)},
            )
            call(
                get(transaction, "update", False),
                ("issues/" + string(get(upload, "issueId", False)) + ""),
                obj(
                    {"completion": completion},
                    {"finalBillPaise": get(upload, "amountPaise", False)},
                    {"status": "resolved"},
                    {
                        "workflowVersion": binary(
                            "+",
                            (
                                0
                                if nullish(
                                    _v112 := get(issue, "workflowVersion", False)
                                )
                                else _v112
                            ),
                            1,
                        )
                    },
                    {"updatedAt": call(get(store, "timestamp", False))},
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                ("repairCharges/" + string(get(upload, "issueId", False)) + ""),
                obj(
                    {"agreementId": get(issue, "agreementId", False)},
                    {"issueId": get(upload, "issueId", False)},
                    {"amountPaise": get(upload, "amountPaise", False)},
                    {"ownerUids": get(issue, "ownerUids", False)},
                    {"participantUids": get(agreement, "participantUids", False)},
                    {"payoutDateISO": get(upload, "payoutDateISO", False)},
                    {"status": "pending_reconciliation"},
                    {"source": "verified_repair_completion"},
                    {"completionUploadId": get(input, "uploadId", False)},
                    {"createdAtMs": call(now)},
                ),
            )
            event = obj(
                {"actorUid": get(auth, "uid", False)},
                {"action": "repair.completed"},
                {
                    "targetPath": (
                        "issues/" + string(get(upload, "issueId", False)) + ""
                    )
                },
                {"amountPaise": get(upload, "amountPaise", False)},
                {"quoteVersion": get(get(issue, "quote", False), "version", False)},
                {"createdAtMs": call(now)},
            )
            call(
                get(transaction, "set", False),
                (
                    "issues/"
                    + string(get(upload, "issueId", False))
                    + "/events/"
                    + string(eventId)
                    + ""
                ),
                event,
            )
            call(
                get(transaction, "set", False),
                ("adminAuditLogs/" + string(eventId) + ""),
                event,
            )
            call(
                get(transaction, "update", False),
                (
                    "repairCompletionUploads/"
                    + string(get(input, "uploadId", False))
                    + ""
                ),
                obj({"status": "completed"}, {"completedAtMs": call(now)}),
            )
            return obj(
                {"issueId": get(upload, "issueId", False)}, {"status": "resolved"}
            )
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn110))
        try:
            (
                await resolve(
                    call(get(files, "cleanup", False), get(initial, "upload", False))
                )
            )
        except Exception as _error113:
            pass
        return result
        return UNDEFINED

    @async_function
    async def _fn114(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                (
                    _v115
                    if truth(
                        _v115 := binary("===", get(input, "outcome", False), "working")
                    )
                    else call(text, get(input, "note", False), 10, 1000)
                )
                if truth(
                    _v116 := call(
                        get(array(["working", "not_working"]), "includes", False),
                        get(input, "outcome", False),
                    )
                )
                else _v116
            ),
            "Tell us whether the repair is working.",
            "invalid-argument",
        )

        @async_function
        async def _fn117(transaction=UNDEFINED, _arg118=UNDEFINED, *_extra):
            _v119 = _arg118
            issue = get(_v119, "issue")
            actor = get(_v119, "actor")
            call(
                requireValue,
                binary("===", get(actor, "role", False), "tenant"),
                "Only a verified tenant can confirm the repair.",
                "permission-denied",
            )
            call(
                requireValue,
                (
                    call(
                        get(
                            array(["resolved", "closed", "needs_attention"]),
                            "includes",
                            False,
                        ),
                        get(issue, "status", False),
                    )
                    if truth(_v120 := get(issue, "completion", False))
                    else _v120
                ),
                "The team has not uploaded the completed repair yet.",
            )
            confirmations = obj(
                get(issue, "tenantConfirmations", False),
                {
                    get(auth, "uid", False): obj(
                        {"outcome": get(input, "outcome", False)},
                        {
                            "note": (
                                call(get(get(input, "note", False), "trim", False))
                                if truth(
                                    binary(
                                        "===",
                                        get(input, "outcome", False),
                                        "not_working",
                                    )
                                )
                                else ""
                            )
                        },
                        {"recordedAtMs": call(now)},
                    )
                },
            )

            def _fn121(reply=UNDEFINED, *_extra):
                return binary("===", get(reply, "outcome", False), "not_working")
                return UNDEFINED

            return obj(
                {"tenantConfirmations": confirmations},
                {
                    "status": (
                        "needs_attention"
                        if truth(
                            call(
                                get(
                                    call(get(Object, "values", False), confirmations),
                                    "some",
                                    False,
                                ),
                                _fn121,
                            )
                        )
                        else "closed"
                    )
                },
            )
            return UNDEFINED

        return call(mutate, input, "repair.tenant_confirmed", False, _fn117)
        return UNDEFINED

    @async_function
    async def _fn122(input=UNDEFINED, *_extra):
        call(
            requireValue,
            call(
                get(array(["bill", "before", "after"]), "includes", False),
                get(input, "slot", False),
            ),
            "Choose repair evidence.",
            "invalid-argument",
        )

        @async_function
        async def _fn123(transaction=UNDEFINED, *_extra):
            _v124 = await resolve(
                call(context, transaction, get(input, "issueId", False))
            )
            issue = get(_v124, "issue")
            file = chain_end(
                get(
                    get(get(issue, "completion", False), "evidence", True),
                    get(input, "slot", False),
                    True,
                )
            )
            call(requireValue, file, "This evidence is unavailable.", "not-found")
            return file
            return UNDEFINED

        initial = await resolve(call(get(store, "transaction", False), _fn123))
        result = await resolve(call(get(files, "read", False), initial))

        @async_function
        async def _fn125(transaction=UNDEFINED, *_extra):
            _v126 = await resolve(
                call(context, transaction, get(input, "issueId", False))
            )
            issue = get(_v126, "issue")
            current = chain_end(
                get(
                    get(get(issue, "completion", False), "evidence", True),
                    get(input, "slot", False),
                    True,
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "===", get(current, "path", False), get(initial, "path", False)
                    )
                    if truth(
                        _v127 := binary(
                            "===",
                            chain_end(get(current, "generation", True)),
                            get(initial, "generation", False),
                        )
                    )
                    else _v127
                ),
                "This evidence changed. Reopen the repair.",
                "aborted",
            )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn125)))
        return result
        return UNDEFINED

    return obj(
        {"fromPhoto": _fn44},
        {"read": _fn57},
        {"quote": _fn59},
        {"approve": _fn69},
        {"schedule": _fn78},
        {"beginCompletion": _fn87},
        {"complete": _fn105},
        {"confirm": _fn114},
        {"readFile": _fn122},
    )
    return UNDEFINED
