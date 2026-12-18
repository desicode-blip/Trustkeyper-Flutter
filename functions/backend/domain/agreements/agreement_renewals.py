"""Python port of agreement-renewals.js; callable/data contracts preserved."""

from backend.shared.compat import *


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


from backend.shared.crypto import createHash
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest


class RenewalError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(RenewalError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), value)
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


safe = _fn2


def createAgreementRenewalService(_arg4=UNDEFINED, *_extra):
    _v5 = _arg4
    auth = get(_v5, "auth")
    store = get(_v5, "store")
    _v6 = get(_v5, "now")
    if _v6 is UNDEFINED:
        _v6 = get(Date, "now", False)
    now = _v6

    @async_function
    async def _fn7(_arg8=UNDEFINED, *_extra):
        _v9 = _arg8
        sourceAgreementId = get(_v9, "sourceAgreementId")
        revision = get(_v9, "revision")
        digest = get(_v9, "digest")
        operationId = get(_v9, "operationId")
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again to renew an agreement.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), operationId)
                if truth(
                    _v15 := (
                        binary("===", unary("typeof", operationId), "string")
                        if truth(
                            _v14 := (
                                call(
                                    get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                                    digest,
                                )
                                if truth(
                                    _v13 := (
                                        binary("===", unary("typeof", digest), "string")
                                        if truth(
                                            _v12 := (
                                                binary(">", revision, 0)
                                                if truth(
                                                    _v11 := (
                                                        call(
                                                            get(
                                                                Number,
                                                                "isSafeInteger",
                                                                False,
                                                            ),
                                                            revision,
                                                        )
                                                        if truth(
                                                            _v10 := call(
                                                                safe, sourceAgreementId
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
            ),
            "Choose a current signed agreement.",
            "invalid-argument",
        )
        sourcePath = "agreements/" + string(sourceAgreementId) + ""

        @async_function
        async def _fn16(transaction=UNDEFINED, *_extra):
            profile = await resolve(
                call(
                    get(transaction, "get", False),
                    ("users/" + string(get(auth, "uid", False)) + ""),
                )
            )
            source = await resolve(call(get(transaction, "get", False), sourcePath))
            call(
                requireValue,
                (
                    chain_end(
                        call(
                            get(
                                get(source, "participantUids", False), "includes", True
                            ),
                            get(auth, "uid", False),
                        )
                    )
                    if truth(
                        _v20 := (
                            binary(
                                "===",
                                chain_end(get(source, "brokerUid", True)),
                                get(auth, "uid", False),
                            )
                            if truth(
                                _v19 := (
                                    binary("!==", get(profile, "paused", False), True)
                                    if truth(
                                        _v18 := (
                                            binary(
                                                "===",
                                                get(profile, "approvalStatus", False),
                                                "approved",
                                            )
                                            if truth(
                                                _v17 := chain_end(
                                                    call(
                                                        get(
                                                            get(profile, "roles", True),
                                                            "includes",
                                                            True,
                                                        ),
                                                        "broker",
                                                    )
                                                )
                                            )
                                            else _v17
                                        )
                                    )
                                    else _v18
                                )
                            )
                            else _v19
                        )
                    )
                    else _v20
                ),
                "Only this home's approved broker can renew it.",
                "permission-denied",
            )
            call(
                requireValue,
                binary("===", get(source, "revision", False), revision),
                "This agreement changed. Choose it again.",
                "aborted",
            )
            call(
                requireValue,
                call(
                    get(array(["signed_copy_received", "active"]), "includes", False),
                    get(source, "status", False),
                ),
                "Only signed agreements can be renewed.",
            )
            snapshot = UNDEFINED
            try:
                (snapshot := call(reviewSnapshot, source))
            except Exception as _error21:
                raise as_exception(
                    construct(
                        RenewalError,
                        "failed-precondition",
                        "The original needs a complete reviewed set of terms.",
                    )
                )
            currentDigest = call(approvalDigest, snapshot)
            copy = get(source, "agreementCopy", False)
            call(
                requireValue,
                binary("===", currentDigest, digest),
                "The original terms changed. Choose it again.",
                "aborted",
            )
            call(
                requireValue,
                (
                    call(
                        get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                        (
                            ""
                            if nullish(
                                _v27 := chain_end(
                                    get(get(copy, "file", False), "sha256", True)
                                )
                            )
                            else _v27
                        ),
                    )
                    if truth(
                        _v28 := (
                            chain_end(get(get(copy, "file", False), "generation", True))
                            if truth(
                                _v26 := (
                                    call(safe, get(copy, "uploadId", False))
                                    if truth(
                                        _v25 := (
                                            binary(
                                                "===",
                                                get(copy, "agreementId", False),
                                                sourceAgreementId,
                                            )
                                            if truth(
                                                _v24 := (
                                                    binary(
                                                        "===",
                                                        get(copy, "digest", False),
                                                        currentDigest,
                                                    )
                                                    if truth(
                                                        _v23 := (
                                                            binary(
                                                                "===",
                                                                get(
                                                                    copy,
                                                                    "revision",
                                                                    False,
                                                                ),
                                                                revision,
                                                            )
                                                            if truth(
                                                                _v22 := binary(
                                                                    "===",
                                                                    chain_end(
                                                                        get(
                                                                            copy,
                                                                            "mode",
                                                                            True,
                                                                        )
                                                                    ),
                                                                    "externally_signed",
                                                                )
                                                            )
                                                            else _v22
                                                        )
                                                    )
                                                    else _v23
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
                    else _v28
                ),
                "The genuine signed original is not ready.",
            )
            call(
                requireValue,
                call(safe, get(source, "propertyId", False)),
                "Link this agreement to its actual home first.",
            )
            property = await resolve(
                call(
                    get(transaction, "get", False),
                    ("properties/" + string(get(source, "propertyId", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    chain_end(
                        call(
                            get(
                                get(property, "participantUids", False),
                                "includes",
                                True,
                            ),
                            get(auth, "uid", False),
                        )
                    )
                    if truth(
                        _v29 := binary(
                            "===",
                            chain_end(get(property, "brokerUid", True)),
                            get(auth, "uid", False),
                        )
                    )
                    else _v29
                ),
                "This broker no longer manages the home.",
                "permission-denied",
            )
            call(
                requireValue,
                (
                    _v30
                    if truth(
                        _v30 := unary("!", get(property, "activeAgreementId", False))
                    )
                    else binary(
                        "===",
                        get(property, "activeAgreementId", False),
                        sourceAgreementId,
                    )
                ),
                "Another agreement is already active for this home.",
            )
            if truth(get(source, "activeRenewalId", False)):
                call(
                    requireValue,
                    call(safe, get(source, "activeRenewalId", False)),
                    "The renewal link needs team review.",
                )
                existing = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "agreements/"
                            + string(get(source, "activeRenewalId", False))
                            + ""
                        ),
                    )
                )
                call(
                    requireValue,
                    (
                        binary(
                            "===", get(existing, "renewalSourceDigest", False), digest
                        )
                        if truth(
                            _v33 := (
                                binary(
                                    "===",
                                    get(existing, "renewalSourceRevision", False),
                                    revision,
                                )
                                if truth(
                                    _v32 := (
                                        binary(
                                            "===",
                                            get(existing, "renewalSourceId", False),
                                            sourceAgreementId,
                                        )
                                        if truth(
                                            _v31 := binary(
                                                "===",
                                                chain_end(
                                                    get(existing, "brokerUid", True)
                                                ),
                                                get(auth, "uid", False),
                                            )
                                        )
                                        else _v31
                                    )
                                )
                                else _v32
                            )
                        )
                        else _v33
                    ),
                    "The linked renewal needs team review.",
                )
                call(
                    requireValue,
                    call(
                        get(
                            array(
                                [
                                    "draft",
                                    "review_requested",
                                    "under_review",
                                    "reviewed",
                                ]
                            ),
                            "includes",
                            False,
                        ),
                        get(existing, "status", False),
                    ),
                    "A renewal already exists for this agreement. Open it from Records.",
                )
                return obj(
                    {"agreementId": get(source, "activeRenewalId", False)},
                    {"status": get(existing, "status", False)},
                    {"resumed": True},
                )
            agreementId = call(
                get(
                    call(
                        get(call(createHash, "sha256"), "update", False),
                        call(
                            get(JSON, "stringify", False),
                            array(
                                [
                                    get(auth, "uid", False),
                                    sourceAgreementId,
                                    operationId,
                                ]
                            ),
                        ),
                    ),
                    "digest",
                    False,
                ),
                "hex",
            )
            targetPath = "agreements/" + string(agreementId) + ""
            call(
                requireValue,
                unary(
                    "!",
                    (await resolve(call(get(transaction, "get", False), targetPath))),
                ),
                "This renewal already exists. Refresh your records.",
                "already-exists",
            )
            start = construct(
                Date,
                (
                    ""
                    + string(
                        call(
                            get(get(snapshot, "endDateISO", False), "slice", False),
                            0,
                            10,
                        )
                    )
                    + "T00:00:00Z"
                ),
            )
            call(
                get(start, "setUTCDate", False),
                binary("+", call(get(start, "getUTCDate", False)), 1),
            )
            duration = call(
                get(Math, "max", False),
                11,
                get(snapshot, "lockInMonths", False),
                get(snapshot, "noticeMonths", False),
            )
            end = call(monthsAfter, start, duration)
            call(
                get(end, "setUTCDate", False),
                binary("-", call(get(end, "getUTCDate", False)), 1),
            )
            fields = array(
                [
                    "propertyAddress",
                    "owners",
                    "tenants",
                    "monthlyRentPaise",
                    "monthlyMaintenancePaise",
                    "securityDepositPaise",
                    "ownerBrokeragePaise",
                    "tenantBrokeragePaise",
                    "rentDueDay",
                    "lockInMonths",
                    "noticeMonths",
                ]
            )

            def _fn34(field=UNDEFINED, *_extra):
                return array([field, get(snapshot, field, False)])
                return UNDEFINED

            def _fn35(person=UNDEFINED, *_extra):
                return get(person, "name", False)
                return UNDEFINED

            draft = obj(
                call(
                    get(Object, "fromEntries", False),
                    call(get(fields, "map", False), _fn34),
                ),
                {"schemaVersion": 2},
                {"propertyId": get(source, "propertyId", False)},
                (
                    obj({"propertyDetails": get(source, "propertyDetails", False)})
                    if truth(get(source, "propertyDetails", False))
                    else obj()
                ),
                {
                    "startDateISO": call(
                        get(call(get(start, "toISOString", False)), "slice", False),
                        0,
                        unary("-", 1),
                    )
                },
                {
                    "endDateISO": call(
                        get(call(get(end, "toISOString", False)), "slice", False),
                        0,
                        unary("-", 1),
                    )
                },
                {"effectiveDate": start},
                {"endDate": end},
                {"status": "draft"},
                {"revision": 1},
                {"brokerUid": get(auth, "uid", False)},
                {"participantUids": array([get(auth, "uid", False)])},
                {"renewalSourceId": sourceAgreementId},
                {"renewalSourceRevision": revision},
                {"renewalSourceDigest": digest},
                {
                    "partyNames": call(
                        get(
                            array(
                                [
                                    Spread(get(snapshot, "owners", False)),
                                    Spread(get(snapshot, "tenants", False)),
                                ]
                            ),
                            "map",
                            False,
                        ),
                        _fn35,
                    )
                },
                {"owner": get(get(snapshot, "owners", False), 0, False)},
                {"tenant": get(get(snapshot, "tenants", False), 0, False)},
                {
                    "brokerageFeePaise": binary(
                        "+",
                        get(snapshot, "ownerBrokeragePaise", False),
                        get(snapshot, "tenantBrokeragePaise", False),
                    )
                },
                {
                    "brokeragePayer": (
                        (
                            "none"
                            if truth(
                                binary(
                                    "===",
                                    get(snapshot, "tenantBrokeragePaise", False),
                                    0,
                                )
                            )
                            else "tenant"
                        )
                        if truth(
                            binary(
                                "===", get(snapshot, "ownerBrokeragePaise", False), 0
                            )
                        )
                        else (
                            "owner"
                            if truth(
                                binary(
                                    "===",
                                    get(snapshot, "tenantBrokeragePaise", False),
                                    0,
                                )
                            )
                            else "split"
                        )
                    )
                },
                {"createdAt": call(get(store, "timestamp", False))},
                {"updatedAt": call(get(store, "timestamp", False))},
            )
            call(reviewSnapshot, draft)
            call(get(transaction, "set", False), targetPath, draft)
            call(
                get(transaction, "update", False),
                sourcePath,
                obj(
                    {"activeRenewalId": agreementId},
                    {"updatedAt": call(get(store, "timestamp", False))},
                ),
            )
            event = obj(
                {"action": "renewal_draft_created"},
                {"actorUid": get(auth, "uid", False)},
                {"sourceAgreementId": sourceAgreementId},
                {"sourceRevision": revision},
                {"sourceDigest": digest},
                {"agreementId": agreementId},
                {"createdAtMs": call(now)},
                {"revision": 1},
            )
            call(
                get(transaction, "set", False),
                ("" + string(targetPath) + "/events/renewal-created"),
                event,
            )
            call(
                get(transaction, "set", False),
                ("adminAuditLogs/renewal-" + string(agreementId) + ""),
                obj(event, {"targetPath": targetPath}),
            )
            return obj(
                {"agreementId": agreementId}, {"status": "draft"}, {"resumed": False}
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn16)
        return UNDEFINED

    return obj({"create": _fn7})
    return UNDEFINED
