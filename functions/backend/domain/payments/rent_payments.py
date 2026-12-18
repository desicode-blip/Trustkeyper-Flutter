"""Python port of rent-payments.js; callable/data contracts preserved."""

from backend.shared.compat import *


def allocate(total=UNDEFINED, tenants=UNDEFINED, monthlyRentPaise=UNDEFINED, *_extra):
    def _fn1(person=UNDEFINED, *_extra):
        numerator = binary(
            "*", call(BigInt, total), call(BigInt, get(person, "rentSharePaise", False))
        )
        return obj(
            {"id": get(person, "id", False)},
            {
                "amount": call(
                    Number, binary("/", numerator, call(BigInt, monthlyRentPaise))
                )
            },
            {"remainder": binary("%", numerator, call(BigInt, monthlyRentPaise))},
        )
        return UNDEFINED

    allocations = call(get(tenants, "map", False), _fn1)

    def _fn2(sum=UNDEFINED, part=UNDEFINED, *_extra):
        return binary("+", sum, get(part, "amount", False))
        return UNDEFINED

    remainder = binary("-", total, call(get(allocations, "reduce", False), _fn2, 0))

    def _fn3(left=UNDEFINED, right=UNDEFINED, *_extra):
        return (
            call(
                get(get(left, "id", False), "localeCompare", False),
                get(right, "id", False),
            )
            if truth(
                binary(
                    "===", get(left, "remainder", False), get(right, "remainder", False)
                )
            )
            else (
                unary("-", 1)
                if truth(
                    binary(
                        ">",
                        get(left, "remainder", False),
                        get(right, "remainder", False),
                    )
                )
                else 1
            )
        )
        return UNDEFINED

    ordered = call(get(array([Spread(allocations)]), "sort", False), _fn3)
    index = 0
    while truth(binary("<", index, remainder)):
        update(get(ordered, index, False), "amount", 1, False)
        update_local(index, (index := binary("+", index, 1)))
    return allocations
    return UNDEFINED


from backend.shared.crypto import createHash, createHmac, randomUUID, timingSafeEqual
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.agreements.agreement_review import reviewSnapshot


class PaymentError(DomainError):
    pass


def _fn4(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(PaymentError, code, message))
    return UNDEFINED


requireValue = _fn4


def _fn5(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,150}$", ""), "test", False), value)
        if truth(_v6 := binary("===", unary("typeof", value), "string"))
        else _v6
    )
    return UNDEFINED


safe = _fn5


