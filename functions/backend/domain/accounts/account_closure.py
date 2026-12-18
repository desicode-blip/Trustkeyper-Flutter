"""Python port of account-closure.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash, randomUUID


class AccountClosureError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(AccountClosureError, code, message))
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
closedStates = array(["closing", "closed", "restoring"])
terminalAgreements = array(["cancelled", "terminated", "completed"])


def createAccountClosureService(_arg4=UNDEFINED, *_extra):
    _v5 = _arg4
    auth = get(_v5, "auth")
    store = get(_v5, "store")
    identity = get(_v5, "identity")
    _v6 = get(_v5, "now")
    if _v6 is UNDEFINED:
        _v6 = get(Date, "now", False)
    now = _v6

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
        current = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )

        def _fn8(role=UNDEFINED, *_extra):
            return call(
                get(array(["broker", "owner", "tenant"]), "includes", False), role
            )
            return UNDEFINED

        call(
            requireValue,
            (
                (
                    (
                        binary("!==", get(current, "paused", False), True)
                        if truth(
                            _v7 := chain_end(
                                call(
                                    get(get(current, "roles", False), "includes", True),
                                    "admin",
                                )
                            )
                        )
                        else _v7
                    )
                    if truth(admin)
                    else (
                        (
                            _v10
                            if truth(
                                _v10 := binary(
                                    "!==", get(current, "paused", False), True
                                )
                            )
                            else call(
                                get(closedStates, "includes", False),
                                chain_end(
                                    get(
                                        get(current, "accountClosure", False),
                                        "status",
                                        True,
                                    )
                                ),
                            )
                        )
                        if truth(
                            _v11 := (
                                chain_end(
                                    call(
                                        get(get(current, "roles", False), "some", True),
                                        _fn8,
                                    )
                                )
                                if truth(
                                    _v9 := unary(
                                        "!",
                                        chain_end(
                                            call(
                                                get(
                                                    get(current, "roles", False),
                                                    "includes",
                                                    True,
                                                ),
                                                "admin",
                                            )
                                        ),
                                    )
                                )
                                else _v9
                            )
                        )
                        else _v11
                    )
                )
                if truth(_v12 := current)
                else _v12
            ),
            "This account is unavailable.",
            "permission-denied",
        )
        return current
        return UNDEFINED

    @async_function
    async def eligibility(transaction=UNDEFINED, current=UNDEFINED, *_extra):
        agreements = await resolve(
            call(
                get(transaction, "related", False),
                "agreements",
                "participantUids",
                get(auth, "uid", False),
                True,
            )
        )
        payouts = await resolve(
            call(
                get(transaction, "related", False),
                "payouts",
                "participantUids",
                get(auth, "uid", False),
                True,
            )
        )
        intents = await resolve(
            call(
                get(transaction, "related", False),
                "rentPaymentIntents",
                "payerUid",
                get(auth, "uid", False),
                False,
            )
        )
        refunds = await resolve(
            call(
                get(transaction, "related", False),
                "moveOutRefundRequests",
                "uid",
                get(auth, "uid", False),
                False,
            )
        )
        blockers = array([])

        def _fn13(record=UNDEFINED, *_extra):
            return (
                binary(
                    "===",
                    chain_end(get(get(record, "agreementCopy", False), "mode", True)),
                    "externally_signed",
                )
                if truth(
                    _v14 := unary(
                        "!",
                        call(
                            get(terminalAgreements, "includes", False),
                            get(record, "status", False),
                        ),
                    )
                )
                else _v14
            )
            return UNDEFINED

        if truth(call(get(agreements, "some", False), _fn13)):
            call(
                get(blockers, "push", False),
                "Close or transfer your active signed agreements with the team first.",
            )

        def _fn15(record=UNDEFINED, *_extra):
            return (
                unary(
                    "!",
                    call(
                        get(
                            array(["paid", "settled", "cancelled", "reversed"]),
                            "includes",
                            False,
                        ),
                        get(record, "status", False),
                    ),
                )
                if truth(
                    _v17 := (
                        binary(
                            "===",
                            get(record, "recipientUid", False),
                            get(auth, "uid", False),
                        )
                        if truth(
                            _v16 := binary("!==", get(record, "mode", False), "test")
                        )
                        else _v16
                    )
                )
                else _v17
            )
            return UNDEFINED

        due = call(get(payouts, "filter", False), _fn15)

        def _fn18(record=UNDEFINED, *_extra):
            return (
                unary(
                    "!",
                    call(
                        get(
                            array(["paid", "settled", "cancelled", "reversed"]),
                            "includes",
                            False,
                        ),
                        get(record, "status", False),
                    ),
                )
                if truth(
                    _v20 := (
                        unary("!", get(record, "recipientUid", False))
                        if truth(
                            _v19 := binary("!==", get(record, "mode", False), "test")
                        )
                        else _v19
                    )
                )
                else _v20
            )
            return UNDEFINED

        if truth(call(get(payouts, "some", False), _fn18)):
            call(
                get(blockers, "push", False),
                "The team must reconcile an unsettled payment record first.",
            )
        if truth(get(due, "length", False)):
            call(
                get(blockers, "push", False),
                "Money still due to you must be settled before closing your account.",
            )

        def _fn21(record=UNDEFINED, *_extra):
            return (
                unary(
                    "!",
                    call(
                        get(
                            array(["paid", "creation_failed", "cancelled", "refunded"]),
                            "includes",
                            False,
                        ),
                        get(record, "status", False),
                    ),
                )
                if truth(_v22 := binary("!==", get(record, "mode", False), "test"))
                else _v22
            )
            return UNDEFINED

        if truth(call(get(intents, "some", False), _fn21)):
            call(
                get(blockers, "push", False),
                "Finish or reconcile your outstanding payment checkout first.",
            )
        for _item23 in iterable(refunds):
            refund = _item23
            if truth(
                call(
                    get(array(["paid", "refunded", "cancelled"]), "includes", False),
                    get(refund, "status", False),
                )
            ):
                continue
            payment = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "payments/"
                                + string(get(refund, "paymentId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(
                    call(
                        get(Regex("^pay_[A-Za-z0-9]+$", ""), "test", False),
                        (
                            ""
                            if nullish(_v24 := get(refund, "paymentId", False))
                            else _v24
                        ),
                    )
                )
                else None
            )
            if truth(
                (
                    _v25
                    if truth(
                        _v25 := binary(
                            "!==", chain_end(get(payment, "mode", True)), "test"
                        )
                    )
                    else binary(
                        "!==", get(payment, "payerUid", False), get(auth, "uid", False)
                    )
                )
            ):
                call(
                    get(blockers, "push", False),
                    "Your outstanding deposit refund must be settled or reconciled first.",
                )
                break

        def _fn26(total=UNDEFINED, record=UNDEFINED, *_extra):
            return binary("+", total, get(record, "amountPaise", False))
            return UNDEFINED

        duePaise = call(get(due, "reduce", False), _fn26, 0)

        def _fn27(record=UNDEFINED, *_extra):
            return (
                binary(">=", get(record, "amountPaise", False), 0)
                if truth(
                    _v28 := call(
                        get(Number, "isSafeInteger", False),
                        get(record, "amountPaise", False),
                    )
                )
                else _v28
            )
            return UNDEFINED

        amountKnown = (
            call(get(due, "every", False), _fn27)
            if truth(_v29 := call(get(Number, "isSafeInteger", False), duePaise))
            else _v29
        )
        if truth(unary("!", amountKnown)):
            call(
                get(blockers, "push", False),
                "The outstanding amount needs team review.",
            )
        return obj(
            {"canClose": binary("===", get(blockers, "length", False), 0)},
            {"blockers": blockers},
            {"duePaise": (duePaise if truth(amountKnown) else None)},
            {
                "status": (
                    "open"
                    if nullish(
                        _v30 := chain_end(
                            get(get(current, "accountClosure", False), "status", True)
                        )
                    )
                    else _v30
                )
            },
            {
                "requiresLogin": (
                    _v32
                    if truth(
                        _v32 := (
                            _v31
                            if truth(
                                _v31 := unary(
                                    "!",
                                    call(
                                        get(Number, "isSafeInteger", False),
                                        chain_end(
                                            get(
                                                get(auth, "token", False),
                                                "auth_time",
                                                True,
                                            )
                                        ),
                                    ),
                                )
                            )
                            else binary(
                                ">",
                                binary(
                                    "-",
                                    call(now),
                                    binary(
                                        "*",
                                        get(
                                            get(auth, "token", False),
                                            "auth_time",
                                            False,
                                        ),
                                        1000,
                                    ),
                                ),
                                binary("*", 10, 60000),
                            )
                        )
                    )
                    else binary(
                        ">",
                        binary(
                            "*",
                            get(get(auth, "token", False), "auth_time", False),
                            1000,
                        ),
                        binary("+", call(now), 60000),
                    )
                )
            },
        )
        return UNDEFINED

    @async_function
    async def complete(
        uid=UNDEFINED, operation=UNDEFINED, restore=UNDEFINED, admin=UNDEFINED, *_extra
    ):
        if restore is UNDEFINED:
            restore = False
        if admin is UNDEFINED:
            admin = False
        attempt = call(randomUUID)
        status = "restoring" if truth(restore) else "closing"

        @async_function
        async def _fn33(transaction=UNDEFINED, *_extra):
            if truth(admin):
                (await resolve(call(profile, transaction, True)))
            person = await resolve(
                call(get(transaction, "get", False), ("users/" + string(uid) + ""))
            )
            closure = await resolve(
                call(
                    get(transaction, "get", False),
                    ("accountClosures/" + string(uid) + ""),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "===",
                        chain_end(
                            get(get(person, "accountClosure", False), "operation", True)
                        ),
                        operation,
                    )
                    if truth(
                        _v36 := (
                            binary("===", get(closure, "operation", False), operation)
                            if truth(
                                _v35 := (closure if truth(_v34 := person) else _v34)
                            )
                            else _v35
                        )
                    )
                    else _v36
                ),
                "The account request changed. Contact the team.",
                "aborted",
            )
            if truth(
                binary(
                    "===",
                    get(closure, "status", False),
                    ("restored" if truth(restore) else "closed"),
                )
            ):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(get(person, "accountClosure", False), "status", False),
                            get(closure, "status", False),
                        )
                        if truth(
                            _v37 := binary(
                                "===", get(person, "paused", False), unary("!", restore)
                            )
                        )
                        else _v37
                    ),
                    "The account access state needs team review.",
                    "aborted",
                )
                return closure
            call(
                requireValue,
                (
                    binary("===", get(person, "paused", False), True)
                    if truth(
                        _v38 := binary("===", get(closure, "status", False), status)
                    )
                    else _v38
                ),
                "The account request is not ready.",
                "aborted",
            )
            call(
                requireValue,
                (
                    _v39
                    if truth(_v39 := unary("!", get(closure, "mutationUntilMs", False)))
                    else binary("<=", get(closure, "mutationUntilMs", False), call(now))
                ),
                "This request is already being confirmed. Wait a moment and retry.",
                "unavailable",
            )
            call(
                get(transaction, "update", False),
                ("accountClosures/" + string(uid) + ""),
                obj(
                    {"mutationAttempt": attempt},
                    {"mutationUntilMs": binary("+", call(now), 120000)},
                ),
            )
            return None
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn33))
        if truth(result):
            return (
                obj({"restored": True})
                if truth(restore)
                else obj(
                    {"closed": True},
                    {"status": "closed"},
                    {"restoreUntilMs": get(result, "restoreUntilMs", False)},
                    {"recordsRetained": True},
                )
            )
        try:
            if truth(restore):
                (await resolve(call(get(identity, "enable", False), uid)))
            else:
                (await resolve(call(get(identity, "disable", False), uid)))
                (await resolve(call(get(identity, "revoke", False), uid)))

            @async_function
            async def _fn40(transaction=UNDEFINED, *_extra):
                if truth(admin):
                    (await resolve(call(profile, transaction, True)))
                person = await resolve(
                    call(get(transaction, "get", False), ("users/" + string(uid) + ""))
                )
                closure = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("accountClosures/" + string(uid) + ""),
                    )
                )
                call(
                    requireValue,
                    (
                        binary("===", get(closure, "mutationAttempt", False), attempt)
                        if truth(
                            _v45 := (
                                binary("===", get(closure, "status", False), status)
                                if truth(
                                    _v44 := (
                                        binary(
                                            "===",
                                            chain_end(
                                                get(
                                                    get(
                                                        person, "accountClosure", False
                                                    ),
                                                    "operation",
                                                    True,
                                                )
                                            ),
                                            operation,
                                        )
                                        if truth(
                                            _v43 := (
                                                binary(
                                                    "===",
                                                    get(closure, "operation", False),
                                                    operation,
                                                )
                                                if truth(
                                                    _v42 := (
                                                        closure
                                                        if truth(_v41 := person)
                                                        else _v41
                                                    )
                                                )
                                                else _v42
                                            )
                                        )
                                        else _v43
                                    )
                                )
                                else _v44
                            )
                        )
                        else _v45
                    ),
                    "The account request changed. Access remains paused.",
                    "aborted",
                )
                confirmedAtMs = call(now)
                completed = obj(
                    get(person, "accountClosure", False),
                    {"status": ("restored" if truth(restore) else "closed")},
                    (
                        obj({"restoredAtMs": confirmedAtMs})
                        if truth(restore)
                        else obj(
                            {"closedAtMs": confirmedAtMs},
                            {
                                "restoreUntilMs": binary(
                                    "+", confirmedAtMs, binary("*", 7, 86400000)
                                )
                            },
                        )
                    ),
                )
                call(
                    get(transaction, "update", False),
                    ("users/" + string(uid) + ""),
                    obj(
                        {"paused": unary("!", restore)},
                        {"accountClosure": completed},
                        {"updatedAtMs": call(now)},
                    ),
                )
                call(
                    get(transaction, "update", False),
                    ("accountClosures/" + string(uid) + ""),
                    obj(completed, {"mutationAttempt": ""}, {"mutationUntilMs": 0}),
                )
                call(
                    get(transaction, "set", False),
                    (
                        "adminAuditLogs/account_"
                        + string(("restored" if truth(restore) else "closed"))
                        + "_"
                        + string(operation)
                        + ""
                    ),
                    obj(
                        {
                            "action": (
                                "account_restored"
                                if truth(restore)
                                else "account_closed"
                            )
                        },
                        {"actorUid": get(auth, "uid", False)},
                        {"targetUid": uid},
                        {"createdAtMs": call(now)},
                    ),
                )
                return (
                    obj({"restored": True})
                    if truth(restore)
                    else obj(
                        {"closed": True},
                        {"status": "closed"},
                        {"restoreUntilMs": get(completed, "restoreUntilMs", False)},
                        {"recordsRetained": True},
                    )
                )
                return UNDEFINED

            return await resolve(call(get(store, "transaction", False), _fn40))
        except Exception as _:

            @async_function
            async def _fn46(transaction=UNDEFINED, *_extra):
                closure = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("accountClosures/" + string(uid) + ""),
                    )
                )
                if truth(
                    (
                        binary("===", get(closure, "operation", False), operation)
                        if truth(
                            _v47 := binary(
                                "===",
                                chain_end(get(closure, "mutationAttempt", True)),
                                attempt,
                            )
                        )
                        else _v47
                    )
                ):
                    call(
                        get(transaction, "update", False),
                        ("accountClosures/" + string(uid) + ""),
                        obj({"mutationAttempt": ""}, {"mutationUntilMs": 0}),
                    )
                return UNDEFINED

            def _fn48(*_extra):
                pass
                return UNDEFINED

            (
                await resolve(
                    call(
                        get(
                            call(get(store, "transaction", False), _fn46),
                            "catch",
                            False,
                        ),
                        _fn48,
                    )
                )
            )
            raise as_exception(
                construct(
                    AccountClosureError,
                    "unavailable",
                    (
                        ""
                        + string(("Restoration" if truth(restore) else "Closure"))
                        + " could not be confirmed. Retry; access remains paused."
                    ),
                )
            )
        return UNDEFINED

    @async_function
    async def _fn49(*_extra):
        @async_function
        async def _fn50(transaction=UNDEFINED, *_extra):
            return call(
                eligibility, transaction, (await resolve(call(profile, transaction)))
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn50)
        return UNDEFINED

    @async_function
    async def _fn51(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("===", get(input, "confirmed", False), True)
                if truth(_v52 := call(safe, get(input, "operationId", False)))
                else _v52
            ),
            "Confirm the final account closure step.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                binary(
                    "<=",
                    get(
                        call(
                            get(
                                (
                                    ""
                                    if nullish(_v56 := get(input, "note", False))
                                    else _v56
                                ),
                                "trim",
                                False,
                            )
                        ),
                        "length",
                        False,
                    ),
                    500,
                )
                if truth(
                    _v57 := (
                        binary(
                            "===",
                            unary(
                                "typeof",
                                (
                                    ""
                                    if nullish(_v54 := get(input, "note", False))
                                    else _v54
                                ),
                            ),
                            "string",
                        )
                        if truth(
                            _v55 := call(
                                get(
                                    array(
                                        [
                                            "",
                                            "stopped",
                                            "difficult",
                                            "another_app",
                                            "other",
                                        ]
                                    ),
                                    "includes",
                                    False,
                                ),
                                (
                                    ""
                                    if nullish(_v53 := get(input, "reason", False))
                                    else _v53
                                ),
                            )
                        )
                        else _v55
                    )
                )
                else _v57
            ),
            "Choose an optional reason and keep the note within 500 characters.",
            "invalid-argument",
        )
        requestedOperation = call(
            get(
                call(
                    get(call(createHash, "sha256"), "update", False),
                    call(
                        get(JSON, "stringify", False),
                        array(
                            [
                                chain_end(get(auth, "uid", True)),
                                get(input, "operationId", False),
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
        async def _fn58(transaction=UNDEFINED, *_extra):
            current = await resolve(call(profile, transaction))
            if truth(
                binary(
                    "===",
                    chain_end(
                        get(get(current, "accountClosure", False), "status", True)
                    ),
                    "closed",
                )
            ):
                return get(get(current, "accountClosure", False), "operation", False)
            if truth(
                binary(
                    "===",
                    chain_end(
                        get(get(current, "accountClosure", False), "status", True)
                    ),
                    "closing",
                )
            ):
                return get(get(current, "accountClosure", False), "operation", False)
            call(
                requireValue,
                (
                    _v59
                    if truth(_v59 := unary("!", get(current, "accountClosure", False)))
                    else binary(
                        "===",
                        get(get(current, "accountClosure", False), "status", False),
                        "restored",
                    )
                ),
                "The team is processing this account.",
            )
            result = await resolve(call(eligibility, transaction, current))
            call(
                requireValue,
                get(result, "canClose", False),
                call(get(get(result, "blockers", False), "join", False), "\n"),
            )
            call(
                requireValue,
                unary("!", get(result, "requiresLogin", False)),
                "For safety, log in again before closing your account.",
                "unauthenticated",
            )
            closure = obj(
                {"status": "closing"},
                {"operation": requestedOperation},
                {"requestedAtMs": call(now)},
                {"restoreUntilMs": binary("+", call(now), binary("*", 7, 86400000))},
                {
                    "reason": (
                        "" if nullish(_v60 := get(input, "reason", False)) else _v60
                    )
                },
                {
                    "note": call(
                        get(
                            (
                                ""
                                if nullish(_v61 := get(input, "note", False))
                                else _v61
                            ),
                            "trim",
                            False,
                        )
                    )
                },
            )
            call(
                get(transaction, "update", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
                obj(
                    {"paused": True},
                    {"accountClosure": closure},
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                ("accountClosures/" + string(get(auth, "uid", False)) + ""),
                obj(
                    {"uid": get(auth, "uid", False)},
                    {
                        "displayName": (
                            ""
                            if nullish(_v62 := get(current, "displayName", False))
                            else _v62
                        )
                    },
                    closure,
                ),
            )
            call(
                get(transaction, "set", False),
                ("adminAuditLogs/account_closure_" + string(requestedOperation) + ""),
                obj(
                    {"action": "account_closure_started"},
                    {"actorUid": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                ),
            )
            return requestedOperation
            return UNDEFINED

        operation = await resolve(call(get(store, "transaction", False), _fn58))
        return call(complete, get(auth, "uid", False), operation)
        return UNDEFINED

    @async_function
    async def _fn63(*_extra):
        def _fn64(transaction=UNDEFINED, *_extra):
            return call(profile, transaction, True)
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn64)))
        return obj({"requests": (await resolve(call(get(store, "pending", False))))})
        return UNDEFINED

    @async_function
    async def _fn65(input=UNDEFINED, *_extra):
        call(
            requireValue,
            call(safe, get(input, "uid", False)),
            "Choose the pending closure.",
            "invalid-argument",
        )

        @async_function
        async def _fn66(transaction=UNDEFINED, *_extra):
            (await resolve(call(profile, transaction, True)))
            closure = await resolve(
                call(
                    get(transaction, "get", False),
                    ("accountClosures/" + string(get(input, "uid", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    call(
                        get(array(["closing", "closed"]), "includes", False),
                        get(closure, "status", False),
                    )
                    if truth(_v67 := closure)
                    else _v67
                ),
                "Only an already requested closure can be completed.",
            )
            return get(closure, "operation", False)
            return UNDEFINED

        operation = await resolve(call(get(store, "transaction", False), _fn66))
        return call(complete, get(input, "uid", False), operation, False, True)
        return UNDEFINED

    @async_function
    async def _fn68(input=UNDEFINED, *_extra):
        call(
            requireValue,
            call(safe, get(input, "uid", False)),
            "Choose the closed account.",
            "invalid-argument",
        )

        @async_function
        async def _fn69(transaction=UNDEFINED, *_extra):
            (await resolve(call(profile, transaction, True)))
            person = await resolve(
                call(
                    get(transaction, "get", False),
                    ("users/" + string(get(input, "uid", False)) + ""),
                )
            )
            closure = await resolve(
                call(
                    get(transaction, "get", False),
                    ("accountClosures/" + string(get(input, "uid", False)) + ""),
                )
            )

            def _fn71(role=UNDEFINED, *_extra):
                return call(
                    get(array(["broker", "owner", "tenant"]), "includes", False), role
                )
                return UNDEFINED

            call(
                requireValue,
                (
                    (
                        _v77
                        if truth(
                            _v77 := binary(
                                ">", get(closure, "restoreUntilMs", False), call(now)
                            )
                        )
                        else (
                            binary(
                                "<",
                                get(closure, "restorationStartedAtMs", False),
                                get(closure, "restoreUntilMs", False),
                            )
                            if truth(
                                _v76 := binary(
                                    "===", get(closure, "status", False), "restoring"
                                )
                            )
                            else _v76
                        )
                    )
                    if truth(
                        _v78 := (
                            binary(
                                "===",
                                chain_end(
                                    get(
                                        get(person, "accountClosure", False),
                                        "operation",
                                        True,
                                    )
                                ),
                                get(closure, "operation", False),
                            )
                            if truth(
                                _v75 := (
                                    call(
                                        get(
                                            array(["closed", "restoring", "restored"]),
                                            "includes",
                                            False,
                                        ),
                                        get(closure, "status", False),
                                    )
                                    if truth(
                                        _v74 := (
                                            closure
                                            if truth(
                                                _v73 := (
                                                    chain_end(
                                                        call(
                                                            get(
                                                                get(
                                                                    person,
                                                                    "roles",
                                                                    False,
                                                                ),
                                                                "some",
                                                                True,
                                                            ),
                                                            _fn71,
                                                        )
                                                    )
                                                    if truth(
                                                        _v72 := (
                                                            unary(
                                                                "!",
                                                                chain_end(
                                                                    call(
                                                                        get(
                                                                            get(
                                                                                person,
                                                                                "roles",
                                                                                False,
                                                                            ),
                                                                            "includes",
                                                                            True,
                                                                        ),
                                                                        "admin",
                                                                    )
                                                                ),
                                                            )
                                                            if truth(_v70 := person)
                                                            else _v70
                                                        )
                                                    )
                                                    else _v72
                                                )
                                            )
                                            else _v73
                                        )
                                    )
                                    else _v74
                                )
                            )
                            else _v75
                        )
                    )
                    else _v78
                ),
                "Only a confirmed closure within its seven-day restoration window can be restored.",
            )
            if truth(binary("===", get(closure, "status", False), "closed")):
                call(
                    get(transaction, "update", False),
                    ("users/" + string(get(input, "uid", False)) + ""),
                    obj(
                        {
                            "accountClosure": obj(
                                get(person, "accountClosure", False),
                                {"status": "restoring"},
                            )
                        }
                    ),
                )
                call(
                    get(transaction, "update", False),
                    ("accountClosures/" + string(get(input, "uid", False)) + ""),
                    obj({"status": "restoring"}, {"restorationStartedAtMs": call(now)}),
                )
            return get(closure, "operation", False)
            return UNDEFINED

        operation = await resolve(call(get(store, "transaction", False), _fn69))
        return call(complete, get(input, "uid", False), operation, True, True)
        return UNDEFINED

    return obj(
        {"read": _fn49},
        {"close": _fn51},
        {"list": _fn63},
        {"finish": _fn65},
        {"restore": _fn68},
    )
    return UNDEFINED
