"""Python port of tenant-setup.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.agreements.agreement_review import reviewSnapshot


class TenantSetupError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(TenantSetupError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        binary(">=", value, 0)
        if truth(_v3 := call(get(Number, "isSafeInteger", False), value))
        else _v3
    )
    return UNDEFINED


money = _fn2


def _fn4(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), value)
        if truth(_v5 := binary("===", unary("typeof", value), "string"))
        else _v5
    )
    return UNDEFINED


safeId = _fn4


def _fn6(value=UNDEFINED, *_extra):
    return (
        call(get(value, "trim", False))
        if truth(binary("===", unary("typeof", value), "string"))
        else ""
    )
    return UNDEFINED


clean = _fn6


def createTenantSetupService(_arg7=UNDEFINED, *_extra):
    _v8 = _arg7
    auth = get(_v8, "auth")
    store = get(_v8, "store")
    _v9 = get(_v8, "now")
    if _v9 is UNDEFINED:
        _v9 = get(Date, "now", False)
    now = _v9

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
        user = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                chain_end(
                    call(
                        get(get(user, "roles", False), "includes", True),
                        ("admin" if truth(admin) else "tenant"),
                    )
                )
                if truth(
                    _v11 := (
                        binary("!==", get(user, "paused", False), True)
                        if truth(_v10 := user)
                        else _v10
                    )
                )
                else _v11
            ),
            "This account cannot open this request.",
            "permission-denied",
        )
        return user
        return UNDEFINED

    @async_function
    async def context(transaction=UNDEFINED, input=UNDEFINED, *_extra):
        (await resolve(call(profile, transaction)))
        call(
            requireValue,
            call(safeId, get(input, "agreementId", False)),
            "Choose your linked agreement.",
            "invalid-argument",
        )
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(get(input, "agreementId", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                chain_end(
                    call(
                        get(get(agreement, "participantUids", False), "includes", True),
                        get(auth, "uid", False),
                    )
                )
                if truth(_v12 := agreement)
                else _v12
            ),
            "This home is not linked to your account.",
            "permission-denied",
        )
        call(
            requireValue,
            unary(
                "!",
                call(
                    get(
                        array(["cancelled", "deleted", "terminated"]), "includes", False
                    ),
                    get(agreement, "status", False),
                ),
            ),
            "This agreement is no longer active.",
        )
        call(
            requireValue,
            call(safeId, get(agreement, "brokerUid", False)),
            "Your property agent details need team review.",
        )
        broker = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(agreement, "brokerUid", False)) + ""),
            )
        )
        tenants = (
            get(agreement, "tenants", False)
            if truth(
                call(get(Array, "isArray", False), get(agreement, "tenants", False))
            )
            else array([])
        )

        def _fn14(person=UNDEFINED, *_extra):
            return (
                binary("===", get(person, "uid", False), get(auth, "uid", False))
                if truth(_v15 := binary("===", get(person, "role", False), "tenant"))
                else _v15
            )
            return UNDEFINED

        links = call(
            get(
                (
                    array([])
                    if nullish(
                        _v13 := chain_end(
                            get(get(agreement, "agreementCopy", False), "people", True)
                        )
                    )
                    else _v13
                ),
                "filter",
                False,
            ),
            _fn14,
        )
        phone = call(verifiedPhone, auth)

        def _fn16(party=UNDEFINED, *_extra):
            def _fn17(link=UNDEFINED, *_extra):
                return (
                    binary("===", get(link, "phone", False), get(party, "phone", False))
                    if truth(
                        _v18 := binary(
                            "===", get(link, "id", False), get(party, "id", False)
                        )
                    )
                    else _v18
                )
                return UNDEFINED

            return (
                (
                    _v21
                    if truth(
                        _v21 := (
                            _v19
                            if truth(
                                _v19 := binary(
                                    "===",
                                    get(party, "uid", False),
                                    get(auth, "uid", False),
                                )
                            )
                            else call(get(links, "some", False), _fn17)
                        )
                    )
                    else (
                        binary("===", get(party, "phone", False), phone)
                        if truth(_v20 := phone)
                        else _v20
                    )
                )
                if truth(_v22 := party)
                else _v22
            )
            return UNDEFINED

        matches = call(get(tenants, "filter", False), _fn16)
        call(
            requireValue,
            binary("===", get(matches, "length", False), 1),
            "Your tenant details need team review.",
            "permission-denied",
        )
        call(
            requireValue,
            (
                binary(">", get(agreement, "revision", False), 0)
                if truth(
                    _v23 := call(
                        get(Number, "isSafeInteger", False),
                        get(agreement, "revision", False),
                    )
                )
                else _v23
            ),
            "Your agreement needs a saved revision. Ask your property agent to review it.",
        )

        def _fn25(party=UNDEFINED, *_extra):
            return (
                call(money, get(party, "depositSharePaise", False))
                if truth(_v26 := call(money, get(party, "rentSharePaise", False)))
                else _v26
            )
            return UNDEFINED

        def _fn28(total=UNDEFINED, party=UNDEFINED, *_extra):
            return binary("+", total, get(party, "rentSharePaise", False))
            return UNDEFINED

        call(
            requireValue,
            (
                binary(
                    "===",
                    call(get(tenants, "reduce", False), _fn28, 0),
                    get(agreement, "monthlyRentPaise", False),
                )
                if truth(
                    _v29 := (
                        call(get(tenants, "every", False), _fn25)
                        if truth(
                            _v27 := (
                                call(money, get(agreement, "monthlyRentPaise", False))
                                if truth(
                                    _v24 := binary(
                                        ">", get(tenants, "length", False), 0
                                    )
                                )
                                else _v24
                            )
                        )
                        else _v27
                    )
                )
                else _v29
            ),
            "The rent shares need correction by your property agent before you confirm.",
        )
        key = (
            ""
            + string(get(input, "agreementId", False))
            + "_"
            + string(get(agreement, "revision", False))
            + "_"
            + string(get(auth, "uid", False))
            + ""
        )
        saved = await resolve(
            call(get(transaction, "get", False), ("tenantSetups/" + string(key) + ""))
        )
        return obj(
            {"agreement": agreement},
            {"party": get(matches, 0, False)},
            {"tenants": tenants},
            {"key": key},
            {"saved": saved},
            {"broker": broker},
        )
        return UNDEFINED

    def response(current=UNDEFINED, *_extra):
        _v30 = current
        agreement = get(_v30, "agreement")
        party = get(_v30, "party")
        tenants = get(_v30, "tenants")
        saved = get(_v30, "saved")
        broker = get(_v30, "broker")

        def _fn33(owner=UNDEFINED, *_extra):
            return call(clean, chain_end(get(owner, "name", True)))
            return UNDEFINED

        def _fn36(tenant=UNDEFINED, *_extra):
            return obj(
                {
                    "name": (
                        _v37
                        if truth(_v37 := call(clean, get(tenant, "name", False)))
                        else "Tenant"
                    )
                },
                {"phone": call(clean, get(tenant, "phone", False))},
                {"you": binary("===", tenant, party)},
                {"rentSharePaise": get(tenant, "rentSharePaise", False)},
            )
            return UNDEFINED

        return obj(
            {"revision": get(agreement, "revision", False)},
            {
                "property": (
                    _v32
                    if truth(
                        _v32 := (
                            _v31
                            if truth(
                                _v31 := call(
                                    clean, get(agreement, "propertyAddress", False)
                                )
                            )
                            else call(clean, get(agreement, "propertyName", False))
                        )
                    )
                    else "Your linked home"
                )
            },
            {
                "ownerNames": call(
                    get(
                        call(
                            get(
                                (
                                    get(agreement, "owners", False)
                                    if truth(
                                        call(
                                            get(Array, "isArray", False),
                                            get(agreement, "owners", False),
                                        )
                                    )
                                    else array([])
                                ),
                                "map",
                                False,
                            ),
                            _fn33,
                        ),
                        "filter",
                        False,
                    ),
                    Boolean,
                )
            },
            {
                "brokerName": (
                    _v35
                    if truth(
                        _v35 := (
                            _v34
                            if truth(
                                _v34 := call(
                                    clean, chain_end(get(broker, "displayName", True))
                                )
                            )
                            else call(clean, get(agreement, "brokerName", False))
                        )
                    )
                    else "your agent"
                )
            },
            {"tenants": call(get(tenants, "map", False), _fn36)},
            {"rentSharePaise": get(party, "rentSharePaise", False)},
            {"depositSharePaise": get(party, "depositSharePaise", False)},
            {"monthlyRentPaise": get(agreement, "monthlyRentPaise", False)},
            {
                "homeConfirmed": binary(
                    "===", chain_end(get(saved, "homeConfirmed", True)), True
                )
            },
            {
                "flatmatesConfirmed": binary(
                    "===", chain_end(get(saved, "flatmatesConfirmed", True)), True
                )
            },
            {"complete": binary("===", chain_end(get(saved, "complete", True)), True)},
            {
                "request": (
                    None
                    if nullish(_v38 := chain_end(get(saved, "request", True)))
                    else _v38
                )
            },
        )
        return UNDEFINED

    @async_function
    async def _fn39(input=UNDEFINED, *_extra):
        @async_function
        async def _fn40(transaction=UNDEFINED, *_extra):
            return call(response, (await resolve(call(context, transaction, input))))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn40)
        return UNDEFINED

    @async_function
    async def _fn41(input=UNDEFINED, *_extra):
        @async_function
        async def _fn42(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, input))
            _v43 = current
            agreement = get(_v43, "agreement")
            saved = get(_v43, "saved")
            key = get(_v43, "key")
            party = get(_v43, "party")
            call(
                requireValue,
                binary(
                    "===",
                    get(input, "revision", False),
                    get(agreement, "revision", False),
                ),
                "The agreement changed. Reopen it before confirming.",
                "aborted",
            )
            call(
                requireValue,
                call(
                    get(
                        array(["home", "flatmates", "complete", "request"]),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                ),
                "Choose a confirmation.",
                "invalid-argument",
            )
            if truth(
                (
                    (
                        _v47
                        if truth(
                            _v47 := binary("!==", get(input, "kind", False), "share")
                        )
                        else binary(
                            "===",
                            get(get(saved, "request", False), "rentSharePaise", False),
                            get(input, "rentSharePaise", False),
                        )
                    )
                    if truth(
                        _v48 := (
                            binary(
                                "===",
                                get(get(saved, "request", False), "note", False),
                                call(clean, get(input, "note", False)),
                            )
                            if truth(
                                _v46 := (
                                    binary(
                                        "===",
                                        get(
                                            get(saved, "request", False), "kind", False
                                        ),
                                        get(input, "kind", False),
                                    )
                                    if truth(
                                        _v45 := (
                                            binary(
                                                "===",
                                                get(input, "action", False),
                                                "request",
                                            )
                                            if truth(
                                                _v44 := binary(
                                                    "===",
                                                    chain_end(
                                                        get(
                                                            get(saved, "request", True),
                                                            "status",
                                                            True,
                                                        )
                                                    ),
                                                    "pending",
                                                )
                                            )
                                            else _v44
                                        )
                                    )
                                    else _v45
                                )
                            )
                            else _v46
                        )
                    )
                    else _v48
                )
            ):
                return call(response, current)
            call(
                requireValue,
                (
                    _v49
                    if truth(_v49 := unary("!", chain_end(get(saved, "request", True))))
                    else binary(
                        "===",
                        get(get(saved, "request", False), "status", False),
                        "resolved",
                    )
                ),
                "Your correction is waiting for team review.",
            )
            next = obj(
                (obj() if nullish(_v50 := saved) else _v50),
                {"agreementId": get(input, "agreementId", False)},
                {"revision": get(agreement, "revision", False)},
                {"tenantUid": get(auth, "uid", False)},
                {"tenantName": call(clean, get(party, "name", False))},
                {"brokerUid": get(agreement, "brokerUid", False)},
                {
                    "property": (
                        _v51
                        if truth(
                            _v51 := call(
                                clean, get(agreement, "propertyAddress", False)
                            )
                        )
                        else call(clean, get(agreement, "propertyName", False))
                    )
                },
                {"updatedAtMs": call(now)},
            )
            if truth(binary("===", get(input, "action", False), "home")):
                assign(next, "homeConfirmed", True, "=")
            if truth(binary("===", get(input, "action", False), "flatmates")):
                call(
                    requireValue,
                    get(next, "homeConfirmed", False),
                    "Confirm your home first.",
                )
                assign(next, "flatmatesConfirmed", True, "=")
            if truth(binary("===", get(input, "action", False), "complete")):
                call(
                    requireValue,
                    (
                        get(next, "flatmatesConfirmed", False)
                        if truth(_v52 := get(next, "homeConfirmed", False))
                        else _v52
                    ),
                    "Confirm your home and flatmates first.",
                )
                assign(next, "complete", True, "=")
                assign(
                    next,
                    "confirmedRentSharePaise",
                    get(party, "rentSharePaise", False),
                    "=",
                )
                assign(
                    next,
                    "confirmedDepositSharePaise",
                    get(party, "depositSharePaise", False),
                    "=",
                )
            if truth(binary("===", get(input, "action", False), "request")):
                call(
                    requireValue,
                    call(
                        get(array(["home", "flatmates", "share"]), "includes", False),
                        get(input, "kind", False),
                    ),
                    "Choose what needs correction.",
                    "invalid-argument",
                )
                note = call(clean, get(input, "note", False))
                call(
                    requireValue,
                    binary("<=", get(note, "length", False), 2000),
                    "Keep your note within 2,000 characters.",
                    "invalid-argument",
                )
                if truth(binary("===", get(input, "kind", False), "share")):
                    call(
                        requireValue,
                        (
                            get(next, "flatmatesConfirmed", False)
                            if truth(_v53 := get(next, "homeConfirmed", False))
                            else _v53
                        ),
                        "Confirm your home and flatmates first.",
                    )
                    call(
                        requireValue,
                        (
                            binary(
                                "<=",
                                get(input, "rentSharePaise", False),
                                get(agreement, "monthlyRentPaise", False),
                            )
                            if truth(
                                _v55 := (
                                    binary(">", get(input, "rentSharePaise", False), 0)
                                    if truth(
                                        _v54 := call(
                                            money, get(input, "rentSharePaise", False)
                                        )
                                    )
                                    else _v54
                                )
                            )
                            else _v55
                        ),
                        "Your share must be within the total rent.",
                        "invalid-argument",
                    )
                    call(
                        requireValue,
                        binary(
                            "!==",
                            get(input, "rentSharePaise", False),
                            get(party, "rentSharePaise", False),
                        ),
                        "Enter a different share.",
                        "invalid-argument",
                    )
                assign(next, "complete", False, "=")
                assign(
                    next,
                    "request",
                    obj(
                        {"kind": get(input, "kind", False)},
                        {"note": note},
                        {"status": "pending"},
                        {"requestedAtMs": call(now)},
                        (
                            obj({"rentSharePaise": get(input, "rentSharePaise", False)})
                            if truth(binary("===", get(input, "kind", False), "share"))
                            else obj()
                        ),
                    ),
                    "=",
                )
                call(
                    get(transaction, "set", False),
                    ("adminAuditLogs/tenant_setup_" + string(key) + ""),
                    obj(
                        {"action": "tenant_setup_correction_requested"},
                        {"actorUid": get(auth, "uid", False)},
                        {"agreementId": get(input, "agreementId", False)},
                        {"revision": get(agreement, "revision", False)},
                        {"requestId": key},
                        {"createdAtMs": call(now)},
                    ),
                )
            call(
                get(transaction, "set", False),
                ("tenantSetups/" + string(key) + ""),
                next,
            )
            return call(response, obj(current, {"saved": next}))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn42)
        return UNDEFINED

    @async_function
    async def _fn56(*_extra):
        @async_function
        async def _fn57(transaction=UNDEFINED, *_extra):
            return call(profile, transaction, True)
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn57)))
        return obj({"requests": (await resolve(call(get(store, "pending", False))))})
        return UNDEFINED

    @async_function
    async def _fn58(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(get(Number, "isSafeInteger", False), get(input, "revision", False))
                if truth(
                    _v60 := (
                        call(safeId, get(input, "tenantUid", False))
                        if truth(_v59 := call(safeId, get(input, "agreementId", False)))
                        else _v59
                    )
                )
                else _v60
            ),
            "Choose the original request.",
            "invalid-argument",
        )
        key = (
            ""
            + string(get(input, "agreementId", False))
            + "_"
            + string(get(input, "revision", False))
            + "_"
            + string(get(input, "tenantUid", False))
            + ""
        )

        @async_function
        async def _fn61(transaction=UNDEFINED, *_extra):
            (await resolve(call(profile, transaction, True)))
            saved = await resolve(
                call(
                    get(transaction, "get", False), ("tenantSetups/" + string(key) + "")
                )
            )
            agreement = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreements/" + string(get(input, "agreementId", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    agreement
                    if truth(_v62 := chain_end(get(saved, "request", True)))
                    else _v62
                ),
                "This request is unavailable.",
            )
            if truth(
                binary(
                    "===",
                    get(get(saved, "request", False), "status", False),
                    "resolved",
                )
            ):
                return obj({"resolved": True})
            call(
                requireValue,
                (
                    binary(
                        "===",
                        chain_end(
                            get(get(agreement, "agreementCopy", False), "mode", True)
                        ),
                        "externally_signed",
                    )
                    if truth(
                        _v65 := (
                            binary(
                                "===",
                                chain_end(
                                    get(
                                        get(agreement, "agreementCopy", False),
                                        "revision",
                                        True,
                                    )
                                ),
                                get(agreement, "revision", False),
                            )
                            if truth(
                                _v64 := (
                                    call(
                                        get(
                                            array(["signed_copy_received", "active"]),
                                            "includes",
                                            False,
                                        ),
                                        get(agreement, "status", False),
                                    )
                                    if truth(
                                        _v63 := binary(
                                            ">",
                                            get(agreement, "revision", False),
                                            get(saved, "revision", False),
                                        )
                                    )
                                    else _v63
                                )
                            )
                            else _v64
                        )
                    )
                    else _v65
                ),
                "Publish the corrected, externally signed agreement revision before resolving this request.",
            )
            call(
                requireValue,
                binary(
                    "===",
                    get(get(agreement, "agreementCopy", False), "digest", False),
                    call(approvalDigest, call(reviewSnapshot, agreement)),
                ),
                "The signed copy does not match the corrected agreement terms.",
            )

            def _fn67(person=UNDEFINED, *_extra):
                return (
                    binary(
                        "===", get(person, "uid", False), get(saved, "tenantUid", False)
                    )
                    if truth(
                        _v68 := binary("===", get(person, "role", False), "tenant")
                    )
                    else _v68
                )
                return UNDEFINED

            links = call(
                get(
                    (
                        array([])
                        if nullish(
                            _v66 := get(
                                get(agreement, "agreementCopy", False), "people", False
                            )
                        )
                        else _v66
                    ),
                    "filter",
                    False,
                ),
                _fn67,
            )

            def _fn70(party=UNDEFINED, *_extra):
                def _fn71(link=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===", get(link, "phone", False), get(party, "phone", False)
                        )
                        if truth(
                            _v72 := binary(
                                "===", get(link, "id", False), get(party, "id", False)
                            )
                        )
                        else _v72
                    )
                    return UNDEFINED

                return call(get(links, "some", False), _fn71)
                return UNDEFINED

            matches = call(
                get(
                    (
                        array([])
                        if nullish(_v69 := get(agreement, "tenants", False))
                        else _v69
                    ),
                    "filter",
                    False,
                ),
                _fn70,
            )
            if truth(
                binary("===", get(get(saved, "request", False), "kind", False), "home")
            ):
                call(
                    requireValue,
                    (
                        binary("===", get(matches, "length", False), 0)
                        if truth(
                            _v73 := unary(
                                "!",
                                chain_end(
                                    call(
                                        get(
                                            get(agreement, "participantUids", False),
                                            "includes",
                                            True,
                                        ),
                                        get(saved, "tenantUid", False),
                                    )
                                ),
                            )
                        )
                        else _v73
                    ),
                    "The tenant is still linked to this home. Correct the agreement membership first.",
                )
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
                                get(saved, "tenantUid", False),
                            )
                        )
                        if truth(
                            _v74 := binary("===", get(matches, "length", False), 1)
                        )
                        else _v74
                    ),
                    "The tenant must remain correctly linked to the revised agreement.",
                )
                if truth(
                    binary(
                        "===", get(get(saved, "request", False), "kind", False), "share"
                    )
                ):

                    def _fn76(party=UNDEFINED, *_extra):
                        return call(money, get(party, "rentSharePaise", False))
                        return UNDEFINED

                    def _fn78(total=UNDEFINED, party=UNDEFINED, *_extra):
                        return binary("+", total, get(party, "rentSharePaise", False))
                        return UNDEFINED

                    call(
                        requireValue,
                        (
                            binary(
                                "===",
                                call(
                                    get(
                                        get(agreement, "tenants", False),
                                        "reduce",
                                        False,
                                    ),
                                    _fn78,
                                    0,
                                ),
                                get(agreement, "monthlyRentPaise", False),
                            )
                            if truth(
                                _v79 := (
                                    call(
                                        get(
                                            (
                                                array([])
                                                if nullish(
                                                    _v75 := get(
                                                        agreement, "tenants", False
                                                    )
                                                )
                                                else _v75
                                            ),
                                            "every",
                                            False,
                                        ),
                                        _fn76,
                                    )
                                    if truth(
                                        _v77 := binary(
                                            "===",
                                            get(
                                                get(matches, 0, False),
                                                "rentSharePaise",
                                                False,
                                            ),
                                            get(
                                                get(saved, "request", False),
                                                "rentSharePaise",
                                                False,
                                            ),
                                        )
                                    )
                                    else _v77
                                )
                            )
                            else _v79
                        ),
                        "The signed revision does not contain the requested share.",
                    )
            call(
                get(transaction, "update", False),
                ("tenantSetups/" + string(key) + ""),
                obj(
                    {
                        "request": obj(
                            get(saved, "request", False),
                            {"status": "resolved"},
                            {"resolvedBy": get(auth, "uid", False)},
                            {"resolvedAtMs": call(now)},
                            {"correctedRevision": get(agreement, "revision", False)},
                        )
                    },
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                ("adminAuditLogs/tenant_setup_resolved_" + string(key) + ""),
                obj(
                    {"action": "tenant_setup_correction_resolved"},
                    {"actorUid": get(auth, "uid", False)},
                    {"agreementId": get(input, "agreementId", False)},
                    {"revision": get(agreement, "revision", False)},
                    {"requestId": key},
                    {"createdAtMs": call(now)},
                ),
            )
            return obj({"resolved": True})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn61)
        return UNDEFINED

    return obj({"read": _fn39}, {"record": _fn41}, {"list": _fn56}, {"resolve": _fn58})
    return UNDEFINED
