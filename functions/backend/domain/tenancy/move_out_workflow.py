"""Python port of move-out-workflow.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash, randomInt, timingSafeEqual


class MoveOutError(DomainError):
    pass


def _fn1(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(MoveOutError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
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


hash = _fn2


def _fn3(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,100}$", ""), "test", False), value)
        if truth(_v4 := binary("===", unary("typeof", value), "string"))
        else _v4
    )
    return UNDEFINED


safe = _fn3


def _fn5(time=UNDEFINED, *_extra):
    return call(
        get(
            call(
                get(
                    construct(Date, binary("+", time, binary("*", 330, 60000))),
                    "toISOString",
                    False,
                )
            ),
            "slice",
            False,
        ),
        0,
        10,
    )
    return UNDEFINED


indianDay = _fn5


def _fn6(value=UNDEFINED, *_extra):
    return call(get(Date, "parse", False), ("" + string(value) + "T00:00:00Z"))
    return UNDEFINED


dateTime = _fn6


def _fn7(value=UNDEFINED, *_extra):
    return (
        binary(
            "===",
            call(
                get(
                    call(
                        get(
                            construct(Date, call(dateTime, value)), "toISOString", False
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
            _v10 := (
                call(get(Number, "isFinite", False), call(dateTime, value))
                if truth(
                    _v9 := (
                        call(
                            get(Regex("^\\d{4}-\\d{2}-\\d{2}$", ""), "test", False),
                            value,
                        )
                        if truth(_v8 := binary("===", unary("typeof", value), "string"))
                        else _v8
                    )
                )
                else _v9
            )
        )
        else _v10
    )
    return UNDEFINED


validDate = _fn7


def _fn11(value=UNDEFINED, *_extra):
    return (
        binary("<=", value, 10000000000)
        if truth(
            _v13 := (
                binary(">=", value, 0)
                if truth(_v12 := call(get(Number, "isSafeInteger", False), value))
                else _v12
            )
        )
        else _v13
    )
    return UNDEFINED


money = _fn11


def _fn14(value=UNDEFINED, *_extra):
    return (
        binary("<=", get(value, "length", False), 1000)
        if truth(
            _v16 := (
                binary(">=", get(call(get(value, "trim", False)), "length", False), 10)
                if truth(_v15 := binary("===", unary("typeof", value), "string"))
                else _v15
            )
        )
        else _v16
    )
    return UNDEFINED


note = _fn14
keyKinds = array(["mainDoor", "bedrooms", "letterBox", "parkingCard"])


def splitMoveOutCost(amount=UNDEFINED, people=UNDEFINED, *_extra):
    def _fn18(person=UNDEFINED, *_extra):
        return call(money, get(person, "depositPaise", False))
        return UNDEFINED

    call(
        requireValue,
        (
            call(get(people, "every", False), _fn18)
            if truth(
                _v19 := (
                    binary(">", get(people, "length", False), 0)
                    if truth(_v17 := call(money, amount))
                    else _v17
                )
            )
            else _v19
        ),
        "Check the deposit and deduction amounts.",
    )

    def _fn20(sum=UNDEFINED, person=UNDEFINED, *_extra):
        return binary("+", sum, get(person, "depositPaise", False))
        return UNDEFINED

    total = call(get(people, "reduce", False), _fn20, 0)
    call(
        requireValue,
        (_v21 if truth(_v21 := binary(">", total, 0)) else binary("===", amount, 0)),
        "A deposit is required before splitting deductions.",
    )

    def _fn22(person=UNDEFINED, *_extra):
        product = binary(
            "*", call(BigInt, amount), call(BigInt, get(person, "depositPaise", False))
        )
        return obj(
            {"personId": get(person, "personId", False)},
            {
                "amountPaise": (
                    call(Number, binary("/", product, call(BigInt, total)))
                    if truth(total)
                    else 0
                )
            },
            {
                "remainder": (
                    binary("%", product, call(BigInt, total)) if truth(total) else 0
                )
            },
        )
        return UNDEFINED

    rows = call(get(people, "map", False), _fn22)

    def _fn23(sum=UNDEFINED, row=UNDEFINED, *_extra):
        return binary("+", sum, get(row, "amountPaise", False))
        return UNDEFINED

    remaining = binary("-", amount, call(get(rows, "reduce", False), _fn23, 0))

    def _fn25(first=UNDEFINED, second=UNDEFINED, *_extra):
        return (
            call(
                get(get(first, "personId", False), "localeCompare", False),
                get(second, "personId", False),
            )
            if truth(
                binary(
                    "===",
                    get(first, "remainder", False),
                    get(second, "remainder", False),
                )
            )
            else (
                unary("-", 1)
                if truth(
                    binary(
                        ">",
                        get(first, "remainder", False),
                        get(second, "remainder", False),
                    )
                )
                else 1
            )
        )
        return UNDEFINED

    for _item24 in iterable(call(get(array([Spread(rows)]), "sort", False), _fn25)):
        row = _item24
        if truth(
            binary(
                ">",
                update_local(remaining, (remaining := binary("+", remaining, -1))),
                0,
            )
        ):
            update(row, "amountPaise", 1, False)

    def _fn26(row=UNDEFINED, *_extra):
        return array([get(row, "personId", False), get(row, "amountPaise", False)])
        return UNDEFINED

    return call(get(Object, "fromEntries", False), call(get(rows, "map", False), _fn26))
    return UNDEFINED


def createMoveOutService(_arg27=UNDEFINED, *_extra):
    _v28 = _arg27
    auth = get(_v28, "auth")
    store = get(_v28, "store")
    tenancy = get(_v28, "tenancy")
    _v29 = get(_v28, "now")
    if _v29 is UNDEFINED:
        _v29 = get(Date, "now", False)
    now = _v29
    _v30 = get(_v28, "code")

    def _fn31(*_extra):
        return call(String, call(randomInt, 100000, 1000000))
        return UNDEFINED

    if _v30 is UNDEFINED:
        _v30 = _fn31
    code = _v30

    @async_function
    async def context(transaction=UNDEFINED, input=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in to open this move-out.",
            "unauthenticated",
        )
        call(
            requireValue,
            call(safe, get(input, "agreementId", False)),
            "Choose a saved agreement.",
            "invalid-argument",
        )
        record = await resolve(
            call(
                get(transaction, "get", False),
                ("moveOuts/" + string(get(input, "agreementId", False)) + ""),
            )
        )
        current = await resolve(
            call(
                get(tenancy, "context", False),
                transaction,
                input,
                obj(
                    {
                        "rentThroughDate": (
                            call(indianDay, get(record, "handoverCompleteAtMs", False))
                            if truth(
                                call(
                                    get(Number, "isSafeInteger", False),
                                    chain_end(
                                        get(record, "handoverCompleteAtMs", True)
                                    ),
                                )
                            )
                            else None
                        )
                    }
                ),
            )
        )

        def _fn39(id=UNDEFINED, *_extra):
            def _fn40(person=UNDEFINED, *_extra):
                return binary("===", get(person, "id", False), id)
                return UNDEFINED

            return call(
                get(
                    get(get(current, "snapshot", False), "tenants", False),
                    "some",
                    False,
                ),
                _fn40,
            )
            return UNDEFINED

        call(
            requireValue,
            (
                call(get(get(record, "personIds", False), "every", False), _fn39)
                if truth(
                    _v41 := (
                        binary(
                            "===",
                            call(
                                get(JSON, "stringify", False),
                                get(record, "personIds", False),
                            ),
                            call(
                                get(JSON, "stringify", False),
                                get(
                                    get(get(current, "state", False), "notice", False),
                                    "personIds",
                                    False,
                                ),
                            ),
                        )
                        if truth(
                            _v38 := (
                                binary(
                                    ">",
                                    get(
                                        get(record, "personIds", False), "length", False
                                    ),
                                    0,
                                )
                                if truth(
                                    _v37 := (
                                        call(
                                            get(Array, "isArray", False),
                                            get(record, "personIds", False),
                                        )
                                        if truth(
                                            _v36 := (
                                                binary(
                                                    "===",
                                                    get(record, "createdAtMs", False),
                                                    get(
                                                        get(
                                                            get(
                                                                current, "state", False
                                                            ),
                                                            "notice",
                                                            False,
                                                        ),
                                                        "createdAtMs",
                                                        False,
                                                    ),
                                                )
                                                if truth(
                                                    _v35 := (
                                                        binary(
                                                            "===",
                                                            get(record, "date", False),
                                                            get(
                                                                get(
                                                                    get(
                                                                        current,
                                                                        "state",
                                                                        False,
                                                                    ),
                                                                    "notice",
                                                                    False,
                                                                ),
                                                                "date",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v34 := (
                                                                record
                                                                if truth(
                                                                    _v33 := (
                                                                        get(
                                                                            get(
                                                                                current,
                                                                                "state",
                                                                                False,
                                                                            ),
                                                                            "notice",
                                                                            False,
                                                                        )
                                                                        if truth(
                                                                            _v32
                                                                            := binary(
                                                                                "===",
                                                                                get(
                                                                                    get(
                                                                                        current,
                                                                                        "state",
                                                                                        False,
                                                                                    ),
                                                                                    "phase",
                                                                                    False,
                                                                                ),
                                                                                "active",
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
                                else _v37
                            )
                        )
                        else _v38
                    )
                )
                else _v41
            ),
            "Give notice from this active signed home before starting the move-out.",
        )
        call(
            requireValue,
            (
                _v42
                if truth(
                    _v42 := binary("===", get(record, "revision", False), UNDEFINED)
                )
                else binary(
                    "===",
                    get(record, "revision", False),
                    get(get(current, "agreement", False), "revision", False),
                )
            ),
            "This move-out belongs to an older signed agreement.",
        )
        people = array([])

        def _fn44(person=UNDEFINED, *_extra):
            return call(
                get(get(record, "personIds", False), "includes", False),
                get(person, "id", False),
            )
            return UNDEFINED

        for _item43 in iterable(
            call(
                get(
                    get(get(current, "snapshot", False), "tenants", False),
                    "filter",
                    False,
                ),
                _fn44,
            )
        ):
            person = _item43
            account = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "rentPaymentAccounts/"
                        + string(
                            call(
                                hash,
                                array(
                                    [
                                        "live",
                                        get(input, "agreementId", False),
                                        get(
                                            get(current, "agreement", False),
                                            "revision",
                                            False,
                                        ),
                                        get(person, "id", False),
                                    ]
                                ),
                            )
                        )
                        + ""
                    ),
                )
            )
            payment = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "payments/"
                                + string(get(account, "firstPaymentId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(call(safe, chain_end(get(account, "firstPaymentId", True))))
                else None
            )

            def _fn45(link=UNDEFINED, *_extra):
                return (
                    binary("===", get(link, "role", False), "tenant")
                    if truth(
                        _v46 := binary(
                            "===", get(link, "id", False), get(person, "id", False)
                        )
                    )
                    else _v46
                )
                return UNDEFINED

            linked = call(
                get(get(get(current, "copy", False), "people", False), "find", False),
                _fn45,
            )

            def _fn47(row=UNDEFINED, *_extra):
                return binary(
                    "===", get(row, "personId", False), get(person, "id", False)
                )
                return UNDEFINED

            verified = (
                binary(
                    "===",
                    (
                        0
                        if nullish(_v58 := get(payment, "refundedPaise", False))
                        else _v58
                    ),
                    0,
                )
                if truth(
                    _v59 := (
                        binary(
                            "===", chain_end(get(account, "depositPaid", True)), True
                        )
                        if truth(
                            _v57 := (
                                binary(
                                    "===",
                                    get(payment, "depositPaise", False),
                                    get(person, "depositSharePaise", False),
                                )
                                if truth(
                                    _v56 := (
                                        binary(
                                            "===",
                                            get(payment, "payerUid", False),
                                            get(linked, "uid", False),
                                        )
                                        if truth(
                                            _v55 := (
                                                binary(
                                                    "===",
                                                    get(payment, "revision", False),
                                                    get(
                                                        get(
                                                            current, "agreement", False
                                                        ),
                                                        "revision",
                                                        False,
                                                    ),
                                                )
                                                if truth(
                                                    _v54 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                payment,
                                                                "agreementId",
                                                                False,
                                                            ),
                                                            get(
                                                                input,
                                                                "agreementId",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v53 := (
                                                                binary(
                                                                    "===",
                                                                    get(
                                                                        payment,
                                                                        "currency",
                                                                        False,
                                                                    ),
                                                                    "INR",
                                                                )
                                                                if truth(
                                                                    _v52 := (
                                                                        binary(
                                                                            "===",
                                                                            get(
                                                                                payment,
                                                                                "providerVerified",
                                                                                False,
                                                                            ),
                                                                            True,
                                                                        )
                                                                        if truth(
                                                                            _v51 := (
                                                                                binary(
                                                                                    "===",
                                                                                    get(
                                                                                        payment,
                                                                                        "captured",
                                                                                        False,
                                                                                    ),
                                                                                    True,
                                                                                )
                                                                                if truth(
                                                                                    _v50
                                                                                    := (
                                                                                        binary(
                                                                                            "===",
                                                                                            get(
                                                                                                payment,
                                                                                                "status",
                                                                                                False,
                                                                                            ),
                                                                                            "paid",
                                                                                        )
                                                                                        if truth(
                                                                                            _v49
                                                                                            := (
                                                                                                binary(
                                                                                                    "===",
                                                                                                    chain_end(
                                                                                                        get(
                                                                                                            payment,
                                                                                                            "mode",
                                                                                                            True,
                                                                                                        )
                                                                                                    ),
                                                                                                    "live",
                                                                                                )
                                                                                                if truth(
                                                                                                    _v48
                                                                                                    := binary(
                                                                                                        "===",
                                                                                                        chain_end(
                                                                                                            get(
                                                                                                                call(
                                                                                                                    get(
                                                                                                                        get(
                                                                                                                            current,
                                                                                                                            "paymentRows",
                                                                                                                            False,
                                                                                                                        ),
                                                                                                                        "find",
                                                                                                                        False,
                                                                                                                    ),
                                                                                                                    _fn47,
                                                                                                                ),
                                                                                                                "paid",
                                                                                                                True,
                                                                                                            )
                                                                                                        ),
                                                                                                        True,
                                                                                                    )
                                                                                                )
                                                                                                else _v48
                                                                                            )
                                                                                        )
                                                                                        else _v49
                                                                                    )
                                                                                )
                                                                                else _v50
                                                                            )
                                                                        )
                                                                        else _v51
                                                                    )
                                                                )
                                                                else _v52
                                                            )
                                                        )
                                                        else _v53
                                                    )
                                                )
                                                else _v54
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
                else _v59
            )
            call(
                get(people, "push", False),
                obj(
                    {"personId": get(person, "id", False)},
                    {"uid": get(linked, "uid", False)},
                    {"name": get(person, "name", False)},
                    {
                        "depositPaise": (
                            get(person, "depositSharePaise", False)
                            if truth(verified)
                            else 0
                        )
                    },
                    {"depositVerified": call(Boolean, verified)},
                    {
                        "paymentId": (
                            None
                            if nullish(
                                _v60 := chain_end(get(account, "firstPaymentId", True))
                            )
                            else _v60
                        )
                    },
                ),
            )
        slots = obj() if nullish(_v61 := get(record, "photoSlots", False)) else _v61
        call(
            requireValue,
            (
                call(
                    get(call(get(Object, "values", False), slots), "every", False), safe
                )
                if truth(
                    _v62 := binary(
                        "<=",
                        get(call(get(Object, "keys", False), slots), "length", False),
                        250,
                    )
                )
                else _v62
            ),
            "The move-out evidence index needs reconciliation.",
        )

        @async_function
        async def _fn63(id=UNDEFINED, *_extra):
            return obj(
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "properties/"
                                + string(
                                    get(
                                        get(current, "agreement", False),
                                        "propertyId",
                                        False,
                                    )
                                )
                                + "/photoChecks/"
                                + string(id)
                                + ""
                            ),
                        )
                    )
                ),
                {"id": id},
            )
            return UNDEFINED

        photos = await resolve(
            call(
                get(Promise, "all", False),
                call(
                    get(
                        array(
                            [
                                Spread(
                                    construct(
                                        Set, call(get(Object, "values", False), slots)
                                    )
                                )
                            ]
                        ),
                        "map",
                        False,
                    ),
                    _fn63,
                ),
            )
        )

        def _fn64(photo=UNDEFINED, *_extra):
            return (
                unary(
                    "!",
                    call(
                        get(array(["flagged", "rejected"]), "includes", False),
                        get(photo, "status", False),
                    ),
                )
                if truth(
                    _v69 := (
                        get(photo, "file", False)
                        if truth(
                            _v68 := (
                                binary("===", get(photo, "actorRole", False), "broker")
                                if truth(
                                    _v67 := (
                                        binary(
                                            "===",
                                            get(photo, "createdBy", False),
                                            get(
                                                get(current, "agreement", False),
                                                "brokerUid",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v66 := (
                                                binary(
                                                    "===",
                                                    get(photo, "revision", False),
                                                    get(
                                                        get(
                                                            current, "agreement", False
                                                        ),
                                                        "revision",
                                                        False,
                                                    ),
                                                )
                                                if truth(
                                                    _v65 := binary(
                                                        "===",
                                                        get(
                                                            photo, "agreementId", False
                                                        ),
                                                        get(
                                                            input, "agreementId", False
                                                        ),
                                                    )
                                                )
                                                else _v65
                                            )
                                        )
                                        else _v66
                                    )
                                )
                                else _v67
                            )
                        )
                        else _v68
                    )
                )
                else _v69
            )
            return UNDEFINED

        received = call(get(photos, "filter", False), _fn64)

        def _fn70(room=UNDEFINED, *_extra):
            def _fn71(item=UNDEFINED, *_extra):
                def _fn72(photo=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===", get(photo, "itemId", False), get(item, "id", False)
                        )
                        if truth(
                            _v73 := binary(
                                "===", get(photo, "purpose", False), "move_out"
                            )
                        )
                        else _v73
                    )
                    return UNDEFINED

                return obj(
                    item,
                    {
                        "beforeId": (
                            get(item, "checkId", False)
                            if truth(
                                chain_end(
                                    call(
                                        get(
                                            get(
                                                get(current, "state", False),
                                                "baselinePhotoIds",
                                                False,
                                            ),
                                            "includes",
                                            True,
                                        ),
                                        get(item, "checkId", False),
                                    )
                                )
                            )
                            else None
                        )
                    },
                    {
                        "afterId": (
                            None
                            if nullish(
                                _v74 := chain_end(
                                    get(
                                        call(get(received, "find", False), _fn72),
                                        "id",
                                        True,
                                    )
                                )
                            )
                            else _v74
                        )
                    },
                    {
                        "comparison": (
                            None
                            if nullish(
                                _v75 := chain_end(
                                    get(
                                        get(record, "comparisons", False),
                                        get(item, "id", False),
                                        True,
                                    )
                                )
                            )
                            else _v75
                        )
                    },
                )
                return UNDEFINED

            return obj(
                room,
                {"items": call(get(get(room, "items", False), "map", False), _fn71)},
            )
            return UNDEFINED

        rooms = call(get(get(current, "rows", False), "map", False), _fn70)
        destination = (
            (
                await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "moveOuts/"
                            + string(get(input, "agreementId", False))
                            + "/destinations/"
                            + string(get(get(current, "person", False), "id", False))
                            + ""
                        ),
                    )
                )
            )
            if truth(binary("===", get(current, "role", False), "tenant"))
            else None
        )

        def _fn76(person=UNDEFINED, *_extra):
            return call(
                get(transaction, "get", False),
                (
                    "moveOutRefundRequests/"
                    + string(
                        call(
                            hash,
                            array(
                                [
                                    get(input, "agreementId", False),
                                    get(person, "personId", False),
                                ]
                            ),
                        )
                    )
                    + ""
                ),
            )
            return UNDEFINED

        refundRequests = await resolve(
            call(get(Promise, "all", False), call(get(people, "map", False), _fn76))
        )
        return obj(
            current,
            {"record": record},
            {"people": people},
            {"rooms": rooms},
            {"received": received},
            {"destination": destination},
            {"refundRequests": refundRequests},
            {"agreementId": get(input, "agreementId", False)},
        )
        return UNDEFINED

    def summary(current=UNDEFINED, *_extra):
        record = get(current, "record", False)
        lines = (
            array([])
            if nullish(
                _v77 := chain_end(get(get(record, "report", False), "lines", True))
            )
            else _v77
        )

        def _fn78(person=UNDEFINED, *_extra):
            return binary("===", get(person, "role", False), "owner")
            return UNDEFINED

        def _fn79(person=UNDEFINED, *_extra):
            return binary(
                "===",
                chain_end(
                    get(
                        get(
                            get(record, "ownerApprovals", False),
                            get(person, "id", False),
                            True,
                        ),
                        "reportVersion",
                        True,
                    )
                ),
                get(get(record, "report", False), "version", False),
            )
            return UNDEFINED

        ownersApproved = (
            call(
                get(
                    call(
                        get(
                            get(get(current, "copy", False), "people", False),
                            "filter",
                            False,
                        ),
                        _fn78,
                    ),
                    "every",
                    False,
                ),
                _fn79,
            )
            if truth(_v80 := call(Boolean, get(record, "report", False)))
            else _v80
        )

        def _fn82(proposal=UNDEFINED, *_extra):
            return binary("===", get(proposal, "status", False), "pending")
            return UNDEFINED

        pendingOwnerReview = call(
            get(
                call(
                    get(Object, "values", False),
                    (
                        obj()
                        if nullish(_v81 := get(record, "proposals", False))
                        else _v81
                    ),
                ),
                "some",
                False,
            ),
            _fn82,
        )

        def _fn83(person=UNDEFINED, *_extra):
            deductions = 0
            held = 0
            for _item84 in iterable(lines):
                line = _item84
                response = chain_end(
                    get(
                        get(
                            get(record, "responses", False),
                            get(person, "personId", False),
                            True,
                        ),
                        get(line, "id", False),
                        True,
                    )
                )
                resolved = chain_end(
                    get(get(record, "decisions", False), get(line, "id", False), True)
                )
                amount = (
                    get(
                        call(
                            splitMoveOutCost,
                            get(resolved, "amountPaise", False),
                            get(current, "people", False),
                        ),
                        get(person, "personId", False),
                        False,
                    )
                    if truth(resolved)
                    else get(
                        get(line, "shares", False),
                        get(person, "personId", False),
                        False,
                    )
                )
                if truth(
                    (
                        _v85
                        if truth(_v85 := resolved)
                        else binary(
                            "===", chain_end(get(response, "status", True)), "agreed"
                        )
                    )
                ):
                    (deductions := binary("+", deductions, amount))
                else:
                    (held := binary("+", held, amount))

            def _fn86(request=UNDEFINED, *_extra):
                return binary(
                    "===",
                    chain_end(get(request, "personId", True)),
                    get(person, "personId", False),
                )
                return UNDEFINED

            request = call(
                get(get(current, "refundRequests", False), "find", False), _fn86
            )
            return obj(
                {"personId": get(person, "personId", False)},
                {"name": get(person, "name", False)},
                {"depositPaise": get(person, "depositPaise", False)},
                {"depositVerified": get(person, "depositVerified", False)},
                {"deductionsPaise": deductions},
                {"heldPaise": held},
                {
                    "refundableNowPaise": (
                        call(
                            get(Math, "max", False),
                            0,
                            binary(
                                "-",
                                binary(
                                    "-", get(person, "depositPaise", False), deductions
                                ),
                                held,
                            ),
                        )
                        if truth(
                            (
                                unary("!", pendingOwnerReview)
                                if truth(_v87 := ownersApproved)
                                else _v87
                            )
                        )
                        else 0
                    )
                },
                {
                    "refundStatus": (
                        "not_requested"
                        if nullish(_v88 := chain_end(get(request, "status", True)))
                        else _v88
                    )
                },
                {
                    "requestedPaise": (
                        0
                        if nullish(_v89 := chain_end(get(request, "amountPaise", True)))
                        else _v89
                    )
                },
            )
            return UNDEFINED

        shares = call(get(get(current, "people", False), "map", False), _fn83)

        def _fn91(_arg92=UNDEFINED, *_extra):
            _v93 = _arg92
            uid = get(_v93, "uid")
            paymentId = get(_v93, "paymentId")
            person = object_without(_v93, ["uid", "paymentId"])
            return person
            return UNDEFINED

        def _fn94(row=UNDEFINED, *_extra):
            return call(
                get(get(record, "personIds", False), "includes", False),
                get(row, "personId", False),
            )
            return UNDEFINED

        def _fn95(_arg96=UNDEFINED, *_extra):
            _v97 = _arg96
            followUpPath = get(_v97, "followUpPath")
            row = object_without(_v97, ["followUpPath"])
            return row
            return UNDEFINED

        def _fn107(person=UNDEFINED, *_extra):
            return binary(
                "===",
                get(person, "personId", False),
                get(get(current, "person", False), "id", False),
            )
            return UNDEFINED

        def _fn108(room=UNDEFINED, *_extra):
            def _fn109(item=UNDEFINED, *_extra):
                return (
                    _v113
                    if truth(
                        _v113 := (
                            unary("!", get(item, "beforeId", False))
                            if truth(_v110 := get(item, "absentReason", False))
                            else _v110
                        )
                    )
                    else (
                        binary(
                            "===",
                            get(get(item, "comparison", False), "beforeId", False),
                            get(item, "beforeId", False),
                        )
                        if truth(
                            _v112 := (
                                binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(item, "comparison", False),
                                            "afterId",
                                            True,
                                        )
                                    ),
                                    get(item, "afterId", False),
                                )
                                if truth(_v111 := get(item, "afterId", False))
                                else _v111
                            )
                        )
                        else _v112
                    )
                )
                return UNDEFINED

            return call(get(get(room, "items", False), "every", False), _fn109)
            return UNDEFINED

        return obj(
            {"agreementId": get(current, "agreementId", False)},
            {"propertyId": get(get(current, "agreement", False), "propertyId", False)},
            {"address": get(get(current, "snapshot", False), "propertyAddress", False)},
            {"role": get(current, "role", False)},
            {
                "myPersonId": (
                    None
                    if nullish(
                        _v90 := chain_end(
                            get(get(current, "person", False), "id", True)
                        )
                    )
                    else _v90
                )
            },
            {"version": get(record, "version", False)},
            {"revision": get(get(current, "agreement", False), "revision", False)},
            {"people": call(get(get(current, "people", False), "map", False), _fn91)},
            {
                "rent": call(
                    get(
                        call(
                            get(get(current, "rentRows", False), "filter", False), _fn94
                        ),
                        "map",
                        False,
                    ),
                    _fn95,
                )
            },
            {
                "charges": call(
                    get(Object, "values", False),
                    (obj() if nullish(_v98 := get(record, "charges", False)) else _v98),
                )
            },
            {"status": get(record, "status", False)},
            {"today": call(indianDay, call(now))},
            {"notice": get(get(current, "state", False), "notice", False)},
            {
                "booking": (
                    None if nullish(_v99 := get(record, "booking", False)) else _v99
                )
            },
            {"canEdit": get(current, "broker", False)},
            {"rooms": get(current, "rooms", False)},
            {"givenKeys": get(get(current, "state", False), "keys", False)},
            {
                "returnedKeys": (
                    None
                    if nullish(_v100 := get(record, "returnedKeys", False))
                    else _v100
                )
            },
            {
                "keyChallenge": (
                    obj(
                        {"id": get(get(record, "keyChallenge", False), "id", False)},
                        {
                            "name": get(
                                get(record, "keyChallenge", False), "name", False
                            )
                        },
                        {
                            "personId": get(
                                get(record, "keyChallenge", False), "personId", False
                            )
                        },
                        {
                            "expiresAtMs": get(
                                get(record, "keyChallenge", False), "expiresAtMs", False
                            )
                        },
                    )
                    if truth(get(record, "keyChallenge", False))
                    else None
                )
            },
            {"keysConfirmed": call(Boolean, get(record, "keysConfirmedAtMs", False))},
            {
                "meters": (
                    None if nullish(_v101 := get(record, "meters", False)) else _v101
                )
            },
            {"beforeMeters": get(get(current, "state", False), "meters", False)},
            {
                "report": (
                    None if nullish(_v102 := get(record, "report", False)) else _v102
                )
            },
            {
                "responses": (
                    obj()
                    if nullish(_v103 := get(record, "responses", False))
                    else _v103
                )
            },
            {
                "decisions": (
                    obj()
                    if nullish(_v104 := get(record, "decisions", False))
                    else _v104
                )
            },
            {"ownersApproved": ownersApproved},
            {
                "proposals": call(
                    get(Object, "values", False),
                    (
                        obj()
                        if nullish(_v105 := get(record, "proposals", False))
                        else _v105
                    ),
                )
            },
            {"pendingOwnerReview": pendingOwnerReview},
            {
                "ownerApprovals": (
                    obj()
                    if nullish(_v106 := get(record, "ownerApprovals", False))
                    else _v106
                )
            },
            {
                "shares": (
                    call(get(shares, "filter", False), _fn107)
                    if truth(binary("===", get(current, "role", False), "tenant"))
                    else shares
                )
            },
            {
                "destination": (
                    obj(
                        {
                            "method": get(
                                get(current, "destination", False), "method", False
                            )
                        },
                        {
                            "maskedAccount": get(
                                get(current, "destination", False),
                                "maskedAccount",
                                False,
                            )
                        },
                        {
                            "name": get(
                                get(current, "destination", False), "name", False
                            )
                        },
                        {
                            "ifsc": get(
                                get(current, "destination", False), "ifsc", False
                            )
                        },
                        {
                            "verificationStatus": get(
                                get(current, "destination", False),
                                "verificationStatus",
                                False,
                            )
                        },
                    )
                    if truth(get(current, "destination", False))
                    else None
                )
            },
            {
                "inspectionComplete": call(
                    get(get(current, "rooms", False), "every", False), _fn108
                )
            },
            {
                "handoverComplete": call(
                    Boolean, get(record, "handoverCompleteAtMs", False)
                )
            },
            {
                "ownerDecisionDueAtMs": (
                    None
                    if nullish(_v114 := get(record, "ownerDecisionDueAtMs", False))
                    else _v114
                )
            },
            {
                "refundTargetAtMs": (
                    binary(
                        "+",
                        get(record, "keysConfirmedAtMs", False),
                        binary("*", 7, 86400000),
                    )
                    if truth(get(record, "keysConfirmedAtMs", False))
                    else None
                )
            },
            {"deliveryStatus": "in_app_only"},
            {"financialReconciliationRequired": True},
        )
        return UNDEFINED

    @async_function
    async def photo(
        current=UNDEFINED,
        transaction=UNDEFINED,
        id=UNDEFINED,
        purpose=UNDEFINED,
        itemId=UNDEFINED,
        actorUid=UNDEFINED,
        *_extra,
    ):
        if actorUid is UNDEFINED:
            actorUid = get(get(current, "agreement", False), "brokerUid", False)
        call(
            requireValue,
            call(safe, id),
            "Add a reviewed private photo.",
            "invalid-argument",
        )
        result = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "properties/"
                    + string(get(get(current, "agreement", False), "propertyId", False))
                    + "/photoChecks/"
                    + string(id)
                    + ""
                ),
            )
        )
        call(
            requireValue,
            (
                unary(
                    "!",
                    call(
                        get(array(["flagged", "rejected"]), "includes", False),
                        get(result, "status", False),
                    ),
                )
                if truth(
                    _v120 := (
                        binary("===", get(result, "itemId", False), itemId)
                        if truth(
                            _v119 := (
                                binary("===", get(result, "purpose", False), purpose)
                                if truth(
                                    _v118 := (
                                        binary(
                                            "===",
                                            get(result, "createdBy", False),
                                            actorUid,
                                        )
                                        if truth(
                                            _v117 := (
                                                binary(
                                                    "===",
                                                    get(result, "revision", False),
                                                    get(
                                                        get(
                                                            current, "agreement", False
                                                        ),
                                                        "revision",
                                                        False,
                                                    ),
                                                )
                                                if truth(
                                                    _v116 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                result,
                                                                "agreementId",
                                                                False,
                                                            ),
                                                            get(
                                                                current,
                                                                "agreementId",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v115 := chain_end(
                                                                get(
                                                                    result, "file", True
                                                                )
                                                            )
                                                        )
                                                        else _v115
                                                    )
                                                )
                                                else _v116
                                            )
                                        )
                                        else _v117
                                    )
                                )
                                else _v118
                            )
                        )
                        else _v119
                    )
                )
                else _v120
            ),
            "This photo is not evidence for this home, item and signed revision.",
            "invalid-argument",
        )
        return result
        return UNDEFINED

    @async_function
    async def _fn121(input=UNDEFINED, *_extra):
        @async_function
        async def _fn122(transaction=UNDEFINED, *_extra):
            return call(summary, (await resolve(call(context, transaction, input))))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn122)
        return UNDEFINED

    @async_function
    async def _fn123(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(
                        array(
                            [
                                "book",
                                "compare",
                                "charge",
                                "meters",
                                "keys",
                                "confirm_keys",
                                "publish",
                                "respond",
                                "owner_approve",
                                "propose",
                                "review_proposal",
                                "decide",
                                "destination",
                                "refund_request",
                                "complete",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
                if truth(
                    _v127 := (
                        binary(">=", get(input, "version", False), 1)
                        if truth(
                            _v126 := (
                                call(
                                    get(Number, "isSafeInteger", False),
                                    get(input, "version", False),
                                )
                                if truth(
                                    _v125 := call(
                                        get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                                        (
                                            ""
                                            if nullish(
                                                _v124 := get(
                                                    input, "operationId", False
                                                )
                                            )
                                            else _v124
                                        ),
                                    )
                                )
                                else _v125
                            )
                        )
                        else _v126
                    )
                )
                else _v127
            ),
            "Choose a move-out action and saved version.",
            "invalid-argument",
        )

        @async_function
        async def _fn128(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, input))
            record = get(current, "record", False)
            operationPath = (
                "moveOutOperations/"
                + string(
                    call(
                        hash,
                        array(
                            [
                                get(auth, "uid", False),
                                get(input, "agreementId", False),
                                get(input, "operationId", False),
                            ]
                        ),
                    )
                )
                + ""
            )
            previous = await resolve(
                call(get(transaction, "get", False), operationPath)
            )
            fingerprint = call(
                hash,
                array(
                    [
                        get(input, "role", False),
                        get(input, "version", False),
                        get(input, "action", False),
                        get(input, "payload", False),
                    ]
                ),
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "fingerprint", False), fingerprint),
                    "Retry the same move-out action.",
                    "aborted",
                )
                return (
                    obj(
                        {"saved": False},
                        {"codeAccepted": False},
                        {"message": "That key-return code is not correct."},
                    )
                    if truth(binary("===", get(previous, "codeAccepted", False), False))
                    else obj(
                        {"saved": True}, {"version": get(record, "version", False)}
                    )
                )
            call(
                requireValue,
                binary(
                    "===", get(record, "version", False), get(input, "version", False)
                ),
                "This move-out changed on another device. Reload before saving.",
                "aborted",
            )
            payload = obj() if nullish(_v129 := get(input, "payload", False)) else _v129
            state = call(summary, current)
            patch = obj()
            writes = array([])
            if truth(
                call(
                    get(
                        array(
                            [
                                "compare",
                                "charge",
                                "meters",
                                "keys",
                                "confirm_keys",
                                "publish",
                                "complete",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
            ):
                call(
                    requireValue,
                    get(current, "broker", False),
                    "Only the approved linked property agent can record the physical handover.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    binary(
                        ">=", call(indianDay, call(now)), get(record, "date", False)
                    ),
                    "Physical handover is recorded on or after the notice move-out day.",
                )
            if truth(
                call(
                    get(
                        array(["compare", "charge", "meters", "keys"]),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
            ):
                call(
                    requireValue,
                    (
                        unary("!", get(record, "handoverCompleteAtMs", False))
                        if truth(_v130 := unary("!", get(record, "report", False)))
                        else _v130
                    ),
                    "The published evidence is frozen. Ask the team to correct it through review.",
                )
            if truth(binary("===", get(input, "action", False), "book")):
                call(
                    requireValue,
                    (
                        call(
                            get(
                                array(["09:00–12:00", "12:00–15:00", "15:00–18:00"]),
                                "includes",
                                False,
                            ),
                            get(payload, "slot", False),
                        )
                        if truth(
                            _v134 := (
                                binary(
                                    ">=",
                                    get(payload, "date", False),
                                    call(indianDay, call(now)),
                                )
                                if truth(
                                    _v133 := (
                                        binary(
                                            ">=",
                                            get(payload, "date", False),
                                            get(record, "date", False),
                                        )
                                        if truth(
                                            _v132 := (
                                                call(
                                                    validDate,
                                                    get(payload, "date", False),
                                                )
                                                if truth(
                                                    _v131 := unary(
                                                        "!",
                                                        get(
                                                            record,
                                                            "keysConfirmedAtMs",
                                                            False,
                                                        ),
                                                    )
                                                )
                                                else _v131
                                            )
                                        )
                                        else _v132
                                    )
                                )
                                else _v133
                            )
                        )
                        else _v134
                    ),
                    "Choose a check on or after the move-out date.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    (
                        _v135
                        if truth(
                            _v135 := binary(
                                "!==", get(current, "role", False), "tenant"
                            )
                        )
                        else call(
                            get(get(record, "personIds", False), "includes", False),
                            get(get(current, "person", False), "id", False),
                        )
                    ),
                    "Only a departing tenant can book this check.",
                    "permission-denied",
                )
                (
                    patch := obj(
                        {
                            "booking": obj(
                                {"date": get(payload, "date", False)},
                                {"slot": get(payload, "slot", False)},
                                {"requestedBy": get(auth, "uid", False)},
                                {"status": "requested"},
                                {"createdAtMs": call(now)},
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "compare")):

                def _fn136(room=UNDEFINED, *_extra):
                    return get(room, "items", False)
                    return UNDEFINED

                def _fn137(item=UNDEFINED, *_extra):
                    return binary(
                        "===", get(item, "id", False), get(payload, "itemId", False)
                    )
                    return UNDEFINED

                item = call(
                    get(
                        call(
                            get(get(current, "rooms", False), "flatMap", False), _fn136
                        ),
                        "find",
                        False,
                    ),
                    _fn137,
                )
                call(
                    requireValue,
                    (
                        (
                            binary("===", get(payload, "costPaise", False), 0)
                            if truth(
                                binary("===", get(payload, "condition", False), "same")
                            )
                            else call(note, get(payload, "note", False))
                        )
                        if truth(
                            _v142 := (
                                binary(
                                    "<=",
                                    get(get(payload, "note", False), "length", False),
                                    1000,
                                )
                                if truth(
                                    _v141 := (
                                        binary(
                                            "===",
                                            unary(
                                                "typeof", get(payload, "note", False)
                                            ),
                                            "string",
                                        )
                                        if truth(
                                            _v140 := (
                                                call(
                                                    money,
                                                    get(payload, "costPaise", False),
                                                )
                                                if truth(
                                                    _v139 := (
                                                        call(
                                                            get(
                                                                array(
                                                                    [
                                                                        "same",
                                                                        "repair",
                                                                        "damaged",
                                                                        "missing",
                                                                    ]
                                                                ),
                                                                "includes",
                                                                False,
                                                            ),
                                                            get(
                                                                payload,
                                                                "condition",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v138 := chain_end(
                                                                get(
                                                                    item,
                                                                    "beforeId",
                                                                    True,
                                                                )
                                                            )
                                                        )
                                                        else _v138
                                                    )
                                                )
                                                else _v139
                                            )
                                        )
                                        else _v140
                                    )
                                )
                                else _v141
                            )
                        )
                        else _v142
                    ),
                    "Choose a condition and explain any proposed repair cost.",
                    "invalid-argument",
                )
                (
                    await resolve(
                        call(
                            photo,
                            current,
                            transaction,
                            get(payload, "checkId", False),
                            "move_out",
                            get(item, "id", False),
                        )
                    )
                )
                (
                    patch := obj(
                        {
                            "comparisons": obj(
                                (
                                    obj()
                                    if nullish(
                                        _v143 := get(record, "comparisons", False)
                                    )
                                    else _v143
                                ),
                                {
                                    get(item, "id", False): obj(
                                        {"condition": get(payload, "condition", False)},
                                        {"costPaise": get(payload, "costPaise", False)},
                                        {
                                            "note": call(
                                                get(
                                                    get(payload, "note", False),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        },
                                        {"beforeId": get(item, "beforeId", False)},
                                        {"afterId": get(payload, "checkId", False)},
                                        {"recordedBy": get(auth, "uid", False)},
                                        {"recordedAtMs": call(now)},
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "meters")):
                meters = obj(
                    {
                        "noGas": binary(
                            "===",
                            get(
                                get(get(current, "state", False), "meters", False),
                                "noGas",
                                False,
                            ),
                            True,
                        )
                    }
                )
                for _item144 in iterable(
                    array(
                        [
                            "electricity",
                            "water",
                            Spread(
                                (
                                    array([])
                                    if truth(get(meters, "noGas", False))
                                    else array(["gas"])
                                )
                            ),
                        ]
                    )
                ):
                    kind = _item144
                    meter = get(payload, kind, False)
                    call(
                        requireValue,
                        (
                            binary(
                                ">=",
                                call(Number, get(meter, "reading", False)),
                                call(
                                    Number,
                                    get(
                                        get(
                                            get(
                                                get(current, "state", False),
                                                "meters",
                                                False,
                                            ),
                                            kind,
                                            False,
                                        ),
                                        "reading",
                                        False,
                                    ),
                                ),
                            )
                            if truth(
                                _v146 := (
                                    call(
                                        get(
                                            Regex("^\\d{1,12}(?:\\.\\d{1,3})?$", ""),
                                            "test",
                                            False,
                                        ),
                                        get(meter, "reading", False),
                                    )
                                    if truth(
                                        _v145 := binary(
                                            "===",
                                            unary(
                                                "typeof",
                                                chain_end(get(meter, "reading", True)),
                                            ),
                                            "string",
                                        )
                                    )
                                    else _v145
                                )
                            )
                            else _v146
                        ),
                        (
                            "Check the final "
                            + string(kind)
                            + " reading against the move-in reading."
                        ),
                        "invalid-argument",
                    )
                    (
                        await resolve(
                            call(
                                photo,
                                current,
                                transaction,
                                get(meter, "checkId", False),
                                "move_out_meter",
                                kind,
                            )
                        )
                    )
                    assign(
                        meters,
                        kind,
                        obj(
                            {"reading": get(meter, "reading", False)},
                            {"checkId": get(meter, "checkId", False)},
                        ),
                        "=",
                    )
                (patch := obj({"meters": meters}))
            if truth(binary("===", get(input, "action", False), "charge")):
                call(
                    requireValue,
                    (
                        binary(
                            "<=", get(get(payload, "title", False), "length", False), 80
                        )
                        if truth(
                            _v152 := (
                                binary(
                                    ">=",
                                    get(
                                        call(
                                            get(
                                                get(payload, "title", False),
                                                "trim",
                                                False,
                                            )
                                        ),
                                        "length",
                                        False,
                                    ),
                                    3,
                                )
                                if truth(
                                    _v151 := (
                                        binary(
                                            "===",
                                            unary(
                                                "typeof", get(payload, "title", False)
                                            ),
                                            "string",
                                        )
                                        if truth(
                                            _v150 := (
                                                call(note, get(payload, "note", False))
                                                if truth(
                                                    _v149 := (
                                                        binary(
                                                            ">",
                                                            get(
                                                                payload,
                                                                "amountPaise",
                                                                False,
                                                            ),
                                                            0,
                                                        )
                                                        if truth(
                                                            _v148 := (
                                                                call(
                                                                    money,
                                                                    get(
                                                                        payload,
                                                                        "amountPaise",
                                                                        False,
                                                                    ),
                                                                )
                                                                if truth(
                                                                    _v147 := call(
                                                                        get(
                                                                            array(
                                                                                [
                                                                                    "key",
                                                                                    "utility",
                                                                                ]
                                                                            ),
                                                                            "includes",
                                                                            False,
                                                                        ),
                                                                        get(
                                                                            payload,
                                                                            "kind",
                                                                            False,
                                                                        ),
                                                                    )
                                                                )
                                                                else _v147
                                                            )
                                                        )
                                                        else _v148
                                                    )
                                                )
                                                else _v149
                                            )
                                        )
                                        else _v150
                                    )
                                )
                                else _v151
                            )
                        )
                        else _v152
                    ),
                    "Name and explain the proposed key or utility charge.",
                    "invalid-argument",
                )
                if truth(binary("===", get(payload, "kind", False), "key")):

                    def _fn153(kind=UNDEFINED, *_extra):
                        return binary(
                            "<",
                            (
                                0
                                if nullish(
                                    _v154 := get(
                                        get(record, "returnedKeys", False), kind, False
                                    )
                                )
                                else _v154
                            ),
                            (
                                0
                                if nullish(
                                    _v155 := get(
                                        get(
                                            get(current, "state", False), "keys", False
                                        ),
                                        kind,
                                        False,
                                    )
                                )
                                else _v155
                            ),
                        )
                        return UNDEFINED

                    call(
                        requireValue,
                        (
                            call(get(keyKinds, "some", False), _fn153)
                            if truth(_v156 := get(record, "keysConfirmedAtMs", False))
                            else _v156
                        ),
                        "No missing key is recorded.",
                    )
                if truth(binary("===", get(payload, "kind", False), "utility")):
                    (
                        await resolve(
                            call(
                                photo,
                                current,
                                transaction,
                                get(payload, "checkId", False),
                                "move_out_meter",
                                get(payload, "meter", False),
                            )
                        )
                    )

                def _fn158(charge=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(charge, "meter", False),
                            (
                                None
                                if nullish(_v159 := get(payload, "meter", False))
                                else _v159
                            ),
                        )
                        if truth(
                            _v160 := binary(
                                "===",
                                get(charge, "kind", False),
                                get(payload, "kind", False),
                            )
                        )
                        else _v160
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    unary(
                        "!",
                        call(
                            get(
                                call(
                                    get(Object, "values", False),
                                    (
                                        obj()
                                        if nullish(
                                            _v157 := get(record, "charges", False)
                                        )
                                        else _v157
                                    ),
                                ),
                                "some",
                                False,
                            ),
                            _fn158,
                        ),
                    ),
                    "This key or utility charge is already recorded. Do not add the same bill twice.",
                )
                id = call(
                    get(
                        call(
                            hash,
                            array(
                                ["move-out-charge", get(input, "operationId", False)]
                            ),
                        ),
                        "slice",
                        False,
                    ),
                    0,
                    32,
                )
                (
                    patch := obj(
                        {
                            "charges": obj(
                                (
                                    obj()
                                    if nullish(_v161 := get(record, "charges", False))
                                    else _v161
                                ),
                                {
                                    id: obj(
                                        {"id": id},
                                        {"kind": get(payload, "kind", False)},
                                        {
                                            "title": call(
                                                get(
                                                    get(payload, "title", False),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        },
                                        {
                                            "room": (
                                                "Keys"
                                                if truth(
                                                    binary(
                                                        "===",
                                                        get(payload, "kind", False),
                                                        "key",
                                                    )
                                                )
                                                else "Utilities"
                                            )
                                        },
                                        {
                                            "meter": (
                                                None
                                                if nullish(
                                                    _v162 := get(
                                                        payload, "meter", False
                                                    )
                                                )
                                                else _v162
                                            )
                                        },
                                        {
                                            "amountPaise": get(
                                                payload, "amountPaise", False
                                            )
                                        },
                                        {
                                            "note": call(
                                                get(
                                                    get(payload, "note", False),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        },
                                        {
                                            "afterId": (
                                                None
                                                if nullish(
                                                    _v163 := get(
                                                        payload, "checkId", False
                                                    )
                                                )
                                                else _v163
                                            )
                                        },
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "keys")):
                call(
                    requireValue,
                    (
                        _v164
                        if truth(
                            _v164 := unary("!", get(record, "keyChallenge", False))
                        )
                        else binary(
                            ">=",
                            binary(
                                "-",
                                call(now),
                                get(
                                    get(record, "keyChallenge", False),
                                    "createdAtMs",
                                    False,
                                ),
                            ),
                            30000,
                        )
                    ),
                    "Wait 30 seconds before preparing another key return.",
                    "resource-exhausted",
                )
                limit = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "moveOutKeyLimits/"
                            + string(
                                call(
                                    hash,
                                    array(
                                        [
                                            get(input, "agreementId", False),
                                            get(record, "createdAtMs", False),
                                        ]
                                    ),
                                )
                            )
                            + ""
                        ),
                    )
                )
                call(
                    requireValue,
                    binary(
                        "<=",
                        (
                            0
                            if nullish(
                                _v165 := chain_end(get(limit, "lockedUntilMs", True))
                            )
                            else _v165
                        ),
                        call(now),
                    ),
                    "Key return is locked for 15 minutes after five incorrect codes.",
                )

                def _fn167(kind=UNDEFINED, *_extra):
                    return (
                        binary(
                            "<=",
                            get(get(payload, "counts", False), kind, False),
                            (
                                0
                                if nullish(
                                    _v169 := get(
                                        get(
                                            get(current, "state", False), "keys", False
                                        ),
                                        kind,
                                        False,
                                    )
                                )
                                else _v169
                            ),
                        )
                        if truth(
                            _v170 := (
                                binary(
                                    ">=",
                                    get(get(payload, "counts", False), kind, False),
                                    0,
                                )
                                if truth(
                                    _v168 := call(
                                        get(Number, "isSafeInteger", False),
                                        get(get(payload, "counts", False), kind, False),
                                    )
                                )
                                else _v168
                            )
                        )
                        else _v170
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        call(get(keyKinds, "every", False), _fn167)
                        if truth(
                            _v171 := (
                                binary(
                                    "===",
                                    get(
                                        call(
                                            get(Object, "keys", False),
                                            get(payload, "counts", False),
                                        ),
                                        "length",
                                        False,
                                    ),
                                    get(keyKinds, "length", False),
                                )
                                if truth(_v166 := get(payload, "counts", False))
                                else _v166
                            )
                        )
                        else _v171
                    ),
                    "Count the actual returned keys; they cannot exceed the recorded handover.",
                    "invalid-argument",
                )

                def _fn172(person=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(person, "personId", False),
                        get(payload, "personId", False),
                    )
                    return UNDEFINED

                person = call(get(get(current, "people", False), "find", False), _fn172)
                call(
                    requireValue,
                    person,
                    "Choose a departing tenant to confirm returned keys.",
                    "invalid-argument",
                )
                id = call(
                    hash,
                    array(
                        [
                            get(input, "agreementId", False),
                            get(record, "createdAtMs", False),
                            get(input, "operationId", False),
                        ]
                    ),
                )
                (
                    patch := obj(
                        {"returnedKeys": get(payload, "counts", False)},
                        {
                            "keyChallenge": obj(
                                {"id": id},
                                {"personId": get(person, "personId", False)},
                                {"uid": get(person, "uid", False)},
                                {"name": get(person, "name", False)},
                                {"createdAtMs": call(now)},
                                {
                                    "expiresAtMs": binary(
                                        "+", call(now), binary("*", 15, 60000)
                                    )
                                },
                            )
                        },
                    )
                )
                call(
                    get(writes, "push", False),
                    array(
                        [
                            ("moveOutKeyChallenges/" + string(id) + ""),
                            obj(
                                {"agreementId": get(input, "agreementId", False)},
                                {
                                    "revision": get(
                                        get(current, "agreement", False),
                                        "revision",
                                        False,
                                    )
                                },
                                {"uid": get(person, "uid", False)},
                                {"personId": get(person, "personId", False)},
                                {"status": "waiting_tenant"},
                                {"attempts": 0},
                                {
                                    "expiresAtMs": get(
                                        get(patch, "keyChallenge", False),
                                        "expiresAtMs",
                                        False,
                                    )
                                },
                            ),
                        ]
                    ),
                )
            if truth(binary("===", get(input, "action", False), "confirm_keys")):
                challenge = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "moveOutKeyChallenges/"
                            + string(
                                (
                                    "missing"
                                    if nullish(
                                        _v173 := chain_end(
                                            get(
                                                get(record, "keyChallenge", False),
                                                "id",
                                                True,
                                            )
                                        )
                                    )
                                    else _v173
                                )
                            )
                            + ""
                        ),
                    )
                )
                limitPath = (
                    "moveOutKeyLimits/"
                    + string(
                        call(
                            hash,
                            array(
                                [
                                    get(input, "agreementId", False),
                                    get(record, "createdAtMs", False),
                                ]
                            ),
                        )
                    )
                    + ""
                )
                limit = await resolve(call(get(transaction, "get", False), limitPath))
                call(
                    requireValue,
                    binary(
                        "<=",
                        (
                            0
                            if nullish(
                                _v174 := chain_end(get(limit, "lockedUntilMs", True))
                            )
                            else _v174
                        ),
                        call(now),
                    ),
                    "Key return is locked for 15 minutes after five incorrect codes.",
                )
                call(
                    requireValue,
                    (
                        call(
                            get(Regex("^\\d{6}$", ""), "test", False),
                            (
                                ""
                                if nullish(_v177 := get(payload, "code", False))
                                else _v177
                            ),
                        )
                        if truth(
                            _v178 := (
                                binary(
                                    "===",
                                    get(payload, "challengeId", False),
                                    chain_end(
                                        get(
                                            get(record, "keyChallenge", False),
                                            "id",
                                            True,
                                        )
                                    ),
                                )
                                if truth(
                                    _v176 := (
                                        binary(
                                            ">",
                                            get(challenge, "expiresAtMs", False),
                                            call(now),
                                        )
                                        if truth(
                                            _v175 := binary(
                                                "===",
                                                chain_end(
                                                    get(challenge, "status", True)
                                                ),
                                                "issued",
                                            )
                                        )
                                        else _v175
                                    )
                                )
                                else _v176
                            )
                        )
                        else _v178
                    ),
                    "Ask the chosen tenant for the current key-return code.",
                    "invalid-argument",
                )
                expected = call(
                    get(Buffer, "from", False), get(challenge, "codeHash", False), "hex"
                )
                actual = call(
                    get(Buffer, "from", False),
                    call(
                        hash,
                        array(
                            [
                                get(get(record, "keyChallenge", False), "id", False),
                                get(payload, "code", False),
                            ]
                        ),
                    ),
                    "hex",
                )
                if truth(
                    (
                        _v179
                        if truth(
                            _v179 := binary(
                                "!==",
                                get(expected, "length", False),
                                get(actual, "length", False),
                            )
                        )
                        else unary("!", call(timingSafeEqual, expected, actual))
                    )
                ):
                    attempts = binary(
                        "+",
                        (
                            0
                            if nullish(_v180 := chain_end(get(limit, "attempts", True)))
                            else _v180
                        ),
                        1,
                    )
                    call(
                        get(transaction, "set", False),
                        limitPath,
                        obj(
                            {"attempts": attempts},
                            {
                                "lockedUntilMs": (
                                    binary("+", call(now), binary("*", 15, 60000))
                                    if truth(binary(">=", attempts, 5))
                                    else 0
                                )
                            },
                        ),
                    )
                    call(
                        get(transaction, "set", False),
                        operationPath,
                        obj(
                            {"fingerprint": fingerprint},
                            {"actorUid": get(auth, "uid", False)},
                            {"codeAccepted": False},
                            {"createdAtMs": call(now)},
                        ),
                    )
                    return obj(
                        {"saved": False},
                        {"codeAccepted": False},
                        {"message": "That key-return code is not correct."},
                    )
                (
                    patch := obj(
                        {"keysConfirmedAtMs": call(now)},
                        {"keyChallenge": None},
                        {"keyConfirmedBy": get(challenge, "uid", False)},
                        {
                            "ownerDecisionDueAtMs": binary(
                                "+",
                                call(dateTime, call(indianDay, call(now))),
                                binary(
                                    "*", binary("-", binary("*", 24, 60), 330), 60000
                                ),
                            )
                        },
                    )
                )
                call(
                    get(writes, "push", False),
                    array(
                        [
                            (
                                "moveOutKeyChallenges/"
                                + string(
                                    get(get(record, "keyChallenge", False), "id", False)
                                )
                                + ""
                            ),
                            obj(challenge, {"status": "used"}, {"usedAtMs": call(now)}),
                        ]
                    ),
                )
            if truth(binary("===", get(input, "action", False), "publish")):

                def _fn184(person=UNDEFINED, *_extra):
                    return get(person, "depositVerified", False)
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        call(get(get(current, "people", False), "every", False), _fn184)
                        if truth(
                            _v185 := (
                                get(record, "keysConfirmedAtMs", False)
                                if truth(
                                    _v183 := (
                                        get(record, "meters", False)
                                        if truth(
                                            _v182 := (
                                                get(state, "inspectionComplete", False)
                                                if truth(
                                                    _v181 := unary(
                                                        "!",
                                                        get(record, "report", False),
                                                    )
                                                )
                                                else _v181
                                            )
                                        )
                                        else _v182
                                    )
                                )
                                else _v183
                            )
                        )
                        else _v185
                    ),
                    "Finish every comparison, meters, confirmed key return and captured-deposit reconciliation before publishing.",
                )

                def _fn186(room=UNDEFINED, *_extra):
                    def _fn187(item=UNDEFINED, *_extra):
                        return binary(
                            ">",
                            (
                                0
                                if nullish(
                                    _v188 := chain_end(
                                        get(
                                            get(item, "comparison", False),
                                            "costPaise",
                                            True,
                                        )
                                    )
                                )
                                else _v188
                            ),
                            0,
                        )
                        return UNDEFINED

                    def _fn189(item=UNDEFINED, *_extra):
                        return obj(
                            {"id": get(item, "id", False)},
                            {"title": get(item, "title", False)},
                            {"room": get(room, "room", False)},
                            {
                                "amountPaise": get(
                                    get(item, "comparison", False), "costPaise", False
                                )
                            },
                            {
                                "note": get(
                                    get(item, "comparison", False), "note", False
                                )
                            },
                            {"beforeId": get(item, "beforeId", False)},
                            {"afterId": get(item, "afterId", False)},
                            {
                                "shares": call(
                                    splitMoveOutCost,
                                    get(
                                        get(item, "comparison", False),
                                        "costPaise",
                                        False,
                                    ),
                                    get(current, "people", False),
                                )
                            },
                        )
                        return UNDEFINED

                    return call(
                        get(
                            call(
                                get(get(room, "items", False), "filter", False), _fn187
                            ),
                            "map",
                            False,
                        ),
                        _fn189,
                    )
                    return UNDEFINED

                def _fn191(charge=UNDEFINED, *_extra):
                    return obj(
                        charge,
                        {
                            "shares": call(
                                splitMoveOutCost,
                                get(charge, "amountPaise", False),
                                get(current, "people", False),
                            )
                        },
                    )
                    return UNDEFINED

                lines = array(
                    [
                        Spread(
                            call(
                                get(get(current, "rooms", False), "flatMap", False),
                                _fn186,
                            )
                        ),
                        Spread(
                            call(
                                get(
                                    call(
                                        get(Object, "values", False),
                                        (
                                            obj()
                                            if nullish(
                                                _v190 := get(record, "charges", False)
                                            )
                                            else _v190
                                        ),
                                    ),
                                    "map",
                                    False,
                                ),
                                _fn191,
                            )
                        ),
                    ]
                )

                def _fn192(total=UNDEFINED, line=UNDEFINED, *_extra):
                    return binary("+", total, get(line, "amountPaise", False))
                    return UNDEFINED

                def _fn193(total=UNDEFINED, person=UNDEFINED, *_extra):
                    return binary("+", total, get(person, "depositPaise", False))
                    return UNDEFINED

                call(
                    requireValue,
                    binary(
                        "<=",
                        call(get(lines, "reduce", False), _fn192, 0),
                        call(
                            get(get(current, "people", False), "reduce", False),
                            _fn193,
                            0,
                        ),
                    ),
                    "Proposed deductions exceed captured deposits. The team must reconcile additional amounts separately.",
                )
                (
                    patch := obj(
                        {
                            "report": obj(
                                {
                                    "version": binary(
                                        "+", get(record, "version", False), 1
                                    )
                                },
                                {"lines": lines},
                                {"publishedAtMs": call(now)},
                                {"publishedBy": get(auth, "uid", False)},
                            )
                        },
                        {"status": "awaiting_decisions"},
                        {"ownerApprovals": obj()},
                        {"responses": obj()},
                        {"decisions": obj()},
                    )
                )
            if truth(
                call(
                    get(
                        array(
                            [
                                "respond",
                                "owner_approve",
                                "propose",
                                "review_proposal",
                                "decide",
                                "destination",
                                "refund_request",
                                "complete",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
            ):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(payload, "reportVersion", False),
                            get(get(record, "report", False), "version", False),
                        )
                        if truth(_v194 := get(record, "report", False))
                        else _v194
                    ),
                    "Open the current published move-out report.",
                    "aborted",
                )
            if truth(binary("===", get(input, "action", False), "respond")):
                call(
                    requireValue,
                    (
                        call(
                            get(get(record, "personIds", False), "includes", False),
                            get(get(current, "person", False), "id", False),
                        )
                        if truth(
                            _v195 := binary(
                                "===", get(current, "role", False), "tenant"
                            )
                        )
                        else _v195
                    ),
                    "Only a departing tenant can answer their own deductions.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    call(
                        get(array(["agreed", "disputed"]), "includes", False),
                        get(payload, "status", False),
                    ),
                    "Agree or question an item.",
                    "invalid-argument",
                )

                def _fn196(line=UNDEFINED, *_extra):
                    return binary(
                        "===", get(line, "id", False), get(payload, "itemId", False)
                    )
                    return UNDEFINED

                line = call(
                    get(
                        get(get(record, "report", False), "lines", False), "find", False
                    ),
                    _fn196,
                )
                call(
                    requireValue,
                    (
                        unary(
                            "!",
                            chain_end(
                                get(
                                    get(record, "decisions", False),
                                    get(line, "id", False),
                                    True,
                                )
                            ),
                        )
                        if truth(_v197 := line)
                        else _v197
                    ),
                    "Choose an undecided item.",
                    "invalid-argument",
                )
                response = obj(
                    {"status": get(payload, "status", False)},
                    {"actorUid": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                )
                if truth(binary("===", get(payload, "status", False), "disputed")):
                    call(
                        requireValue,
                        call(note, get(payload, "reason", False)),
                        "Explain the questioned item in at least ten characters.",
                        "invalid-argument",
                    )
                    if truth(get(payload, "checkId", False)):
                        (
                            await resolve(
                                call(
                                    photo,
                                    current,
                                    transaction,
                                    get(payload, "checkId", False),
                                    "move_out_dispute",
                                    get(line, "id", False),
                                    get(auth, "uid", False),
                                )
                            )
                        )
                    call(
                        get(Object, "assign", False),
                        response,
                        obj(
                            {
                                "reason": call(
                                    get(get(payload, "reason", False), "trim", False)
                                )
                            },
                            {
                                "checkId": (
                                    None
                                    if nullish(_v198 := get(payload, "checkId", False))
                                    else _v198
                                )
                            },
                            {
                                "reviewTargetAtMs": binary(
                                    "+", call(now), binary("*", 2, 86400000)
                                )
                            },
                        ),
                    )
                call(
                    requireValue,
                    unary(
                        "!",
                        chain_end(
                            get(
                                get(
                                    get(record, "responses", False),
                                    get(get(current, "person", False), "id", False),
                                    True,
                                ),
                                get(line, "id", False),
                                True,
                            )
                        ),
                    ),
                    "This response is already saved. Ask the team to review changes.",
                )
                (
                    patch := obj(
                        {
                            "responses": obj(
                                (
                                    obj()
                                    if nullish(_v199 := get(record, "responses", False))
                                    else _v199
                                ),
                                {
                                    get(
                                        get(current, "person", False), "id", False
                                    ): obj(
                                        (
                                            obj()
                                            if nullish(
                                                _v200 := chain_end(
                                                    get(
                                                        get(record, "responses", False),
                                                        get(
                                                            get(
                                                                current, "person", False
                                                            ),
                                                            "id",
                                                            False,
                                                        ),
                                                        True,
                                                    )
                                                )
                                            )
                                            else _v200
                                        ),
                                        {get(line, "id", False): response},
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "owner_approve")):
                call(
                    requireValue,
                    (
                        binary("===", get(payload, "reviewedAllItems", False), True)
                        if truth(
                            _v201 := binary("===", get(current, "role", False), "owner")
                        )
                        else _v201
                    ),
                    "Only a verified owner can approve the reviewed report.",
                    "permission-denied",
                )
                (
                    patch := obj(
                        {
                            "ownerApprovals": obj(
                                (
                                    obj()
                                    if nullish(
                                        _v202 := get(record, "ownerApprovals", False)
                                    )
                                    else _v202
                                ),
                                {
                                    get(
                                        get(current, "person", False), "id", False
                                    ): obj(
                                        {
                                            "reportVersion": get(
                                                get(record, "report", False),
                                                "version",
                                                False,
                                            )
                                        },
                                        {"actorUid": get(auth, "uid", False)},
                                        {"createdAtMs": call(now)},
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "propose")):
                call(
                    requireValue,
                    binary("===", get(current, "role", False), "owner"),
                    "Only a verified owner can propose a missed deduction.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    unary(
                        "!",
                        call(
                            get(get(current, "refundRequests", False), "some", False),
                            Boolean,
                        ),
                    ),
                    "A refund is already queued. The team must reconcile changes separately.",
                )

                def _fn203(room=UNDEFINED, *_extra):
                    return get(room, "items", False)
                    return UNDEFINED

                def _fn204(item=UNDEFINED, *_extra):
                    return binary(
                        "===", get(item, "id", False), get(payload, "itemId", False)
                    )
                    return UNDEFINED

                item = call(
                    get(
                        call(
                            get(get(current, "rooms", False), "flatMap", False), _fn203
                        ),
                        "find",
                        False,
                    ),
                    _fn204,
                )

                def _fn209(line=UNDEFINED, *_extra):
                    return binary("===", get(line, "id", False), get(item, "id", False))
                    return UNDEFINED

                def _fn212(proposal=UNDEFINED, *_extra):
                    return (
                        binary("===", get(proposal, "status", False), "pending")
                        if truth(
                            _v213 := binary(
                                "===",
                                get(proposal, "itemId", False),
                                get(item, "id", False),
                            )
                        )
                        else _v213
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        unary(
                            "!",
                            call(
                                get(
                                    call(
                                        get(Object, "values", False),
                                        (
                                            obj()
                                            if nullish(
                                                _v211 := get(record, "proposals", False)
                                            )
                                            else _v211
                                        ),
                                    ),
                                    "some",
                                    False,
                                ),
                                _fn212,
                            ),
                        )
                        if truth(
                            _v214 := (
                                unary(
                                    "!",
                                    call(
                                        get(
                                            get(
                                                get(record, "report", False),
                                                "lines",
                                                False,
                                            ),
                                            "some",
                                            False,
                                        ),
                                        _fn209,
                                    ),
                                )
                                if truth(
                                    _v210 := (
                                        call(note, get(payload, "reason", False))
                                        if truth(
                                            _v208 := (
                                                binary(
                                                    ">",
                                                    get(payload, "amountPaise", False),
                                                    0,
                                                )
                                                if truth(
                                                    _v207 := (
                                                        call(
                                                            money,
                                                            get(
                                                                payload,
                                                                "amountPaise",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v206 := (
                                                                get(
                                                                    item,
                                                                    "afterId",
                                                                    False,
                                                                )
                                                                if truth(
                                                                    _v205 := chain_end(
                                                                        get(
                                                                            item,
                                                                            "beforeId",
                                                                            True,
                                                                        )
                                                                    )
                                                                )
                                                                else _v205
                                                            )
                                                        )
                                                        else _v206
                                                    )
                                                )
                                                else _v207
                                            )
                                        )
                                        else _v208
                                    )
                                )
                                else _v210
                            )
                        )
                        else _v214
                    ),
                    "Choose an inspected item not already deducted and explain the missed cost.",
                    "invalid-argument",
                )
                id = call(
                    get(
                        call(
                            hash,
                            array(
                                [
                                    get(auth, "uid", False),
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

                def _fn215(room=UNDEFINED, *_extra):
                    def _fn216(value=UNDEFINED, *_extra):
                        return binary(
                            "===", get(value, "id", False), get(item, "id", False)
                        )
                        return UNDEFINED

                    return call(get(get(room, "items", False), "some", False), _fn216)
                    return UNDEFINED

                room = call(get(get(current, "rooms", False), "find", False), _fn215)
                (
                    patch := obj(
                        {
                            "proposals": obj(
                                (
                                    obj()
                                    if nullish(_v217 := get(record, "proposals", False))
                                    else _v217
                                ),
                                {
                                    id: obj(
                                        {"id": id},
                                        {"itemId": get(item, "id", False)},
                                        {"title": get(item, "title", False)},
                                        {"room": get(room, "room", False)},
                                        {"beforeId": get(item, "beforeId", False)},
                                        {"afterId": get(item, "afterId", False)},
                                        {
                                            "amountPaise": get(
                                                payload, "amountPaise", False
                                            )
                                        },
                                        {
                                            "reason": call(
                                                get(
                                                    get(payload, "reason", False),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        },
                                        {"proposedBy": get(auth, "uid", False)},
                                        {"proposedAtMs": call(now)},
                                        {
                                            "reportVersion": get(
                                                get(record, "report", False),
                                                "version",
                                                False,
                                            )
                                        },
                                        {"status": "pending"},
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "review_proposal")):
                call(
                    requireValue,
                    get(current, "admin", False),
                    "Only the team can review a missed-item proposal.",
                    "permission-denied",
                )
                proposal = chain_end(
                    get(
                        get(record, "proposals", False),
                        get(payload, "proposalId", False),
                        True,
                    )
                )
                call(
                    requireValue,
                    (
                        call(note, get(payload, "reason", False))
                        if truth(
                            _v220 := (
                                call(
                                    get(array(["accept", "reject"]), "includes", False),
                                    get(payload, "decision", False),
                                )
                                if truth(
                                    _v219 := (
                                        binary(
                                            "===",
                                            get(proposal, "reportVersion", False),
                                            get(
                                                get(record, "report", False),
                                                "version",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v218 := binary(
                                                "===",
                                                chain_end(
                                                    get(proposal, "status", True)
                                                ),
                                                "pending",
                                            )
                                        )
                                        else _v218
                                    )
                                )
                                else _v219
                            )
                        )
                        else _v220
                    ),
                    "Open a current proposal and explain its review.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    unary(
                        "!",
                        call(
                            get(get(current, "refundRequests", False), "some", False),
                            Boolean,
                        ),
                    ),
                    "A refund is already queued. Reconcile any further change separately.",
                )
                assign(
                    patch,
                    "proposals",
                    obj(
                        get(record, "proposals", False),
                        {
                            get(proposal, "id", False): obj(
                                proposal,
                                {
                                    "status": (
                                        "accepted"
                                        if truth(
                                            binary(
                                                "===",
                                                get(payload, "decision", False),
                                                "accept",
                                            )
                                        )
                                        else "rejected"
                                    )
                                },
                                {"reviewedBy": get(auth, "uid", False)},
                                {"reviewedAtMs": call(now)},
                                {
                                    "reviewReason": call(
                                        get(
                                            get(payload, "reason", False), "trim", False
                                        )
                                    )
                                },
                            )
                        },
                    ),
                    "=",
                )
                if truth(binary("===", get(payload, "decision", False), "accept")):
                    call(
                        requireValue,
                        (
                            binary(
                                "<=",
                                get(payload, "amountPaise", False),
                                get(proposal, "amountPaise", False),
                            )
                            if truth(
                                _v222 := (
                                    binary(">", get(payload, "amountPaise", False), 0)
                                    if truth(
                                        _v221 := call(
                                            money, get(payload, "amountPaise", False)
                                        )
                                    )
                                    else _v221
                                )
                            )
                            else _v222
                        ),
                        "The reviewed cost must be positive and no larger than the owner’s proposal.",
                        "invalid-argument",
                    )
                    lines = array(
                        [
                            Spread(get(get(record, "report", False), "lines", False)),
                            obj(
                                {"id": get(proposal, "itemId", False)},
                                {"title": get(proposal, "title", False)},
                                {"room": get(proposal, "room", False)},
                                {"beforeId": get(proposal, "beforeId", False)},
                                {"afterId": get(proposal, "afterId", False)},
                                {"amountPaise": get(payload, "amountPaise", False)},
                                {
                                    "note": call(
                                        get(
                                            get(payload, "reason", False), "trim", False
                                        )
                                    )
                                },
                                {
                                    "shares": call(
                                        splitMoveOutCost,
                                        get(payload, "amountPaise", False),
                                        get(current, "people", False),
                                    )
                                },
                            ),
                        ]
                    )

                    def _fn223(sum=UNDEFINED, line=UNDEFINED, *_extra):
                        return binary("+", sum, get(line, "amountPaise", False))
                        return UNDEFINED

                    def _fn224(sum=UNDEFINED, person=UNDEFINED, *_extra):
                        return binary("+", sum, get(person, "depositPaise", False))
                        return UNDEFINED

                    call(
                        requireValue,
                        binary(
                            "<=",
                            call(get(lines, "reduce", False), _fn223, 0),
                            call(
                                get(get(current, "people", False), "reduce", False),
                                _fn224,
                                0,
                            ),
                        ),
                        "Reviewed deductions exceed captured deposits. Reconcile excess separately.",
                    )
                    call(
                        get(writes, "push", False),
                        array(
                            [
                                (
                                    "moveOuts/"
                                    + string(get(input, "agreementId", False))
                                    + "/reports/"
                                    + string(
                                        get(
                                            get(record, "report", False),
                                            "version",
                                            False,
                                        )
                                    )
                                    + ""
                                ),
                                obj(
                                    get(record, "report", False),
                                    {
                                        "ownerApprovals": (
                                            obj()
                                            if nullish(
                                                _v225 := get(
                                                    record, "ownerApprovals", False
                                                )
                                            )
                                            else _v225
                                        )
                                    },
                                    {
                                        "responses": (
                                            obj()
                                            if nullish(
                                                _v226 := get(record, "responses", False)
                                            )
                                            else _v226
                                        )
                                    },
                                    {
                                        "decisions": (
                                            obj()
                                            if nullish(
                                                _v227 := get(record, "decisions", False)
                                            )
                                            else _v227
                                        )
                                    },
                                ),
                            ]
                        ),
                    )
                    for _item228 in iterable(
                        call(
                            get(Object, "values", False), get(patch, "proposals", False)
                        )
                    ):
                        pending = _item228
                        if truth(
                            binary("===", get(pending, "status", False), "pending")
                        ):
                            assign(
                                get(patch, "proposals", False),
                                get(pending, "id", False),
                                obj(pending, {"status": "superseded"}),
                                "=",
                            )
                    call(
                        get(Object, "assign", False),
                        patch,
                        obj(
                            {
                                "report": obj(
                                    {
                                        "version": binary(
                                            "+", get(record, "version", False), 1
                                        )
                                    },
                                    {"lines": lines},
                                    {"publishedBy": get(auth, "uid", False)},
                                    {"publishedAtMs": call(now)},
                                    {
                                        "sourceVersion": get(
                                            get(record, "report", False),
                                            "version",
                                            False,
                                        )
                                    },
                                )
                            },
                            {"responses": obj()},
                            {"ownerApprovals": obj()},
                            {"decisions": obj()},
                            {"status": "awaiting_decisions"},
                        ),
                    )
            if truth(binary("===", get(input, "action", False), "decide")):
                call(
                    requireValue,
                    get(current, "admin", False),
                    "Only the team can decide a disputed deduction.",
                    "permission-denied",
                )

                def _fn229(line=UNDEFINED, *_extra):
                    return binary(
                        "===", get(line, "id", False), get(payload, "itemId", False)
                    )
                    return UNDEFINED

                line = call(
                    get(
                        get(get(record, "report", False), "lines", False), "find", False
                    ),
                    _fn229,
                )

                def _fn230(person=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        chain_end(
                            get(
                                get(
                                    get(
                                        get(record, "responses", False),
                                        get(person, "personId", False),
                                        True,
                                    ),
                                    get(line, "id", False),
                                    True,
                                ),
                                "status",
                                True,
                            )
                        ),
                        "disputed",
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        call(note, get(payload, "reason", False))
                        if truth(
                            _v235 := (
                                binary(
                                    "<=",
                                    get(payload, "amountPaise", False),
                                    get(line, "amountPaise", False),
                                )
                                if truth(
                                    _v234 := (
                                        call(money, get(payload, "amountPaise", False))
                                        if truth(
                                            _v233 := (
                                                unary(
                                                    "!",
                                                    chain_end(
                                                        get(
                                                            get(
                                                                record,
                                                                "decisions",
                                                                False,
                                                            ),
                                                            get(line, "id", False),
                                                            True,
                                                        )
                                                    ),
                                                )
                                                if truth(
                                                    _v232 := (
                                                        call(
                                                            get(
                                                                get(
                                                                    current,
                                                                    "people",
                                                                    False,
                                                                ),
                                                                "some",
                                                                False,
                                                            ),
                                                            _fn230,
                                                        )
                                                        if truth(_v231 := line)
                                                        else _v231
                                                    )
                                                )
                                                else _v232
                                            )
                                        )
                                        else _v233
                                    )
                                )
                                else _v234
                            )
                        )
                        else _v235
                    ),
                    "Keep, reduce or remove a disputed item and explain the evidence-based decision.",
                    "invalid-argument",
                )
                (
                    patch := obj(
                        {
                            "decisions": obj(
                                (
                                    obj()
                                    if nullish(_v236 := get(record, "decisions", False))
                                    else _v236
                                ),
                                {
                                    get(line, "id", False): obj(
                                        {
                                            "amountPaise": get(
                                                payload, "amountPaise", False
                                            )
                                        },
                                        {
                                            "reason": call(
                                                get(
                                                    get(payload, "reason", False),
                                                    "trim",
                                                    False,
                                                )
                                            )
                                        },
                                        {"decidedBy": get(auth, "uid", False)},
                                        {"decidedAtMs": call(now)},
                                        {
                                            "reportVersion": get(
                                                get(record, "report", False),
                                                "version",
                                                False,
                                            )
                                        },
                                    )
                                },
                            )
                        }
                    )
                )
            if truth(binary("===", get(input, "action", False), "destination")):
                call(
                    requireValue,
                    (
                        call(
                            get(
                                array(["original_payment", "bank_review"]),
                                "includes",
                                False,
                            ),
                            get(payload, "method", False),
                        )
                        if truth(
                            _v238 := (
                                call(
                                    get(
                                        get(record, "personIds", False),
                                        "includes",
                                        False,
                                    ),
                                    get(get(current, "person", False), "id", False),
                                )
                                if truth(
                                    _v237 := binary(
                                        "===", get(current, "role", False), "tenant"
                                    )
                                )
                                else _v237
                            )
                        )
                        else _v238
                    ),
                    "Choose your own refund destination.",
                    "permission-denied",
                )

                def _fn239(request=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        chain_end(get(request, "personId", True)),
                        get(get(current, "person", False), "id", False),
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    unary(
                        "!",
                        call(
                            get(get(current, "refundRequests", False), "some", False),
                            _fn239,
                        ),
                    ),
                    "This refund destination is locked to the queued request. Ask the team to reconcile any change.",
                )
                destination = obj(
                    {"method": get(payload, "method", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {"updatedAtMs": call(now)},
                    {"verificationStatus": "pending_provider"},
                )
                if truth(binary("===", get(payload, "method", False), "bank_review")):
                    call(
                        requireValue,
                        (
                            binary("===", get(payload, "inMyName", False), True)
                            if truth(
                                _v246 := (
                                    call(
                                        get(
                                            Regex("^[A-Z]{4}0[A-Z0-9]{6}$", ""),
                                            "test",
                                            False,
                                        ),
                                        (
                                            ""
                                            if nullish(
                                                _v244 := get(payload, "ifsc", False)
                                            )
                                            else _v244
                                        ),
                                    )
                                    if truth(
                                        _v245 := (
                                            call(
                                                get(
                                                    Regex("^\\d{9,18}$", ""),
                                                    "test",
                                                    False,
                                                ),
                                                (
                                                    ""
                                                    if nullish(
                                                        _v242 := get(
                                                            payload, "account", False
                                                        )
                                                    )
                                                    else _v242
                                                ),
                                            )
                                            if truth(
                                                _v243 := (
                                                    binary(
                                                        "<=",
                                                        get(
                                                            get(payload, "name", False),
                                                            "length",
                                                            False,
                                                        ),
                                                        100,
                                                    )
                                                    if truth(
                                                        _v241 := (
                                                            binary(
                                                                ">=",
                                                                get(
                                                                    call(
                                                                        get(
                                                                            get(
                                                                                payload,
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
                                                                _v240 := binary(
                                                                    "===",
                                                                    unary(
                                                                        "typeof",
                                                                        get(
                                                                            payload,
                                                                            "name",
                                                                            False,
                                                                        ),
                                                                    ),
                                                                    "string",
                                                                )
                                                            )
                                                            else _v240
                                                        )
                                                    )
                                                    else _v241
                                                )
                                            )
                                            else _v243
                                        )
                                    )
                                    else _v245
                                )
                            )
                            else _v246
                        ),
                        "Enter a bank account in your name. The team must verify it before any transfer.",
                        "invalid-argument",
                    )
                    call(
                        get(Object, "assign", False),
                        destination,
                        obj(
                            {
                                "name": call(
                                    get(get(payload, "name", False), "trim", False)
                                )
                            },
                            {"account": get(payload, "account", False)},
                            {
                                "maskedAccount": (
                                    "•••• "
                                    + string(
                                        call(
                                            get(
                                                get(payload, "account", False),
                                                "slice",
                                                False,
                                            ),
                                            unary("-", 4),
                                        )
                                    )
                                    + ""
                                )
                            },
                            {"ifsc": get(payload, "ifsc", False)},
                        ),
                    )
                call(
                    get(writes, "push", False),
                    array(
                        [
                            (
                                "moveOuts/"
                                + string(get(input, "agreementId", False))
                                + "/destinations/"
                                + string(
                                    get(get(current, "person", False), "id", False)
                                )
                                + ""
                            ),
                            destination,
                        ]
                    ),
                )
            if truth(binary("===", get(input, "action", False), "refund_request")):
                call(
                    requireValue,
                    (
                        get(record, "handoverCompleteAtMs", False)
                        if truth(
                            _v248 := (
                                get(state, "ownersApproved", False)
                                if truth(_v247 := get(current, "admin", False))
                                else _v247
                            )
                        )
                        else _v248
                    ),
                    "The team requests a refund after handover and all-owner review.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    unary("!", get(state, "pendingOwnerReview", False)),
                    "Review all pending owner proposals before preparing a refund request.",
                )

                def _fn249(person=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(person, "personId", False),
                        get(payload, "personId", False),
                    )
                    return UNDEFINED

                person = call(get(get(current, "people", False), "find", False), _fn249)

                def _fn250(share=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(share, "personId", False),
                        get(payload, "personId", False),
                    )
                    return UNDEFINED

                share = call(get(get(state, "shares", False), "find", False), _fn250)
                call(
                    requireValue,
                    (
                        binary(
                            ">", chain_end(get(share, "refundableNowPaise", True)), 0
                        )
                        if truth(
                            _v251 := chain_end(get(person, "depositVerified", True))
                        )
                        else _v251
                    ),
                    "No verified undisputed amount is currently refundable.",
                )

                def _fn252(row=UNDEFINED, *_extra):
                    return call(
                        get(get(record, "personIds", False), "includes", False),
                        get(row, "personId", False),
                    )
                    return UNDEFINED

                def _fn253(row=UNDEFINED, *_extra):
                    return binary("===", get(row, "status", False), "paid")
                    return UNDEFINED

                call(
                    requireValue,
                    call(
                        get(
                            call(
                                get(get(current, "rentRows", False), "filter", False),
                                _fn252,
                            ),
                            "every",
                            False,
                        ),
                        _fn253,
                    ),
                    "Reconcile all departing tenants’ captured rent before preparing a refund request.",
                )
                destination = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "moveOuts/"
                            + string(get(input, "agreementId", False))
                            + "/destinations/"
                            + string(get(person, "personId", False))
                            + ""
                        ),
                    )
                )
                call(
                    requireValue,
                    destination,
                    "The tenant must choose their refund destination first.",
                )
                refundPath = (
                    "moveOutRefundRequests/"
                    + string(
                        call(
                            hash,
                            array(
                                [
                                    get(input, "agreementId", False),
                                    get(person, "personId", False),
                                ]
                            ),
                        )
                    )
                    + ""
                )
                existing = await resolve(
                    call(get(transaction, "get", False), refundPath)
                )
                call(
                    requireValue,
                    unary("!", existing),
                    "A refund is already requested. Reconcile its provider outcome before requesting another.",
                )
                call(
                    get(writes, "push", False),
                    array(
                        [
                            refundPath,
                            obj(
                                {"agreementId": get(input, "agreementId", False)},
                                {
                                    "revision": get(
                                        get(current, "agreement", False),
                                        "revision",
                                        False,
                                    )
                                },
                                {
                                    "reportVersion": get(
                                        get(record, "report", False), "version", False
                                    )
                                },
                                {"personId": get(person, "personId", False)},
                                {"uid": get(person, "uid", False)},
                                {"paymentId": get(person, "paymentId", False)},
                                {
                                    "amountPaise": get(
                                        share, "refundableNowPaise", False
                                    )
                                },
                                {"method": get(destination, "method", False)},
                                {"status": "awaiting_provider"},
                                {"createdBy": get(auth, "uid", False)},
                                {"createdAtMs": call(now)},
                                {
                                    "targetAtMs": binary(
                                        "+",
                                        get(record, "keysConfirmedAtMs", False),
                                        binary("*", 7, 86400000),
                                    )
                                },
                            ),
                        ]
                    ),
                )
            if truth(binary("===", get(input, "action", False), "complete")):
                call(
                    requireValue,
                    (
                        unary("!", get(record, "handoverCompleteAtMs", False))
                        if truth(
                            _v256 := (
                                get(record, "meters", False)
                                if truth(
                                    _v255 := (
                                        get(record, "keysConfirmedAtMs", False)
                                        if truth(
                                            _v254 := get(
                                                state, "inspectionComplete", False
                                            )
                                        )
                                        else _v254
                                    )
                                )
                                else _v255
                            )
                        )
                        else _v256
                    ),
                    "Complete the recorded photos, final meters and confirmed keys first.",
                )
                call(
                    requireValue,
                    binary(
                        "===", get(payload, "confirmedPhysicalHandover", False), True
                    ),
                    "Confirm the home was physically handed back.",
                    "invalid-argument",
                )
                (
                    patch := obj(
                        {"handoverCompleteAtMs": call(now)},
                        {"handoverCompletedBy": get(auth, "uid", False)},
                        {"status": "awaiting_settlement"},
                    )
                )
            for _item257 in iterable(writes):
                _v258 = _item257
                path = get(_v258, 0)
                data = get(_v258, 1)
                call(get(transaction, "set", False), path, data)
            call(
                get(transaction, "update", False),
                ("moveOuts/" + string(get(input, "agreementId", False)) + ""),
                obj(
                    patch,
                    {"version": binary("+", get(record, "version", False), 1)},
                    {
                        "revision": get(
                            get(current, "agreement", False), "revision", False
                        )
                    },
                    {"updatedAtMs": call(now)},
                    {"deliveryStatus": "in_app_only"},
                ),
            )
            call(
                get(transaction, "set", False),
                operationPath,
                obj(
                    {"fingerprint": fingerprint},
                    {"actorUid": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                (
                    "agreements/"
                    + string(get(input, "agreementId", False))
                    + "/events/"
                    + string(
                        call(
                            hash,
                            array(
                                [
                                    "move_out",
                                    get(auth, "uid", False),
                                    get(input, "operationId", False),
                                ]
                            ),
                        )
                    )
                    + ""
                ),
                obj(
                    {
                        "action": (
                            "move_out." + string(get(input, "action", False)) + ""
                        )
                    },
                    {"actorUid": get(auth, "uid", False)},
                    {"actorRole": get(current, "role", False)},
                    {
                        "revision": get(
                            get(current, "agreement", False), "revision", False
                        )
                    },
                    {"createdAtMs": call(now)},
                    {
                        "reportVersion": (
                            None
                            if nullish(
                                _v259 := chain_end(
                                    get(get(record, "report", False), "version", True)
                                )
                            )
                            else _v259
                        )
                    },
                ),
            )
            return obj(
                {"saved": True},
                {"version": binary("+", get(record, "version", False), 1)},
                {"moneyTransferred": False},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn128)
        return UNDEFINED

    @async_function
    async def _fn260(input=UNDEFINED, *_extra):
        call(
            requireValue,
            binary("===", get(input, "countsConfirmed", False), True),
            "Confirm the returned key count first.",
            "invalid-argument",
        )

        @async_function
        async def _fn261(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, input))
            challenge = get(get(current, "record", False), "keyChallenge", False)
            call(
                requireValue,
                (
                    binary("===", get(challenge, "uid", False), get(auth, "uid", False))
                    if truth(
                        _v263 := (
                            binary(
                                "===",
                                chain_end(get(challenge, "personId", True)),
                                get(get(current, "person", False), "id", False),
                            )
                            if truth(
                                _v262 := binary(
                                    "===", get(current, "role", False), "tenant"
                                )
                            )
                            else _v262
                        )
                    )
                    else _v263
                ),
                "Only the selected departing tenant can confirm these returned keys.",
                "permission-denied",
            )
            limit = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "moveOutKeyLimits/"
                        + string(
                            call(
                                hash,
                                array(
                                    [
                                        get(input, "agreementId", False),
                                        get(
                                            get(current, "record", False),
                                            "createdAtMs",
                                            False,
                                        ),
                                    ]
                                ),
                            )
                        )
                        + ""
                    ),
                )
            )
            saved = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "moveOutKeyChallenges/"
                        + string(get(challenge, "id", False))
                        + ""
                    ),
                )
            )
            call(
                requireValue,
                (
                    binary(">", get(saved, "expiresAtMs", False), call(now))
                    if truth(
                        _v267 := (
                            call(
                                get(
                                    array(["waiting_tenant", "issued"]),
                                    "includes",
                                    False,
                                ),
                                get(saved, "status", False),
                            )
                            if truth(
                                _v266 := (
                                    saved
                                    if truth(
                                        _v265 := binary(
                                            "<=",
                                            (
                                                0
                                                if nullish(
                                                    _v264 := chain_end(
                                                        get(
                                                            limit, "lockedUntilMs", True
                                                        )
                                                    )
                                                )
                                                else _v264
                                            ),
                                            call(now),
                                        )
                                    )
                                    else _v265
                                )
                            )
                            else _v266
                        )
                    )
                    else _v267
                ),
                "This key return expired or is locked.",
            )
            call(
                requireValue,
                (
                    _v268
                    if truth(_v268 := unary("!", get(saved, "issuedAtMs", False)))
                    else binary(
                        ">=",
                        binary("-", call(now), get(saved, "issuedAtMs", False)),
                        30000,
                    )
                ),
                "Wait 30 seconds before requesting another code.",
                "resource-exhausted",
            )
            value = call(code)
            call(
                requireValue,
                call(get(Regex("^\\d{6}$", ""), "test", False), value),
                "A key-return code could not be created.",
                "internal",
            )
            expiresAtMs = call(
                get(Math, "min", False),
                get(challenge, "expiresAtMs", False),
                binary("+", call(now), binary("*", 5, 60000)),
            )
            call(
                get(transaction, "update", False),
                ("moveOutKeyChallenges/" + string(get(challenge, "id", False)) + ""),
                obj(
                    {"status": "issued"},
                    {"issuedAtMs": call(now)},
                    {
                        "codeHash": call(
                            hash, array([get(challenge, "id", False), value])
                        )
                    },
                    {"expiresAtMs": expiresAtMs},
                ),
            )
            return obj(
                {"code": value},
                {"expiresAtMs": expiresAtMs},
                {"challengeId": get(challenge, "id", False)},
                {"delivery": "authenticated_tenant_screen"},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn261)
        return UNDEFINED

    return obj({"read": _fn121}, {"record": _fn123}, {"issueCode": _fn260})
    return UNDEFINED
