"""Python port of manager-callbacks.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.accounts.verified_phone import verifiedPhone


class ManagerCallbackError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(ManagerCallbackError, code, message))
    return UNDEFINED


check = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[A-Za-z0-9_-]{1,128}$", ""), "test", False), value)
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


safeUid = _fn2
shift = binary("*", 330, 60000)
day = 86400000


def callbackWindow(choice=UNDEFINED, timestamp=UNDEFINED, *_extra):
    local = construct(Date, binary("+", timestamp, shift))
    midnight = binary(
        "-",
        call(
            get(Date, "UTC", False),
            call(get(local, "getUTCFullYear", False)),
            call(get(local, "getUTCMonth", False)),
            call(get(local, "getUTCDate", False)),
        ),
        shift,
    )
    ranges = obj(
        {
            "soon": array(
                [
                    binary("+", timestamp, binary("*", 10, 60000)),
                    binary("+", timestamp, binary("*", 30, 60000)),
                ]
            )
        },
        {
            "today_evening": array(
                [
                    call(
                        get(Math, "max", False),
                        binary("+", timestamp, binary("*", 10, 60000)),
                        binary("+", midnight, binary("*", 18, 3600000)),
                    ),
                    binary("+", midnight, binary("*", 20, 3600000)),
                ]
            )
        },
        {
            "tomorrow_morning": array(
                [
                    binary("+", binary("+", midnight, day), binary("*", 9, 3600000)),
                    binary("+", binary("+", midnight, day), binary("*", 12, 3600000)),
                ]
            )
        },
        {
            "tomorrow_evening": array(
                [
                    binary("+", binary("+", midnight, day), binary("*", 18, 3600000)),
                    binary("+", binary("+", midnight, day), binary("*", 20, 3600000)),
                ]
            )
        },
    )
    range = get(ranges, choice, False)
    call(
        check,
        (
            (
                _v6
                if truth(_v6 := binary("!==", choice, "soon"))
                else binary(
                    "<=",
                    get(range, 1, False),
                    binary("+", midnight, binary("*", 20, 3600000)),
                )
            )
            if truth(
                _v7 := (
                    binary(
                        ">=",
                        get(range, 0, False),
                        binary("+", midnight, binary("*", 9, 3600000)),
                    )
                    if truth(
                        _v5 := (
                            binary("<", get(range, 0, False), get(range, 1, False))
                            if truth(_v4 := range)
                            else _v4
                        )
                    )
                    else _v5
                )
            )
            else _v7
        ),
        "Choose an available time between 9 am and 8 pm.",
        "invalid-argument",
    )
    return obj({"fromMs": get(range, 0, False)}, {"untilMs": get(range, 1, False)})
    return UNDEFINED


def createManagerCallbackService(_arg8=UNDEFINED, *_extra):
    _v9 = _arg8
    auth = get(_v9, "auth")
    store = get(_v9, "store")
    _v10 = get(_v9, "phoneForUser")

    @async_function
    async def _fn11(*_extra):
        return None
        return UNDEFINED

    if _v10 is UNDEFINED:
        _v10 = _fn11
    phoneForUser = _v10
    _v12 = get(_v9, "now")
    if _v12 is UNDEFINED:
        _v12 = get(Date, "now", False)
    now = _v12

    @async_function
    async def identity(transaction=UNDEFINED, adminOnly=UNDEFINED, *_extra):
        if adminOnly is UNDEFINED:
            adminOnly = False
        call(
            check,
            call(safeUid, chain_end(get(auth, "uid", True))),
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
            check,
            (
                binary("!==", get(user, "paused", False), True)
                if truth(_v13 := user)
                else _v13
            ),
            "This account is unavailable.",
            "permission-denied",
        )
        admin = binary(
            "===",
            chain_end(call(get(get(user, "roles", False), "includes", True), "admin")),
            True,
        )
        call(
            check,
            (
                admin
                if truth(adminOnly)
                else (
                    _v14
                    if truth(_v14 := admin)
                    else chain_end(
                        call(get(get(user, "roles", False), "includes", True), "owner")
                    )
                )
            ),
            "Use your owner or team account.",
            "permission-denied",
        )
        if truth(unary("!", admin)):
            call(
                check,
                (
                    binary("===", get(user, "phone", False), call(verifiedPhone, auth))
                    if truth(
                        _v16 := call(
                            get(Regex("^\\+91\\d{10}$", ""), "test", False),
                            (
                                ""
                                if nullish(_v15 := call(verifiedPhone, auth))
                                else _v15
                            ),
                        )
                    )
                    else _v16
                ),
                "Verify your account phone first.",
                "permission-denied",
            )
        return obj({"user": user}, {"admin": admin})
        return UNDEFINED

    @async_function
    async def manager(transaction=UNDEFINED, assignment=UNDEFINED, *_extra):
        if truth(
            unary("!", call(safeUid, chain_end(get(assignment, "managerUid", True))))
        ):
            return None
        profile = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(assignment, "managerUid", False)) + ""),
            )
        )
        if truth(
            (
                _v17
                if truth(
                    _v17 := unary(
                        "!",
                        chain_end(
                            call(
                                get(get(profile, "roles", True), "includes", True),
                                "admin",
                            )
                        ),
                    )
                )
                else binary("===", get(profile, "paused", False), True)
            )
        ):
            return None
        return obj(
            {"uid": get(assignment, "managerUid", False)},
            {
                "name": (
                    _v19
                    if truth(
                        _v19 := call(
                            get(
                                call(
                                    String,
                                    (
                                        ""
                                        if nullish(
                                            _v18 := get(profile, "displayName", False)
                                        )
                                        else _v18
                                    ),
                                ),
                                "trim",
                                False,
                            )
                        )
                    )
                    else "TrustKeyper manager"
                )
            },
            {"phone": get(assignment, "phone", False)},
            {"email": get(assignment, "email", False)},
        )
        return UNDEFINED

    def view(record=UNDEFINED, assigned=UNDEFINED, phone=UNDEFINED, *_extra):
        def _fn22(choice=UNDEFINED, *_extra):
            try:
                call(callbackWindow, choice, call(now))
                return True
            except Exception as _error23:
                return False
            return UNDEFINED

        return obj(
            {
                "version": (
                    0
                    if nullish(_v20 := chain_end(get(record, "version", True)))
                    else _v20
                )
            },
            {"phone": phone},
            {"manager": assigned},
            {"callback": (None if nullish(_v21 := record) else _v21)},
            {
                "availableWindows": call(
                    get(
                        array(
                            [
                                "soon",
                                "today_evening",
                                "tomorrow_morning",
                                "tomorrow_evening",
                            ]
                        ),
                        "filter",
                        False,
                    ),
                    _fn22,
                )
            },
            {"serverTimeMs": call(now)},
            {"deliveryStatus": "in_app_only"},
        )
        return UNDEFINED

    @async_function
    async def _fn24(input=UNDEFINED, *_extra):
        if input is UNDEFINED:
            input = obj()

        @async_function
        async def _fn25(transaction=UNDEFINED, *_extra):
            _v26 = await resolve(call(identity, transaction))
            user = get(_v26, "user")
            admin = get(_v26, "admin")
            uid = (
                get(input, "ownerUid", False)
                if truth(admin)
                else get(auth, "uid", False)
            )
            call(check, call(safeUid, uid), "Choose an owner.", "invalid-argument")
            owner = (
                user
                if truth(binary("===", uid, get(auth, "uid", False)))
                else (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            ("users/" + string(uid) + ""),
                        )
                    )
                )
            )
            call(
                check,
                (
                    binary("!==", get(owner, "paused", False), True)
                    if truth(
                        _v27 := chain_end(
                            call(
                                get(get(owner, "roles", True), "includes", True),
                                "owner",
                            )
                        )
                    )
                    else _v27
                ),
                "This owner is unavailable.",
                "permission-denied",
            )
            if truth(admin):
                call(
                    check,
                    binary(
                        "===",
                        get(owner, "phone", False),
                        (await resolve(call(phoneForUser, uid))),
                    ),
                    "The owner needs to verify their account phone.",
                )
            record = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerCallbacks/" + string(uid) + ""),
                )
            )
            assignment = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerManagers/" + string(uid) + ""),
                )
            )
            return call(
                view,
                record,
                (await resolve(call(manager, transaction, assignment))),
                ("" if nullish(_v28 := get(owner, "phone", False)) else _v28),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn25)
        return UNDEFINED

    @async_function
    async def _fn29(*_extra):
        @async_function
        async def _fn30(transaction=UNDEFINED, *_extra):
            (await resolve(call(identity, transaction, True)))
            return obj(
                {
                    "records": (
                        await resolve(
                            call(get(transaction, "list", False), "ownerCallbacks", 100)
                        )
                    )
                }
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn30)
        return UNDEFINED

    @async_function
    async def _fn31(input=UNDEFINED, *_extra):
        call(
            check,
            (
                call(
                    get(
                        array(
                            [
                                "request",
                                "cancel",
                                "assign",
                                "confirm",
                                "missed",
                                "complete",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
                if truth(_v32 := input)
                else _v32
            ),
            "Choose a callback action.",
            "invalid-argument",
        )
        call(
            check,
            (
                binary(">=", get(input, "version", False), 0)
                if truth(
                    _v35 := (
                        call(
                            get(Number, "isSafeInteger", False),
                            get(input, "version", False),
                        )
                        if truth(
                            _v34 := call(
                                get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                                (
                                    ""
                                    if nullish(_v33 := get(input, "operationId", False))
                                    else _v33
                                ),
                            )
                        )
                        else _v34
                    )
                )
                else _v35
            ),
            "Reopen the request before saving.",
            "invalid-argument",
        )
        payload = obj() if nullish(_v36 := get(input, "payload", False)) else _v36
        call(
            check,
            (
                unary("!", call(get(Array, "isArray", False), payload))
                if truth(
                    _v38 := (
                        binary("===", unary("typeof", payload), "object")
                        if truth(_v37 := payload)
                        else _v37
                    )
                )
                else _v38
            ),
            "Invalid request.",
            "invalid-argument",
        )
        digest = call(
            get(
                call(
                    get(call(createHash, "sha256"), "update", False),
                    call(
                        get(JSON, "stringify", False),
                        array(
                            [
                                get(input, "action", False),
                                (
                                    None
                                    if nullish(_v39 := get(input, "ownerUid", False))
                                    else _v39
                                ),
                                get(input, "version", False),
                                payload,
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
        async def _fn40(transaction=UNDEFINED, *_extra):
            customerAction = call(
                get(array(["request", "cancel"]), "includes", False),
                get(input, "action", False),
            )
            _v41 = await resolve(
                call(identity, transaction, unary("!", customerAction))
            )
            user = get(_v41, "user")
            admin = get(_v41, "admin")
            call(
                check,
                (
                    _v42
                    if truth(_v42 := unary("!", customerAction))
                    else unary("!", admin)
                ),
                "Use the owner account for a callback request.",
                "permission-denied",
            )
            uid = (
                get(auth, "uid", False)
                if truth(customerAction)
                else get(input, "ownerUid", False)
            )
            call(check, call(safeUid, uid), "Choose an owner.", "invalid-argument")
            owner = (
                user
                if truth(customerAction)
                else (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            ("users/" + string(uid) + ""),
                        )
                    )
                )
            )
            call(
                check,
                (
                    call(
                        get(Regex("^\\+91\\d{10}$", ""), "test", False),
                        ("" if nullish(_v44 := get(owner, "phone", False)) else _v44),
                    )
                    if truth(
                        _v45 := (
                            binary("!==", get(owner, "paused", False), True)
                            if truth(
                                _v43 := chain_end(
                                    call(
                                        get(
                                            get(owner, "roles", True), "includes", True
                                        ),
                                        "owner",
                                    )
                                )
                            )
                            else _v43
                        )
                    )
                    else _v45
                ),
                "The owner needs a verified phone.",
                "failed-precondition",
            )
            if truth(admin):
                call(
                    check,
                    binary(
                        "===",
                        get(owner, "phone", False),
                        (await resolve(call(phoneForUser, uid))),
                    ),
                    "The owner needs to verify their account phone.",
                )
            operationKey = call(
                get(
                    call(
                        get(call(createHash, "sha256"), "update", False),
                        (
                            ""
                            + string(get(auth, "uid", False))
                            + ":"
                            + string(get(input, "operationId", False))
                            + ""
                        ),
                    ),
                    "digest",
                    False,
                ),
                "hex",
            )
            operationPath = "callbackOperations/" + string(operationKey) + ""
            replay = await resolve(call(get(transaction, "get", False), operationPath))
            recordPath = "ownerCallbacks/" + string(uid) + ""
            current = await resolve(call(get(transaction, "get", False), recordPath))
            assignment = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerManagers/" + string(uid) + ""),
                )
            )
            assigned = await resolve(call(manager, transaction, assignment))
            if truth(replay):
                call(
                    check,
                    binary("===", get(replay, "digest", False), digest),
                    "This retry changed. Reopen the request.",
                    "already-exists",
                )
                return call(view, current, assigned, get(owner, "phone", False))
            call(
                check,
                binary(
                    "===",
                    (
                        0
                        if nullish(_v46 := chain_end(get(current, "version", True)))
                        else _v46
                    ),
                    get(input, "version", False),
                ),
                "This request changed. Reload before saving.",
                "aborted",
            )
            limitsPath = "callbackLimits/" + string(uid) + ""
            limits = (
                (await resolve(call(get(transaction, "get", False), limitsPath)))
                if truth(customerAction)
                else None
            )
            timestamp = call(now)
            next = obj(
                (obj() if nullish(_v47 := current) else _v47),
                {"ownerUid": uid},
                {
                    "ownerName": call(
                        get(
                            call(
                                String,
                                (
                                    ""
                                    if nullish(_v48 := get(owner, "displayName", False))
                                    else _v48
                                ),
                            ),
                            "trim",
                            False,
                        )
                    )
                },
                {"phone": get(owner, "phone", False)},
                {
                    "version": binary(
                        "+",
                        (
                            0
                            if nullish(_v49 := chain_end(get(current, "version", True)))
                            else _v49
                        ),
                        1,
                    )
                },
                {"updatedAtMs": timestamp},
            )
            if truth(binary("===", get(input, "action", False), "request")):
                call(
                    check,
                    call(
                        get(array(["property", "plan", "tenant"]), "includes", False),
                        get(payload, "topic", False),
                    ),
                    "Choose what you need help with.",
                    "invalid-argument",
                )
                range = call(callbackWindow, get(payload, "window", False), timestamp)
                dateKey = call(
                    get(Math, "floor", False),
                    binary("/", binary("+", timestamp, shift), day),
                )
                count = (
                    get(limits, "count", False)
                    if truth(
                        binary("===", chain_end(get(limits, "dateKey", True)), dateKey)
                    )
                    else 0
                )
                call(
                    check,
                    (
                        binary("<", count, 6)
                        if truth(
                            _v51 := binary(
                                ">=",
                                binary(
                                    "-",
                                    timestamp,
                                    (
                                        0
                                        if nullish(
                                            _v50 := chain_end(
                                                get(limits, "lastRequestMs", True)
                                            )
                                        )
                                        else _v50
                                    ),
                                ),
                                30000,
                            )
                        )
                        else _v51
                    ),
                    "Wait before requesting another call.",
                    "resource-exhausted",
                )
                (
                    next := obj(
                        next,
                        {"status": "requested"},
                        {"topic": get(payload, "topic", False)},
                        {"window": get(payload, "window", False)},
                        {"requestedFromMs": get(range, "fromMs", False)},
                        {"requestedUntilMs": get(range, "untilMs", False)},
                        {"requestedAtMs": timestamp},
                        {"confirmedAtMs": None},
                        {"scheduledAtMs": None},
                        {"attemptedAtMs": None},
                        {"outcome": None},
                        {
                            "createdAtMs": (
                                timestamp
                                if nullish(
                                    _v52 := chain_end(get(current, "createdAtMs", True))
                                )
                                else _v52
                            )
                        },
                        {
                            "managerUid": (
                                None
                                if nullish(
                                    _v53 := chain_end(get(assigned, "uid", True))
                                )
                                else _v53
                            )
                        },
                    )
                )
                call(
                    get(transaction, "set", False),
                    limitsPath,
                    obj(
                        {"dateKey": dateKey},
                        {"count": binary("+", count, 1)},
                        {"lastRequestMs": timestamp},
                    ),
                )
            else:
                if truth(binary("===", get(input, "action", False), "cancel")):
                    call(
                        check,
                        call(
                            get(
                                array(["requested", "confirmed", "missed"]),
                                "includes",
                                False,
                            ),
                            chain_end(get(current, "status", True)),
                        ),
                        "There is no open callback to cancel.",
                    )
                    assign(next, "status", "cancelled", "=")
                else:
                    if truth(binary("===", get(input, "action", False), "assign")):
                        call(
                            check,
                            call(safeUid, get(payload, "managerUid", False)),
                            "Choose an active team member.",
                            "invalid-argument",
                        )
                        team = await resolve(
                            call(
                                get(transaction, "get", False),
                                (
                                    "users/"
                                    + string(get(payload, "managerUid", False))
                                    + ""
                                ),
                            )
                        )
                        call(
                            check,
                            (
                                binary("!==", get(team, "paused", False), True)
                                if truth(
                                    _v54 := chain_end(
                                        call(
                                            get(
                                                get(team, "roles", True),
                                                "includes",
                                                True,
                                            ),
                                            "admin",
                                        )
                                    )
                                )
                                else _v54
                            ),
                            "This team member is unavailable.",
                            "permission-denied",
                        )
                        call(
                            check,
                            (
                                call(
                                    get(
                                        Regex("^[^\\s@]+@trustkeyper\\.com$", "i"),
                                        "test",
                                        False,
                                    ),
                                    (
                                        ""
                                        if nullish(_v56 := get(payload, "email", False))
                                        else _v56
                                    ),
                                )
                                if truth(
                                    _v57 := call(
                                        get(Regex("^\\+91\\d{10}$", ""), "test", False),
                                        (
                                            ""
                                            if nullish(
                                                _v55 := get(payload, "phone", False)
                                            )
                                            else _v55
                                        ),
                                    )
                                )
                                else _v57
                            ),
                            "Enter the manager’s published work phone and company email.",
                            "invalid-argument",
                        )
                        (
                            assigned := obj(
                                {"uid": get(payload, "managerUid", False)},
                                {
                                    "name": (
                                        _v59
                                        if truth(
                                            _v59 := call(
                                                get(
                                                    call(
                                                        String,
                                                        (
                                                            ""
                                                            if nullish(
                                                                _v58 := get(
                                                                    team,
                                                                    "displayName",
                                                                    False,
                                                                )
                                                            )
                                                            else _v58
                                                        ),
                                                    ),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        )
                                        else "TrustKeyper manager"
                                    )
                                },
                                {"phone": get(payload, "phone", False)},
                                {
                                    "email": call(
                                        get(
                                            get(payload, "email", False),
                                            "toLowerCase",
                                            False,
                                        )
                                    )
                                },
                            )
                        )
                        assign(next, "managerUid", get(assigned, "uid", False), "=")
                        if truth(
                            (
                                binary(
                                    "!==",
                                    get(current, "managerUid", False),
                                    get(assigned, "uid", False),
                                )
                                if truth(
                                    _v60 := binary(
                                        "===",
                                        chain_end(get(current, "status", True)),
                                        "confirmed",
                                    )
                                )
                                else _v60
                            )
                        ):
                            assign(next, "status", "requested", "=")
                            assign(next, "scheduledAtMs", None, "=")
                            assign(next, "confirmedAtMs", None, "=")
                        if truth(unary("!", current)):
                            assign(next, "status", "none", "=")
                            assign(next, "createdAtMs", timestamp, "=")
                        call(
                            get(transaction, "set", False),
                            ("ownerManagers/" + string(uid) + ""),
                            obj(
                                {"managerUid": get(assigned, "uid", False)},
                                {"phone": get(assigned, "phone", False)},
                                {"email": get(assigned, "email", False)},
                                {"updatedAtMs": timestamp},
                            ),
                        )
                    else:
                        call(
                            check,
                            (
                                binary(
                                    "===",
                                    chain_end(get(current, "managerUid", True)),
                                    get(assigned, "uid", False),
                                )
                                if truth(_v61 := assigned)
                                else _v61
                            ),
                            "Assign an active manager before recording the call.",
                        )
                        if truth(binary("===", get(input, "action", False), "confirm")):
                            call(
                                check,
                                binary(
                                    "===", get(current, "status", False), "requested"
                                ),
                                "Only a requested callback can be confirmed.",
                            )
                            call(
                                check,
                                (
                                    binary(
                                        "<=",
                                        get(payload, "scheduledAtMs", False),
                                        get(current, "requestedUntilMs", False),
                                    )
                                    if truth(
                                        _v64 := (
                                            binary(
                                                ">=",
                                                get(payload, "scheduledAtMs", False),
                                                get(current, "requestedFromMs", False),
                                            )
                                            if truth(
                                                _v63 := (
                                                    binary(
                                                        ">=",
                                                        get(
                                                            payload,
                                                            "scheduledAtMs",
                                                            False,
                                                        ),
                                                        timestamp,
                                                    )
                                                    if truth(
                                                        _v62 := call(
                                                            get(
                                                                Number,
                                                                "isSafeInteger",
                                                                False,
                                                            ),
                                                            get(
                                                                payload,
                                                                "scheduledAtMs",
                                                                False,
                                                            ),
                                                        )
                                                    )
                                                    else _v62
                                                )
                                            )
                                            else _v63
                                        )
                                    )
                                    else _v64
                                ),
                                "Choose a future time inside the owner’s requested window.",
                                "invalid-argument",
                            )
                            assign(next, "status", "confirmed", "=")
                            assign(
                                next,
                                "scheduledAtMs",
                                get(payload, "scheduledAtMs", False),
                                "=",
                            )
                            assign(next, "confirmedAtMs", timestamp, "=")
                        else:
                            call(
                                check,
                                (
                                    binary(
                                        ">=",
                                        timestamp,
                                        get(current, "scheduledAtMs", False),
                                    )
                                    if truth(
                                        _v65 := binary(
                                            "===",
                                            get(current, "status", False),
                                            "confirmed",
                                        )
                                    )
                                    else _v65
                                ),
                                "Wait for the confirmed call time.",
                            )
                            call(
                                check,
                                (
                                    binary(
                                        "<=",
                                        get(
                                            get(payload, "note", False), "length", False
                                        ),
                                        1000,
                                    )
                                    if truth(
                                        _v67 := (
                                            binary(
                                                ">=",
                                                get(
                                                    call(
                                                        get(
                                                            get(payload, "note", False),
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
                                                _v66 := binary(
                                                    "===",
                                                    unary(
                                                        "typeof",
                                                        get(payload, "note", False),
                                                    ),
                                                    "string",
                                                )
                                            )
                                            else _v66
                                        )
                                    )
                                    else _v67
                                ),
                                "Record what actually happened on the call.",
                                "invalid-argument",
                            )
                            assign(
                                next,
                                "status",
                                (
                                    "missed"
                                    if truth(
                                        binary(
                                            "===", get(input, "action", False), "missed"
                                        )
                                    )
                                    else "completed"
                                ),
                                "=",
                            )
                            assign(next, "attemptedAtMs", timestamp, "=")
                            assign(
                                next,
                                "outcome",
                                call(get(get(payload, "note", False), "trim", False)),
                                "=",
                            )
            result = call(view, next, assigned, get(owner, "phone", False))
            call(get(transaction, "set", False), recordPath, next)
            call(
                get(transaction, "set", False),
                (
                    "ownerCallbacks/"
                    + string(uid)
                    + "/events/"
                    + string(operationKey)
                    + ""
                ),
                obj(
                    {"action": get(input, "action", False)},
                    {"actorUid": get(auth, "uid", False)},
                    {"version": get(next, "version", False)},
                    {"createdAtMs": timestamp},
                    {"status": get(next, "status", False)},
                    {
                        "topic": (
                            None if nullish(_v68 := get(next, "topic", False)) else _v68
                        )
                    },
                    {
                        "window": (
                            None
                            if nullish(_v69 := get(next, "window", False))
                            else _v69
                        )
                    },
                    {
                        "managerUid": (
                            None
                            if nullish(_v70 := get(next, "managerUid", False))
                            else _v70
                        )
                    },
                    {
                        "scheduledAtMs": (
                            None
                            if nullish(_v71 := get(next, "scheduledAtMs", False))
                            else _v71
                        )
                    },
                    {
                        "attemptedAtMs": (
                            None
                            if nullish(_v72 := get(next, "attemptedAtMs", False))
                            else _v72
                        )
                    },
                    {
                        "outcome": (
                            None
                            if nullish(_v73 := get(next, "outcome", False))
                            else _v73
                        )
                    },
                ),
            )
            call(
                get(transaction, "set", False),
                operationPath,
                obj(
                    {"digest": digest},
                    {"ownerUid": uid},
                    {"action": get(input, "action", False)},
                    {"version": get(next, "version", False)},
                    {"createdAtMs": timestamp},
                ),
            )
            return result
            return UNDEFINED

        return call(get(store, "transaction", False), _fn40)
        return UNDEFINED

    return obj({"read": _fn24}, {"list": _fn29}, {"record": _fn31})
    return UNDEFINED
