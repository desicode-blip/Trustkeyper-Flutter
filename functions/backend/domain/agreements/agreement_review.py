"""Python port of agreement-review.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *


def requireValue(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(ReviewError, code, message))
    return UNDEFINED


def dateValue(value=UNDEFINED, *_extra):
    call(
        requireValue,
        (
            call(
                get(
                    Regex("^\\d{4}-\\d{2}-\\d{2}T00:00:00(?:\\.0+)?Z?$", ""),
                    "test",
                    False,
                ),
                value,
            )
            if truth(_v1 := binary("===", unary("typeof", value), "string"))
            else _v1
        ),
        "Save valid agreement dates before requesting review.",
    )
    date = construct(
        Date, ("" + string(call(get(value, "slice", False), 0, 10)) + "T00:00:00Z")
    )
    call(
        requireValue,
        (
            binary(
                "===",
                call(get(call(get(date, "toISOString", False)), "slice", False), 0, 10),
                call(get(value, "slice", False), 0, 10),
            )
            if truth(
                _v2 := call(
                    get(Number, "isFinite", False), call(get(date, "getTime", False))
                )
            )
            else _v2
        ),
        "Save valid agreement dates before requesting review.",
    )
    return date
    return UNDEFINED


def monthsAfter(date=UNDEFINED, months=UNDEFINED, *_extra):
    first = construct(
        Date,
        call(
            get(Date, "UTC", False),
            call(get(date, "getUTCFullYear", False)),
            binary("+", call(get(date, "getUTCMonth", False)), months),
            1,
        ),
    )
    last = call(
        get(
            construct(
                Date,
                call(
                    get(Date, "UTC", False),
                    call(get(first, "getUTCFullYear", False)),
                    binary("+", call(get(first, "getUTCMonth", False)), 1),
                    0,
                ),
            ),
            "getUTCDate",
            False,
        )
    )
    call(
        get(first, "setUTCDate", False),
        call(get(Math, "min", False), call(get(date, "getUTCDate", False)), last),
    )
    return first
    return UNDEFINED


def canonical(value=UNDEFINED, *_extra):
    if truth(call(get(Array, "isArray", False), value)):
        return call(get(value, "map", False), canonical)
    if truth(
        (
            binary("===", unary("typeof", value), "object")
            if truth(_v3 := value)
            else _v3
        )
    ):

        def _fn4(key=UNDEFINED, *_extra):
            return array([key, call(canonical, get(value, key, False))])
            return UNDEFINED

        return call(
            get(Object, "fromEntries", False),
            call(
                get(
                    call(get(call(get(Object, "keys", False), value), "sort", False)),
                    "map",
                    False,
                ),
                _fn4,
            ),
        )
    return value
    return UNDEFINED


from backend.shared.crypto import createHash, randomUUID


class ReviewError(DomainError):
    pass


def reviewSnapshot(data=UNDEFINED, *_extra):
    def parties(values=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("<=", get(values, "length", False), 20)
                if truth(
                    _v6 := (
                        binary(">=", get(values, "length", False), 1)
                        if truth(_v5 := call(get(Array, "isArray", False), values))
                        else _v5
                    )
                )
                else _v6
            ),
            "Add all owners and tenants before requesting review.",
        )
        phones = construct(Set)

        def _fn7(party=UNDEFINED, *_extra):
            call(
                requireValue,
                (
                    unary(
                        "!", call(get(phones, "has", False), get(party, "phone", False))
                    )
                    if truth(
                        _v16 := (
                            call(
                                get(Regex("^\\+91[1-9]\\d{9}$", ""), "test", False),
                                get(party, "phone", False),
                            )
                            if truth(
                                _v15 := (
                                    binary(
                                        "===",
                                        unary("typeof", get(party, "phone", False)),
                                        "string",
                                    )
                                    if truth(
                                        _v14 := (
                                            binary(
                                                "<=",
                                                get(
                                                    get(party, "name", False),
                                                    "length",
                                                    False,
                                                ),
                                                200,
                                            )
                                            if truth(
                                                _v13 := (
                                                    binary(
                                                        ">=",
                                                        get(
                                                            call(
                                                                get(
                                                                    get(
                                                                        party,
                                                                        "name",
                                                                        False,
                                                                    ),
                                                                    "trim",
                                                                    False,
                                                                )
                                                            ),
                                                            "length",
                                                            False,
                                                        ),
                                                        2,
                                                    )
                                                    if truth(
                                                        _v12 := (
                                                            binary(
                                                                "===",
                                                                unary(
                                                                    "typeof",
                                                                    get(
                                                                        party,
                                                                        "name",
                                                                        False,
                                                                    ),
                                                                ),
                                                                "string",
                                                            )
                                                            if truth(
                                                                _v11 := (
                                                                    unary(
                                                                        "!",
                                                                        call(
                                                                            get(
                                                                                partyIds,
                                                                                "has",
                                                                                False,
                                                                            ),
                                                                            get(
                                                                                party,
                                                                                "id",
                                                                                False,
                                                                            ),
                                                                        ),
                                                                    )
                                                                    if truth(
                                                                        _v10 := (
                                                                            call(
                                                                                get(
                                                                                    Regex(
                                                                                        "^[\\w-]{1,150}$",
                                                                                        "",
                                                                                    ),
                                                                                    "test",
                                                                                    False,
                                                                                ),
                                                                                get(
                                                                                    party,
                                                                                    "id",
                                                                                    False,
                                                                                ),
                                                                            )
                                                                            if truth(
                                                                                _v9 := (
                                                                                    binary(
                                                                                        "===",
                                                                                        unary(
                                                                                            "typeof",
                                                                                            get(
                                                                                                party,
                                                                                                "id",
                                                                                                False,
                                                                                            ),
                                                                                        ),
                                                                                        "string",
                                                                                    )
                                                                                    if truth(
                                                                                        _v8
                                                                                        := party
                                                                                    )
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
                                                )
                                            )
                                            else _v13
                                        )
                                    )
                                    else _v14
                                )
                            )
                            else _v15
                        )
                    )
                    else _v16
                ),
                "Check every person and remove duplicate contacts or identifiers.",
            )
            call(
                requireValue,
                (
                    (
                        _v18
                        if truth(_v18 := binary("===", get(party, "email", False), ""))
                        else call(
                            get(
                                Regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", ""),
                                "test",
                                False,
                            ),
                            get(party, "email", False),
                        )
                    )
                    if truth(
                        _v19 := (
                            binary(
                                "<=",
                                get(get(party, "email", False), "length", False),
                                254,
                            )
                            if truth(
                                _v17 := binary(
                                    "===",
                                    unary("typeof", get(party, "email", False)),
                                    "string",
                                )
                            )
                            else _v17
                        )
                    )
                    else _v19
                ),
                "Check the participant email addresses.",
            )
            call(get(partyIds, "add", False), get(party, "id", False))
            call(get(phones, "add", False), get(party, "phone", False))
            for _item20 in iterable(array(["rentSharePaise", "depositSharePaise"])):
                field = _item20
                call(
                    requireValue,
                    (
                        binary("<=", get(party, field, False), 10000000000)
                        if truth(
                            _v22 := (
                                binary(">=", get(party, field, False), 0)
                                if truth(
                                    _v21 := call(
                                        get(Number, "isSafeInteger", False),
                                        get(party, field, False),
                                    )
                                )
                                else _v21
                            )
                        )
                        else _v22
                    ),
                    "Save valid integer-paise participant shares.",
                )

            def _fn23(field=UNDEFINED, *_extra):
                return array([field, get(party, field, False)])
                return UNDEFINED

            return call(
                get(Object, "fromEntries", False),
                call(
                    get(
                        array(
                            [
                                "id",
                                "name",
                                "phone",
                                "email",
                                "rentSharePaise",
                                "depositSharePaise",
                            ]
                        ),
                        "map",
                        False,
                    ),
                    _fn23,
                ),
            )
            return UNDEFINED

        return call(get(values, "map", False), _fn7)
        return UNDEFINED

    call(
        requireValue,
        (
            binary(
                "<=", get(get(data, "propertyAddress", False), "length", False), 2000
            )
            if truth(
                _v25 := (
                    binary(
                        "===",
                        unary("typeof", get(data, "propertyAddress", False)),
                        "string",
                    )
                    if truth(
                        _v24 := binary(
                            "===", chain_end(get(data, "schemaVersion", True)), 2
                        )
                    )
                    else _v24
                )
            )
            else _v25
        ),
        "Save a complete current-format draft before requesting review.",
    )
    partyIds = construct(Set)
    owners = call(parties, get(data, "owners", False))
    tenants = call(parties, get(data, "tenants", False))
    amountFields = array(
        [
            "monthlyRentPaise",
            "monthlyMaintenancePaise",
            "securityDepositPaise",
            "ownerBrokeragePaise",
            "tenantBrokeragePaise",
        ]
    )
    for _item26 in iterable(amountFields):
        field = _item26
        call(
            requireValue,
            (
                binary("<=", get(data, field, False), 10000000000)
                if truth(
                    _v28 := (
                        binary(">=", get(data, field, False), 0)
                        if truth(
                            _v27 := call(
                                get(Number, "isSafeInteger", False),
                                get(data, field, False),
                            )
                        )
                        else _v27
                    )
                )
                else _v28
            ),
            "Save valid integer-paise rent, deposit and brokerage amounts.",
        )
    call(
        requireValue,
        (
            binary(
                "<=",
                binary(
                    "+",
                    get(data, "ownerBrokeragePaise", False),
                    get(data, "tenantBrokeragePaise", False),
                ),
                10000000000,
            )
            if truth(
                _v30 := (
                    binary(">", get(data, "securityDepositPaise", False), 0)
                    if truth(
                        _v29 := binary(">", get(data, "monthlyRentPaise", False), 0)
                    )
                    else _v29
                )
            )
            else _v30
        ),
        "Check the rent, deposit and brokerage totals.",
    )
    for _item31 in iterable(
        array(
            [
                array(["rentSharePaise", "monthlyRentPaise"]),
                array(["depositSharePaise", "securityDepositPaise"]),
            ]
        )
    ):
        _v32 = _item31
        share = get(_v32, 0)
        total = get(_v32, 1)

        def _fn33(sum=UNDEFINED, party=UNDEFINED, *_extra):
            return binary("+", sum, get(party, share, False))
            return UNDEFINED

        call(
            requireValue,
            binary(
                "===",
                call(get(tenants, "reduce", False), _fn33, 0),
                get(data, total, False),
            ),
            "Tenant shares must exactly match the agreement totals.",
        )
    start = call(dateValue, get(data, "startDateISO", False))
    end = call(dateValue, get(data, "endDateISO", False))
    call(
        requireValue,
        (
            binary("<=", get(data, "noticeMonths", False), 12)
            if truth(
                _v40 := (
                    binary(">=", get(data, "noticeMonths", False), 1)
                    if truth(
                        _v39 := (
                            call(
                                get(Number, "isInteger", False),
                                get(data, "noticeMonths", False),
                            )
                            if truth(
                                _v38 := (
                                    binary("<=", get(data, "lockInMonths", False), 60)
                                    if truth(
                                        _v37 := (
                                            binary(
                                                ">=",
                                                get(data, "lockInMonths", False),
                                                0,
                                            )
                                            if truth(
                                                _v36 := (
                                                    call(
                                                        get(Number, "isInteger", False),
                                                        get(
                                                            data, "lockInMonths", False
                                                        ),
                                                    )
                                                    if truth(
                                                        _v35 := (
                                                            call(
                                                                get(
                                                                    array([1, 5, 10]),
                                                                    "includes",
                                                                    False,
                                                                ),
                                                                get(
                                                                    data,
                                                                    "rentDueDay",
                                                                    False,
                                                                ),
                                                            )
                                                            if truth(
                                                                _v34 := binary(
                                                                    ">", end, start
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
                        )
                    )
                    else _v39
                )
            )
            else _v40
        ),
        "Check the agreement dates, due day, lock-in and notice.",
    )
    boundary = construct(Date, binary("+", call(get(end, "getTime", False)), 86400000))
    call(
        requireValue,
        (
            binary(
                "<=",
                call(monthsAfter, start, get(data, "noticeMonths", False)),
                boundary,
            )
            if truth(
                _v41 := binary(
                    "<=",
                    call(monthsAfter, start, get(data, "lockInMonths", False)),
                    boundary,
                )
            )
            else _v41
        ),
        "Lock-in and notice cannot exceed the agreement period.",
    )

    def _fn42(field=UNDEFINED, *_extra):
        return array([field, get(data, field, False)])
        return UNDEFINED

    return call(
        canonical,
        obj(
            {"templateVersion": "demo-v1"},
            {"signable": False},
            {
                "propertyAddress": call(
                    get(get(data, "propertyAddress", False), "trim", False)
                )
            },
            {"owners": owners},
            {"tenants": tenants},
            call(
                get(Object, "fromEntries", False),
                call(
                    get(
                        array(
                            [
                                Spread(amountFields),
                                "startDateISO",
                                "endDateISO",
                                "rentDueDay",
                                "lockInMonths",
                                "noticeMonths",
                            ]
                        ),
                        "map",
                        False,
                    ),
                    _fn42,
                ),
            ),
        ),
    )
    return UNDEFINED


def createAgreementReviewService(_arg43=UNDEFINED, *_extra):
    _v44 = _arg43
    store = get(_v44, "store")
    uid = get(_v44, "uid")
    _v45 = get(_v44, "now")
    if _v45 is UNDEFINED:
        _v45 = get(Date, "now", False)
    now = _v45
    _v46 = get(_v44, "eventId")
    if _v46 is UNDEFINED:
        _v46 = randomUUID
    eventId = _v46

    def inputs(agreementId=UNDEFINED, revision=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(">", get(uid, "length", False), 0)
                if truth(_v47 := binary("===", unary("typeof", uid), "string"))
                else _v47
            ),
            "Log in again.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                binary(">=", revision, 1)
                if truth(
                    _v50 := (
                        call(get(Number, "isSafeInteger", False), revision)
                        if truth(
                            _v49 := (
                                call(
                                    get(Regex("^[\\w-]{1,150}$", ""), "test", False),
                                    agreementId,
                                )
                                if truth(
                                    _v48 := binary(
                                        "===", unary("typeof", agreementId), "string"
                                    )
                                )
                                else _v48
                            )
                        )
                        else _v49
                    )
                )
                else _v50
            ),
            "Choose a saved draft revision.",
            "invalid-argument",
        )
        return "agreements/" + string(agreementId) + ""
        return UNDEFINED

    @async_function
    async def records(
        transaction=UNDEFINED,
        path=UNDEFINED,
        revision=UNDEFINED,
        role=UNDEFINED,
        *_extra,
    ):
        profile = await resolve(
            call(get(transaction, "get", False), ("users/" + string(uid) + ""))
        )
        data = await resolve(call(get(transaction, "get", False), path))
        call(
            requireValue,
            (
                (
                    _v53
                    if truth(_v53 := binary("!==", role, "broker"))
                    else await broker_approved(transaction, uid, profile)
                )
                if truth(
                    _v54 := (
                        binary("!==", get(profile, "paused", False), True)
                        if truth(
                            _v52 := (
                                call(
                                    get(
                                        get(profile, "roles", False), "includes", False
                                    ),
                                    role,
                                )
                                if truth(
                                    _v51 := call(
                                        get(Array, "isArray", False),
                                        chain_end(get(profile, "roles", True)),
                                    )
                                )
                                else _v51
                            )
                        )
                        else _v52
                    )
                )
                else _v54
            ),
            "This account cannot perform that action.",
            "permission-denied",
        )
        call(
            requireValue,
            (
                (
                    _v55
                    if truth(_v55 := binary("!==", role, "broker"))
                    else binary("===", get(data, "brokerUid", False), uid)
                )
                if truth(_v56 := data)
                else _v56
            ),
            "Agreement unavailable.",
            "permission-denied",
        )
        call(
            requireValue,
            binary("===", get(data, "revision", False), revision),
            "This draft changed. Reopen it before continuing.",
            "aborted",
        )
        return data
        return UNDEFINED

    def audit(
        transaction=UNDEFINED,
        path=UNDEFINED,
        revision=UNDEFINED,
        action=UNDEFINED,
        timestamp=UNDEFINED,
        id=UNDEFINED,
        metadata=UNDEFINED,
        *_extra,
    ):
        if metadata is UNDEFINED:
            metadata = obj()
        entry = obj(
            {"action": action},
            {"actorUid": uid},
            {"revision": revision},
            {"createdAtMs": timestamp},
            metadata,
        )
        call(
            get(transaction, "set", False),
            ("" + string(path) + "/events/" + string(id) + ""),
            entry,
        )
        call(
            get(transaction, "set", False),
            ("adminAuditLogs/" + string(id) + ""),
            obj(entry, {"targetPath": path}),
        )
        return UNDEFINED

    @async_function
    async def _fn57(_arg58=UNDEFINED, *_extra):
        _v59 = _arg58
        agreementId = get(_v59, "agreementId")
        revision = get(_v59, "revision")
        path = call(inputs, agreementId, revision)
        id = call(eventId)
        timestamp = call(now)

        @async_function
        async def _fn60(transaction=UNDEFINED, *_extra):
            data = await resolve(call(records, transaction, path, revision, "broker"))
            call(
                requireValue,
                (
                    binary(
                        "===", get(get(data, "participantUids", False), 0, False), uid
                    )
                    if truth(
                        _v62 := (
                            binary(
                                "===",
                                get(
                                    get(data, "participantUids", False), "length", False
                                ),
                                1,
                            )
                            if truth(
                                _v61 := call(
                                    get(Array, "isArray", False),
                                    get(data, "participantUids", False),
                                )
                            )
                            else _v61
                        )
                    )
                    else _v62
                ),
                "This private draft already has linked participants.",
            )
            if truth(
                (
                    call(
                        get(
                            array(["review_requested", "under_review", "reviewed"]),
                            "includes",
                            False,
                        ),
                        get(data, "status", False),
                    )
                    if truth(
                        _v63 := binary(
                            "===", get(data, "lastReviewRevision", False), revision
                        )
                    )
                    else _v63
                )
            ):
                return obj(
                    {"agreementId": agreementId},
                    {"revision": revision},
                    {"status": get(data, "status", False)},
                )
            call(
                requireValue,
                (
                    binary(
                        "<",
                        (
                            0
                            if nullish(_v64 := get(data, "lastReviewRevision", False))
                            else _v64
                        ),
                        revision,
                    )
                    if truth(_v65 := binary("===", get(data, "status", False), "draft"))
                    else _v65
                ),
                "Save a new revision before requesting another review.",
            )
            snapshot = call(reviewSnapshot, data)
            digest = call(
                get(
                    call(
                        get(call(createHash, "sha256"), "update", False),
                        call(get(JSON, "stringify", False), snapshot),
                    ),
                    "digest",
                    False,
                ),
                "hex",
            )
            roundId = call(
                get(
                    call(
                        get(call(createHash, "sha256"), "update", False),
                        call(
                            get(JSON, "stringify", False),
                            array([agreementId, revision]),
                        ),
                    ),
                    "digest",
                    False,
                ),
                "hex",
            )
            approval = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementApprovalRounds/" + string(roundId) + ""),
                )
            )
            parties = array(
                [
                    Spread(get(snapshot, "owners", False)),
                    Spread(get(snapshot, "tenants", False)),
                ]
            )

            def _fn67(party=UNDEFINED, *_extra):
                return (
                    binary(
                        "===",
                        get(
                            get(
                                get(approval, "replies", False),
                                get(party, "id", False),
                                False,
                            ),
                            "digest",
                            False,
                        ),
                        digest,
                    )
                    if truth(
                        _v69 := (
                            binary(
                                "===",
                                get(
                                    get(
                                        get(approval, "replies", False),
                                        get(party, "id", False),
                                        False,
                                    ),
                                    "revision",
                                    False,
                                ),
                                revision,
                            )
                            if truth(
                                _v68 := binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(
                                                get(approval, "replies", False),
                                                get(party, "id", False),
                                                True,
                                            ),
                                            "status",
                                            True,
                                        )
                                    ),
                                    "agreed",
                                )
                            )
                            else _v68
                        )
                    )
                    else _v69
                )
                return UNDEFINED

            call(
                requireValue,
                (
                    call(get(parties, "every", False), _fn67)
                    if truth(
                        _v70 := (
                            binary("===", get(approval, "digest", False), digest)
                            if truth(
                                _v66 := binary(
                                    "===",
                                    chain_end(get(approval, "revision", True)),
                                    revision,
                                )
                            )
                            else _v66
                        )
                    )
                    else _v70
                ),
                "Every owner and tenant must reply yes to this saved version before team review.",
            )
            call(
                get(transaction, "set", False),
                ("" + string(path) + "/reviews/" + string(revision) + ""),
                obj(
                    {"snapshot": snapshot},
                    {"digest": digest},
                    {"revision": revision},
                    {"requestedBy": uid},
                    {"requestedAtMs": timestamp},
                ),
            )
            call(
                get(transaction, "update", False),
                path,
                obj(
                    {"status": "review_requested"},
                    {"lastReviewRevision": revision},
                    {"reviewDigest": digest},
                    {"reviewTemplateVersion": "demo-v1"},
                    {"reviewSignable": False},
                    {"reviewRequestedAtMs": timestamp},
                    {"updatedAtMs": timestamp},
                ),
            )
            call(
                audit,
                transaction,
                path,
                revision,
                "agreement.review_requested",
                timestamp,
                id,
                obj({"digest": digest}),
            )
            return obj(
                {"agreementId": agreementId},
                {"revision": revision},
                {"status": "review_requested"},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn60)
        return UNDEFINED

    @async_function
    async def _fn71(_arg72=UNDEFINED, *_extra):
        _v73 = _arg72
        agreementId = get(_v73, "agreementId")
        revision = get(_v73, "revision")
        step = get(_v73, "step")
        reason = get(_v73, "reason")
        path = call(inputs, agreementId, revision)
        call(
            requireValue,
            call(
                get(
                    array(["request_received", "reviewed", "return_to_broker"]),
                    "includes",
                    False,
                ),
                step,
            ),
            "Demo agreements cannot be stamped, sent for signature or marked signed.",
            "failed-precondition",
        )
        if truth(binary("===", step, "return_to_broker")):
            call(
                requireValue,
                (
                    binary("<=", get(reason, "length", False), 500)
                    if truth(
                        _v75 := (
                            binary(
                                ">=",
                                get(call(get(reason, "trim", False)), "length", False),
                                5,
                            )
                            if truth(
                                _v74 := binary("===", unary("typeof", reason), "string")
                            )
                            else _v74
                        )
                    )
                    else _v75
                ),
                "Give the property agent a correction reason (5–500 characters).",
                "invalid-argument",
            )
        id = call(eventId)
        timestamp = call(now)

        @async_function
        async def _fn76(transaction=UNDEFINED, *_extra):
            data = await resolve(call(records, transaction, path, revision, "admin"))
            call(
                requireValue,
                (
                    binary("===", get(data, "reviewSignable", False), False)
                    if truth(
                        _v78 := (
                            binary(
                                "===", get(data, "lastReviewRevision", False), revision
                            )
                            if truth(
                                _v77 := call(
                                    get(
                                        array(
                                            [
                                                "review_requested",
                                                "under_review",
                                                "reviewed",
                                            ]
                                        ),
                                        "includes",
                                        False,
                                    ),
                                    get(data, "status", False),
                                )
                            )
                            else _v77
                        )
                    )
                    else _v78
                ),
                "This agreement is not awaiting demo review.",
            )
            review = await resolve(
                call(
                    get(transaction, "get", False),
                    ("" + string(path) + "/reviews/" + string(revision) + ""),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "===",
                        chain_end(
                            get(get(review, "snapshot", False), "signable", True)
                        ),
                        False,
                    )
                    if truth(
                        _v79 := binary(
                            "===",
                            chain_end(get(review, "digest", True)),
                            get(data, "reviewDigest", False),
                        )
                    )
                    else _v79
                ),
                "The review evidence is missing or mismatched.",
            )
            status = (
                "draft"
                if truth(binary("===", step, "return_to_broker"))
                else (
                    "reviewed"
                    if truth(binary("===", step, "reviewed"))
                    else "under_review"
                )
            )
            if truth(binary("===", get(data, "status", False), status)):
                return obj(
                    {"agreementId": agreementId},
                    {"revision": revision},
                    {"status": status},
                )
            call(
                requireValue,
                (
                    _v80
                    if truth(_v80 := binary("!==", step, "request_received"))
                    else binary("===", get(data, "status", False), "review_requested")
                ),
                "Review cannot move backwards.",
            )
            call(
                requireValue,
                (
                    _v81
                    if truth(_v81 := binary("!==", step, "reviewed"))
                    else binary("===", get(data, "status", False), "under_review")
                ),
                "Receive the review request first.",
            )
            call(
                get(transaction, "update", False),
                path,
                obj(
                    {"status": status},
                    {"adminStep": step},
                    {"reviewUpdatedBy": uid},
                    {"reviewUpdatedAtMs": timestamp},
                    {
                        "reviewReturnReason": (
                            call(get(reason, "trim", False))
                            if truth(binary("===", step, "return_to_broker"))
                            else ""
                        )
                    },
                    {"updatedAtMs": timestamp},
                ),
            )
            call(
                audit,
                transaction,
                path,
                revision,
                ("agreement." + string(step) + ""),
                timestamp,
                id,
                (
                    obj({"reason": call(get(reason, "trim", False))})
                    if truth(binary("===", step, "return_to_broker"))
                    else obj()
                ),
            )
            return obj(
                {"agreementId": agreementId}, {"revision": revision}, {"status": status}
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn76)
        return UNDEFINED

    return obj({"submit": _fn57}, {"record": _fn71})
    return UNDEFINED