def _fn7(value=UNDEFINED, *_extra):
    return call(
        get(
            call(get(call(createHash, "sha256"), "update", False), value),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


hash = _fn7


def _fn8(date=UNDEFINED, *_extra):
    return call(get(call(get(date, "toISOString", False)), "slice", False), 0, 7)
    return UNDEFINED


monthKey = _fn8


def _fn9(value=UNDEFINED, *_extra):
    return (
        binary(">=", value, 0)
        if truth(_v10 := call(get(Number, "isSafeInteger", False), value))
        else _v10
    )
    return UNDEFINED


money = _fn9


def validPaymentSignature(
    payload=UNDEFINED, signature=UNDEFINED, secret=UNDEFINED, *_extra
):
    if truth(
        (
            _v12
            if truth(_v12 := unary("!", secret))
            else unary(
                "!",
                call(
                    get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                    ("" if nullish(_v11 := signature) else _v11),
                ),
            )
        )
    ):
        return False
    expected = call(
        get(
            call(get(call(createHmac, "sha256", secret), "update", False), payload),
            "digest",
            False,
        )
    )
    return call(
        timingSafeEqual, expected, call(get(Buffer, "from", False), signature, "hex")
    )
    return UNDEFINED


def rentPeriods(snapshot=UNDEFINED, personId=UNDEFINED, *_extra):
    def _fn13(person=UNDEFINED, *_extra):
        return binary("===", get(person, "id", False), personId)
        return UNDEFINED

    person = call(get(get(snapshot, "tenants", False), "find", False), _fn13)
    call(requireValue, person, "This tenant is not in this version.")
    start = construct(
        Date,
        (
            ""
            + string(
                call(get(get(snapshot, "startDateISO", False), "slice", False), 0, 10)
            )
            + "T00:00:00Z"
        ),
    )
    end = construct(
        Date,
        (
            ""
            + string(
                call(get(get(snapshot, "endDateISO", False), "slice", False), 0, 10)
            )
            + "T00:00:00Z"
        ),
    )
    periods = array([])
    cursor = construct(
        Date,
        call(
            get(Date, "UTC", False),
            call(get(start, "getUTCFullYear", False)),
            call(get(start, "getUTCMonth", False)),
            1,
        ),
    )
    while truth(
        (
            binary("<=", get(periods, "length", False), 120)
            if truth(_v14 := binary("<=", cursor, end))
            else _v14
        )
    ):
        first = construct(Date, cursor)
        last = construct(
            Date,
            call(
                get(Date, "UTC", False),
                call(get(cursor, "getUTCFullYear", False)),
                binary("+", call(get(cursor, "getUTCMonth", False)), 1),
                0,
            ),
        )
        coveredStart = construct(
            Date,
            call(
                get(Math, "max", False),
                call(get(first, "getTime", False)),
                call(get(start, "getTime", False)),
            ),
        )
        coveredEnd = construct(
            Date,
            call(
                get(Math, "min", False),
                call(get(last, "getTime", False)),
                call(get(end, "getTime", False)),
            ),
        )
        days = binary(
            "+",
            call(
                get(Math, "round", False),
                binary("/", binary("-", coveredEnd, coveredStart), 86400000),
            ),
            1,
        )
        daysInMonth = call(get(last, "getUTCDate", False))

        def _fn15(part=UNDEFINED, *_extra):
            return binary("===", get(part, "id", False), personId)
            return UNDEFINED

        rentPaise = get(
            call(
                get(
                    call(
                        allocate,
                        call(
                            get(Math, "round", False),
                            binary(
                                "/",
                                binary(
                                    "*", get(snapshot, "monthlyRentPaise", False), days
                                ),
                                daysInMonth,
                            ),
                        ),
                        get(snapshot, "tenants", False),
                        get(snapshot, "monthlyRentPaise", False),
                    ),
                    "find",
                    False,
                ),
                _fn15,
            ),
            "amount",
            False,
        )

        def _fn16(part=UNDEFINED, *_extra):
            return binary("===", get(part, "id", False), personId)
            return UNDEFINED

        maintenancePaise = get(
            call(
                get(
                    call(
                        allocate,
                        call(
                            get(Math, "round", False),
                            binary(
                                "/",
                                binary(
                                    "*",
                                    get(snapshot, "monthlyMaintenancePaise", False),
                                    days,
                                ),
                                daysInMonth,
                            ),
                        ),
                        get(snapshot, "tenants", False),
                        get(snapshot, "monthlyRentPaise", False),
                    ),
                    "find",
                    False,
                ),
                _fn16,
            ),
            "amount",
            False,
        )
        call(
            get(periods, "push", False),
            obj(
                {"month": call(monthKey, first)},
                {"rentPaise": rentPaise},
                {"maintenancePaise": maintenancePaise},
                {"totalPaise": binary("+", rentPaise, maintenancePaise)},
                {"days": days},
                {"daysInMonth": daysInMonth},
                {
                    "from": call(
                        get(
                            call(get(coveredStart, "toISOString", False)),
                            "slice",
                            False,
                        ),
                        0,
                        10,
                    )
                },
                {
                    "to": call(
                        get(
                            call(get(coveredEnd, "toISOString", False)), "slice", False
                        ),
                        0,
                        10,
                    )
                },
            ),
        )
        call(
            get(cursor, "setUTCMonth", False),
            binary("+", call(get(cursor, "getUTCMonth", False)), 1),
        )
    call(
        requireValue,
        (
            binary("<=", get(periods, "length", False), 120)
            if truth(_v17 := binary(">", get(periods, "length", False), 0))
            else _v17
        ),
        "The agreement period must be at most ten years.",
    )
    return periods
    return UNDEFINED


def createRentPaymentService(_arg18=UNDEFINED, *_extra):
    _v19 = _arg18
    store = get(_v19, "store")
    provider = get(_v19, "provider")
    auth = get(_v19, "auth")
    _v20 = get(_v19, "now")
    if _v20 is UNDEFINED:
        _v20 = get(Date, "now", False)
    now = _v20
    _v21 = get(_v19, "eventId")
    if _v21 is UNDEFINED:
        _v21 = randomUUID
    eventId = _v21

    def initialMonth(periods=UNDEFINED, *_extra):
        currentMonth = call(
            monthKey, construct(Date, binary("+", call(now), binary("*", 330, 60000)))
        )
        if truth(
            binary("<", currentMonth, get(get(periods, 0, False), "month", False))
        ):
            return get(get(periods, 0, False), "month", False)

        def _fn22(period=UNDEFINED, *_extra):
            return binary("===", get(period, "month", False), currentMonth)
            return UNDEFINED

        return (
            None
            if nullish(
                _v23 := chain_end(
                    get(call(get(periods, "find", False), _fn22), "month", True)
                )
            )
            else _v23
        )
        return UNDEFINED

    @async_function
    async def context(
        transaction=UNDEFINED, agreementId=UNDEFINED, revision=UNDEFINED, *_extra
    ):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in with your verified tenant phone.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                binary(">", revision, 0)
                if truth(
                    _v25 := (
                        call(get(Number, "isSafeInteger", False), revision)
                        if truth(_v24 := call(safe, agreementId))
                        else _v24
                    )
                )
                else _v25
            ),
            "Choose a saved agreement version.",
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
                call(
                    get(
                        array(["reviewed", "signed_copy_received", "active"]),
                        "includes",
                        False,
                    ),
                    get(agreement, "status", False),
                )
                if truth(
                    _v27 := (
                        binary("===", chain_end(get(copy, "revision", True)), revision)
                        if truth(
                            _v26 := binary(
                                "===",
                                chain_end(get(agreement, "revision", True)),
                                revision,
                            )
                        )
                        else _v26
                    )
                )
                else _v27
            ),
            "Your reviewed agreement copy must be ready first.",
        )
        snapshot = call(reviewSnapshot, agreement)
        call(
            requireValue,
            binary("===", get(copy, "digest", False), call(approvalDigest, snapshot)),
            "The agreement terms changed. Reopen the current copy.",
        )

        def _fn28(person=UNDEFINED, *_extra):
            return (
                binary("===", get(person, "phone", False), call(verifiedPhone, auth))
                if truth(
                    _v30 := (
                        binary(
                            "===", get(person, "uid", False), get(auth, "uid", False)
                        )
                        if truth(
                            _v29 := binary("===", get(person, "role", False), "tenant")
                        )
                        else _v29
                    )
                )
                else _v30
            )
            return UNDEFINED

        people = call(get(get(copy, "people", False), "filter", False), _fn28)
        call(
            requireValue,
            binary("===", get(people, "length", False), 1),
            "Only the verified tenant can pay their personal share.",
            "permission-denied",
        )

        def _fn31(person=UNDEFINED, *_extra):
            return binary(
                "===", get(person, "id", False), get(get(people, 0, False), "id", False)
            )
            return UNDEFINED

        person = call(get(get(snapshot, "tenants", False), "find", False), _fn31)
        call(requireValue, person, "The verified tenant share is unavailable.")
        accountId = call(
            hash,
            call(
                get(JSON, "stringify", False),
                array(["test", agreementId, revision, get(person, "id", False)]),
            ),
        )
        account = (
            obj({"paidMonths": array([])}, {"depositPaid": False})
            if nullish(
                _v32 := (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            ("rentPaymentAccounts/" + string(accountId) + ""),
                        )
                    )
                )
            )
            else _v32
        )
        return obj(
            {"agreementId": agreementId},
            {"revision": revision},
            {"agreement": agreement},
            {"snapshot": snapshot},
            {"copy": copy},
            {"person": person},
            {"accountId": accountId},
            {"account": account},
            {"periods": call(rentPeriods, snapshot, get(person, "id", False))},
        )
        return UNDEFINED

    def plan(current=UNDEFINED, months=UNDEFINED, *_extra):
        firstPayment = binary(
            "!==", get(get(current, "account", False), "depositPaid", False), True
        )

        def _fn33(period=UNDEFINED, *_extra):
            return unary(
                "!",
                call(
                    get(
                        get(get(current, "account", False), "paidMonths", False),
                        "includes",
                        False,
                    ),
                    get(period, "month", False),
                ),
            )
            return UNDEFINED

        available = call(get(get(current, "periods", False), "filter", False), _fn33)
        firstPaymentMonth = call(initialMonth, get(current, "periods", False))
        call(
            requireValue,
            (_v34 if truth(_v34 := unary("!", firstPayment)) else firstPaymentMonth),
            "This agreement has ended. Ask the team to review outstanding rent before the first payment.",
        )

        def _fn35(period=UNDEFINED, *_extra):
            return get(period, "month", False)
            return UNDEFINED

        selected = (
            (
                array([firstPaymentMonth])
                if truth(firstPayment)
                else call(
                    get(call(get(available, "slice", False), 0, 1), "map", False), _fn35
                )
            )
            if nullish(_v36 := months)
            else _v36
        )

        def _fn40(month=UNDEFINED, *_extra):
            def _fn41(period=UNDEFINED, *_extra):
                return binary("===", get(period, "month", False), month)
                return UNDEFINED

            return call(get(available, "some", False), _fn41)
            return UNDEFINED

        call(
            requireValue,
            (
                call(get(selected, "every", False), _fn40)
                if truth(
                    _v42 := (
                        binary(
                            "===",
                            get(construct(Set, selected), "size", False),
                            get(selected, "length", False),
                        )
                        if truth(
                            _v39 := (
                                binary("<=", get(selected, "length", False), 120)
                                if truth(
                                    _v38 := (
                                        binary(">", get(selected, "length", False), 0)
                                        if truth(
                                            _v37 := call(
                                                get(Array, "isArray", False), selected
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
                else _v42
            ),
            "Select unpaid months within this agreement.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                _v44
                if truth(_v44 := unary("!", firstPayment))
                else (
                    binary("===", get(selected, 0, False), firstPaymentMonth)
                    if truth(_v43 := binary("===", get(selected, "length", False), 1))
                    else _v43
                )
            ),
            "First payment is only the current rental month, deposit and maintenance.",
            "invalid-argument",
        )

        def _fn45(period=UNDEFINED, *_extra):
            return call(get(selected, "includes", False), get(period, "month", False))
            return UNDEFINED

        lines = call(get(available, "filter", False), _fn45)
        depositPaise = (
            get(get(current, "person", False), "depositSharePaise", False)
            if truth(firstPayment)
            else 0
        )

        def _fn46(sum=UNDEFINED, period=UNDEFINED, *_extra):
            return binary("+", sum, get(period, "totalPaise", False))
            return UNDEFINED

        amountPaise = binary(
            "+", depositPaise, call(get(lines, "reduce", False), _fn46, 0)
        )
        call(
            requireValue,
            (
                binary("<=", amountPaise, 100000000)
                if truth(
                    _v48 := (
                        binary(">=", amountPaise, 100)
                        if truth(_v47 := call(money, amountPaise))
                        else _v47
                    )
                )
                else _v48
            ),
            "The checkout amount is outside the supported gateway limits.",
        )

        def _fn49(period=UNDEFINED, *_extra):
            return get(period, "month", False)
            return UNDEFINED

        return obj(
            {"firstPayment": firstPayment},
            {"months": call(get(lines, "map", False), _fn49)},
            {"lines": lines},
            {"depositPaise": depositPaise},
            {"amountPaise": amountPaise},
            {"currency": "INR"},
        )
        return UNDEFINED

    def summary(intent=UNDEFINED, *_extra):
        return obj(
            {"intentId": get(intent, "id", False)},
            {"agreementId": get(intent, "agreementId", False)},
            {"revision": get(intent, "revision", False)},
            {"mode": "test"},
            {"status": get(intent, "status", False)},
            {
                "orderId": (
                    None if nullish(_v50 := get(intent, "orderId", False)) else _v50
                )
            },
            {"amountPaise": get(intent, "amountPaise", False)},
            {"currency": "INR"},
            {"depositPaise": get(intent, "depositPaise", False)},
            {"lines": get(intent, "lines", False)},
            {
                "paymentId": (
                    None if nullish(_v51 := get(intent, "paymentId", False)) else _v51
                )
            },
            {
                "receiptNumber": (
                    None
                    if nullish(_v52 := get(intent, "receiptNumber", False))
                    else _v52
                )
            },
            {
                "paidAtMs": (
                    None if nullish(_v53 := get(intent, "paidAtMs", False)) else _v53
                )
            },
            {"legalReady": get(intent, "legalReady", False)},
            {"propertyAddress": get(intent, "propertyAddress", False)},
            {"payerName": get(intent, "payerName", False)},
            {"payerPhone": get(intent, "payerPhone", False)},
        )
        return UNDEFINED

    @async_function
    async def owned(transaction=UNDEFINED, intentId=UNDEFINED, *_extra):
        call(
            requireValue, call(safe, intentId), "Invalid checkout.", "invalid-argument"
        )
        intent = await resolve(
            call(
                get(transaction, "get", False),
                ("rentPaymentIntents/" + string(intentId) + ""),
            )
        )
        call(
            requireValue,
            binary(
                "===",
                chain_end(get(intent, "payerUid", True)),
                chain_end(get(auth, "uid", True)),
            ),
            "This checkout belongs to its verified tenant.",
            "permission-denied",
        )
        current = await resolve(
            call(
                context,
                transaction,
                get(intent, "agreementId", False),
                get(intent, "revision", False),
            )
        )
        call(
            requireValue,
            binary(
                "===",
                get(get(current, "person", False), "id", False),
                get(intent, "personId", False),
            ),
            "Your verified tenant identity changed.",
            "permission-denied",
        )
        return obj({"intent": intent}, {"current": current})
        return UNDEFINED

    @async_function
    async def attachOrder(intent=UNDEFINED, order=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(
                    "===",
                    get(order, "receipt", False),
                    get(intent, "providerReceipt", False),
                )
                if truth(
                    _v57 := (
                        binary("===", get(order, "currency", False), "INR")
                        if truth(
                            _v56 := (
                                binary(
                                    "===",
                                    get(order, "amount", False),
                                    get(intent, "amountPaise", False),
                                )
                                if truth(
                                    _v55 := call(
                                        get(
                                            Regex("^order_[A-Za-z0-9]+$", ""),
                                            "test",
                                            False,
                                        ),
                                        (
                                            ""
                                            if nullish(
                                                _v54 := chain_end(
                                                    get(order, "id", True)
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
            ),
            "Gateway order did not match the saved invoice.",
            "internal",
        )

        @async_function
        async def _fn58(transaction=UNDEFINED, *_extra):
            saved = await resolve(
                call(
                    get(transaction, "get", False),
                    ("rentPaymentIntents/" + string(get(intent, "id", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    (
                        _v59
                        if truth(_v59 := unary("!", get(saved, "orderId", False)))
                        else binary(
                            "===", get(saved, "orderId", False), get(order, "id", False)
                        )
                    )
                    if truth(_v60 := saved)
                    else _v60
                ),
                "This checkout already has another gateway order.",
                "aborted",
            )
            mapped = await resolve(
                call(
                    get(transaction, "get", False),
                    ("razorpayTestOrders/" + string(get(order, "id", False)) + ""),
                )
            )
            call(
                requireValue,
                (
                    _v61
                    if truth(_v61 := unary("!", mapped))
                    else binary(
                        "===", get(mapped, "intentId", False), get(intent, "id", False)
                    )
                ),
                "Gateway order is already assigned.",
                "aborted",
            )
            call(
                get(transaction, "update", False),
                ("rentPaymentIntents/" + string(get(intent, "id", False)) + ""),
                obj(
                    {"orderId": get(order, "id", False)},
                    {
                        "status": (
                            "paid"
                            if truth(binary("===", get(saved, "status", False), "paid"))
                            else "awaiting_payment"
                        )
                    },
                    {"updatedAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                ("razorpayTestOrders/" + string(get(order, "id", False)) + ""),
                obj({"intentId": get(intent, "id", False)}),
            )
            return call(
                summary,
                obj(
                    saved,
                    {"orderId": get(order, "id", False)},
                    {
                        "status": (
                            "paid"
                            if truth(binary("===", get(saved, "status", False), "paid"))
                            else "awaiting_payment"
                        )
                    },
                ),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn58)
        return UNDEFINED

    @async_function
    async def settle(intent=UNDEFINED, payment=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(Regex("^pay_[A-Za-z0-9]+$", ""), "test", False),
                    ("" if nullish(_v64 := get(payment, "id", False)) else _v64),
                )
                if truth(
                    _v65 := (
                        binary(
                            "===",
                            get(payment, "amount", False),
                            get(intent, "amountPaise", False),
                        )
                        if truth(
                            _v63 := (
                                binary("===", get(payment, "currency", False), "INR")
                                if truth(
                                    _v62 := binary(
                                        "===",
                                        chain_end(get(payment, "order_id", True)),
                                        get(intent, "orderId", False),
                                    )
                                )
                                else _v62
                            )
                        )
                        else _v63
                    )
                )
                else _v65
            ),
            "Gateway payment does not match this invoice.",
            "permission-denied",
        )
        if truth(
            (
                _v66
                if truth(
                    _v66 := binary("!==", get(payment, "status", False), "captured")
                )
                else binary("!==", get(payment, "captured", False), True)
            )
        ):
            return call(summary, intent)
        call(
            requireValue,
            binary(
                "===",
                (
                    0
                    if nullish(_v67 := get(payment, "amount_refunded", False))
                    else _v67
                ),
                0,
            ),
            "This payment was refunded; the team must reconcile it.",
        )

        @async_function
        async def _fn68(transaction=UNDEFINED, *_extra):
            saved = await resolve(
                call(
                    get(transaction, "get", False),
                    ("rentPaymentIntents/" + string(get(intent, "id", False)) + ""),
                )
            )
            account = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "rentPaymentAccounts/"
                        + string(get(intent, "accountId", False))
                        + ""
                    ),
                )
            )
            agreement = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreements/" + string(get(intent, "agreementId", False)) + ""),
                )
            )
            paymentRecord = await resolve(
                call(
                    get(transaction, "get", False),
                    ("payments/" + string(get(payment, "id", False)) + ""),
                )
            )
            profile = await resolve(
                call(
                    get(transaction, "get", False),
                    ("users/" + string(get(intent, "payerUid", False)) + ""),
                )
            )
            call(
                requireValue,
                binary(
                    "===",
                    chain_end(get(saved, "orderId", True)),
                    get(payment, "order_id", False),
                ),
                "Checkout order changed.",
                "aborted",
            )
            if truth(
                call(
                    get(array(["paid", "reconciliation_required"]), "includes", False),
                    get(saved, "status", False),
                )
            ):
                call(
                    requireValue,
                    binary(
                        "===", get(saved, "paymentId", False), get(payment, "id", False)
                    ),
                    "This order has more than one captured payment. Contact the team.",
                )
                return call(summary, saved)
            call(
                requireValue,
                unary("!", paymentRecord),
                "Payment was assigned to a different checkout.",
                "aborted",
            )
            termsMatch = False
            try:

                def _fn73(person=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(person, "phone", False),
                            get(intent, "payerPhone", False),
                        )
                        if truth(
                            _v76 := (
                                binary(
                                    "===",
                                    get(person, "uid", False),
                                    get(intent, "payerUid", False),
                                )
                                if truth(
                                    _v75 := (
                                        binary(
                                            "===",
                                            get(person, "id", False),
                                            get(intent, "personId", False),
                                        )
                                        if truth(
                                            _v74 := binary(
                                                "===",
                                                get(person, "role", False),
                                                "tenant",
                                            )
                                        )
                                        else _v74
                                    )
                                )
                                else _v75
                            )
                        )
                        else _v76
                    )
                    return UNDEFINED

                (
                    termsMatch := (
                        call(
                            get(
                                get(
                                    get(agreement, "agreementCopy", False),
                                    "people",
                                    False,
                                ),
                                "some",
                                False,
                            ),
                            _fn73,
                        )
                        if truth(
                            _v77 := (
                                call(
                                    get(
                                        array(
                                            [
                                                "reviewed",
                                                "signed_copy_received",
                                                "active",
                                            ]
                                        ),
                                        "includes",
                                        False,
                                    ),
                                    get(agreement, "status", False),
                                )
                                if truth(
                                    _v72 := (
                                        binary(
                                            "===",
                                            call(
                                                approvalDigest,
                                                call(reviewSnapshot, agreement),
                                            ),
                                            get(intent, "digest", False),
                                        )
                                        if truth(
                                            _v71 := (
                                                binary(
                                                    "===",
                                                    chain_end(
                                                        get(
                                                            get(
                                                                agreement,
                                                                "agreementCopy",
                                                                False,
                                                            ),
                                                            "digest",
                                                            True,
                                                        )
                                                    ),
                                                    get(intent, "digest", False),
                                                )
                                                if truth(
                                                    _v70 := (
                                                        binary(
                                                            "===",
                                                            chain_end(
                                                                get(
                                                                    agreement,
                                                                    "revision",
                                                                    True,
                                                                )
                                                            ),
                                                            get(
                                                                intent,
                                                                "revision",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v69 := binary(
                                                                "!==",
                                                                chain_end(
                                                                    get(
                                                                        profile,
                                                                        "paused",
                                                                        True,
                                                                    )
                                                                ),
                                                                True,
                                                            )
                                                        )
                                                        else _v69
                                                    )
                                                )
                                                else _v70
                                            )
                                        )
                                        else _v71
                                    )
                                )
                                else _v72
                            )
                        )
                        else _v77
                    )
                )
            except Exception as _:
                pass

            def _fn78(month=UNDEFINED, *_extra):
                return call(
                    get(get(account, "paidMonths", False), "includes", False), month
                )
                return UNDEFINED

            balanceMatch = (
                (
                    _v80
                    if truth(_v80 := unary("!", get(intent, "firstPayment", False)))
                    else binary("!==", get(account, "depositPaid", False), True)
                )
                if truth(
                    _v81 := (
                        unary(
                            "!",
                            call(
                                get(get(intent, "months", False), "some", False), _fn78
                            ),
                        )
                        if truth(
                            _v79 := binary(
                                "===",
                                chain_end(get(account, "pendingIntentId", True)),
                                get(intent, "id", False),
                            )
                        )
                        else _v79
                    )
                )
                else _v81
            )
            status = (
                "paid"
                if truth((balanceMatch if truth(_v82 := termsMatch) else _v82))
                else "reconciliation_required"
            )
            receiptNumber = (
                "TK-TEST-"
                + string(call(get(get(payment, "id", False), "slice", False), 4))
                + ""
            )
            paidAtMs = call(now)
            record = obj(
                call(
                    summary,
                    obj(
                        saved,
                        {"status": status},
                        {"receiptNumber": receiptNumber},
                        {"paidAtMs": paidAtMs},
                        {"paymentId": get(payment, "id", False)},
                    ),
                ),
                {"participantUids": get(intent, "participantUids", False)},
                {"createdAtMs": paidAtMs},
                {"payerUid": get(intent, "payerUid", False)},
                {"status": status},
                {"amountPaise": get(intent, "amountPaise", False)},
                {"agreementId": get(intent, "agreementId", False)},
                {"mode": "test"},
                {
                    "method": (
                        get(payment, "method", False)
                        if truth(
                            binary(
                                "===",
                                unary("typeof", get(payment, "method", False)),
                                "string",
                            )
                        )
                        else "gateway"
                    )
                },
                {"settlementStatus": "test_only_no_payout"},
                {"deliveryStatus": "not_sent"},
            )
            call(
                get(transaction, "set", False),
                ("payments/" + string(get(payment, "id", False)) + ""),
                record,
            )
            call(
                get(transaction, "update", False),
                ("rentPaymentIntents/" + string(get(intent, "id", False)) + ""),
                obj(
                    {"status": status},
                    {"paymentId": get(payment, "id", False)},
                    {"receiptNumber": receiptNumber},
                    {"paidAtMs": paidAtMs},
                    {"updatedAtMs": call(now)},
                ),
            )
            if truth(binary("===", status, "paid")):
                call(
                    get(transaction, "update", False),
                    (
                        "rentPaymentAccounts/"
                        + string(get(intent, "accountId", False))
                        + ""
                    ),
                    obj(
                        {
                            "paidMonths": call(
                                get(
                                    array(
                                        [
                                            Spread(get(account, "paidMonths", False)),
                                            Spread(get(intent, "months", False)),
                                        ]
                                    ),
                                    "sort",
                                    False,
                                )
                            )
                        },
                        {
                            "depositPaid": (
                                _v83
                                if truth(_v83 := get(account, "depositPaid", False))
                                else get(intent, "firstPayment", False)
                            )
                        },
                        {"pendingIntentId": None},
                        {"updatedAtMs": call(now)},
                    ),
                )
            call(
                get(transaction, "set", False),
                (
                    "agreements/"
                    + string(get(intent, "agreementId", False))
                    + "/events/"
                    + string(call(eventId))
                    + ""
                ),
                obj(
                    {"action": "payment.test_captured"},
                    {"actorUid": get(intent, "payerUid", False)},
                    {"revision": get(intent, "revision", False)},
                    {"paymentId": get(payment, "id", False)},
                    {"amountPaise": get(intent, "amountPaise", False)},
                    {"status": status},
                    {"createdAtMs": call(now)},
                ),
            )
            return call(
                summary,
                obj(
                    saved,
                    {"status": status},
                    {"paymentId": get(payment, "id", False)},
                    {"receiptNumber": receiptNumber},
                    {"paidAtMs": paidAtMs},
                ),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn68)
        return UNDEFINED

    @async_function
    async def _fn84(_arg85=UNDEFINED, *_extra):
        _v86 = _arg85
        agreementId = get(_v86, "agreementId")
        revision = get(_v86, "revision")

        @async_function
        async def _fn87(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, agreementId, revision))
            pending = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "rentPaymentIntents/"
                                + string(
                                    get(
                                        get(current, "account", False),
                                        "pendingIntentId",
                                        False,
                                    )
                                )
                                + ""
                            ),
                        )
                    )
                )
                if truth(get(get(current, "account", False), "pendingIntentId", False))
                else None
            )

            def _fn88(period=UNDEFINED, *_extra):
                return obj(
                    period,
                    {
                        "paid": call(
                            get(
                                get(
                                    get(current, "account", False), "paidMonths", False
                                ),
                                "includes",
                                False,
                            ),
                            get(period, "month", False),
                        )
                    },
                )
                return UNDEFINED

            return obj(
                {"agreementId": agreementId},
                {"revision": revision},
                {"mode": "test"},
                {
                    "propertyAddress": get(
                        get(current, "snapshot", False), "propertyAddress", False
                    )
                },
                {"payerName": get(get(current, "person", False), "name", False)},
                {
                    "legalReady": binary(
                        "===",
                        get(get(current, "copy", False), "mode", False),
                        "externally_signed",
                    )
                },
                {
                    "firstPayment": binary(
                        "!==",
                        get(get(current, "account", False), "depositPaid", False),
                        True,
                    )
                },
                {
                    "firstPaymentMonth": call(
                        initialMonth, get(current, "periods", False)
                    )
                },
                {
                    "depositPaise": (
                        0
                        if truth(
                            get(get(current, "account", False), "depositPaid", False)
                        )
                        else get(
                            get(current, "person", False), "depositSharePaise", False
                        )
                    )
                },
                {
                    "periods": call(
                        get(get(current, "periods", False), "map", False), _fn88
                    )
                },
                {"pending": (call(summary, pending) if truth(pending) else None)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn87)
        return UNDEFINED

    @async_function
    async def _fn89(_arg90=UNDEFINED, *_extra):
        _v91 = _arg90
        agreementId = get(_v91, "agreementId")
        revision = get(_v91, "revision")
        months = get(_v91, "months")
        operationId = get(_v91, "operationId")
        call(
            requireValue,
            (
                call(get(Array, "isArray", False), months)
                if truth(_v92 := call(safe, operationId))
                else _v92
            ),
            "Keep the checkout open and retry.",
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
                call(
                    get(
                        array(
                            [Spread((array([]) if nullish(_v93 := months) else _v93))]
                        ),
                        "sort",
                        False,
                    )
                ),
            ),
        )

        @async_function
        async def _fn94(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, agreementId, revision))
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("rentPaymentIntents/" + string(id) + ""),
                )
            )
            pending = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "rentPaymentIntents/"
                                + string(
                                    get(
                                        get(current, "account", False),
                                        "pendingIntentId",
                                        False,
                                    )
                                )
                                + ""
                            ),
                        )
                    )
                )
                if truth(get(get(current, "account", False), "pendingIntentId", False))
                else None
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "payloadHash", False), payloadHash),
                    "Retry the same selected months.",
                    "aborted",
                )
                return obj({"intent": previous}, {"create": False})
            call(
                requireValue,
                (
                    _v95
                    if truth(_v95 := unary("!", pending))
                    else call(
                        get(array(["paid", "creation_failed"]), "includes", False),
                        get(pending, "status", False),
                    )
                ),
                "A checkout is already open. Resume or check its status before starting another.",
            )
            due = call(plan, current, months)

            def _fn96(person=UNDEFINED, *_extra):
                return get(person, "uid", False)
                return UNDEFINED

            intent = obj(
                {"id": id},
                due,
                {"payloadHash": payloadHash},
                {"operationId": operationId},
                {"agreementId": agreementId},
                {"revision": revision},
                {"accountId": get(current, "accountId", False)},
                {"personId": get(get(current, "person", False), "id", False)},
                {"payerUid": get(auth, "uid", False)},
                {"payerPhone": get(get(current, "person", False), "phone", False)},
                {"payerName": get(get(current, "person", False), "name", False)},
                {
                    "propertyAddress": get(
                        get(current, "snapshot", False), "propertyAddress", False
                    )
                },
                {"digest": get(get(current, "copy", False), "digest", False)},
                {"mode": "test"},
                {
                    "legalReady": binary(
                        "===",
                        get(get(current, "copy", False), "mode", False),
                        "externally_signed",
                    )
                },
                {
                    "participantUids": array(
                        [
                            Spread(
                                construct(
                                    Set,
                                    array(
                                        [
                                            get(auth, "uid", False),
                                            get(
                                                get(current, "agreement", False),
                                                "brokerUid",
                                                False,
                                            ),
                                            Spread(
                                                call(
                                                    get(
                                                        get(
                                                            get(current, "copy", False),
                                                            "people",
                                                            False,
                                                        ),
                                                        "map",
                                                        False,
                                                    ),
                                                    _fn96,
                                                )
                                            ),
                                        ]
                                    ),
                                )
                            )
                        ]
                    )
                },
                {
                    "providerReceipt": (
                        "tk_" + string(call(get(id, "slice", False), 0, 32)) + ""
                    )
                },
                {"status": "creating_order"},
                {"createdAtMs": call(now)},
                {"updatedAtMs": call(now)},
            )
            call(
                get(transaction, "set", False),
                ("rentPaymentIntents/" + string(id) + ""),
                intent,
            )
            call(
                get(transaction, "set", False),
                (
                    "rentPaymentAccounts/"
                    + string(get(current, "accountId", False))
                    + ""
                ),
                obj(
                    get(current, "account", False),
                    {"agreementId": agreementId},
                    {"revision": revision},
                    {"personId": get(get(current, "person", False), "id", False)},
                    {"payerUid": get(auth, "uid", False)},
                    {"mode": "test"},
                    {"pendingIntentId": id},
                    {"updatedAtMs": call(now)},
                ),
            )
            return obj({"intent": intent}, {"create": True})
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn94))
        intent = get(result, "intent", False)
        if truth(get(result, "create", False)):
            try:
                order = await resolve(
                    call(
                        get(provider, "createOrder", False),
                        obj(
                            {"amount": get(intent, "amountPaise", False)},
                            {"currency": "INR"},
                            {"receipt": get(intent, "providerReceipt", False)},
                            {"partial_payment": False},
                            {"notes": obj({"tk_test_intent": id})},
                        ),
                    )
                )
                return obj(
                    (await resolve(call(attachOrder, intent, order))),
                    {"keyId": get(provider, "keyId", False)},
                )
            except Exception as error:
                creation_failed = get(error, "definitive", False) is True

                @async_function
                async def _fn97(transaction=UNDEFINED, *_extra):
                    saved = await resolve(
                        call(
                            get(transaction, "get", False),
                            ("rentPaymentIntents/" + string(id) + ""),
                        )
                    )
                    if truth(unary("!", get(saved, "orderId", False))):
                        call(
                            get(transaction, "update", False),
                            ("rentPaymentIntents/" + string(id) + ""),
                            obj(
                                {
                                    "status": (
                                        "creation_failed"
                                        if truth(
                                            binary(
                                                "===",
                                                creation_failed,
                                                True,
                                            )
                                        )
                                        else "creation_unknown"
                                    )
                                },
                                {"updatedAtMs": call(now)},
                            ),
                        )
                    return UNDEFINED

                (await resolve(call(get(store, "transaction", False), _fn97)))
                raise as_exception(
                    construct(
                        PaymentError,
                        "unavailable",
                        "Order creation could not be confirmed. Check status; do not create another checkout.",
                    )
                )
        if truth(
            (
                binary(
                    ">=",
                    binary("-", call(now), get(intent, "createdAtMs", False)),
                    25000,
                )
                if truth(_v98 := unary("!", get(intent, "orderId", False)))
                else _v98
            )
        ):
            orders = await resolve(
                call(
                    get(provider, "findOrders", False),
                    get(intent, "providerReceipt", False),
                )
            )
            call(
                requireValue,
                binary("<=", get(orders, "length", False), 1),
                "More than one gateway order exists. Contact the team.",
            )
            if truth(binary("===", get(orders, "length", False), 1)):
                return obj(
                    (await resolve(call(attachOrder, intent, get(orders, 0, False)))),
                    {"keyId": get(provider, "keyId", False)},
                )
        return obj(call(summary, intent), {"keyId": get(provider, "keyId", False)})
        return UNDEFINED

    @async_function
    async def _fn99(_arg100=UNDEFINED, *_extra):
        _v101 = _arg100
        intentId = get(_v101, "intentId")
        paymentId = get(_v101, "paymentId")
        signature = get(_v101, "signature")

        def _fn102(transaction=UNDEFINED, *_extra):
            return call(owned, transaction, intentId)
            return UNDEFINED

        _v103 = await resolve(call(get(store, "transaction", False), _fn102))
        intent = get(_v103, "intent")
        call(
            requireValue,
            (
                call(
                    validPaymentSignature,
                    (
                        ""
                        + string(get(intent, "orderId", False))
                        + "|"
                        + string(paymentId)
                        + ""
                    ),
                    signature,
                    get(provider, "keySecret", False),
                )
                if truth(
                    _v106 := (
                        call(
                            get(Regex("^pay_[A-Za-z0-9]+$", ""), "test", False),
                            ("" if nullish(_v104 := paymentId) else _v104),
                        )
                        if truth(_v105 := get(intent, "orderId", False))
                        else _v105
                    )
                )
                else _v106
            ),
            "Gateway confirmation could not be verified. Check payment status.",
            "permission-denied",
        )
        return call(
            settle,
            intent,
            (await resolve(call(get(provider, "payment", False), paymentId))),
        )
        return UNDEFINED

    @async_function
    async def _fn107(_arg108=UNDEFINED, *_extra):
        _v109 = _arg108
        intentId = get(_v109, "intentId")

        def _fn110(transaction=UNDEFINED, *_extra):
            return call(owned, transaction, intentId)
            return UNDEFINED

        _v111 = await resolve(call(get(store, "transaction", False), _fn110))
        intent = get(_v111, "intent")
        if truth(unary("!", get(intent, "orderId", False))):
            result = await resolve(
                call(
                    get(this_value(), "begin", False),
                    obj(
                        {"agreementId": get(intent, "agreementId", False)},
                        {"revision": get(intent, "revision", False)},
                        {"months": get(intent, "months", False)},
                        {"operationId": get(intent, "operationId", False)},
                    ),
                )
            )
            return result
        payments = await resolve(
            call(get(provider, "orderPayments", False), get(intent, "orderId", False))
        )

        def _fn112(payment=UNDEFINED, *_extra):
            return (
                binary("===", get(payment, "captured", False), True)
                if truth(
                    _v113 := binary("===", get(payment, "status", False), "captured")
                )
                else _v113
            )
            return UNDEFINED

        captured = call(get(payments, "filter", False), _fn112)
        call(
            requireValue,
            binary("<=", get(captured, "length", False), 1),
            "More than one captured payment exists. Contact the team.",
        )
        if truth(binary("===", get(captured, "length", False), 1)):
            return call(settle, intent, get(captured, 0, False))
        return obj(call(summary, intent), {"keyId": get(provider, "keyId", False)})
        return UNDEFINED

    @async_function
    async def _fn114(
        rawBody=UNDEFINED,
        signature=UNDEFINED,
        webhookSecret=UNDEFINED,
        eventHeader=UNDEFINED,
        *_extra,
    ):
        call(
            requireValue,
            (
                call(validPaymentSignature, rawBody, signature, webhookSecret)
                if truth(
                    _v116 := (
                        binary(
                            "<=", get(rawBody, "length", False), binary("*", 512, 1024)
                        )
                        if truth(_v115 := call(get(Buffer, "isBuffer", False), rawBody))
                        else _v115
                    )
                )
                else _v116
            ),
            "Invalid webhook signature.",
            "permission-denied",
        )
        event = UNDEFINED
        try:
            (
                event := call(
                    get(JSON, "parse", False),
                    call(get(rawBody, "toString", False), "utf8"),
                )
            )
        except Exception as _error117:
            raise as_exception(
                construct(PaymentError, "invalid-argument", "Invalid webhook body.")
            )
        if truth(
            unary(
                "!",
                call(
                    get(
                        array(["payment.captured", "order.paid", "payment.failed"]),
                        "includes",
                        False,
                    ),
                    get(event, "event", False),
                ),
            )
        ):
            return obj({"ignored": True})
        payment = chain_end(
            get(get(get(event, "payload", False), "payment", True), "entity", True)
        )
        call(
            requireValue,
            (
                call(
                    get(Regex("^pay_[A-Za-z0-9]+$", ""), "test", False),
                    (
                        ""
                        if nullish(_v119 := chain_end(get(payment, "id", True)))
                        else _v119
                    ),
                )
                if truth(
                    _v120 := call(
                        get(Regex("^order_[A-Za-z0-9]+$", ""), "test", False),
                        (
                            ""
                            if nullish(
                                _v118 := chain_end(get(payment, "order_id", True))
                            )
                            else _v118
                        ),
                    )
                )
                else _v120
            ),
            "Invalid payment event.",
            "invalid-argument",
        )

        def _fn121(transaction=UNDEFINED, *_extra):
            return call(
                get(transaction, "get", False),
                ("razorpayTestOrders/" + string(get(payment, "order_id", False)) + ""),
            )
            return UNDEFINED

        mapping = await resolve(call(get(store, "transaction", False), _fn121))
        if truth(unary("!", mapping)):
            return obj({"ignored": True})
        eventId = call(
            hash,
            (
                eventHeader
                if truth(
                    (
                        binary("<=", get(eventHeader, "length", False), 200)
                        if truth(
                            _v122 := binary(
                                "===", unary("typeof", eventHeader), "string"
                            )
                        )
                        else _v122
                    )
                )
                else rawBody
            ),
        )
        path = "razorpayTestEvents/" + string(eventId) + ""

        def _fn123(transaction=UNDEFINED, *_extra):
            return call(get(transaction, "get", False), path)
            return UNDEFINED

        previous = await resolve(call(get(store, "transaction", False), _fn123))
        if truth(previous):
            return obj({"duplicate": True})

        def _fn124(transaction=UNDEFINED, *_extra):
            return call(
                get(transaction, "get", False),
                ("rentPaymentIntents/" + string(get(mapping, "intentId", False)) + ""),
            )
            return UNDEFINED

        intent = await resolve(call(get(store, "transaction", False), _fn124))
        actual = await resolve(
            call(get(provider, "payment", False), get(payment, "id", False))
        )
        result = await resolve(call(settle, intent, actual))

        @async_function
        async def _fn125(transaction=UNDEFINED, *_extra):
            duplicate = await resolve(call(get(transaction, "get", False), path))
            if truth(unary("!", duplicate)):
                call(
                    get(transaction, "set", False),
                    path,
                    obj(
                        {"orderId": get(payment, "order_id", False)},
                        {"paymentId": get(payment, "id", False)},
                        {"event": get(event, "event", False)},
                        {"status": get(result, "status", False)},
                        {"processedAtMs": call(now)},
                    ),
                )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn125)))
        return obj({"processed": True})
        return UNDEFINED

    return obj(
        {"quote": _fn84},
        {"begin": _fn89},
        {"confirm": _fn99},
        {"reconcile": _fn107},
        {"webhook": _fn114},
    )
    return UNDEFINED
