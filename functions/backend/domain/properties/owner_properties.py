"""Python port of owner-properties.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_imports import validateImportFiles


class OwnerPropertyError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(OwnerPropertyError, code, message))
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


hash = _fn4
ownerFeatures = array(
    [
        "AC",
        "Geyser",
        "Fridge",
        "Washing machine",
        "Cupboard",
        "Chimney",
        "Sofa",
        "Bed",
        "Lift",
        "Car parking",
        "Power backup",
        "Security",
        "Gym",
        "Pool",
        "Garden",
        "Gas line",
    ]
)
fields = array(
    [
        array(["address", "name", "homeType"]),
        array(
            [
                "rooms",
                "bathrooms",
                "balconies",
                "floor",
                "totalFloors",
                "sizeSqFt",
                "furnishing",
            ]
        ),
        array(["features", "pets"]),
        array(
            [
                "rentPaise",
                "maintenancePaise",
                "depositPaise",
                "availableFrom",
                "whoCanStay",
                "negotiable",
            ]
        ),
        array(["teamPhotos"]),
    ]
)


def _fn5(value=UNDEFINED, minimum=UNDEFINED, maximum=UNDEFINED, *_extra):
    return (
        binary("<=", get(call(get(value, "trim", False)), "length", False), maximum)
        if truth(
            _v7 := (
                binary(
                    ">=", get(call(get(value, "trim", False)), "length", False), minimum
                )
                if truth(_v6 := binary("===", unary("typeof", value), "string"))
                else _v6
            )
        )
        else _v7
    )
    return UNDEFINED


text = _fn5


def _fn8(value=UNDEFINED, minimum=UNDEFINED, maximum=UNDEFINED, *_extra):
    return (
        binary("<=", value, maximum)
        if truth(
            _v10 := (
                binary(">=", value, minimum)
                if truth(_v9 := call(get(Number, "isSafeInteger", False), value))
                else _v9
            )
        )
        else _v10
    )
    return UNDEFINED


integer = _fn8


def _fn11(value=UNDEFINED, *_extra):
    return (
        binary(
            "===",
            call(
                get(
                    call(
                        get(
                            construct(Date, ("" + string(value) + "T00:00:00Z")),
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
            value,
        )
        if truth(
            _v14 := (
                call(
                    get(Number, "isFinite", False),
                    call(
                        get(Date, "parse", False), ("" + string(value) + "T00:00:00Z")
                    ),
                )
                if truth(
                    _v13 := (
                        call(
                            get(Regex("^\\d{4}-\\d{2}-\\d{2}$", ""), "test", False),
                            value,
                        )
                        if truth(
                            _v12 := binary("===", unary("typeof", value), "string")
                        )
                        else _v12
                    )
                )
                else _v13
            )
        )
        else _v14
    )
    return UNDEFINED


date = _fn11


def validateOwnerPropertyStep(step=UNDEFINED, input=UNDEFINED, *_extra):
    def _fn17(key=UNDEFINED, *_extra):
        return call(get(get(fields, step, False), "includes", False), key)
        return UNDEFINED

    call(
        requireValue,
        (
            call(get(call(get(Object, "keys", False), input), "every", False), _fn17)
            if truth(
                _v18 := (
                    unary("!", call(get(Array, "isArray", False), input))
                    if truth(
                        _v16 := (
                            input if truth(_v15 := call(integer, step, 0, 4)) else _v15
                        )
                    )
                    else _v16
                )
            )
            else _v18
        ),
        "Save only the details for this step.",
        "invalid-argument",
    )
    valid = False
    if truth(binary("===", step, 0)):
        (
            valid := (
                call(
                    get(
                        array(["Apartment", "House", "Villa", "Studio", "Other"]),
                        "includes",
                        False,
                    ),
                    get(input, "homeType", False),
                )
                if truth(
                    _v20 := (
                        call(text, get(input, "name", False), 0, 100)
                        if truth(
                            _v19 := call(text, get(input, "address", False), 0, 500)
                        )
                        else _v19
                    )
                )
                else _v20
            )
        )
    if truth(binary("===", step, 1)):
        (
            valid := (
                call(
                    get(array(["Empty", "Semi", "Full"]), "includes", False),
                    get(input, "furnishing", False),
                )
                if truth(
                    _v26 := (
                        call(integer, get(input, "sizeSqFt", False), 1, 100000)
                        if truth(
                            _v25 := (
                                call(
                                    integer,
                                    get(input, "totalFloors", False),
                                    get(input, "floor", False),
                                    200,
                                )
                                if truth(
                                    _v24 := (
                                        call(
                                            integer, get(input, "floor", False), 0, 200
                                        )
                                        if truth(
                                            _v23 := (
                                                call(
                                                    integer,
                                                    get(input, "balconies", False),
                                                    0,
                                                    30,
                                                )
                                                if truth(
                                                    _v22 := (
                                                        call(
                                                            integer,
                                                            get(
                                                                input,
                                                                "bathrooms",
                                                                False,
                                                            ),
                                                            0,
                                                            30,
                                                        )
                                                        if truth(
                                                            _v21 := call(
                                                                get(
                                                                    array(
                                                                        [
                                                                            "1 RK",
                                                                            "1 BHK",
                                                                            "2 BHK",
                                                                            "3 BHK",
                                                                            "4 BHK",
                                                                            "4+ BHK",
                                                                        ]
                                                                    ),
                                                                    "includes",
                                                                    False,
                                                                ),
                                                                get(
                                                                    input,
                                                                    "rooms",
                                                                    False,
                                                                ),
                                                            )
                                                        )
                                                        else _v21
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
    if truth(binary("===", step, 2)):

        def _fn29(value=UNDEFINED, *_extra):
            return call(get(ownerFeatures, "includes", False), value)
            return UNDEFINED

        (
            valid := (
                call(
                    get(array(["Yes", "No", "Ask me"]), "includes", False),
                    get(input, "pets", False),
                )
                if truth(
                    _v31 := (
                        call(get(get(input, "features", False), "every", False), _fn29)
                        if truth(
                            _v30 := (
                                binary(
                                    "===",
                                    get(
                                        construct(Set, get(input, "features", False)),
                                        "size",
                                        False,
                                    ),
                                    get(get(input, "features", False), "length", False),
                                )
                                if truth(
                                    _v28 := (
                                        binary(
                                            "<=",
                                            get(
                                                get(input, "features", False),
                                                "length",
                                                False,
                                            ),
                                            get(ownerFeatures, "length", False),
                                        )
                                        if truth(
                                            _v27 := call(
                                                get(Array, "isArray", False),
                                                get(input, "features", False),
                                            )
                                        )
                                        else _v27
                                    )
                                )
                                else _v28
                            )
                        )
                        else _v30
                    )
                )
                else _v31
            )
        )
    if truth(binary("===", step, 3)):
        (
            valid := (
                binary(
                    "===", unary("typeof", get(input, "negotiable", False)), "boolean"
                )
                if truth(
                    _v36 := (
                        call(
                            get(
                                array(["Family", "Men only", "Women only", "Anyone"]),
                                "includes",
                                False,
                            ),
                            get(input, "whoCanStay", False),
                        )
                        if truth(
                            _v35 := (
                                call(date, get(input, "availableFrom", False))
                                if truth(
                                    _v34 := (
                                        call(
                                            integer,
                                            get(input, "depositPaise", False),
                                            0,
                                            1000000000,
                                        )
                                        if truth(
                                            _v33 := (
                                                call(
                                                    integer,
                                                    get(
                                                        input, "maintenancePaise", False
                                                    ),
                                                    0,
                                                    1000000000,
                                                )
                                                if truth(
                                                    _v32 := call(
                                                        integer,
                                                        get(input, "rentPaise", False),
                                                        1,
                                                        1000000000,
                                                    )
                                                )
                                                else _v32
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
    if truth(binary("===", step, 4)):
        (
            valid := binary(
                "===", unary("typeof", get(input, "teamPhotos", False)), "boolean"
            )
        )
    call(
        requireValue,
        valid,
        "Complete the required property details with valid amounts, counts and dates.",
        "invalid-argument",
    )

    def _fn37(_arg38=UNDEFINED, *_extra):
        _v39 = _arg38
        key = get(_v39, 0)
        value = get(_v39, 1)
        return array(
            [
                key,
                (
                    call(get(value, "trim", False))
                    if truth(binary("===", unary("typeof", value), "string"))
                    else value
                ),
            ]
        )
        return UNDEFINED

    return call(
        get(Object, "fromEntries", False),
        call(get(call(get(Object, "entries", False), input), "map", False), _fn37),
    )
    return UNDEFINED


def createOwnerPropertyService(_arg40=UNDEFINED, *_extra):
    _v41 = _arg40
    auth = get(_v41, "auth")
    store = get(_v41, "store")
    files = get(_v41, "files")
    _v42 = get(_v41, "now")
    if _v42 is UNDEFINED:
        _v42 = get(Date, "now", False)
    now = _v42

    @async_function
    async def identity(transaction=UNDEFINED, admin=UNDEFINED, *_extra):
        if admin is UNDEFINED:
            admin = False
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
                (
                    chain_end(
                        call(
                            get(get(profile, "roles", True), "includes", True), "admin"
                        )
                    )
                    if truth(admin)
                    else (
                        binary(
                            "===",
                            call(verifiedPhone, auth),
                            get(profile, "phone", False),
                        )
                        if truth(
                            _v43 := chain_end(
                                call(
                                    get(get(profile, "roles", True), "includes", True),
                                    "owner",
                                )
                            )
                        )
                        else _v43
                    )
                )
                if truth(
                    _v44 := binary("!==", chain_end(get(profile, "paused", True)), True)
                )
                else _v44
            ),
            "An active, verified owner account is required.",
            "permission-denied",
        )
        return profile
        return UNDEFINED

    @async_function
    async def home(transaction=UNDEFINED, id=UNDEFINED, admin=UNDEFINED, *_extra):
        if admin is UNDEFINED:
            admin = False
        call(requireValue, call(safe, id), "Open a saved property.", "invalid-argument")
        (await resolve(call(identity, transaction, admin)))
        value = await resolve(
            call(get(transaction, "get", False), ("ownerProperties/" + string(id) + ""))
        )
        call(
            requireValue,
            (
                (
                    _v45
                    if truth(_v45 := admin)
                    else binary(
                        "===", get(value, "ownerUid", False), get(auth, "uid", False)
                    )
                )
                if truth(_v46 := value)
                else _v46
            ),
            "This property is private to its owner.",
            "permission-denied",
        )
        return value
        return UNDEFINED

    def audit(
        transaction=UNDEFINED,
        id=UNDEFINED,
        revision=UNDEFINED,
        action=UNDEFINED,
        detail=UNDEFINED,
        *_extra,
    ):
        if detail is UNDEFINED:
            detail = obj()
        call(
            get(transaction, "set", False),
            (
                "adminAuditLogs/owner-property-"
                + string(id)
                + "-"
                + string(revision)
                + ""
            ),
            obj(
                {"actorUid": get(auth, "uid", False)},
                {"propertyId": id},
                {"revision": revision},
                {"action": action},
                detail,
                {"createdAtMs": call(now)},
            ),
        )
        return UNDEFINED

    def view(id=UNDEFINED, value=UNDEFINED, *_extra):
        _v47 = value
        photos = get(_v47, "photos")
        data = object_without(_v47, ["photos"])
        contract = get(value, "contract", False)

        def _fn48(file=UNDEFINED, *_extra):
            return (
                obj(
                    {"size": get(file, "size", False)},
                    {"sha256": get(file, "sha256", False)},
                    {"pageCount": get(file, "pageCount", False)},
                )
                if truth(file)
                else None
            )
            return UNDEFINED

        fileView = _fn48

        def _fn50(_arg51=UNDEFINED, *_extra):
            _v52 = _arg51
            path = get(_v52, "path")
            generation = get(_v52, "generation")
            file = object_without(_v52, ["path", "generation"])
            return file
            return UNDEFINED

        return obj(
            {"id": id},
            data,
            {
                "photos": call(
                    get((array([]) if nullish(_v49 := photos) else _v49), "map", False),
                    _fn50,
                )
            },
            (
                obj(
                    {
                        "contract": obj(
                            contract,
                            {
                                "sourceFile": call(
                                    fileView, get(contract, "sourceFile", False)
                                )
                            },
                            {
                                "signedFile": call(
                                    fileView, get(contract, "signedFile", False)
                                )
                            },
                        )
                    }
                )
                if truth(contract)
                else obj()
            ),
        )
        return UNDEFINED

    @async_function
    async def _fn53(_arg54=UNDEFINED, *_extra):
        if _arg54 is UNDEFINED:
            _arg54 = obj()
        _v55 = _arg54
        _v56 = get(_v55, "admin")
        if _v56 is UNDEFINED:
            _v56 = False
        admin = _v56

        def _fn57(transaction=UNDEFINED, *_extra):
            return call(identity, transaction, admin)
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn57)))
        values = await resolve(
            call(
                get(store, "list", False),
                (None if truth(admin) else get(auth, "uid", False)),
                100,
            )
        )

        def _fn58(_arg59=UNDEFINED, *_extra):
            _v60 = _arg59
            id = get(_v60, "id")
            value = object_without(_v60, ["id"])
            return call(view, id, value)
            return UNDEFINED

        return obj({"properties": call(get(values, "map", False), _fn58)})
        return UNDEFINED

    @async_function
    async def _fn61(_arg62=UNDEFINED, *_extra):
        _v63 = _arg62
        id = get(_v63, "id")
        operationId = get(_v63, "operationId")
        revision = get(_v63, "revision")
        step = get(_v63, "step")
        input = get(_v63, "input")
        value = call(validateOwnerPropertyStep, step, input)
        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), operationId)
                if truth(
                    _v67 := (
                        binary("===", unary("typeof", operationId), "string")
                        if truth(
                            _v66 := (
                                (
                                    _v64
                                    if truth(_v64 := binary("==", id, None))
                                    else call(safe, id)
                                )
                                if truth(
                                    _v65 := call(
                                        integer,
                                        revision,
                                        0,
                                        get(Number, "MAX_SAFE_INTEGER", False),
                                    )
                                )
                                else _v65
                            )
                        )
                        else _v66
                    )
                )
                else _v67
            ),
            "Reopen your saved property.",
            "invalid-argument",
        )
        propertyId = (
            call(hash, array([chain_end(get(auth, "uid", True)), operationId]))
            if nullish(_v68 := id)
            else _v68
        )
        payloadDigest = call(hash, array([step, value]))

        @async_function
        async def _fn69(transaction=UNDEFINED, *_extra):
            (await resolve(call(identity, transaction)))
            current = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerProperties/" + string(propertyId) + ""),
                )
            )
            property = await resolve(
                call(
                    get(transaction, "get", False),
                    ("properties/" + string(propertyId) + ""),
                )
            )
            limit = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerPropertyLimits/" + string(get(auth, "uid", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    _v70
                    if truth(_v70 := unary("!", current))
                    else binary(
                        "===", get(current, "ownerUid", False), get(auth, "uid", False)
                    )
                ),
                "This property belongs to another account.",
                "permission-denied",
            )
            call(
                requireValue,
                (
                    _v73
                    if truth(
                        _v73 := (
                            _v71
                            if truth(_v71 := unary("!", property))
                            else binary(
                                "===",
                                get(property, "ownerUid", False),
                                get(auth, "uid", False),
                            )
                        )
                    )
                    else (
                        call(
                            get(
                                get(property, "participantUids", False),
                                "includes",
                                False,
                            ),
                            get(auth, "uid", False),
                        )
                        if truth(
                            _v72 := call(
                                get(Array, "isArray", False),
                                get(property, "participantUids", False),
                            )
                        )
                        else _v72
                    )
                ),
                "This property belongs to another account.",
                "permission-denied",
            )
            if truth(
                binary(
                    "===", chain_end(get(current, "lastOperationId", True)), operationId
                )
            ):
                call(
                    requireValue,
                    binary(
                        "===", get(current, "lastPayloadDigest", False), payloadDigest
                    ),
                    "This save attempt has different details. Refresh the saved property.",
                    "already-exists",
                )
                return call(view, propertyId, current)
            call(
                requireValue,
                binary(
                    "===",
                    (
                        0
                        if nullish(_v74 := chain_end(get(current, "revision", True)))
                        else _v74
                    ),
                    revision,
                ),
                "This property changed on another device. Refresh before saving.",
                "aborted",
            )
            call(
                requireValue,
                (
                    binary("<=", step, get(current, "nextStep", False))
                    if truth(current)
                    else binary("===", step, 0)
                ),
                "Complete the earlier property steps first.",
            )
            call(
                requireValue,
                (
                    _v75
                    if truth(_v75 := unary("!", current))
                    else call(
                        get(
                            array(
                                [
                                    "draft",
                                    "property_added",
                                    "plan_requested",
                                    "check_requested",
                                ]
                            ),
                            "includes",
                            False,
                        ),
                        get(current, "status", False),
                    )
                ),
                "The contract or listing needs team review before these details change.",
            )
            call(
                requireValue,
                unary("!", chain_end(get(property, "activeAgreementId", True))),
                "This home already has a tenancy. Ask your manager to change its listing details.",
            )
            if truth(unary("!", current)):
                call(
                    requireValue,
                    binary(
                        "<",
                        (
                            get(limit, "count", False)
                            if truth(
                                binary(
                                    ">",
                                    chain_end(get(limit, "windowEndsAtMs", True)),
                                    call(now),
                                )
                            )
                            else 0
                        ),
                        10,
                    ),
                    "Too many new properties. Try again in an hour.",
                    "resource-exhausted",
                )
            details = obj(chain_end(get(current, "details", True)), value)
            if truth(binary("===", step, 4)):
                check = 0
                while truth(binary("<", check, 4)):

                    def _fn76(key=UNDEFINED, *_extra):
                        return array([key, get(details, key, False)])
                        return UNDEFINED

                    call(
                        validateOwnerPropertyStep,
                        check,
                        call(
                            get(Object, "fromEntries", False),
                            call(get(get(fields, check, False), "map", False), _fn76),
                        ),
                    )
                    update_local(check, (check := binary("+", check, 1)))
                call(
                    requireValue,
                    (
                        _v77
                        if truth(
                            _v77 := binary(
                                "===", get(details, "teamPhotos", False), True
                            )
                        )
                        else binary(
                            ">",
                            chain_end(
                                get(get(current, "photos", False), "length", True)
                            ),
                            0,
                        )
                    ),
                    "Add 1 to 5 clear property photos, or request our team to take them.",
                )
            next = obj(
                {"ownerUid": get(auth, "uid", False)},
                {"revision": binary("+", revision, 1)},
                {"details": details},
                {
                    "nextStep": call(
                        get(Math, "max", False),
                        (
                            0
                            if nullish(
                                _v78 := chain_end(get(current, "nextStep", True))
                            )
                            else _v78
                        ),
                        call(get(Math, "min", False), binary("+", step, 1), 4),
                    )
                },
                {
                    "status": (
                        "property_added" if truth(binary("===", step, 4)) else "draft"
                    )
                },
                {
                    "photos": (
                        array([])
                        if nullish(_v79 := chain_end(get(current, "photos", True)))
                        else _v79
                    )
                },
                {
                    "createdAtMs": (
                        call(now)
                        if nullish(_v80 := chain_end(get(current, "createdAtMs", True)))
                        else _v80
                    )
                },
                {"updatedAtMs": call(now)},
                {"lastOperationId": operationId},
                {"lastPayloadDigest": payloadDigest},
            )
            if truth(unary("!", current)):
                call(
                    get(transaction, "set", False),
                    ("ownerPropertyLimits/" + string(get(auth, "uid", False)) + ""),
                    obj(
                        {
                            "count": binary(
                                "+",
                                (
                                    get(limit, "count", False)
                                    if truth(
                                        binary(
                                            ">",
                                            chain_end(
                                                get(limit, "windowEndsAtMs", True)
                                            ),
                                            call(now),
                                        )
                                    )
                                    else 0
                                ),
                                1,
                            )
                        },
                        {
                            "windowEndsAtMs": (
                                get(limit, "windowEndsAtMs", False)
                                if truth(
                                    binary(
                                        ">",
                                        chain_end(get(limit, "windowEndsAtMs", True)),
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
                ("ownerProperties/" + string(propertyId) + ""),
                next,
            )
            if truth(binary("===", step, 4)):
                call(
                    get(transaction, "set", False),
                    ("properties/" + string(propertyId) + ""),
                    obj(
                        property,
                        {"ownerUid": get(auth, "uid", False)},
                        {
                            "participantUids": (
                                array([get(auth, "uid", False)])
                                if nullish(
                                    _v81 := chain_end(
                                        get(property, "participantUids", True)
                                    )
                                )
                                else _v81
                            )
                        },
                        {
                            "address": (
                                _v82
                                if truth(_v82 := get(details, "address", False))
                                else get(details, "name", False)
                            )
                        },
                        {
                            "name": (
                                _v83
                                if truth(_v83 := get(details, "name", False))
                                else get(details, "address", False)
                            )
                        },
                        {"rooms": get(details, "rooms", False)},
                        {"floor": get(details, "floor", False)},
                        {"totalFloors": get(details, "totalFloors", False)},
                        {"sizeSqFt": get(details, "sizeSqFt", False)},
                        {"furnishing": get(details, "furnishing", False)},
                        {"source": "owner_self_onboarding"},
                        {"ownerOnboardingId": propertyId},
                        {"updatedAtMs": call(now)},
                    ),
                )
            call(
                audit,
                transaction,
                propertyId,
                binary("+", revision, 1),
                (
                    "owner_property_added"
                    if truth(binary("===", step, 4))
                    else "owner_property_step_saved"
                ),
                obj({"step": step}),
            )
            return call(view, propertyId, next)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn69)
        return UNDEFINED

    @async_function
    async def _fn84(_arg85=UNDEFINED, *_extra):
        _v86 = _arg85
        id = get(_v86, "id")
        revision = get(_v86, "revision")
        operationId = get(_v86, "operationId")
        specs = get(_v86, "specs")
        _v87 = get(_v86, "admin")
        if _v87 is UNDEFINED:
            _v87 = False
        admin = _v87
        validated = UNDEFINED
        try:
            (validated := call(validateImportFiles, specs))
        except Exception as _error88:
            raise as_exception(
                construct(
                    OwnerPropertyError,
                    "invalid-argument",
                    "Add 1 to 5 JPG/PNG photos, up to 10 MB each and 20 MB in total.",
                )
            )

        def _fn89(file=UNDEFINED, *_extra):
            return (
                binary("<=", get(file, "size", False), 10485760)
                if truth(
                    _v90 := binary(
                        "!==", get(file, "contentType", False), "application/pdf"
                    )
                )
                else _v90
            )
            return UNDEFINED

        call(
            requireValue,
            (
                call(get(Regex("^[a-f0-9]{32}$", ""), "test", False), operationId)
                if truth(
                    _v93 := (
                        binary("===", unary("typeof", operationId), "string")
                        if truth(
                            _v92 := (
                                call(get(validated, "every", False), _fn89)
                                if truth(
                                    _v91 := binary(
                                        "<=", get(validated, "length", False), 5
                                    )
                                )
                                else _v91
                            )
                        )
                        else _v92
                    )
                )
                else _v93
            ),
            "Choose 1 to 5 clear photos.",
            "invalid-argument",
        )
        uploadId = call(
            hash, array([chain_end(get(auth, "uid", True)), id, operationId])
        )

        @async_function
        async def _fn94(transaction=UNDEFINED, *_extra):
            current = await resolve(call(home, transaction, id, admin))
            existing = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerPropertyUploads/" + string(uploadId) + ""),
                )
            )
            payload = call(hash, array([id, revision, validated]))
            if truth(existing):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            binary("===", get(existing, "admin", False), True),
                            admin,
                        )
                        if truth(
                            _v96 := (
                                binary(
                                    "===",
                                    get(existing, "uid", False),
                                    get(auth, "uid", False),
                                )
                                if truth(
                                    _v95 := binary(
                                        "===", get(existing, "payload", False), payload
                                    )
                                )
                                else _v95
                            )
                        )
                        else _v96
                    ),
                    "Keep the same photos for this retry.",
                    "already-exists",
                )
                call(
                    requireValue,
                    (
                        _v97
                        if truth(
                            _v97 := binary(
                                "===", get(existing, "status", False), "completed"
                            )
                        )
                        else binary(">", get(existing, "expiresAtMs", False), call(now))
                    ),
                    "This photo upload expired.",
                )

                def _fn98(_=UNDEFINED, index=UNDEFINED, *_extra):
                    return (
                        "ownerPropertyUploads/"
                        + string(get(auth, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/"
                        + string(index)
                        + ""
                    )
                    return UNDEFINED

                return obj(
                    {"uploadId": uploadId},
                    {
                        "completed": binary(
                            "===", get(existing, "status", False), "completed"
                        )
                    },
                    {"paths": call(get(validated, "map", False), _fn98)},
                )
            call(
                requireValue,
                (
                    unary("!", get(current, "chosenTenantId", False))
                    if truth(
                        _v101 := (
                            call(
                                get(
                                    array(
                                        [
                                            "draft",
                                            "property_added",
                                            "check_requested",
                                            "check_confirmed",
                                            "fee_offered",
                                            "contract_accepted",
                                            "plan_active",
                                            "listing_paused",
                                        ]
                                    ),
                                    "includes",
                                    False,
                                ),
                                get(current, "status", False),
                            )
                            if truth(
                                _v100 := (
                                    binary("===", get(current, "nextStep", False), 4)
                                    if truth(
                                        _v99 := binary(
                                            "===",
                                            get(current, "revision", False),
                                            revision,
                                        )
                                    )
                                    else _v99
                                )
                            )
                            else _v100
                        )
                    )
                    else _v101
                ),
                "Refresh and finish the earlier steps before adding photos.",
                "aborted",
            )
            call(
                get(transaction, "set", False),
                ("ownerPropertyUploads/" + string(uploadId) + ""),
                obj(
                    {"uid": get(auth, "uid", False)},
                    {"propertyId": id},
                    {"revision": revision},
                    {"admin": admin},
                    {"specs": validated},
                    {"payload": payload},
                    {"status": "uploading"},
                    {"expiresAtMs": binary("+", call(now), 3600000)},
                ),
            )

            def _fn102(_=UNDEFINED, index=UNDEFINED, *_extra):
                return (
                    "ownerPropertyUploads/"
                    + string(get(auth, "uid", False))
                    + "/"
                    + string(uploadId)
                    + "/"
                    + string(index)
                    + ""
                )
                return UNDEFINED

            return obj(
                {"uploadId": uploadId},
                {"completed": False},
                {"paths": call(get(validated, "map", False), _fn102)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn94)
        return UNDEFINED

    @async_function
    async def _fn103(_arg104=UNDEFINED, *_extra):
        _v105 = _arg104
        uploadId = get(_v105, "uploadId")
        _v106 = get(_v105, "admin")
        if _v106 is UNDEFINED:
            _v106 = False
        admin = _v106
        call(
            requireValue,
            call(safe, uploadId),
            "Choose the current photos.",
            "invalid-argument",
        )

        @async_function
        async def _fn107(transaction=UNDEFINED, *_extra):
            (await resolve(call(identity, transaction, admin)))
            upload = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerPropertyUploads/" + string(uploadId) + ""),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "===", binary("===", get(upload, "admin", False), True), admin
                    )
                    if truth(
                        _v108 := binary(
                            "===",
                            chain_end(get(upload, "uid", True)),
                            chain_end(get(auth, "uid", True)),
                        )
                    )
                    else _v108
                ),
                "These photos belong to another account.",
                "permission-denied",
            )
            current = await resolve(
                call(home, transaction, get(upload, "propertyId", False), admin)
            )
            call(
                requireValue,
                (
                    _v110
                    if truth(
                        _v110 := binary(
                            "===", get(upload, "status", False), "completed"
                        )
                    )
                    else (
                        binary(
                            "===",
                            get(current, "revision", False),
                            get(upload, "revision", False),
                        )
                        if truth(
                            _v109 := binary(
                                ">", get(upload, "expiresAtMs", False), call(now)
                            )
                        )
                        else _v109
                    )
                ),
                "This home changed or the upload expired. Refresh.",
                "aborted",
            )
            return upload
            return UNDEFINED

        grant = await resolve(call(get(store, "transaction", False), _fn107))
        if truth(binary("===", get(grant, "status", False), "completed")):
            return call(
                get(this_value(), "read", False),
                obj({"id": get(grant, "propertyId", False)}, {"admin": admin}),
            )
        photos = await resolve(call(get(files, "snapshot", False), grant, uploadId))

        @async_function
        async def _fn111(transaction=UNDEFINED, *_extra):
            upload = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerPropertyUploads/" + string(uploadId) + ""),
                )
            )
            current = await resolve(
                call(home, transaction, get(grant, "propertyId", False), admin)
            )
            if truth(binary("===", get(upload, "status", False), "completed")):
                return call(view, get(grant, "propertyId", False), current)
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(current, "revision", False),
                        get(grant, "revision", False),
                    )
                    if truth(
                        _v112 := binary(
                            ">", get(upload, "expiresAtMs", False), call(now)
                        )
                    )
                    else _v112
                ),
                "This home changed. Refresh.",
                "aborted",
            )
            next = obj(
                current,
                {"photos": photos},
                {"revision": binary("+", get(current, "revision", False), 1)},
                {"updatedAtMs": call(now)},
            )
            call(
                get(transaction, "set", False),
                ("ownerProperties/" + string(get(grant, "propertyId", False)) + ""),
                next,
            )
            call(
                get(transaction, "update", False),
                ("ownerPropertyUploads/" + string(uploadId) + ""),
                obj({"status": "completed"}),
            )
            call(
                audit,
                transaction,
                get(grant, "propertyId", False),
                get(next, "revision", False),
                "owner_property_photos_received",
                obj({"photoCount": get(photos, "length", False)}),
            )
            return call(view, get(grant, "propertyId", False), next)
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn111))

        def _fn113(*_extra):
            pass
            return UNDEFINED

        (
            await resolve(
                call(
                    get(
                        call(get(files, "cleanup", False), grant, uploadId),
                        "catch",
                        False,
                    ),
                    _fn113,
                )
            )
        )
        return result
        return UNDEFINED

    @async_function
    async def _fn114(_arg115=UNDEFINED, *_extra):
        _v116 = _arg115
        id = get(_v116, "id")
        _v117 = get(_v116, "admin")
        if _v117 is UNDEFINED:
            _v117 = False
        admin = _v117

        @async_function
        async def _fn118(transaction=UNDEFINED, *_extra):
            return call(view, id, (await resolve(call(home, transaction, id, admin))))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn118)
        return UNDEFINED

    @async_function
    async def _fn119(_arg120=UNDEFINED, *_extra):
        _v121 = _arg120
        id = get(_v121, "id")
        index = get(_v121, "index")
        _v122 = get(_v121, "admin")
        if _v122 is UNDEFINED:
            _v122 = False
        admin = _v122

        def _fn123(transaction=UNDEFINED, *_extra):
            return call(home, transaction, id, admin)
            return UNDEFINED

        current = await resolve(call(get(store, "transaction", False), _fn123))
        call(
            requireValue,
            call(
                integer,
                index,
                0,
                binary(
                    "-",
                    (
                        0
                        if nullish(
                            _v124 := chain_end(
                                get(get(current, "photos", False), "length", True)
                            )
                        )
                        else _v124
                    ),
                    1,
                ),
            ),
            "This photo is not available.",
            "not-found",
        )
        file = get(get(current, "photos", False), index, False)
        return obj(
            file,
            {"path": UNDEFINED},
            {"generation": UNDEFINED},
            {"base64": (await resolve(call(get(files, "read", False), file)))},
        )
        return UNDEFINED

    @async_function
    async def _fn125(_arg126=UNDEFINED, *_extra):
        _v127 = _arg126
        id = get(_v127, "id")
        revision = get(_v127, "revision")
        plan = get(_v127, "plan")
        method = get(_v127, "method")
        day = get(_v127, "day")
        slot = get(_v127, "slot")
        call(
            requireValue,
            (
                call(
                    get(
                        array(["10:00–12:00", "12:00–14:00", "16:00–18:00"]),
                        "includes",
                        False,
                    ),
                    slot,
                )
                if truth(
                    _v131 := (
                        binary(
                            "<=",
                            call(
                                get(Date, "parse", False),
                                ("" + string(day) + "T00:00:00+05:30"),
                            ),
                            binary("+", call(now), binary("*", 60, 86400000)),
                        )
                        if truth(
                            _v130 := (
                                call(date, day)
                                if truth(
                                    _v129 := (
                                        call(
                                            get(
                                                array(["visit", "video"]),
                                                "includes",
                                                False,
                                            ),
                                            method,
                                        )
                                        if truth(
                                            _v128 := call(
                                                get(
                                                    array(["diy", "full_service"]),
                                                    "includes",
                                                    False,
                                                ),
                                                plan,
                                            )
                                        )
                                        else _v128
                                    )
                                )
                                else _v129
                            )
                        )
                        else _v130
                    )
                )
                else _v131
            ),
            "Pick a plan, a future day and a time for the free check.",
            "invalid-argument",
        )
        call(
            requireValue,
            binary(
                ">",
                call(
                    get(Date, "parse", False),
                    (
                        ""
                        + string(day)
                        + "T"
                        + string(call(get(slot, "slice", False), 0, 5))
                        + ":00+05:30"
                    ),
                ),
                call(now),
            ),
            "Choose a check time that has not passed.",
            "invalid-argument",
        )

        @async_function
        async def _fn132(transaction=UNDEFINED, *_extra):
            current = await resolve(call(home, transaction, id))
            call(
                requireValue,
                (
                    call(
                        get(
                            array(
                                ["property_added", "plan_requested", "check_requested"]
                            ),
                            "includes",
                            False,
                        ),
                        get(current, "status", False),
                    )
                    if truth(
                        _v133 := binary(
                            "===", get(current, "revision", False), revision
                        )
                    )
                    else _v133
                ),
                "Refresh the saved property before requesting a plan.",
                "aborted",
            )
            next = obj(
                current,
                {"status": "check_requested"},
                {"revision": binary("+", revision, 1)},
                {"plan": plan},
                {
                    "check": obj(
                        {"status": "requested"},
                        {"method": method},
                        {"day": day},
                        {"slot": slot},
                        {"requestedAtMs": call(now)},
                    )
                },
                {"updatedAtMs": call(now)},
            )
            call(
                get(transaction, "set", False),
                ("ownerProperties/" + string(id) + ""),
                next,
            )
            call(
                audit,
                transaction,
                id,
                binary("+", revision, 1),
                "owner_plan_check_requested",
                obj({"plan": plan}, {"method": method}, {"day": day}, {"slot": slot}),
            )
            return call(view, id, next)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn132)
        return UNDEFINED

    @async_function
    async def _fn134(_arg135=UNDEFINED, *_extra):
        _v136 = _arg135
        id = get(_v136, "id")
        revision = get(_v136, "revision")
        action = get(_v136, "action")
        managerName = get(_v136, "managerName")
        managerPhone = get(_v136, "managerPhone")
        day = get(_v136, "day")
        slot = get(_v136, "slot")
        reference = get(_v136, "reference")
        _v137 = get(_v136, "notes")
        if _v137 is UNDEFINED:
            _v137 = ""
        notes = _v137
        feeBps = get(_v136, "feeBps")
        effectiveFrom = get(_v136, "effectiveFrom")
        checkCompleted = get(_v136, "checkCompleted")
        call(
            requireValue,
            (
                call(text, notes, 0, 1000)
                if truth(
                    _v140 := (
                        call(text, reference, 3, 200)
                        if truth(
                            _v139 := (
                                call(
                                    get(
                                        array(["confirm", "offer_fee"]),
                                        "includes",
                                        False,
                                    ),
                                    action,
                                )
                                if truth(
                                    _v138 := call(
                                        integer,
                                        revision,
                                        1,
                                        get(Number, "MAX_SAFE_INTEGER", False),
                                    )
                                )
                                else _v138
                            )
                        )
                        else _v139
                    )
                )
                else _v140
            ),
            "Record the actual check reference and current revision.",
            "invalid-argument",
        )
        if truth(binary("===", action, "confirm")):
            call(
                requireValue,
                (
                    binary(
                        "<=",
                        call(
                            get(Date, "parse", False),
                            ("" + string(day) + "T00:00:00+05:30"),
                        ),
                        binary("+", call(now), binary("*", 60, 86400000)),
                    )
                    if truth(
                        _v146 := (
                            binary(
                                ">",
                                call(
                                    get(Date, "parse", False),
                                    (
                                        ""
                                        + string(day)
                                        + "T"
                                        + string(call(get(slot, "slice", False), 0, 5))
                                        + ":00+05:30"
                                    ),
                                ),
                                call(now),
                            )
                            if truth(
                                _v145 := (
                                    call(
                                        get(
                                            array(
                                                [
                                                    "10:00–12:00",
                                                    "12:00–14:00",
                                                    "16:00–18:00",
                                                ]
                                            ),
                                            "includes",
                                            False,
                                        ),
                                        slot,
                                    )
                                    if truth(
                                        _v144 := (
                                            call(date, day)
                                            if truth(
                                                _v143 := (
                                                    call(
                                                        get(
                                                            Regex(
                                                                "^\\+91[0-9]{10}$", ""
                                                            ),
                                                            "test",
                                                            False,
                                                        ),
                                                        (
                                                            ""
                                                            if nullish(
                                                                _v141 := managerPhone
                                                            )
                                                            else _v141
                                                        ),
                                                    )
                                                    if truth(
                                                        _v142 := call(
                                                            text, managerName, 2, 100
                                                        )
                                                    )
                                                    else _v142
                                                )
                                            )
                                            else _v143
                                        )
                                    )
                                    else _v144
                                )
                            )
                            else _v145
                        )
                    )
                    else _v146
                ),
                "Record the assigned manager and an actual future appointment.",
                "invalid-argument",
            )
        if truth(binary("===", action, "offer_fee")):
            call(
                requireValue,
                (
                    binary(
                        ">=",
                        effectiveFrom,
                        call(
                            get(
                                call(
                                    get(
                                        construct(
                                            Date, binary("+", call(now), 19800000)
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
                    )
                    if truth(
                        _v149 := (
                            binary("===", checkCompleted, True)
                            if truth(
                                _v148 := (
                                    call(date, effectiveFrom)
                                    if truth(_v147 := call(integer, feeBps, 500, 2000))
                                    else _v147
                                )
                            )
                            else _v148
                        )
                    )
                    else _v149
                ),
                "Complete the real home check, then record a 5–20% offer with its effective date.",
                "invalid-argument",
            )

        @async_function
        async def _fn150(transaction=UNDEFINED, *_extra):
            current = await resolve(call(home, transaction, id, True))
            call(
                requireValue,
                binary("===", get(current, "revision", False), revision),
                "This property changed. Refresh before recording the check.",
                "aborted",
            )
            call(
                requireValue,
                (
                    call(
                        get(
                            array(["check_requested", "check_confirmed"]),
                            "includes",
                            False,
                        ),
                        get(current, "status", False),
                    )
                    if truth(binary("===", action, "confirm"))
                    else binary("===", get(current, "status", False), "check_confirmed")
                ),
                "Confirm the requested check before recording the completed check and fee.",
            )
            next = obj(
                current,
                {"revision": binary("+", revision, 1)},
                {
                    "status": (
                        "check_confirmed"
                        if truth(binary("===", action, "confirm"))
                        else "fee_offered"
                    )
                },
                {"updatedAtMs": call(now)},
            )
            if truth(binary("===", action, "confirm")):
                assign(
                    next,
                    "check",
                    obj(
                        get(current, "check", False),
                        {"status": "confirmed"},
                        {"managerName": call(get(managerName, "trim", False))},
                        {"managerPhone": managerPhone},
                        {"day": day},
                        {"slot": slot},
                        {"reference": call(get(reference, "trim", False))},
                        {"confirmedByUid": get(auth, "uid", False)},
                        {"confirmedAtMs": call(now)},
                    ),
                    "=",
                )
            else:
                call(
                    requireValue,
                    binary(
                        "<=",
                        call(
                            get(Date, "parse", False),
                            (
                                ""
                                + string(
                                    get(get(current, "check", False), "day", False)
                                )
                                + "T"
                                + string(
                                    call(
                                        get(
                                            get(
                                                get(current, "check", False),
                                                "slot",
                                                False,
                                            ),
                                            "slice",
                                            False,
                                        ),
                                        0,
                                        5,
                                    )
                                )
                                + ":00+05:30"
                            ),
                        ),
                        call(now),
                    ),
                    "The confirmed visit has not occurred yet. Record a fee only after the actual check.",
                )
                assign(
                    next,
                    "check",
                    obj(
                        get(current, "check", False),
                        {"status": "completed"},
                        {"completedAtMs": call(now)},
                        {"completedByUid": get(auth, "uid", False)},
                    ),
                    "=",
                )
                assign(
                    next,
                    "feeOffer",
                    obj(
                        {"version": binary("+", revision, 1)},
                        {"feeBps": feeBps},
                        {"effectiveFrom": effectiveFrom},
                        {"reference": call(get(reference, "trim", False))},
                        {"notes": call(get(notes, "trim", False))},
                        {"recordedByUid": get(auth, "uid", False)},
                        {"recordedAtMs": call(now)},
                        {"status": "offered"},
                    ),
                    "=",
                )
            call(
                get(transaction, "set", False),
                ("ownerProperties/" + string(id) + ""),
                next,
            )
            call(
                audit,
                transaction,
                id,
                binary("+", revision, 1),
                (
                    "owner_check_confirmed"
                    if truth(binary("===", action, "confirm"))
                    else "owner_fee_offered"
                ),
                obj(
                    {"reference": call(get(reference, "trim", False))},
                    {"notes": call(get(notes, "trim", False))},
                    (
                        obj(
                            {"feeBps": feeBps},
                            {"effectiveFrom": effectiveFrom},
                            {"checkCompleted": checkCompleted},
                        )
                        if truth(binary("===", action, "offer_fee"))
                        else obj(
                            {"day": day},
                            {"slot": slot},
                            {"managerName": call(get(managerName, "trim", False))},
                            {"managerPhone": managerPhone},
                        )
                    ),
                ),
            )
            return call(view, id, next)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn150)
        return UNDEFINED

    return obj(
        {"list": _fn53},
        {"save": _fn61},
        {"beginPhotos": _fn84},
        {"completePhotos": _fn103},
        {"read": _fn114},
        {"readPhoto": _fn119},
        {"requestPlan": _fn125},
        {"recordCheck": _fn134},
    )
    return UNDEFINED
