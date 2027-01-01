"""Python port of property-inspections.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.tenancy.move_in_plan import moveInPlan


class InspectionError(DomainError):
    pass


def _fn1(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(InspectionError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,100}$", ""), "test", False), value)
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


hash = _fn4


def _fn5(_=UNDEFINED, index=UNDEFINED, *_extra):
    return "Bedroom " + string(binary("+", index, 1)) + ""
    return UNDEFINED


def _fn6(_=UNDEFINED, index=UNDEFINED, *_extra):
    return "Washroom " + string(binary("+", index, 1)) + ""
    return UNDEFINED


rooms = array(
    [
        "Living room",
        "Kitchen",
        Spread(call(get(Array, "from", False), obj({"length": 9}), _fn5)),
        Spread(call(get(Array, "from", False), obj({"length": 9}), _fn6)),
        "Balcony / utility",
        "Fixtures & fittings",
    ]
)


def createInspectionService(_arg7=UNDEFINED, *_extra):
    _v8 = _arg7
    auth = get(_v8, "auth")
    store = get(_v8, "store")
    files = get(_v8, "files")
    _v9 = get(_v8, "now")
    if _v9 is UNDEFINED:
        _v9 = get(Date, "now", False)
    now = _v9

    @async_function
    async def context(
        transaction=UNDEFINED,
        propertyId=UNDEFINED,
        role=UNDEFINED,
        selectedAgreementId=UNDEFINED,
        *_extra,
    ):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in to open photo checks.",
            "unauthenticated",
        )
        call(
            requireValue,
            call(safe, propertyId),
            "Choose a property.",
            "invalid-argument",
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
                if truth(_v10 := profile)
                else _v10
            ),
            "This account cannot open photo checks.",
            "permission-denied",
        )
        property = await resolve(
            call(
                get(transaction, "get", False),
                ("properties/" + string(propertyId) + ""),
            )
        )
        call(requireValue, property, "This property is unavailable.", "not-found")
        admin = chain_end(
            call(get(get(profile, "roles", False), "includes", True), "admin")
        )
        broker = (
            binary("===", get(property, "brokerUid", False), get(auth, "uid", False))
            if truth(
                _v12 := (
                    await broker_approved(transaction, get(auth, "uid", False), profile)
                    if truth(
                        _v11 := chain_end(
                            call(
                                get(get(profile, "roles", False), "includes", True),
                                "broker",
                            )
                        )
                    )
                    else _v11
                )
            )
            else _v12
        )
        agreementId = (
            get(property, "agreementId", False)
            if nullish(_v13 := selectedAgreementId)
            else _v13
        )
        agreement = (
            (
                await resolve(
                    call(
                        get(transaction, "get", False),
                        ("agreements/" + string(agreementId) + ""),
                    )
                )
            )
            if truth(call(safe, agreementId))
            else None
        )
        call(
            requireValue,
            (
                _v14
                if truth(_v14 := unary("!", selectedAgreementId))
                else binary(
                    "===", chain_end(get(agreement, "propertyId", True)), propertyId
                )
            ),
            "Choose this property’s linked agreement.",
            "permission-denied",
        )
        copy = chain_end(get(agreement, "agreementCopy", True))

        def _fn19(person=UNDEFINED, *_extra):
            return (
                call(
                    get(array(["owner", "tenant"]), "includes", False),
                    get(person, "role", False),
                )
                if truth(
                    _v20 := binary(
                        "===", get(person, "uid", False), get(auth, "uid", False)
                    )
                )
                else _v20
            )
            return UNDEFINED

        def _fn21(person=UNDEFINED, *_extra):
            return get(person, "role", False)
            return UNDEFINED

        partyRoles = (
            call(
                get(
                    call(
                        get(
                            (
                                array([])
                                if nullish(_v18 := get(copy, "people", False))
                                else _v18
                            ),
                            "filter",
                            False,
                        ),
                        _fn19,
                    ),
                    "map",
                    False,
                ),
                _fn21,
            )
            if truth(
                (
                    binary(
                        "===",
                        get(copy, "revision", False),
                        get(agreement, "revision", False),
                    )
                    if truth(
                        _v17 := (
                            binary(
                                "===",
                                chain_end(get(copy, "mode", True)),
                                "externally_signed",
                            )
                            if truth(
                                _v16 := (
                                    chain_end(
                                        call(
                                            get(
                                                get(
                                                    agreement, "participantUids", False
                                                ),
                                                "includes",
                                                True,
                                            ),
                                            get(auth, "uid", False),
                                        )
                                    )
                                    if truth(
                                        _v15 := binary(
                                            "===",
                                            chain_end(
                                                get(agreement, "propertyId", True)
                                            ),
                                            propertyId,
                                        )
                                    )
                                    else _v15
                                )
                            )
                            else _v16
                        )
                    )
                    else _v17
                )
            )
            else array([])
        )
        available = array(
            [
                Spread((array(["broker"]) if truth(broker) else array([]))),
                Spread(partyRoles),
            ]
        )
        call(
            requireValue,
            (
                _v22
                if truth(_v22 := admin)
                else binary(">", get(available, "length", False), 0)
            ),
            "This property is not linked to your account.",
            "permission-denied",
        )
        if truth(binary("!==", role, UNDEFINED)):
            call(
                requireValue,
                call(get(available, "includes", False), role),
                "Choose your linked property role.",
                "permission-denied",
            )
        return obj(
            {"profile": profile},
            {"property": property},
            {"agreement": agreement},
            {"admin": admin},
            {"broker": broker},
            {
                "role": (
                    "admin"
                    if nullish(
                        _v24 := (
                            get(available, 0, False) if nullish(_v23 := role) else _v23
                        )
                    )
                    else _v24
                )
            },
            {
                "agreementId": (
                    agreementId
                    if truth(
                        binary(
                            "===",
                            chain_end(get(agreement, "propertyId", True)),
                            propertyId,
                        )
                    )
                    else None
                )
            },
        )
        return UNDEFINED

    def checkPath(propertyId=UNDEFINED, checkId=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), checkId)
                if truth(_v25 := binary("===", unary("typeof", checkId), "string"))
                else _v25
            ),
            "Choose a photo check.",
            "invalid-argument",
        )
        return (
            "properties/" + string(propertyId) + "/photoChecks/" + string(checkId) + ""
        )
        return UNDEFINED

    @async_function
    async def uploadContext(transaction=UNDEFINED, checkId=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in to save this photo.",
            "unauthenticated",
        )
        call(
            requireValue,
            call(
                get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                ("" if nullish(_v26 := checkId) else _v26),
            ),
            "Choose the photo being uploaded.",
            "invalid-argument",
        )
        upload = await resolve(
            call(
                get(transaction, "get", False),
                ("inspectionUploads/" + string(checkId) + ""),
            )
        )
        call(
            requireValue,
            binary("===", chain_end(get(upload, "uid", True)), get(auth, "uid", False)),
            "This upload belongs to another account.",
            "permission-denied",
        )
        current = await resolve(
            call(
                context,
                transaction,
                get(upload, "propertyId", False),
                get(upload, "role", False),
                get(upload, "agreementId", False),
            )
        )
        photo = await resolve(
            call(
                get(transaction, "get", False),
                call(checkPath, get(upload, "propertyId", False), checkId),
            )
        )
        return obj(current, {"upload": upload}, {"photo": photo})
        return UNDEFINED

    @async_function
    async def moveOutScope(
        transaction=UNDEFINED, current=UNDEFINED, input=UNDEFINED, *_extra
    ):
        tenancy = await resolve(
            call(
                get(transaction, "get", False),
                ("tenancies/" + string(get(current, "agreementId", False)) + ""),
            )
        )
        moveOut = await resolve(
            call(
                get(transaction, "get", False),
                ("moveOuts/" + string(get(current, "agreementId", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(tenancy, "digest", False),
                    get(
                        get(get(current, "agreement", False), "agreementCopy", False),
                        "digest",
                        False,
                    ),
                )
                if truth(
                    _v32 := (
                        binary(
                            "===",
                            get(tenancy, "revision", False),
                            get(get(current, "agreement", False), "revision", False),
                        )
                        if truth(
                            _v31 := (
                                binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(
                                                get(current, "agreement", False),
                                                "agreementCopy",
                                                True,
                                            ),
                                            "mode",
                                            True,
                                        )
                                    ),
                                    "externally_signed",
                                )
                                if truth(
                                    _v30 := (
                                        binary(
                                            "===",
                                            get(moveOut, "createdAtMs", False),
                                            get(
                                                get(tenancy, "notice", False),
                                                "createdAtMs",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v29 := (
                                                moveOut
                                                if truth(
                                                    _v28 := (
                                                        get(tenancy, "notice", False)
                                                        if truth(
                                                            _v27 := binary(
                                                                "===",
                                                                chain_end(
                                                                    get(
                                                                        tenancy,
                                                                        "phase",
                                                                        True,
                                                                    )
                                                                ),
                                                                "active",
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
                            )
                        )
                        else _v31
                    )
                )
                else _v32
            ),
            "Give notice from the current active signed home before recording move-out evidence.",
        )
        if truth(binary("===", get(input, "purpose", False), "move_out_dispute")):

            def _fn33(person=UNDEFINED, *_extra):
                return (
                    binary("===", get(person, "role", False), "tenant")
                    if truth(
                        _v34 := binary(
                            "===", get(person, "uid", False), get(auth, "uid", False)
                        )
                    )
                    else _v34
                )
                return UNDEFINED

            person = call(
                get(
                    get(
                        get(get(current, "agreement", False), "agreementCopy", False),
                        "people",
                        False,
                    ),
                    "find",
                    False,
                ),
                _fn33,
            )

            def _fn37(line=UNDEFINED, *_extra):
                return binary(
                    "===", get(line, "id", False), get(input, "itemId", False)
                )
                return UNDEFINED

            call(
                requireValue,
                (
                    chain_end(
                        call(
                            get(
                                get(get(moveOut, "report", False), "lines", True),
                                "some",
                                False,
                            ),
                            _fn37,
                        )
                    )
                    if truth(
                        _v38 := (
                            call(
                                get(
                                    get(moveOut, "personIds", False), "includes", False
                                ),
                                get(person, "id", False),
                            )
                            if truth(
                                _v36 := (
                                    person
                                    if truth(
                                        _v35 := binary(
                                            "===", get(current, "role", False), "tenant"
                                        )
                                    )
                                    else _v35
                                )
                            )
                            else _v36
                        )
                    )
                    else _v38
                ),
                "Only a departing tenant can add evidence for a published deduction.",
                "permission-denied",
            )
        else:
            call(
                requireValue,
                (
                    unary("!", get(moveOut, "handoverCompleteAtMs", False))
                    if truth(
                        _v41 := (
                            unary("!", get(moveOut, "report", False))
                            if truth(
                                _v40 := (
                                    binary("===", get(current, "role", False), "broker")
                                    if truth(_v39 := get(current, "broker", False))
                                    else _v39
                                )
                            )
                            else _v40
                        )
                    )
                    else _v41
                ),
                "Only the linked property agent can add official evidence before the report is frozen.",
                "permission-denied",
            )
            call(
                requireValue,
                binary(
                    ">=",
                    call(
                        get(
                            call(
                                get(
                                    construct(
                                        Date,
                                        binary("+", call(now), binary("*", 330, 60000)),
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
                    get(moveOut, "date", False),
                ),
                "Take official move-out evidence on or after the notice date.",
            )
            if truth(binary("===", get(input, "purpose", False), "move_out")):

                def _fn42(room=UNDEFINED, *_extra):
                    return binary(
                        "===", get(room, "room", False), get(input, "room", False)
                    )
                    return UNDEFINED

                room = call(
                    get(
                        call(
                            moveInPlan,
                            get(current, "agreement", False),
                            get(tenancy, "roomConfiguration", False),
                        ),
                        "find",
                        False,
                    ),
                    _fn42,
                )

                def _fn43(item=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(item, "title", False),
                            call(get(get(input, "title", False), "trim", False)),
                        )
                        if truth(
                            _v44 := binary(
                                "===",
                                get(item, "id", False),
                                get(input, "itemId", False),
                            )
                        )
                        else _v44
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    chain_end(
                        call(get(get(room, "items", True), "some", False), _fn43)
                    ),
                    "Choose the actual item from this home’s frozen room plan.",
                    "invalid-argument",
                )
            else:
                call(
                    requireValue,
                    (
                        binary("===", get(input, "room", False), "Fixtures & fittings")
                        if truth(
                            _v45 := call(
                                get(
                                    array(["electricity", "water", "gas"]),
                                    "includes",
                                    False,
                                ),
                                get(input, "itemId", False),
                            )
                        )
                        else _v45
                    ),
                    "Choose this home’s final electricity, water or gas meter.",
                    "invalid-argument",
                )
        return moveOut
        return UNDEFINED

    @async_function
    async def _fn46(input=UNDEFINED, *_extra):
        @async_function
        async def _fn47(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(
                    context,
                    transaction,
                    get(input, "propertyId", False),
                    get(input, "role", False),
                    get(input, "agreementId", False),
                )
            )
            checks = await resolve(
                call(
                    get(transaction, "list", False),
                    (
                        "properties/"
                        + string(get(input, "propertyId", False))
                        + "/photoChecks"
                    ),
                    100,
                )
            )

            def _fn50(check=UNDEFINED, *_extra):
                return (
                    _v52
                    if truth(
                        _v52 := (
                            _v51
                            if truth(_v51 := get(current, "admin", False))
                            else get(current, "broker", False)
                        )
                    )
                    else binary(
                        "===",
                        get(check, "agreementId", False),
                        get(current, "agreementId", False),
                    )
                )
                return UNDEFINED

            return obj(
                {"propertyId": get(input, "propertyId", False)},
                {
                    "address": (
                        ""
                        if nullish(
                            _v49 := (
                                get(
                                    get(current, "property", False),
                                    "propertyAddress",
                                    False,
                                )
                                if nullish(
                                    _v48 := get(
                                        get(current, "property", False),
                                        "address",
                                        False,
                                    )
                                )
                                else _v48
                            )
                        )
                        else _v49
                    )
                },
                {"actorRole": get(current, "role", False)},
                {"canCapture": unary("!", get(current, "admin", False))},
                {"checks": call(get(checks, "filter", False), _fn50)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn47)
        return UNDEFINED

    @async_function
    async def _fn53(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("===", get(input, "source", False), "camera")
                if truth(
                    _v61 := (
                        binary(
                            "<=", get(get(input, "note", False), "length", False), 1000
                        )
                        if truth(
                            _v60 := (
                                binary(
                                    "===",
                                    unary("typeof", get(input, "note", False)),
                                    "string",
                                )
                                if truth(
                                    _v59 := (
                                        binary(
                                            "<=",
                                            get(
                                                call(
                                                    get(
                                                        get(input, "title", False),
                                                        "trim",
                                                        False,
                                                    )
                                                ),
                                                "length",
                                                False,
                                            ),
                                            80,
                                        )
                                        if truth(
                                            _v58 := (
                                                binary(
                                                    ">=",
                                                    get(
                                                        call(
                                                            get(
                                                                get(
                                                                    input,
                                                                    "title",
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
                                                    _v57 := (
                                                        binary(
                                                            "===",
                                                            unary(
                                                                "typeof",
                                                                get(
                                                                    input,
                                                                    "title",
                                                                    False,
                                                                ),
                                                            ),
                                                            "string",
                                                        )
                                                        if truth(
                                                            _v56 := (
                                                                call(
                                                                    get(
                                                                        rooms,
                                                                        "includes",
                                                                        False,
                                                                    ),
                                                                    get(
                                                                        input,
                                                                        "room",
                                                                        False,
                                                                    ),
                                                                )
                                                                if truth(
                                                                    _v55 := call(
                                                                        get(
                                                                            Regex(
                                                                                "^[a-f0-9]{32}$",
                                                                                "",
                                                                            ),
                                                                            "test",
                                                                            False,
                                                                        ),
                                                                        (
                                                                            ""
                                                                            if nullish(
                                                                                _v54
                                                                                := get(
                                                                                    input,
                                                                                    "operationId",
                                                                                    False,
                                                                                )
                                                                            )
                                                                            else _v54
                                                                        ),
                                                                    )
                                                                )
                                                                else _v55
                                                            )
                                                        )
                                                        else _v56
                                                    )
                                                )
                                                else _v57
                                            )
                                        )
                                        else _v58
                                    )
                                )
                                else _v59
                            )
                        )
                        else _v60
                    )
                )
                else _v61
            ),
            "Choose a room, name the item and take a new camera photo.",
            "invalid-argument",
        )
        checkId = call(
            get(
                call(
                    hash,
                    array(
                        [
                            chain_end(get(auth, "uid", True)),
                            get(input, "propertyId", False),
                            get(input, "operationId", False),
                        ]
                    ),
                ),
                "slice",
                False,
            ),
            0,
            32,
        )
        purpose = "regular" if nullish(_v62 := get(input, "purpose", False)) else _v62
        call(
            requireValue,
            call(
                get(
                    array(
                        [
                            "regular",
                            "move_in",
                            "move_in_meter",
                            "move_out",
                            "move_out_meter",
                            "move_out_dispute",
                        ]
                    ),
                    "includes",
                    False,
                ),
                purpose,
            ),
            "Choose a photo record type.",
            "invalid-argument",
        )
        payloadHash = call(
            hash,
            array(
                [
                    get(input, "propertyId", False),
                    get(input, "room", False),
                    call(get(get(input, "title", False), "trim", False)),
                    call(get(get(input, "note", False), "trim", False)),
                    get(input, "role", False),
                    "camera",
                    purpose,
                    (None if nullish(_v63 := get(input, "itemId", False)) else _v63),
                ]
            ),
        )

        @async_function
        async def _fn64(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(
                    context,
                    transaction,
                    get(input, "propertyId", False),
                    get(input, "role", False),
                    get(input, "agreementId", False),
                )
            )
            call(
                requireValue,
                unary("!", get(current, "admin", False)),
                "Capture photos using your linked customer role.",
                "permission-denied",
            )
            if truth(call(get(purpose, "startsWith", False), "move_out")):
                (
                    await resolve(
                        call(
                            moveOutScope,
                            transaction,
                            current,
                            obj(input, {"purpose": purpose}),
                        )
                    )
                )
            if truth(
                (
                    _v65
                    if truth(_v65 := binary("===", purpose, "move_in"))
                    else binary("===", purpose, "move_in_meter")
                )
            ):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(
                                get(
                                    get(current, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                                "revision",
                                False,
                            ),
                            get(get(current, "agreement", False), "revision", False),
                        )
                        if truth(
                            _v68 := (
                                binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(
                                                get(current, "agreement", False),
                                                "agreementCopy",
                                                True,
                                            ),
                                            "mode",
                                            True,
                                        )
                                    ),
                                    "externally_signed",
                                )
                                if truth(
                                    _v67 := (
                                        binary(
                                            "===", get(current, "role", False), "broker"
                                        )
                                        if truth(_v66 := get(current, "broker", False))
                                        else _v66
                                    )
                                )
                                else _v67
                            )
                        )
                        else _v68
                    ),
                    "Only the linked property agent can take official move-in evidence.",
                    "permission-denied",
                )
                tenancy = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "tenancies/"
                            + string(get(current, "agreementId", False))
                            + ""
                        ),
                    )
                )
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(tenancy, "digest", False),
                            get(
                                get(
                                    get(current, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                                "digest",
                                False,
                            ),
                        )
                        if truth(
                            _v70 := (
                                binary(
                                    "===",
                                    get(tenancy, "revision", False),
                                    get(
                                        get(current, "agreement", False),
                                        "revision",
                                        False,
                                    ),
                                )
                                if truth(
                                    _v69 := chain_end(
                                        get(tenancy, "roomConfiguration", True)
                                    )
                                )
                                else _v69
                            )
                        )
                        else _v70
                    ),
                    "Confirm the actual room layout of this signed version before taking official move-in photos.",
                )
                if truth(binary("===", purpose, "move_in")):

                    def _fn71(room=UNDEFINED, *_extra):
                        return binary(
                            "===", get(room, "room", False), get(input, "room", False)
                        )
                        return UNDEFINED

                    room = call(
                        get(
                            call(
                                moveInPlan,
                                get(current, "agreement", False),
                                get(tenancy, "roomConfiguration", False),
                            ),
                            "find",
                            False,
                        ),
                        _fn71,
                    )

                    def _fn72(item=UNDEFINED, *_extra):
                        return (
                            binary(
                                "===",
                                get(item, "title", False),
                                call(get(get(input, "title", False), "trim", False)),
                            )
                            if truth(
                                _v73 := binary(
                                    "===",
                                    get(item, "id", False),
                                    get(input, "itemId", False),
                                )
                            )
                            else _v73
                        )
                        return UNDEFINED

                    call(
                        requireValue,
                        chain_end(
                            call(get(get(room, "items", True), "some", False), _fn72)
                        ),
                        "Choose an item from this home’s move-in checklist.",
                        "invalid-argument",
                    )
                else:
                    call(
                        requireValue,
                        (
                            binary(
                                "===", get(input, "room", False), "Fixtures & fittings"
                            )
                            if truth(
                                _v74 := call(
                                    get(
                                        array(["electricity", "water", "gas"]),
                                        "includes",
                                        False,
                                    ),
                                    get(input, "itemId", False),
                                )
                            )
                            else _v74
                        ),
                        "Choose the electricity, water or gas meter.",
                        "invalid-argument",
                    )
                call(
                    requireValue,
                    binary("!==", chain_end(get(tenancy, "phase", True)), "active"),
                    "The completed move-in record cannot be changed.",
                )
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("inspectionUploads/" + string(checkId) + ""),
                )
            )
            call(
                requireValue,
                (
                    _v77
                    if truth(_v77 := unary("!", previous))
                    else (
                        binary(
                            "===",
                            get(previous, "role", False),
                            get(current, "role", False),
                        )
                        if truth(
                            _v76 := (
                                binary(
                                    "===",
                                    get(previous, "agreementId", False),
                                    get(current, "agreementId", False),
                                )
                                if truth(
                                    _v75 := binary(
                                        "===",
                                        get(previous, "payloadHash", False),
                                        payloadHash,
                                    )
                                )
                                else _v75
                            )
                        )
                        else _v76
                    )
                ),
                "Retry with the same agreement, room and item.",
                "aborted",
            )
            upload = (
                obj(
                    {"uid": get(auth, "uid", False)},
                    {"propertyId": get(input, "propertyId", False)},
                    {"agreementId": get(current, "agreementId", False)},
                    {"role": get(current, "role", False)},
                    {"room": get(input, "room", False)},
                    {"title": call(get(get(input, "title", False), "trim", False))},
                    {"note": call(get(get(input, "note", False), "trim", False))},
                    {"payloadHash": payloadHash},
                    {
                        "actorName": (
                            _v78
                            if truth(
                                _v78 := chain_end(
                                    call(
                                        get(
                                            get(
                                                get(current, "profile", False),
                                                "displayName",
                                                False,
                                            ),
                                            "trim",
                                            True,
                                        )
                                    )
                                )
                            )
                            else "Property participant"
                        )
                    },
                    {"startedAtMs": call(now)},
                    {
                        "expiresAtMs": binary(
                            "+", call(now), binary("*", binary("*", 15, 60), 1000)
                        )
                    },
                    {"status": "uploading"},
                    {"source": "camera"},
                    {"purpose": purpose},
                    {
                        "itemId": (
                            None
                            if nullish(_v79 := get(input, "itemId", False))
                            else _v79
                        )
                    },
                    {
                        "revision": (
                            None
                            if nullish(
                                _v80 := chain_end(
                                    get(
                                        get(current, "agreement", False),
                                        "revision",
                                        True,
                                    )
                                )
                            )
                            else _v80
                        )
                    },
                )
                if nullish(_v81 := previous)
                else _v81
            )
            call(
                requireValue,
                (
                    _v82
                    if truth(
                        _v82 := binary("===", get(upload, "status", False), "submitted")
                    )
                    else binary(">", get(upload, "expiresAtMs", False), call(now))
                ),
                "This upload expired. Take the photo again.",
            )
            if truth(unary("!", previous)):
                call(
                    get(transaction, "set", False),
                    ("inspectionUploads/" + string(checkId) + ""),
                    upload,
                )
            return obj(
                {"checkId": checkId},
                {
                    "path": (
                        "inspectionUploads/"
                        + string(get(auth, "uid", False))
                        + "/"
                        + string(checkId)
                        + "/photo"
                    )
                },
                {"submitted": binary("===", get(upload, "status", False), "submitted")},
                {"actorName": get(upload, "actorName", False)},
                {"actorRole": get(upload, "role", False)},
                {"startedAtMs": get(upload, "startedAtMs", False)},
                {"expiresAtMs": get(upload, "expiresAtMs", False)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn64)
        return UNDEFINED

    @async_function
    async def _fn83(input=UNDEFINED, *_extra):
        def _fn84(transaction=UNDEFINED, *_extra):
            return call(uploadContext, transaction, get(input, "checkId", False))
            return UNDEFINED

        initial = await resolve(call(get(store, "transaction", False), _fn84))
        if truth(get(initial, "photo", False)):
            return obj({"checkId": get(input, "checkId", False)}, {"submitted": True})
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(get(initial, "upload", False), "status", False),
                    "uploading",
                )
                if truth(
                    _v85 := binary(
                        ">",
                        get(get(initial, "upload", False), "expiresAtMs", False),
                        call(now),
                    )
                )
                else _v85
            ),
            "This upload expired. Take the photo again.",
        )
        file = await resolve(
            call(
                get(files, "snapshot", False),
                get(auth, "uid", False),
                get(input, "checkId", False),
            )
        )

        @async_function
        async def _fn86(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(uploadContext, transaction, get(input, "checkId", False))
            )
            if truth(get(current, "photo", False)):
                return UNDEFINED
            call(
                requireValue,
                (
                    binary(
                        "===",
                        (
                            None
                            if nullish(
                                _v89 := chain_end(
                                    get(
                                        get(current, "agreement", False),
                                        "revision",
                                        True,
                                    )
                                )
                            )
                            else _v89
                        ),
                        get(get(current, "upload", False), "revision", False),
                    )
                    if truth(
                        _v90 := (
                            binary(
                                "===",
                                get(current, "agreementId", False),
                                get(
                                    get(current, "upload", False), "agreementId", False
                                ),
                            )
                            if truth(
                                _v88 := (
                                    binary(
                                        "===",
                                        get(
                                            get(current, "upload", False),
                                            "status",
                                            False,
                                        ),
                                        "uploading",
                                    )
                                    if truth(
                                        _v87 := binary(
                                            ">",
                                            get(
                                                get(current, "upload", False),
                                                "expiresAtMs",
                                                False,
                                            ),
                                            call(now),
                                        )
                                    )
                                    else _v87
                                )
                            )
                            else _v88
                        )
                    )
                    else _v90
                ),
                "The property or upload changed. Reopen photo checks.",
                "aborted",
            )
            moveOut = (
                (
                    await resolve(
                        call(
                            moveOutScope,
                            transaction,
                            current,
                            get(current, "upload", False),
                        )
                    )
                )
                if truth(
                    call(
                        get(
                            get(get(current, "upload", False), "purpose", False),
                            "startsWith",
                            False,
                        ),
                        "move_out",
                    )
                )
                else None
            )
            tenancy = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "tenancies/"
                                + string(get(current, "agreementId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(
                    call(
                        get(array(["move_in", "move_in_meter"]), "includes", False),
                        get(get(current, "upload", False), "purpose", False),
                    )
                )
                else None
            )
            call(
                requireValue,
                (
                    _v94
                    if truth(
                        _v94 := (
                            _v91
                            if truth(
                                _v91 := binary(
                                    "===",
                                    get(
                                        get(current, "upload", False), "purpose", False
                                    ),
                                    "regular",
                                )
                            )
                            else moveOut
                        )
                    )
                    else (
                        binary(
                            "===",
                            get(tenancy, "digest", False),
                            get(
                                get(
                                    get(current, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                                "digest",
                                False,
                            ),
                        )
                        if truth(
                            _v93 := (
                                binary(
                                    "===",
                                    get(tenancy, "revision", False),
                                    get(
                                        get(current, "agreement", False),
                                        "revision",
                                        False,
                                    ),
                                )
                                if truth(
                                    _v92 := chain_end(
                                        get(tenancy, "roomConfiguration", True)
                                    )
                                )
                                else _v92
                            )
                        )
                        else _v93
                    )
                ),
                "The move-in record is unavailable. Reopen the home.",
            )
            if truth(tenancy):
                call(
                    requireValue,
                    binary("!==", chain_end(get(tenancy, "phase", True)), "active"),
                    "The completed move-in record cannot be changed.",
                )

                def _fn95(room=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(room, "room", False),
                        get(get(current, "upload", False), "room", False),
                    )
                    return UNDEFINED

                def _fn96(item=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(item, "title", False),
                            get(get(current, "upload", False), "title", False),
                        )
                        if truth(
                            _v97 := binary(
                                "===",
                                get(item, "id", False),
                                get(get(current, "upload", False), "itemId", False),
                            )
                        )
                        else _v97
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        (
                            _v98
                            if truth(
                                _v98 := binary(
                                    "!==",
                                    get(
                                        get(current, "upload", False), "purpose", False
                                    ),
                                    "move_in",
                                )
                            )
                            else chain_end(
                                call(
                                    get(
                                        get(
                                            call(
                                                get(
                                                    call(
                                                        moveInPlan,
                                                        get(
                                                            current, "agreement", False
                                                        ),
                                                        get(
                                                            tenancy,
                                                            "roomConfiguration",
                                                            False,
                                                        ),
                                                    ),
                                                    "find",
                                                    False,
                                                ),
                                                _fn95,
                                            ),
                                            "items",
                                            True,
                                        ),
                                        "some",
                                        False,
                                    ),
                                    _fn96,
                                )
                            )
                        )
                        if truth(_v99 := get(tenancy, "roomConfiguration", False))
                        else _v99
                    ),
                    "The room plan changed. Retake this item from the current checklist.",
                    "aborted",
                )
            call(
                get(transaction, "set", False),
                call(
                    checkPath,
                    get(get(current, "upload", False), "propertyId", False),
                    get(input, "checkId", False),
                ),
                obj(
                    {"title": get(get(current, "upload", False), "title", False)},
                    {"room": get(get(current, "upload", False), "room", False)},
                    {"note": get(get(current, "upload", False), "note", False)},
                    {
                        "propertyId": get(
                            get(current, "upload", False), "propertyId", False
                        )
                    },
                    {
                        "propertyAddress": (
                            ""
                            if nullish(
                                _v101 := (
                                    get(
                                        get(current, "property", False),
                                        "propertyAddress",
                                        False,
                                    )
                                    if nullish(
                                        _v100 := get(
                                            get(current, "property", False),
                                            "address",
                                            False,
                                        )
                                    )
                                    else _v100
                                )
                            )
                            else _v101
                        )
                    },
                    {"agreementId": get(current, "agreementId", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {
                        "actorName": get(
                            get(current, "upload", False), "actorName", False
                        )
                    },
                    {"purpose": get(get(current, "upload", False), "purpose", False)},
                    {"itemId": get(get(current, "upload", False), "itemId", False)},
                    {"revision": get(get(current, "upload", False), "revision", False)},
                    {"actorRole": get(get(current, "upload", False), "role", False)},
                    {
                        "captureStartedAtMs": get(
                            get(current, "upload", False), "startedAtMs", False
                        )
                    },
                    {"receivedAtMs": call(now)},
                    {"createdAt": call(get(store, "timestamp", False))},
                    {"source": "camera"},
                    {"status": "submitted"},
                    {"version": 1},
                    {"file": file},
                ),
            )
            call(
                get(transaction, "update", False),
                ("inspectionUploads/" + string(get(input, "checkId", False)) + ""),
                obj({"status": "submitted"}, {"submittedAtMs": call(now)}),
            )
            if truth(tenancy):
                call(
                    get(transaction, "update", False),
                    ("tenancies/" + string(get(current, "agreementId", False)) + ""),
                    obj(
                        {
                            "photoSlots": obj(
                                (
                                    obj()
                                    if nullish(
                                        _v102 := get(tenancy, "photoSlots", False)
                                    )
                                    else _v102
                                ),
                                {
                                    (
                                        ""
                                        + string(
                                            get(
                                                get(current, "upload", False),
                                                "purpose",
                                                False,
                                            )
                                        )
                                        + ":"
                                        + string(
                                            get(
                                                get(current, "upload", False),
                                                "itemId",
                                                False,
                                            )
                                        )
                                        + ""
                                    ): get(input, "checkId", False)
                                },
                            )
                        },
                        {"version": binary("+", get(tenancy, "version", False), 1)},
                        {"challenge": None},
                        {"updatedAtMs": call(now)},
                    ),
                )
            if truth(moveOut):
                patch = obj(
                    {"version": binary("+", get(moveOut, "version", False), 1)},
                    {"updatedAtMs": call(now)},
                )
                if truth(
                    binary(
                        "!==",
                        get(get(current, "upload", False), "purpose", False),
                        "move_out_dispute",
                    )
                ):
                    assign(
                        patch,
                        "photoSlots",
                        obj(
                            (
                                obj()
                                if nullish(_v103 := get(moveOut, "photoSlots", False))
                                else _v103
                            ),
                            {
                                (
                                    ""
                                    + string(
                                        get(
                                            get(current, "upload", False),
                                            "purpose",
                                            False,
                                        )
                                    )
                                    + ":"
                                    + string(
                                        get(
                                            get(current, "upload", False),
                                            "itemId",
                                            False,
                                        )
                                    )
                                    + ""
                                ): get(input, "checkId", False)
                            },
                        ),
                        "=",
                    )
                    if truth(
                        binary(
                            "===",
                            get(get(current, "upload", False), "purpose", False),
                            "move_out",
                        )
                    ):
                        assign(
                            patch,
                            "comparisons",
                            obj(
                                (
                                    obj()
                                    if nullish(
                                        _v104 := get(moveOut, "comparisons", False)
                                    )
                                    else _v104
                                )
                            ),
                            "=",
                        )
                        delete(
                            get(patch, "comparisons", False),
                            get(get(current, "upload", False), "itemId", False),
                        )
                call(
                    get(transaction, "update", False),
                    ("moveOuts/" + string(get(current, "agreementId", False)) + ""),
                    patch,
                )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn86)))
        try:
            (
                await resolve(
                    call(
                        get(files, "cleanup", False),
                        get(auth, "uid", False),
                        get(input, "checkId", False),
                    )
                )
            )
        except Exception as _error105:
            pass
        return obj({"checkId": get(input, "checkId", False)}, {"submitted": True})
        return UNDEFINED

    @async_function
    async def _fn106(input=UNDEFINED, *_extra):
        @async_function
        async def authorized(transaction=UNDEFINED, *_extra):
            photo = await resolve(call(get(transaction, "get", False), path))
            call(
                requireValue,
                chain_end(get(photo, "file", True)),
                "This photo is unavailable.",
                "not-found",
            )
            (
                await resolve(
                    call(
                        context,
                        transaction,
                        get(input, "propertyId", False),
                        UNDEFINED,
                        get(photo, "agreementId", False),
                    )
                )
            )
            return photo
            return UNDEFINED

        path = call(
            checkPath, get(input, "propertyId", False), get(input, "checkId", False)
        )
        photo = await resolve(call(get(store, "transaction", False), authorized))
        result = await resolve(
            call(
                get(files, "read", False),
                get(input, "checkId", False),
                get(photo, "file", False),
            )
        )
        refreshed = await resolve(call(get(store, "transaction", False), authorized))
        call(
            requireValue,
            binary(
                "===",
                get(get(refreshed, "file", False), "generation", False),
                get(get(photo, "file", False), "generation", False),
            ),
            "This photo changed. Try again.",
            "aborted",
        )
        return result
        return UNDEFINED

    @async_function
    async def _fn107(input=UNDEFINED, *_extra):
        path = call(
            checkPath, get(input, "propertyId", False), get(input, "checkId", False)
        )
        call(
            requireValue,
            (
                (
                    _v113
                    if truth(
                        _v113 := binary("!==", get(input, "status", False), "flagged")
                    )
                    else (
                        binary(
                            "<=", get(get(input, "note", False), "length", False), 1000
                        )
                        if truth(
                            _v112 := (
                                binary(
                                    ">=",
                                    get(
                                        call(
                                            get(
                                                get(input, "note", False), "trim", False
                                            )
                                        ),
                                        "length",
                                        False,
                                    ),
                                    10,
                                )
                                if truth(
                                    _v111 := binary(
                                        "===",
                                        unary("typeof", get(input, "note", False)),
                                        "string",
                                    )
                                )
                                else _v111
                            )
                        )
                        else _v112
                    )
                )
                if truth(
                    _v114 := (
                        call(
                            get(Number, "isSafeInteger", False),
                            get(input, "version", False),
                        )
                        if truth(
                            _v110 := (
                                call(
                                    get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                                    (
                                        ""
                                        if nullish(
                                            _v108 := get(input, "operationId", False)
                                        )
                                        else _v108
                                    ),
                                )
                                if truth(
                                    _v109 := call(
                                        get(
                                            array(["approved", "flagged"]),
                                            "includes",
                                            False,
                                        ),
                                        get(input, "status", False),
                                    )
                                )
                                else _v109
                            )
                        )
                        else _v110
                    )
                )
                else _v114
            ),
            "Choose a review and explain flagged photos.",
            "invalid-argument",
        )

        @async_function
        async def _fn115(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(context, transaction, get(input, "propertyId", False))
            )
            call(
                requireValue,
                get(current, "admin", False),
                "Only support can review photo checks.",
                "permission-denied",
            )
            photo = await resolve(call(get(transaction, "get", False), path))
            call(
                requireValue,
                chain_end(get(photo, "file", True)),
                "Open the uploaded photo before reviewing it.",
                "not-found",
            )
            auditPath = (
                "adminAuditLogs/"
                + string(
                    call(
                        hash,
                        array(
                            [
                                "inspection-review",
                                path,
                                get(input, "operationId", False),
                            ]
                        ),
                    )
                )
                + ""
            )
            previous = await resolve(call(get(transaction, "get", False), auditPath))
            fingerprint = call(
                hash,
                array(
                    [
                        get(input, "status", False),
                        (
                            ""
                            if nullish(
                                _v116 := chain_end(
                                    call(get(get(input, "note", False), "trim", True))
                                )
                            )
                            else _v116
                        ),
                        get(input, "version", False),
                    ]
                ),
            )
            if truth(previous):
                call(
                    requireValue,
                    (
                        binary("===", get(previous, "fingerprint", False), fingerprint)
                        if truth(
                            _v117 := binary(
                                "===",
                                get(previous, "actorUid", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v117
                    ),
                    "Retry the same review.",
                    "aborted",
                )
                return obj(
                    {"status": get(previous, "status", False)}, {"reviewed": True}
                )
            call(
                requireValue,
                (
                    unary("!", get(photo, "issueId", False))
                    if truth(
                        _v118 := binary(
                            "===",
                            get(photo, "version", False),
                            get(input, "version", False),
                        )
                    )
                    else _v118
                ),
                "The photo review changed. Refresh it.",
                "aborted",
            )
            call(
                get(transaction, "update", False),
                path,
                obj(
                    {"status": get(input, "status", False)},
                    {"version": binary("+", get(photo, "version", False), 1)},
                    {"reviewedBy": get(auth, "uid", False)},
                    {"reviewedAt": call(get(store, "timestamp", False))},
                    {
                        "reviewNote": (
                            call(get(get(input, "note", False), "trim", False))
                            if truth(
                                binary("===", get(input, "status", False), "flagged")
                            )
                            else ""
                        )
                    },
                ),
            )
            call(
                get(transaction, "set", False),
                auditPath,
                obj(
                    {"action": "photo_check.reviewed"},
                    {"actorUid": get(auth, "uid", False)},
                    {"targetPath": path},
                    {"status": get(input, "status", False)},
                    {"createdAtMs": call(now)},
                    {"fingerprint": fingerprint},
                ),
            )
            return obj({"status": get(input, "status", False)}, {"reviewed": True})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn115)
        return UNDEFINED

    return obj(
        {"list": _fn46},
        {"begin": _fn53},
        {"submit": _fn83},
        {"readPhoto": _fn106},
        {"review": _fn107},
    )
    return UNDEFINED
