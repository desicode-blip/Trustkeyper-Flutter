"""Python port of tenancy-workflow.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *


def validDate(value=UNDEFINED, *_extra):
    return (
        binary(
            "===",
            call(
                get(
                    call(
                        get(construct(Date, call(dayTime, value)), "toISOString", False)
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
            _v3 := (
                call(get(Number, "isFinite", False), call(dayTime, value))
                if truth(
                    _v2 := (
                        call(
                            get(Regex("^\\d{4}-\\d{2}-\\d{2}$", ""), "test", False),
                            value,
                        )
                        if truth(_v1 := binary("===", unary("typeof", value), "string"))
                        else _v1
                    )
                )
                else _v2
            )
        )
        else _v3
    )
    return UNDEFINED


def monthsAfter(value=UNDEFINED, months=UNDEFINED, *_extra):
    original = construct(Date, call(dayTime, value))
    next = construct(
        Date,
        call(
            get(Date, "UTC", False),
            call(get(original, "getUTCFullYear", False)),
            binary("+", call(get(original, "getUTCMonth", False)), months),
            1,
        ),
    )
    call(
        get(next, "setUTCDate", False),
        call(
            get(Math, "min", False),
            call(get(original, "getUTCDate", False)),
            call(
                get(
                    construct(
                        Date,
                        call(
                            get(Date, "UTC", False),
                            call(get(next, "getUTCFullYear", False)),
                            binary("+", call(get(next, "getUTCMonth", False)), 1),
                            0,
                        ),
                    ),
                    "getUTCDate",
                    False,
                )
            ),
        ),
    )
    return call(get(call(get(next, "toISOString", False)), "slice", False), 0, 10)
    return UNDEFINED


from backend.shared.crypto import createHash, randomInt, randomUUID, timingSafeEqual
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.payments.rent_payments import rentPeriods
from backend.domain.tenancy.move_in_plan import moveInPlan


class TenancyError(DomainError):
    pass


def _fn4(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(TenancyError, code, message))
    return UNDEFINED


requireValue = _fn4


def _fn5(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,100}$", ""), "test", False), value)
        if truth(_v6 := binary("===", unary("typeof", value), "string"))
        else _v6
    )
    return UNDEFINED


safe = _fn5


def _fn7(value=UNDEFINED, *_extra):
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


hash = _fn7


def _fn8(milliseconds=UNDEFINED, *_extra):
    return call(
        get(
            call(
                get(
                    construct(Date, binary("+", milliseconds, binary("*", 330, 60000))),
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


indianDay = _fn8


def _fn9(value=UNDEFINED, *_extra):
    return call(get(Date, "parse", False), ("" + string(value) + "T00:00:00Z"))
    return UNDEFINED


dayTime = _fn9


def createTenancyService(_arg10=UNDEFINED, *_extra):
    _v11 = _arg10
    auth = get(_v11, "auth")
    store = get(_v11, "store")
    _v12 = get(_v11, "now")
    if _v12 is UNDEFINED:
        _v12 = get(Date, "now", False)
    now = _v12
    _v13 = get(_v11, "code")

    def _fn14(*_extra):
        return call(String, call(randomInt, 100000, 1000000))
        return UNDEFINED

    if _v13 is UNDEFINED:
        _v13 = _fn14
    code = _v13
    _v15 = get(_v11, "eventId")
    if _v15 is UNDEFINED:
        _v15 = randomUUID
    eventId = _v15

    @async_function
    async def context(
        transaction=UNDEFINED, input=UNDEFINED, _arg16=UNDEFINED, *_extra
    ):
        if _arg16 is UNDEFINED:
            _arg16 = obj()
        _v17 = _arg16
        _v18 = get(_v17, "rentThroughDate")
        if _v18 is UNDEFINED:
            _v18 = None
        rentThroughDate = _v18

        @async_function
        async def readPayment(id=UNDEFINED, *_extra):
            if truth(unary("!", call(safe, id))):
                return None
            if truth(unary("!", call(get(paymentCache, "has", False), id))):
                call(
                    get(paymentCache, "set", False),
                    id,
                    call(
                        get(transaction, "get", False), ("payments/" + string(id) + "")
                    ),
                )
            return call(get(paymentCache, "get", False), id)
            return UNDEFINED

        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in to open this home.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                call(
                    get(
                        array(["broker", "owner", "tenant", "admin"]), "includes", False
                    ),
                    get(input, "role", False),
                )
                if truth(_v19 := call(safe, get(input, "agreementId", False)))
                else _v19
            ),
            "Choose a linked home and role.",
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
                chain_end(
                    call(
                        get(get(profile, "roles", False), "includes", True),
                        get(input, "role", False),
                    )
                )
                if truth(
                    _v21 := (
                        binary("!==", get(profile, "paused", False), True)
                        if truth(_v20 := profile)
                        else _v20
                    )
                )
                else _v21
            ),
            "This role is unavailable.",
            "permission-denied",
        )
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(get(input, "agreementId", False)) + ""),
            )
        )
        copy = chain_end(get(agreement, "agreementCopy", True))
        call(
            requireValue,
            (
                call(safe, get(agreement, "propertyId", False))
                if truth(_v22 := agreement)
                else _v22
            ),
            "This agreement has no linked property. Ask the team to correct it.",
        )
        property = await resolve(
            call(
                get(transaction, "get", False),
                ("properties/" + string(get(agreement, "propertyId", False)) + ""),
            )
        )
        call(requireValue, property, "The linked property is unavailable.")
        broker = (
            await broker_approved(transaction, get(auth, "uid", False), profile)
            if truth(
                _v25 := (
                    binary(
                        "===",
                        get(property, "brokerUid", False),
                        get(auth, "uid", False),
                    )
                    if truth(
                        _v24 := (
                            binary(
                                "===",
                                get(agreement, "brokerUid", False),
                                get(auth, "uid", False),
                            )
                            if truth(
                                _v23 := binary(
                                    "===", get(input, "role", False), "broker"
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
        admin = binary("===", get(input, "role", False), "admin")

        def _fn27(person=UNDEFINED, *_extra):
            return (
                binary("===", get(person, "phone", False), call(verifiedPhone, auth))
                if truth(
                    _v29 := (
                        binary(
                            "===", get(person, "role", False), get(input, "role", False)
                        )
                        if truth(
                            _v28 := binary(
                                "===",
                                get(person, "uid", False),
                                get(auth, "uid", False),
                            )
                        )
                        else _v28
                    )
                )
                else _v29
            )
            return UNDEFINED

        matches = call(
            get(
                (
                    array([])
                    if nullish(_v26 := chain_end(get(copy, "people", True)))
                    else _v26
                ),
                "filter",
                False,
            ),
            _fn27,
        )
        call(
            requireValue,
            (
                _v32
                if truth(_v32 := (_v30 if truth(_v30 := admin) else broker))
                else (
                    binary("===", get(matches, "length", False), 1)
                    if truth(
                        _v31 := chain_end(
                            call(
                                get(
                                    get(agreement, "participantUids", False),
                                    "includes",
                                    True,
                                ),
                                get(auth, "uid", False),
                            )
                        )
                    )
                    else _v31
                )
            ),
            "This home is not linked to your verified role.",
            "permission-denied",
        )
        snapshot = call(reviewSnapshot, agreement)
        call(
            requireValue,
            (
                call(
                    get(array(["signed_copy_received", "active"]), "includes", False),
                    get(agreement, "status", False),
                )
                if truth(
                    _v35 := (
                        binary(
                            "===",
                            get(copy, "digest", False),
                            call(approvalDigest, snapshot),
                        )
                        if truth(
                            _v34 := (
                                binary(
                                    "===",
                                    get(copy, "revision", False),
                                    get(agreement, "revision", False),
                                )
                                if truth(
                                    _v33 := binary(
                                        "===",
                                        chain_end(get(copy, "mode", True)),
                                        "externally_signed",
                                    )
                                )
                                else _v33
                            )
                        )
                        else _v34
                    )
                )
                else _v35
            ),
            "A completed signed original of the current agreement is required. Demo copies cannot start a tenancy.",
        )

        def _fn36(role=UNDEFINED, *_extra):
            def _fn37(person=UNDEFINED, *_extra):
                def _fn38(link=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(link, "phone", False),
                            get(person, "phone", False),
                        )
                        if truth(
                            _v41 := (
                                call(safe, get(link, "uid", False))
                                if truth(
                                    _v40 := (
                                        binary("===", get(link, "role", False), role)
                                        if truth(
                                            _v39 := binary(
                                                "===",
                                                get(link, "id", False),
                                                get(person, "id", False),
                                            )
                                        )
                                        else _v39
                                    )
                                )
                                else _v40
                            )
                        )
                        else _v41
                    )
                    return UNDEFINED

                return binary(
                    "===",
                    get(
                        call(get(get(copy, "people", False), "filter", False), _fn38),
                        "length",
                        False,
                    ),
                    1,
                )
                return UNDEFINED

            return call(
                get(
                    get(
                        snapshot,
                        (
                            "owners"
                            if truth(binary("===", role, "owner"))
                            else "tenants"
                        ),
                        False,
                    ),
                    "every",
                    False,
                ),
                _fn37,
            )
            return UNDEFINED

        call(
            requireValue,
            call(get(array(["owner", "tenant"]), "every", False), _fn36),
            "Every owner and tenant must be linked to their verified account.",
        )
        state = (
            obj(
                {"version": 0},
                {"revision": get(agreement, "revision", False)},
                {"digest": get(copy, "digest", False)},
                {"phase": "preparing"},
                {"absentItems": obj()},
                {"meters": None},
                {"keys": None},
            )
            if nullish(
                _v42 := (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "tenancies/"
                                + string(get(input, "agreementId", False))
                                + ""
                            ),
                        )
                    )
                )
            )
            else _v42
        )
        call(
            requireValue,
            (
                binary("===", get(state, "digest", False), get(copy, "digest", False))
                if truth(
                    _v43 := binary(
                        "===",
                        get(state, "revision", False),
                        get(agreement, "revision", False),
                    )
                )
                else _v43
            ),
            "The signed agreement changed. Ask the team to reconcile this home.",
        )
        photoIds = array(
            [
                Spread(
                    construct(
                        Set,
                        call(
                            get(Object, "values", False),
                            (
                                obj()
                                if nullish(_v44 := get(state, "photoSlots", False))
                                else _v44
                            ),
                        ),
                    )
                )
            ]
        )
        call(
            requireValue,
            (
                call(get(photoIds, "every", False), safe)
                if truth(_v45 := binary("<=", get(photoIds, "length", False), 250))
                else _v45
            ),
            "The move-in evidence index needs team reconciliation.",
        )

        @async_function
        async def _fn46(id=UNDEFINED, *_extra):
            photo = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "properties/"
                        + string(get(agreement, "propertyId", False))
                        + "/photoChecks/"
                        + string(id)
                        + ""
                    ),
                )
            )
            return obj(photo, {"id": id}) if truth(photo) else None
            return UNDEFINED

        photos = call(
            get(
                (
                    await resolve(
                        call(
                            get(Promise, "all", False),
                            call(get(photoIds, "map", False), _fn46),
                        )
                    )
                ),
                "filter",
                False,
            ),
            Boolean,
        )

        def _fn47(photo=UNDEFINED, *_extra):
            return (
                unary(
                    "!",
                    call(
                        get(array(["flagged", "rejected"]), "includes", False),
                        get(photo, "status", False),
                    ),
                )
                if truth(
                    _v52 := (
                        get(photo, "file", False)
                        if truth(
                            _v51 := (
                                binary("===", get(photo, "actorRole", False), "broker")
                                if truth(
                                    _v50 := (
                                        binary(
                                            "===",
                                            get(photo, "createdBy", False),
                                            get(agreement, "brokerUid", False),
                                        )
                                        if truth(
                                            _v49 := (
                                                binary(
                                                    "===",
                                                    get(photo, "revision", False),
                                                    get(agreement, "revision", False),
                                                )
                                                if truth(
                                                    _v48 := binary(
                                                        "===",
                                                        get(
                                                            photo, "agreementId", False
                                                        ),
                                                        get(
                                                            input, "agreementId", False
                                                        ),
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
            return UNDEFINED

        matching = call(get(photos, "filter", False), _fn47)
        plan = call(moveInPlan, agreement, get(state, "roomConfiguration", False))

        def _fn53(room=UNDEFINED, *_extra):
            def _fn54(item=UNDEFINED, *_extra):
                def _fn55(photo=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===", get(photo, "itemId", False), get(item, "id", False)
                        )
                        if truth(
                            _v56 := binary(
                                "===", get(photo, "purpose", False), "move_in"
                            )
                        )
                        else _v56
                    )
                    return UNDEFINED

                return obj(
                    item,
                    {
                        "checkId": (
                            None
                            if nullish(
                                _v57 := chain_end(
                                    get(
                                        call(get(matching, "find", False), _fn55),
                                        "id",
                                        True,
                                    )
                                )
                            )
                            else _v57
                        )
                    },
                    {
                        "absentReason": (
                            None
                            if nullish(
                                _v58 := get(
                                    get(state, "absentItems", False),
                                    get(item, "id", False),
                                    False,
                                )
                            )
                            else _v58
                        )
                    },
                )
                return UNDEFINED

            return obj(
                room,
                {"items": call(get(get(room, "items", False), "map", False), _fn54)},
            )
            return UNDEFINED

        rows = call(get(plan, "map", False), _fn53)

        def _fn60(room=UNDEFINED, *_extra):
            def _fn61(item=UNDEFINED, *_extra):
                return (
                    _v63
                    if truth(_v63 := get(item, "checkId", False))
                    else (
                        get(item, "absentReason", False)
                        if truth(_v62 := get(item, "optional", False))
                        else _v62
                    )
                )
                return UNDEFINED

            return call(get(get(room, "items", False), "every", False), _fn61)
            return UNDEFINED

        photoComplete = (
            call(get(rows, "every", False), _fn60)
            if truth(
                _v64 := (
                    binary(">", get(rows, "length", False), 0)
                    if truth(
                        _v59 := call(Boolean, get(state, "roomConfiguration", False))
                    )
                    else _v59
                )
            )
            else _v64
        )
        paymentRows = array([])
        rentRows = array([])
        paymentCache = construct(Map)
        for _item65 in iterable(get(snapshot, "tenants", False)):
            person = _item65
            accountId = call(
                hash,
                array(
                    [
                        "live",
                        get(input, "agreementId", False),
                        get(agreement, "revision", False),
                        get(person, "id", False),
                    ]
                ),
            )
            account = await resolve(
                call(
                    get(transaction, "get", False),
                    ("rentPaymentAccounts/" + string(accountId) + ""),
                )
            )
            payment = await resolve(
                call(readPayment, chain_end(get(account, "firstPaymentId", True)))
            )
            periods = call(rentPeriods, snapshot, get(person, "id", False))
            month = (
                (
                    get(get(periods, 0, False), "month", False)
                    if truth(
                        binary(
                            "<",
                            call(get(call(indianDay, call(now)), "slice", False), 0, 7),
                            get(get(periods, 0, False), "month", False),
                        )
                    )
                    else call(get(call(indianDay, call(now)), "slice", False), 0, 7)
                )
                if nullish(_v66 := chain_end(get(account, "firstPaymentMonth", True)))
                else _v66
            )

            def _fn67(period=UNDEFINED, *_extra):
                return binary("===", get(period, "month", False), month)
                return UNDEFINED

            period = call(get(periods, "find", False), _fn67)

            def _fn68(link=UNDEFINED, *_extra):
                return (
                    binary("===", get(link, "role", False), "tenant")
                    if truth(
                        _v69 := binary(
                            "===", get(link, "id", False), get(person, "id", False)
                        )
                    )
                    else _v69
                )
                return UNDEFINED

            linked = call(get(get(copy, "people", False), "find", False), _fn68)

            def _fn80(line=UNDEFINED, *_extra):
                return (
                    binary(
                        "===",
                        get(line, "totalPaise", False),
                        chain_end(get(period, "totalPaise", True)),
                    )
                    if truth(_v81 := binary("===", get(line, "month", False), month))
                    else _v81
                )
                return UNDEFINED

            def _fn83(total=UNDEFINED, line=UNDEFINED, *_extra):
                return binary("+", total, get(line, "totalPaise", False))
                return UNDEFINED

            paid = (
                binary(
                    "===",
                    (
                        0
                        if nullish(_v85 := get(payment, "refundedPaise", False))
                        else _v85
                    ),
                    0,
                )
                if truth(
                    _v86 := (
                        binary(
                            "===",
                            get(payment, "amountPaise", False),
                            binary(
                                "+",
                                get(payment, "depositPaise", False),
                                call(
                                    get(get(payment, "lines", False), "reduce", False),
                                    _fn83,
                                    0,
                                ),
                            ),
                        )
                        if truth(
                            _v84 := (
                                chain_end(
                                    call(
                                        get(get(payment, "lines", False), "some", True),
                                        _fn80,
                                    )
                                )
                                if truth(
                                    _v82 := (
                                        binary(
                                            "===",
                                            get(payment, "depositPaise", False),
                                            get(person, "depositSharePaise", False),
                                        )
                                        if truth(
                                            _v79 := (
                                                binary(
                                                    "===",
                                                    get(payment, "payerUid", False),
                                                    get(linked, "uid", False),
                                                )
                                                if truth(
                                                    _v78 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                payment,
                                                                "revision",
                                                                False,
                                                            ),
                                                            get(
                                                                agreement,
                                                                "revision",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v77 := (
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
                                                                    _v76 := (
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
                                                                            _v75 := (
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
                                                                                    _v74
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
                                                                                            _v73
                                                                                            := (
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
                                                                                                    _v72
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
                                                                                                            _v71
                                                                                                            := (
                                                                                                                chain_end(
                                                                                                                    call(
                                                                                                                        get(
                                                                                                                            get(
                                                                                                                                account,
                                                                                                                                "paidMonths",
                                                                                                                                False,
                                                                                                                            ),
                                                                                                                            "includes",
                                                                                                                            True,
                                                                                                                        ),
                                                                                                                        month,
                                                                                                                    )
                                                                                                                )
                                                                                                                if truth(
                                                                                                                    _v70
                                                                                                                    := binary(
                                                                                                                        "===",
                                                                                                                        chain_end(
                                                                                                                            get(
                                                                                                                                account,
                                                                                                                                "depositPaid",
                                                                                                                                True,
                                                                                                                            )
                                                                                                                        ),
                                                                                                                        True,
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
                                                                                        else _v73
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
                                                        )
                                                        else _v77
                                                    )
                                                )
                                                else _v78
                                            )
                                        )
                                        else _v79
                                    )
                                )
                                else _v82
                            )
                        )
                        else _v84
                    )
                )
                else _v86
            )
            call(
                get(paymentRows, "push", False),
                obj(
                    {"personId": get(person, "id", False)},
                    {"uid": get(linked, "uid", False)},
                    {"name": get(person, "name", False)},
                    {"month": month},
                    {
                        "amountPaise": (
                            binary(
                                "+",
                                get(period, "totalPaise", False),
                                get(person, "depositSharePaise", False),
                            )
                            if truth(period)
                            else None
                        )
                    },
                    {"paid": call(Boolean, paid)},
                ),
            )
            rentThrough = (
                rentThroughDate
                if truth(
                    (
                        binary("<", rentThroughDate, call(indianDay, call(now)))
                        if truth(_v87 := call(validDate, rentThroughDate))
                        else _v87
                    )
                )
                else call(indianDay, call(now))
            )

            def _fn88(period=UNDEFINED, *_extra):
                return binary("<=", get(period, "from", False), rentThrough)
                return UNDEFINED

            duePeriods = call(get(periods, "filter", False), _fn88)
            unpaid = None
            for _item89 in iterable(duePeriods):
                duePeriod = _item89
                paidId = chain_end(
                    get(
                        get(account, "paymentIdsByMonth", True),
                        get(duePeriod, "month", False),
                        True,
                    )
                )
                capture = (
                    payment
                    if truth(
                        (
                            paid
                            if truth(
                                _v90 := binary(
                                    "===", get(duePeriod, "month", False), month
                                )
                            )
                            else _v90
                        )
                    )
                    else (await resolve(call(readPayment, paidId)))
                )

                def _fn91(line=UNDEFINED, *_extra):
                    return binary(
                        "===", get(line, "month", False), get(duePeriod, "month", False)
                    )
                    return UNDEFINED

                line = chain_end(
                    call(get(get(capture, "lines", True), "find", True), _fn91)
                )

                def _fn101(total=UNDEFINED, item=UNDEFINED, *_extra):
                    return binary("+", total, get(item, "totalPaise", False))
                    return UNDEFINED

                verified = (
                    binary(
                        "===",
                        (
                            0
                            if nullish(_v103 := get(capture, "refundedPaise", False))
                            else _v103
                        ),
                        0,
                    )
                    if truth(
                        _v104 := (
                            binary(
                                "===",
                                get(capture, "amountPaise", False),
                                binary(
                                    "+",
                                    (
                                        0
                                        if nullish(
                                            _v100 := get(capture, "depositPaise", False)
                                        )
                                        else _v100
                                    ),
                                    call(
                                        get(
                                            get(capture, "lines", False),
                                            "reduce",
                                            False,
                                        ),
                                        _fn101,
                                        0,
                                    ),
                                ),
                            )
                            if truth(
                                _v102 := (
                                    binary(
                                        "===",
                                        chain_end(get(line, "totalPaise", True)),
                                        get(duePeriod, "totalPaise", False),
                                    )
                                    if truth(
                                        _v99 := (
                                            binary(
                                                "===",
                                                get(capture, "payerUid", False),
                                                get(linked, "uid", False),
                                            )
                                            if truth(
                                                _v98 := (
                                                    binary(
                                                        "===",
                                                        get(capture, "revision", False),
                                                        get(
                                                            agreement, "revision", False
                                                        ),
                                                    )
                                                    if truth(
                                                        _v97 := (
                                                            binary(
                                                                "===",
                                                                get(
                                                                    capture,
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
                                                                _v96 := (
                                                                    binary(
                                                                        "===",
                                                                        get(
                                                                            capture,
                                                                            "captured",
                                                                            False,
                                                                        ),
                                                                        True,
                                                                    )
                                                                    if truth(
                                                                        _v95 := (
                                                                            binary(
                                                                                "===",
                                                                                get(
                                                                                    capture,
                                                                                    "providerVerified",
                                                                                    False,
                                                                                ),
                                                                                True,
                                                                            )
                                                                            if truth(
                                                                                _v94
                                                                                := (
                                                                                    binary(
                                                                                        "===",
                                                                                        get(
                                                                                            capture,
                                                                                            "status",
                                                                                            False,
                                                                                        ),
                                                                                        "paid",
                                                                                    )
                                                                                    if truth(
                                                                                        _v93
                                                                                        := (
                                                                                            binary(
                                                                                                "===",
                                                                                                get(
                                                                                                    capture,
                                                                                                    "currency",
                                                                                                    False,
                                                                                                ),
                                                                                                "INR",
                                                                                            )
                                                                                            if truth(
                                                                                                _v92
                                                                                                := binary(
                                                                                                    "===",
                                                                                                    chain_end(
                                                                                                        get(
                                                                                                            capture,
                                                                                                            "mode",
                                                                                                            True,
                                                                                                        )
                                                                                                    ),
                                                                                                    "live",
                                                                                                )
                                                                                            )
                                                                                            else _v92
                                                                                        )
                                                                                    )
                                                                                    else _v93
                                                                                )
                                                                            )
                                                                            else _v94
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
                                        )
                                    )
                                    else _v99
                                )
                            )
                            else _v102
                        )
                    )
                    else _v104
                )
                if truth(unary("!", verified)):
                    (unpaid := duePeriod)
                    break
            followUpPath = (
                (
                    "tenancies/"
                    + string(get(input, "agreementId", False))
                    + "/rentFollowUps/"
                    + string(
                        call(
                            hash,
                            array(
                                [
                                    get(agreement, "revision", False),
                                    get(person, "id", False),
                                    get(unpaid, "month", False),
                                ]
                            ),
                        )
                    )
                    + ""
                )
                if truth(unpaid)
                else None
            )
            followUp = (
                (await resolve(call(get(transaction, "get", False), followUpPath)))
                if truth(followUpPath)
                else None
            )
            dueDate = (
                call(
                    get(
                        call(
                            get(
                                construct(
                                    Date,
                                    call(
                                        get(Math, "max", False),
                                        call(
                                            dayTime,
                                            (
                                                ""
                                                + string(get(unpaid, "month", False))
                                                + "-"
                                                + string(
                                                    call(
                                                        get(
                                                            call(
                                                                String,
                                                                get(
                                                                    snapshot,
                                                                    "rentDueDay",
                                                                    False,
                                                                ),
                                                            ),
                                                            "padStart",
                                                            False,
                                                        ),
                                                        2,
                                                        "0",
                                                    )
                                                )
                                                + ""
                                            ),
                                        ),
                                        (
                                            0
                                            if truth(
                                                call(
                                                    get(
                                                        get(unpaid, "from", False),
                                                        "endsWith",
                                                        False,
                                                    ),
                                                    "-01",
                                                )
                                            )
                                            else binary(
                                                "+",
                                                call(
                                                    dayTime, get(unpaid, "from", False)
                                                ),
                                                binary("*", 5, 86400000),
                                            )
                                        ),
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
                )
                if truth(unpaid)
                else None
            )
            deadline = (
                dueDate
                if nullish(
                    _v105 := chain_end(
                        get(get(followUp, "extension", True), "date", True)
                    )
                )
                else _v105
            )
            daysLate = (
                call(
                    get(Math, "max", False),
                    0,
                    call(
                        get(Math, "floor", False),
                        binary(
                            "/",
                            binary(
                                "-",
                                call(dayTime, call(indianDay, call(now))),
                                call(dayTime, deadline),
                            ),
                            86400000,
                        ),
                    ),
                )
                if truth(unpaid)
                else 0
            )
            call(
                get(rentRows, "push", False),
                obj(
                    {"personId": get(person, "id", False)},
                    {"uid": get(linked, "uid", False)},
                    {"name": get(person, "name", False)},
                    {"phone": get(person, "phone", False)},
                    {
                        "month": (
                            None
                            if nullish(
                                _v107 := (
                                    chain_end(
                                        get(
                                            call(
                                                get(duePeriods, "at", False),
                                                unary("-", 1),
                                            ),
                                            "month",
                                            True,
                                        )
                                    )
                                    if nullish(
                                        _v106 := chain_end(get(unpaid, "month", True))
                                    )
                                    else _v106
                                )
                            )
                            else _v107
                        )
                    },
                    {
                        "amountPaise": (
                            0
                            if nullish(
                                _v108 := chain_end(get(unpaid, "totalPaise", True))
                            )
                            else _v108
                        )
                    },
                    {"status": ("unpaid" if truth(unpaid) else "paid")},
                    {"dueDate": dueDate},
                    {"deadline": deadline},
                    {"daysLate": daysLate},
                    {"lateFeePaise": 0},
                    {
                        "manualNoticeReviewRequired": call(
                            Boolean,
                            (
                                binary(">=", daysLate, 30)
                                if truth(_v109 := unpaid)
                                else _v109
                            ),
                        )
                    },
                    {"followUp": (None if nullish(_v110 := followUp) else _v110)},
                    {"followUpPath": followUpPath},
                ),
            )

        def _fn111(person=UNDEFINED, *_extra):
            return get(person, "paid", False)
            return UNDEFINED

        moneyComplete = (
            call(get(paymentRows, "every", False), _fn111)
            if truth(_v112 := binary(">", get(paymentRows, "length", False), 0))
            else _v112
        )

        def _fn113(kind=UNDEFINED, *_extra):
            meter = get(get(state, "meters", False), kind, False)

            def _fn114(photo=UNDEFINED, *_extra):
                return (
                    binary("===", get(photo, "itemId", False), kind)
                    if truth(
                        _v116 := (
                            binary("===", get(photo, "purpose", False), "move_in_meter")
                            if truth(
                                _v115 := binary(
                                    "===",
                                    get(photo, "id", False),
                                    get(meter, "checkId", False),
                                )
                            )
                            else _v115
                        )
                    )
                    else _v116
                )
                return UNDEFINED

            return (
                call(get(matching, "some", False), _fn114)
                if truth(_v117 := meter)
                else _v117
            )
            return UNDEFINED

        def _fn119(photo=UNDEFINED, *_extra):
            return (
                binary("===", get(photo, "itemId", False), "gas")
                if truth(
                    _v121 := (
                        binary("===", get(photo, "purpose", False), "move_in_meter")
                        if truth(
                            _v120 := binary(
                                "===",
                                get(photo, "id", False),
                                chain_end(
                                    get(
                                        get(get(state, "meters", False), "gas", False),
                                        "checkId",
                                        True,
                                    )
                                ),
                            )
                        )
                        else _v120
                    )
                )
                else _v121
            )
            return UNDEFINED

        meterComplete = (
            (
                _v122
                if truth(
                    _v122 := binary(
                        "===", get(get(state, "meters", False), "noGas", False), True
                    )
                )
                else call(get(matching, "some", False), _fn119)
            )
            if truth(
                _v123 := (
                    call(get(array(["electricity", "water"]), "every", False), _fn113)
                    if truth(_v118 := get(state, "meters", False))
                    else _v118
                )
            )
            else _v123
        )
        gate = (
            (
                _v128
                if truth(_v128 := unary("!", get(property, "activeAgreementId", False)))
                else binary(
                    "===",
                    get(property, "activeAgreementId", False),
                    get(input, "agreementId", False),
                )
            )
            if truth(
                _v129 := (
                    binary(
                        "<=",
                        call(indianDay, call(now)),
                        call(
                            get(get(snapshot, "endDateISO", False), "slice", False),
                            0,
                            10,
                        ),
                    )
                    if truth(
                        _v127 := (
                            binary(
                                ">=",
                                call(indianDay, call(now)),
                                call(
                                    get(
                                        get(snapshot, "startDateISO", False),
                                        "slice",
                                        False,
                                    ),
                                    0,
                                    10,
                                ),
                            )
                            if truth(
                                _v126 := (
                                    call(Boolean, meterComplete)
                                    if truth(
                                        _v125 := (
                                            photoComplete
                                            if truth(_v124 := moneyComplete)
                                            else _v124
                                        )
                                    )
                                    else _v125
                                )
                            )
                            else _v126
                        )
                    )
                    else _v127
                )
            )
            else _v129
        )
        return obj(
            {"agreement": agreement},
            {"property": property},
            {"snapshot": snapshot},
            {"copy": copy},
            {"state": state},
            {"broker": broker},
            {"admin": admin},
            {"person": get(matches, 0, False)},
            {"rows": rows},
            {"matching": matching},
            {"moneyComplete": moneyComplete},
            {"photoComplete": photoComplete},
            {"meterComplete": call(Boolean, meterComplete)},
            {"paymentRows": paymentRows},
            {"rentRows": rentRows},
            {"gate": gate},
            {"role": get(input, "role", False)},
            {"agreementId": get(input, "agreementId", False)},
        )
        return UNDEFINED

    def summary(current=UNDEFINED, *_extra):
        _v130 = current
        state = get(_v130, "state")

        def _fn141(_arg142=UNDEFINED, *_extra):
            _v143 = _arg142
            followUpPath = get(_v143, "followUpPath")
            row = object_without(_v143, ["followUpPath"])
            return row
            return UNDEFINED

        return obj(
            {"agreementId": get(current, "agreementId", False)},
            {"propertyId": get(get(current, "agreement", False), "propertyId", False)},
            {"address": get(get(current, "snapshot", False), "propertyAddress", False)},
            {"role": get(current, "role", False)},
            {"revision": get(get(current, "agreement", False), "revision", False)},
            {"version": get(state, "version", False)},
            {"phase": get(state, "phase", False)},
            {
                "startDate": call(
                    get(
                        get(get(current, "snapshot", False), "startDateISO", False),
                        "slice",
                        False,
                    ),
                    0,
                    10,
                )
            },
            {
                "endDate": call(
                    get(
                        get(get(current, "snapshot", False), "endDateISO", False),
                        "slice",
                        False,
                    ),
                    0,
                    10,
                )
            },
            {"today": call(indianDay, call(now))},
            {"canEdit": get(current, "broker", False)},
            {"moneyComplete": get(current, "moneyComplete", False)},
            {"photoComplete": get(current, "photoComplete", False)},
            {"meterComplete": get(current, "meterComplete", False)},
            {
                "canHandOver": (
                    binary("!==", get(state, "phase", False), "active")
                    if truth(
                        _v132 := (
                            get(current, "gate", False)
                            if truth(_v131 := get(current, "broker", False))
                            else _v131
                        )
                    )
                    else _v132
                )
            },
            {"payments": get(current, "paymentRows", False)},
            {"rooms": get(current, "rows", False)},
            {"meters": get(state, "meters", False)},
            {"keys": get(state, "keys", False)},
            {
                "challenge": (
                    obj(
                        {"id": get(get(state, "challenge", False), "id", False)},
                        {
                            "personId": get(
                                get(state, "challenge", False), "personId", False
                            )
                        },
                        {"name": get(get(state, "challenge", False), "name", False)},
                        {
                            "expiresAtMs": get(
                                get(state, "challenge", False), "expiresAtMs", False
                            )
                        },
                    )
                    if truth(get(state, "challenge", False))
                    else None
                )
            },
            {
                "canIssueCode": (
                    binary(
                        "===",
                        chain_end(
                            get(get(state, "challenge", False), "personId", True)
                        ),
                        get(get(current, "person", False), "id", False),
                    )
                    if truth(
                        _v135 := (
                            binary("!==", get(state, "phase", False), "active")
                            if truth(
                                _v134 := (
                                    get(current, "gate", False)
                                    if truth(
                                        _v133 := binary(
                                            "===", get(current, "role", False), "tenant"
                                        )
                                    )
                                    else _v133
                                )
                            )
                            else _v134
                        )
                    )
                    else _v135
                )
            },
            {
                "myPersonId": (
                    None
                    if nullish(
                        _v136 := chain_end(
                            get(get(current, "person", False), "id", True)
                        )
                    )
                    else _v136
                )
            },
            {
                "movedInAtMs": (
                    None
                    if nullish(_v137 := get(state, "movedInAtMs", False))
                    else _v137
                )
            },
            {
                "nextInspectionDate": (
                    None
                    if nullish(_v138 := get(state, "nextInspectionDate", False))
                    else _v138
                )
            },
            {
                "notice": (
                    None if nullish(_v139 := get(state, "notice", False)) else _v139
                )
            },
            {
                "earliestMoveOutDate": call(
                    monthsAfter,
                    call(indianDay, call(now)),
                    get(get(current, "snapshot", False), "noticeMonths", False),
                )
            },
            {
                "lockInEnds": call(
                    monthsAfter,
                    call(
                        get(
                            get(get(current, "snapshot", False), "startDateISO", False),
                            "slice",
                            False,
                        ),
                        0,
                        10,
                    ),
                    get(get(current, "snapshot", False), "lockInMonths", False),
                )
            },
            {
                "noticeMonths": get(
                    get(current, "snapshot", False), "noticeMonths", False
                )
            },
            {
                "roomConfiguration": (
                    None
                    if nullish(_v140 := get(state, "roomConfiguration", False))
                    else _v140
                )
            },
            {"rent": call(get(get(current, "rentRows", False), "map", False), _fn141)},
        )
        return UNDEFINED

    def requireBroker(current=UNDEFINED, *_extra):
        call(
            requireValue,
            get(current, "broker", False),
            "Only the approved linked property agent can record this handover.",
            "permission-denied",
        )
        return UNDEFINED

    @async_function
    async def _fn144(input=UNDEFINED, *_extra):
        @async_function
        async def _fn145(transaction=UNDEFINED, *_extra):
            return call(summary, (await resolve(call(context, transaction, input))))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn145)
        return UNDEFINED

    @async_function
    async def _fn146(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(
                        array(
                            [
                                "rooms",
                                "meters",
                                "absent",
                                "keys",
                                "confirm",
                                "notice",
                                "rent_call",
                                "rent_promise",
                                "rent_extension",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
                if truth(
                    _v150 := (
                        binary(">=", get(input, "version", False), 0)
                        if truth(
                            _v149 := (
                                call(
                                    get(Number, "isSafeInteger", False),
                                    get(input, "version", False),
                                )
                                if truth(
                                    _v148 := call(
                                        get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                                        (
                                            ""
                                            if nullish(
                                                _v147 := get(
                                                    input, "operationId", False
                                                )
                                            )
                                            else _v147
                                        ),
                                    )
                                )
                                else _v148
                            )
                        )
                        else _v149
                    )
                )
                else _v150
            ),
            "Choose a saved action and version.",
            "invalid-argument",
        )
        operationPath = (
            "tenancyOperations/"
            + string(
                call(
                    hash,
                    array(
                        [
                            chain_end(get(auth, "uid", True)),
                            get(input, "agreementId", False),
                            get(input, "operationId", False),
                        ]
                    ),
                )
            )
            + ""
        )
        fingerprint = call(
            hash,
            array(
                [
                    get(input, "role", False),
                    get(input, "action", False),
                    get(input, "version", False),
                    get(input, "payload", False),
                ]
            ),
        )

        @async_function
        async def _fn151(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, input))
            previous = await resolve(
                call(get(transaction, "get", False), operationPath)
            )
            limitPath = (
                "keyHandoverLimits/"
                + string(
                    call(
                        hash,
                        array(
                            [
                                get(current, "agreementId", False),
                                get(
                                    get(current, "agreement", False), "revision", False
                                ),
                            ]
                        ),
                    )
                )
                + ""
            )
            limit = (
                (await resolve(call(get(transaction, "get", False), limitPath)))
                if truth(
                    call(
                        get(array(["keys", "confirm"]), "includes", False),
                        get(input, "action", False),
                    )
                )
                else None
            )
            if truth(previous):
                call(
                    requireValue,
                    binary("===", get(previous, "fingerprint", False), fingerprint),
                    "Retry this exact action, not a different form.",
                    "aborted",
                )
                return call(summary, current)
            call(
                requireValue,
                binary(
                    "===",
                    get(get(current, "state", False), "version", False),
                    get(input, "version", False),
                ),
                "This home changed on another device. Refresh before saving.",
                "aborted",
            )
            payload = obj() if nullish(_v152 := get(input, "payload", False)) else _v152
            patch = UNDEFINED
            challengeWrite = UNDEFINED
            wrongCode = UNDEFINED
            followUpWrite = UNDEFINED
            if truth(
                call(
                    get(
                        array(["rooms", "meters", "absent", "keys", "confirm"]),
                        "includes",
                        False,
                    ),
                    get(input, "action", False),
                )
            ):
                call(requireBroker, current)
                call(
                    requireValue,
                    binary(
                        "!==",
                        get(get(current, "state", False), "phase", False),
                        "active",
                    ),
                    "The completed handover cannot be edited.",
                )
            if truth(binary("===", get(input, "action", False), "rooms")):
                call(
                    requireValue,
                    (
                        binary(
                            "===", get(payload, "confirmedPhysicalLayout", False), True
                        )
                        if truth(
                            _v159 := (
                                binary(
                                    "===",
                                    unary("typeof", get(payload, "balcony", False)),
                                    "boolean",
                                )
                                if truth(
                                    _v158 := (
                                        binary(
                                            "<=", get(payload, "washrooms", False), 9
                                        )
                                        if truth(
                                            _v157 := (
                                                binary(
                                                    ">=",
                                                    get(payload, "washrooms", False),
                                                    1,
                                                )
                                                if truth(
                                                    _v156 := (
                                                        call(
                                                            get(
                                                                Number,
                                                                "isInteger",
                                                                False,
                                                            ),
                                                            get(
                                                                payload,
                                                                "washrooms",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v155 := (
                                                                binary(
                                                                    "<=",
                                                                    get(
                                                                        payload,
                                                                        "bedrooms",
                                                                        False,
                                                                    ),
                                                                    9,
                                                                )
                                                                if truth(
                                                                    _v154 := (
                                                                        binary(
                                                                            ">=",
                                                                            get(
                                                                                payload,
                                                                                "bedrooms",
                                                                                False,
                                                                            ),
                                                                            0,
                                                                        )
                                                                        if truth(
                                                                            _v153
                                                                            := call(
                                                                                get(
                                                                                    Number,
                                                                                    "isInteger",
                                                                                    False,
                                                                                ),
                                                                                get(
                                                                                    payload,
                                                                                    "bedrooms",
                                                                                    False,
                                                                                ),
                                                                            )
                                                                        )
                                                                        else _v153
                                                                    )
                                                                )
                                                                else _v154
                                                            )
                                                        )
                                                        else _v155
                                                    )
                                                )
                                                else _v156
                                            )
                                        )
                                        else _v157
                                    )
                                )
                                else _v158
                            )
                        )
                        else _v159
                    ),
                    "Confirm the actual bedrooms, washrooms and balcony at this home.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    binary(
                        "===",
                        get(
                            call(
                                get(Object, "keys", False),
                                (
                                    obj()
                                    if nullish(
                                        _v160 := get(
                                            get(current, "state", False),
                                            "photoSlots",
                                            False,
                                        )
                                    )
                                    else _v160
                                ),
                            ),
                            "length",
                            False,
                        ),
                        0,
                    ),
                    "The room plan is frozen once move-in evidence is received. Contact support to correct it.",
                )
                (
                    patch := obj(
                        {
                            "roomConfiguration": obj(
                                {"bedrooms": get(payload, "bedrooms", False)},
                                {"washrooms": get(payload, "washrooms", False)},
                                {"balcony": get(payload, "balcony", False)},
                            )
                        },
                        {"roomPlanConfirmedBy": get(auth, "uid", False)},
                        {"roomPlanConfirmedAtMs": call(now)},
                        {"challenge": None},
                    )
                )
            if truth(binary("===", get(input, "action", False), "absent")):

                def _fn161(room=UNDEFINED, *_extra):
                    return get(room, "items", False)
                    return UNDEFINED

                def _fn162(item=UNDEFINED, *_extra):
                    return binary(
                        "===", get(item, "id", False), get(payload, "itemId", False)
                    )
                    return UNDEFINED

                item = call(
                    get(
                        call(
                            get(get(current, "rows", False), "flatMap", False), _fn161
                        ),
                        "find",
                        False,
                    ),
                    _fn162,
                )
                call(
                    requireValue,
                    (
                        (
                            _v165
                            if truth(
                                _v165 := binary(
                                    "===", get(payload, "clear", False), True
                                )
                            )
                            else (
                                binary(
                                    "<=",
                                    get(get(payload, "reason", False), "length", False),
                                    500,
                                )
                                if truth(
                                    _v164 := (
                                        binary(
                                            ">=",
                                            get(
                                                call(
                                                    get(
                                                        get(payload, "reason", False),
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
                                            _v163 := binary(
                                                "===",
                                                unary(
                                                    "typeof",
                                                    get(payload, "reason", False),
                                                ),
                                                "string",
                                            )
                                        )
                                        else _v163
                                    )
                                )
                                else _v164
                            )
                        )
                        if truth(_v166 := chain_end(get(item, "optional", True)))
                        else _v166
                    ),
                    "Only an optional item can be marked not present; explain what is absent.",
                    "invalid-argument",
                )
                absentItems = obj(
                    get(get(current, "state", False), "absentItems", False)
                )
                if truth(binary("===", get(payload, "clear", False), True)):
                    delete(absentItems, get(payload, "itemId", False))
                else:
                    assign(
                        absentItems,
                        get(payload, "itemId", False),
                        call(get(get(payload, "reason", False), "trim", False)),
                        "=",
                    )
                (patch := obj({"absentItems": absentItems}, {"challenge": None}))
            if truth(binary("===", get(input, "action", False), "meters")):
                meters = obj(
                    {"noGas": binary("===", get(payload, "noGas", False), True)}
                )
                for _item167 in iterable(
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
                    kind = _item167
                    meter = get(payload, kind, False)

                    def _fn170(photo=UNDEFINED, *_extra):
                        return (
                            binary("===", get(photo, "itemId", False), kind)
                            if truth(
                                _v172 := (
                                    binary(
                                        "===",
                                        get(photo, "purpose", False),
                                        "move_in_meter",
                                    )
                                    if truth(
                                        _v171 := binary(
                                            "===",
                                            get(photo, "id", False),
                                            get(meter, "checkId", False),
                                        )
                                    )
                                    else _v171
                                )
                            )
                            else _v172
                        )
                        return UNDEFINED

                    call(
                        requireValue,
                        (
                            call(
                                get(get(current, "matching", False), "some", False),
                                _fn170,
                            )
                            if truth(
                                _v173 := (
                                    call(
                                        get(
                                            Regex("^\\d{1,12}(?:\\.\\d{1,3})?$", ""),
                                            "test",
                                            False,
                                        ),
                                        get(meter, "reading", False),
                                    )
                                    if truth(
                                        _v169 := (
                                            binary(
                                                "===",
                                                unary(
                                                    "typeof",
                                                    get(meter, "reading", False),
                                                ),
                                                "string",
                                            )
                                            if truth(_v168 := meter)
                                            else _v168
                                        )
                                    )
                                    else _v169
                                )
                            )
                            else _v173
                        ),
                        (
                            "Add a new "
                            + string(kind)
                            + " meter photo and a valid reading."
                        ),
                        "invalid-argument",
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
                (patch := obj({"meters": meters}, {"challenge": None}))
            if truth(binary("===", get(input, "action", False), "keys")):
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
                    "Key confirmation is locked for 15 minutes after five incorrect codes.",
                )
                call(
                    requireValue,
                    (
                        _v175
                        if truth(
                            _v175 := unary(
                                "!",
                                get(get(current, "state", False), "challenge", False),
                            )
                        )
                        else binary(
                            ">=",
                            binary(
                                "-",
                                call(now),
                                get(
                                    get(
                                        get(current, "state", False), "challenge", False
                                    ),
                                    "createdAtMs",
                                    False,
                                ),
                            ),
                            30000,
                        )
                    ),
                    "Wait 30 seconds before preparing another key confirmation.",
                    "resource-exhausted",
                )
                call(
                    requireValue,
                    get(current, "gate", False),
                    "Keys require the current signed original, every tenant’s LIVE captured payment, room records and meters on move-in day. TEST payments do not release keys.",
                )
                kinds = array(["mainDoor", "bedrooms", "letterBox", "parkingCard"])

                def _fn177(kind=UNDEFINED, *_extra):
                    return (
                        binary(
                            "<=", get(get(payload, "counts", False), kind, False), 50
                        )
                        if truth(
                            _v179 := (
                                binary(
                                    ">=",
                                    get(get(payload, "counts", False), kind, False),
                                    0,
                                )
                                if truth(
                                    _v178 := call(
                                        get(Number, "isSafeInteger", False),
                                        get(get(payload, "counts", False), kind, False),
                                    )
                                )
                                else _v178
                            )
                        )
                        else _v179
                    )
                    return UNDEFINED

                def _fn181(total=UNDEFINED, kind=UNDEFINED, *_extra):
                    return binary(
                        "+", total, get(get(payload, "counts", False), kind, False)
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        binary(">", call(get(kinds, "reduce", False), _fn181, 0), 0)
                        if truth(
                            _v182 := (
                                call(get(kinds, "every", False), _fn177)
                                if truth(
                                    _v180 := (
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
                                            get(kinds, "length", False),
                                        )
                                        if truth(_v176 := get(payload, "counts", False))
                                        else _v176
                                    )
                                )
                                else _v180
                            )
                        )
                        else _v182
                    ),
                    "Count all keys and access cards.",
                    "invalid-argument",
                )

                def _fn183(person=UNDEFINED, *_extra):
                    return (
                        binary(
                            "===",
                            get(person, "id", False),
                            get(payload, "personId", False),
                        )
                        if truth(
                            _v184 := binary("===", get(person, "role", False), "tenant")
                        )
                        else _v184
                    )
                    return UNDEFINED

                recipient = call(
                    get(
                        get(get(current, "copy", False), "people", False), "find", False
                    ),
                    _fn183,
                )
                call(
                    requireValue,
                    recipient,
                    "Choose the tenant receiving the keys.",
                    "invalid-argument",
                )
                id = call(
                    hash,
                    array(
                        [
                            get(current, "agreementId", False),
                            get(get(current, "agreement", False), "revision", False),
                            get(input, "operationId", False),
                        ]
                    ),
                )
                (
                    patch := obj(
                        {"keys": get(payload, "counts", False)},
                        {
                            "challenge": obj(
                                {"id": id},
                                {"personId": get(recipient, "id", False)},
                                {"uid": get(recipient, "uid", False)},
                                {"name": get(recipient, "name", False)},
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
                (
                    challengeWrite := obj(
                        {"path": ("keyHandoverChallenges/" + string(id) + "")},
                        {
                            "data": obj(
                                {"agreementId": get(current, "agreementId", False)},
                                {"uid": get(recipient, "uid", False)},
                                {"personId": get(recipient, "id", False)},
                                {
                                    "revision": get(
                                        get(current, "agreement", False),
                                        "revision",
                                        False,
                                    )
                                },
                                {"attempts": 0},
                                {"issuedAtMs": None},
                                {
                                    "expiresAtMs": get(
                                        get(patch, "challenge", False),
                                        "expiresAtMs",
                                        False,
                                    )
                                },
                                {"status": "waiting_tenant"},
                                {"counts": get(payload, "counts", False)},
                            )
                        },
                    )
                )
            if truth(binary("===", get(input, "action", False), "confirm")):
                call(
                    requireValue,
                    binary(
                        "<=",
                        (
                            0
                            if nullish(
                                _v185 := chain_end(get(limit, "lockedUntilMs", True))
                            )
                            else _v185
                        ),
                        call(now),
                    ),
                    "Key confirmation is locked for 15 minutes after five incorrect codes.",
                )
                call(
                    requireValue,
                    get(current, "gate", False),
                    "The signing, payment, photo or meter gate changed. Keys cannot be confirmed.",
                )
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            chain_end(
                                get(
                                    get(
                                        get(current, "state", False), "challenge", False
                                    ),
                                    "id",
                                    True,
                                )
                            ),
                            get(payload, "challengeId", False),
                        )
                        if truth(
                            _v189 := (
                                call(
                                    get(Regex("^\\d{6}$", ""), "test", False),
                                    (
                                        ""
                                        if nullish(_v187 := get(payload, "code", False))
                                        else _v187
                                    ),
                                )
                                if truth(
                                    _v188 := call(
                                        get(Regex("^[a-f0-9]{64}$", ""), "test", False),
                                        (
                                            ""
                                            if nullish(
                                                _v186 := get(
                                                    payload, "challengeId", False
                                                )
                                            )
                                            else _v186
                                        ),
                                    )
                                )
                                else _v188
                            )
                        )
                        else _v189
                    ),
                    "Ask the selected tenant for their current confirmation code.",
                    "invalid-argument",
                )
                challenge = await resolve(
                    call(
                        get(transaction, "get", False),
                        (
                            "keyHandoverChallenges/"
                            + string(get(payload, "challengeId", False))
                            + ""
                        ),
                    )
                )
                call(
                    requireValue,
                    (
                        binary(
                            "<=",
                            (
                                0
                                if nullish(
                                    _v192 := get(challenge, "lockedUntilMs", False)
                                )
                                else _v192
                            ),
                            call(now),
                        )
                        if truth(
                            _v193 := (
                                binary(
                                    ">", get(challenge, "expiresAtMs", False), call(now)
                                )
                                if truth(
                                    _v191 := (
                                        binary(
                                            "===",
                                            get(challenge, "revision", False),
                                            get(
                                                get(current, "agreement", False),
                                                "revision",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v190 := binary(
                                                "===",
                                                chain_end(
                                                    get(challenge, "status", True)
                                                ),
                                                "issued",
                                            )
                                        )
                                        else _v190
                                    )
                                )
                                else _v191
                            )
                        )
                        else _v193
                    ),
                    "This code expired or is locked. The tenant must request a new code.",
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
                                get(payload, "challengeId", False),
                                get(payload, "code", False),
                            ]
                        ),
                    ),
                    "hex",
                )
                if truth(unary("!", call(timingSafeEqual, expected, actual))):
                    attempts = binary("+", get(challenge, "attempts", False), 1)
                    failures = (
                        binary("+", get(limit, "failures", False), 1)
                        if truth(
                            (
                                binary(
                                    "<",
                                    binary(
                                        "-",
                                        call(now),
                                        get(limit, "firstFailureAtMs", False),
                                    ),
                                    binary("*", 15, 60000),
                                )
                                if truth(_v194 := limit)
                                else _v194
                            )
                        )
                        else 1
                    )
                    call(
                        get(transaction, "set", False),
                        limitPath,
                        obj(
                            {"failures": failures},
                            {
                                "firstFailureAtMs": (
                                    call(now)
                                    if truth(binary("===", failures, 1))
                                    else get(limit, "firstFailureAtMs", False)
                                )
                            },
                            {
                                "lockedUntilMs": (
                                    binary("+", call(now), binary("*", 15, 60000))
                                    if truth(binary(">=", failures, 5))
                                    else 0
                                )
                            },
                        ),
                    )
                    (
                        challengeWrite := obj(
                            {
                                "path": (
                                    "keyHandoverChallenges/"
                                    + string(get(payload, "challengeId", False))
                                    + ""
                                )
                            },
                            {
                                "data": obj(
                                    challenge,
                                    {"attempts": attempts},
                                    (
                                        obj(
                                            {"status": "locked"},
                                            {
                                                "lockedUntilMs": binary(
                                                    "+",
                                                    call(now),
                                                    binary("*", 15, 60000),
                                                )
                                            },
                                        )
                                        if truth(binary(">=", attempts, 5))
                                        else obj()
                                    ),
                                )
                            },
                        )
                    )
                    (wrongCode := True)
                else:

                    def _fn195(person=UNDEFINED, *_extra):
                        return (
                            binary(
                                "===",
                                get(person, "uid", False),
                                get(challenge, "uid", False),
                            )
                            if truth(
                                _v196 := binary(
                                    "===",
                                    get(person, "personId", False),
                                    get(challenge, "personId", False),
                                )
                            )
                            else _v196
                        )
                        return UNDEFINED

                    call(
                        requireValue,
                        call(
                            get(get(current, "paymentRows", False), "some", False),
                            _fn195,
                        ),
                        "The receiving tenant changed.",
                    )

                    def _fn197(room=UNDEFINED, *_extra):
                        return get(room, "items", False)
                        return UNDEFINED

                    def _fn198(item=UNDEFINED, *_extra):
                        return get(item, "checkId", False)
                        return UNDEFINED

                    (
                        patch := obj(
                            {"phase": "active"},
                            {"movedInAtMs": call(now)},
                            {"movedInBy": get(auth, "uid", False)},
                            {"keyRecipientUid": get(challenge, "uid", False)},
                            {"keyRecipientId": get(challenge, "personId", False)},
                            {"challenge": None},
                            {
                                "nextInspectionDate": call(
                                    monthsAfter, call(indianDay, call(now)), 3
                                )
                            },
                            {
                                "baselinePhotoIds": call(
                                    get(
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        get(current, "rows", False),
                                                        "flatMap",
                                                        False,
                                                    ),
                                                    _fn197,
                                                ),
                                                "map",
                                                False,
                                            ),
                                            _fn198,
                                        ),
                                        "filter",
                                        False,
                                    ),
                                    Boolean,
                                )
                            },
                        )
                    )
                    (
                        challengeWrite := obj(
                            {
                                "path": (
                                    "keyHandoverChallenges/"
                                    + string(get(payload, "challengeId", False))
                                    + ""
                                )
                            },
                            {
                                "data": obj(
                                    challenge,
                                    {"status": "used"},
                                    {"usedAtMs": call(now)},
                                )
                            },
                        )
                    )
            if truth(binary("===", get(input, "action", False), "notice")):
                call(
                    requireValue,
                    (
                        unary("!", get(get(current, "state", False), "notice", False))
                        if truth(
                            _v199 := binary(
                                "===",
                                get(get(current, "state", False), "phase", False),
                                "active",
                            )
                        )
                        else _v199
                    ),
                    "A completed move-in is required and only one current notice is allowed.",
                )
                earliest = call(
                    monthsAfter,
                    call(indianDay, call(now)),
                    get(get(current, "snapshot", False), "noticeMonths", False),
                )
                lockInEnds = call(
                    monthsAfter,
                    call(
                        get(
                            get(get(current, "snapshot", False), "startDateISO", False),
                            "slice",
                            False,
                        ),
                        0,
                        10,
                    ),
                    get(get(current, "snapshot", False), "lockInMonths", False),
                )
                call(
                    requireValue,
                    (
                        (
                            _v202
                            if truth(
                                _v202 := binary(
                                    ">=", get(payload, "date", False), lockInEnds
                                )
                            )
                            else binary(
                                "===", get(payload, "lockInAcknowledged", False), True
                            )
                        )
                        if truth(
                            _v203 := (
                                binary(
                                    "<=",
                                    get(payload, "date", False),
                                    call(monthsAfter, call(indianDay, call(now)), 12),
                                )
                                if truth(
                                    _v201 := (
                                        binary(
                                            ">=", get(payload, "date", False), earliest
                                        )
                                        if truth(
                                            _v200 := call(
                                                validDate, get(payload, "date", False)
                                            )
                                        )
                                        else _v200
                                    )
                                )
                                else _v201
                            )
                        )
                        else _v203
                    ),
                    "Choose a date after the notice period and acknowledge any lock-in warning.",
                    "invalid-argument",
                )

                def _fn206(id=UNDEFINED, *_extra):
                    def _fn207(person=UNDEFINED, *_extra):
                        return binary("===", get(person, "id", False), id)
                        return UNDEFINED

                    return call(
                        get(
                            get(get(current, "snapshot", False), "tenants", False),
                            "some",
                            False,
                        ),
                        _fn207,
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        (
                            _v209
                            if truth(
                                _v209 := binary(
                                    "!==", get(current, "role", False), "tenant"
                                )
                            )
                            else call(
                                get(
                                    get(payload, "personIds", False), "includes", False
                                ),
                                get(get(current, "person", False), "id", False),
                            )
                        )
                        if truth(
                            _v210 := (
                                call(
                                    get(
                                        get(payload, "personIds", False), "every", False
                                    ),
                                    _fn206,
                                )
                                if truth(
                                    _v208 := (
                                        binary(
                                            "===",
                                            get(
                                                construct(
                                                    Set,
                                                    get(payload, "personIds", False),
                                                ),
                                                "size",
                                                False,
                                            ),
                                            get(
                                                get(payload, "personIds", False),
                                                "length",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v205 := (
                                                binary(
                                                    ">",
                                                    get(
                                                        get(
                                                            payload, "personIds", False
                                                        ),
                                                        "length",
                                                        False,
                                                    ),
                                                    0,
                                                )
                                                if truth(
                                                    _v204 := call(
                                                        get(Array, "isArray", False),
                                                        get(
                                                            payload, "personIds", False
                                                        ),
                                                    )
                                                )
                                                else _v204
                                            )
                                        )
                                        else _v205
                                    )
                                )
                                else _v208
                            )
                        )
                        else _v210
                    ),
                    "Choose the tenants moving out.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    (
                        call(
                            get(array(["owner", "tenant"]), "includes", False),
                            get(payload, "requestedBy", False),
                        )
                        if truth(
                            _v212 := (
                                binary(
                                    "<=",
                                    get(get(payload, "reason", False), "length", False),
                                    1000,
                                )
                                if truth(
                                    _v211 := binary(
                                        "===",
                                        unary("typeof", get(payload, "reason", False)),
                                        "string",
                                    )
                                )
                                else _v211
                            )
                        )
                        else _v212
                    ),
                    "Choose who requested the move-out.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    (
                        _v213
                        if truth(
                            _v213 := binary(
                                "!==", get(current, "role", False), "tenant"
                            )
                        )
                        else binary("===", get(payload, "requestedBy", False), "tenant")
                    ),
                    "A tenant notice must be from the tenant.",
                    "permission-denied",
                )
                call(
                    requireValue,
                    (
                        _v214
                        if truth(
                            _v214 := binary("!==", get(current, "role", False), "owner")
                        )
                        else binary("===", get(payload, "requestedBy", False), "owner")
                    ),
                    "An owner notice must be from the owner.",
                    "permission-denied",
                )
                notice = obj(
                    {"date": get(payload, "date", False)},
                    {"personIds": get(payload, "personIds", False)},
                    {"reason": call(get(get(payload, "reason", False), "trim", False))},
                    {"requestedBy": get(payload, "requestedBy", False)},
                    {"createdBy": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                    {
                        "lockInAcknowledged": binary(
                            "<", get(payload, "date", False), lockInEnds
                        )
                    },
                    {"status": "notice_received"},
                    {
                        "participantUids": get(
                            get(current, "agreement", False), "participantUids", False
                        )
                    },
                    {"deliveryStatus": "in_app_only"},
                    {"refundStatus": "not_started"},
                )
                (patch := obj({"notice": notice}))
            if truth(
                call(get(get(input, "action", False), "startsWith", False), "rent_")
            ):
                call(
                    requireValue,
                    binary(
                        "===",
                        get(get(current, "state", False), "phase", False),
                        "active",
                    ),
                    "A completed live move-in is required for rent follow-up. TEST payments never create a live tenancy.",
                )

                def _fn215(row=UNDEFINED, *_extra):
                    return (
                        binary("===", get(row, "status", False), "unpaid")
                        if truth(
                            _v217 := (
                                binary(
                                    "===",
                                    get(row, "month", False),
                                    get(payload, "month", False),
                                )
                                if truth(
                                    _v216 := binary(
                                        "===",
                                        get(row, "personId", False),
                                        get(payload, "personId", False),
                                    )
                                )
                                else _v216
                            )
                        )
                        else _v217
                    )
                    return UNDEFINED

                rent = call(get(get(current, "rentRows", False), "find", False), _fn215)
                call(
                    requireValue,
                    rent,
                    "That rental period is already paid or changed. Refresh the rent record.",
                    "aborted",
                )
                call(
                    requireValue,
                    (
                        binary(
                            "<=",
                            get(get(payload, "note", False), "length", False),
                            1000,
                        )
                        if truth(
                            _v219 := (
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
                                    _v218 := binary(
                                        "===",
                                        unary("typeof", get(payload, "note", False)),
                                        "string",
                                    )
                                )
                                else _v218
                            )
                        )
                        else _v219
                    ),
                    "Explain the conversation, promise or extension in at least ten characters.",
                    "invalid-argument",
                )
                followUp = (
                    obj({"version": 0}, {"history": array([])})
                    if nullish(_v220 := get(rent, "followUp", False))
                    else _v220
                )
                event = obj(
                    {"action": get(input, "action", False)},
                    {"actorUid": get(auth, "uid", False)},
                    {"actorRole": get(current, "role", False)},
                    {"note": call(get(get(payload, "note", False), "trim", False))},
                    {"createdAtMs": call(now)},
                )
                updated = obj(
                    followUp,
                    {"personId": get(rent, "personId", False)},
                    {"month": get(rent, "month", False)},
                    {"version": binary("+", get(followUp, "version", False), 1)},
                    {
                        "history": call(
                            get(
                                array([Spread(get(followUp, "history", False)), event]),
                                "slice",
                                False,
                            ),
                            unary("-", 50),
                        )
                    },
                    {"updatedAtMs": call(now)},
                )
                if truth(binary("===", get(input, "action", False), "rent_call")):
                    call(
                        requireValue,
                        (
                            _v221
                            if truth(_v221 := get(current, "broker", False))
                            else get(current, "admin", False)
                        ),
                        "Only the linked property agent or team can save a follow-up call.",
                        "permission-denied",
                    )
                    call(
                        requireValue,
                        binary("===", get(payload, "contacted", False), True),
                        "Record the call only after speaking to the tenant.",
                        "invalid-argument",
                    )
                    assign(updated, "lastCall", event, "=")
                else:
                    call(
                        requireValue,
                        (
                            binary(
                                "<=",
                                call(dayTime, get(payload, "date", False)),
                                binary(
                                    "+",
                                    call(dayTime, call(indianDay, call(now))),
                                    binary("*", 90, 86400000),
                                ),
                            )
                            if truth(
                                _v223 := (
                                    binary(
                                        ">",
                                        get(payload, "date", False),
                                        call(indianDay, call(now)),
                                    )
                                    if truth(
                                        _v222 := call(
                                            validDate, get(payload, "date", False)
                                        )
                                    )
                                    else _v222
                                )
                            )
                            else _v223
                        ),
                        "Choose a future date within 90 days.",
                        "invalid-argument",
                    )
                    if truth(
                        binary("===", get(input, "action", False), "rent_promise")
                    ):
                        call(
                            requireValue,
                            (
                                binary(
                                    "===",
                                    get(get(current, "person", False), "id", False),
                                    get(rent, "personId", False),
                                )
                                if truth(
                                    _v224 := binary(
                                        "===", get(current, "role", False), "tenant"
                                    )
                                )
                                else _v224
                            ),
                            "Only that tenant can record their payment promise.",
                            "permission-denied",
                        )
                        assign(
                            updated,
                            "promise",
                            obj(
                                event,
                                {"date": get(payload, "date", False)},
                                {"status": "requested"},
                                {"amountPaise": get(rent, "amountPaise", False)},
                            ),
                            "=",
                        )
                    else:
                        call(
                            requireValue,
                            (
                                _v226
                                if truth(
                                    _v226 := (
                                        _v225
                                        if truth(
                                            _v225 := binary(
                                                "===",
                                                get(current, "role", False),
                                                "owner",
                                            )
                                        )
                                        else get(current, "broker", False)
                                    )
                                )
                                else get(current, "admin", False)
                            ),
                            "Only an owner, linked property agent or team can grant more time.",
                            "permission-denied",
                        )
                        call(
                            requireValue,
                            (
                                _v227
                                if truth(
                                    _v227 := binary(
                                        "===", get(current, "role", False), "owner"
                                    )
                                )
                                else binary(
                                    "===", get(payload, "ownerInformed", False), True
                                )
                            ),
                            "Speak to the owner before granting more time.",
                            "invalid-argument",
                        )
                        call(
                            requireValue,
                            binary(
                                ">=",
                                get(payload, "date", False),
                                get(rent, "deadline", False),
                            ),
                            "More time must not shorten the original payment deadline.",
                            "invalid-argument",
                        )
                        call(
                            requireValue,
                            (
                                _v228
                                if truth(
                                    _v228 := unary(
                                        "!", get(followUp, "extension", False)
                                    )
                                )
                                else binary(
                                    ">=",
                                    get(payload, "date", False),
                                    get(
                                        get(followUp, "extension", False), "date", False
                                    ),
                                )
                            ),
                            "A new extension cannot shorten the existing last date.",
                            "invalid-argument",
                        )
                        assign(
                            updated,
                            "extension",
                            obj(
                                event,
                                {"date": get(payload, "date", False)},
                                {"ownerInformed": True},
                                {"deliveryStatus": "in_app_only"},
                            ),
                            "=",
                        )
                (
                    followUpWrite := obj(
                        {"path": get(rent, "followUpPath", False)}, {"data": updated}
                    )
                )
                (patch := obj())
            if truth(challengeWrite):
                call(
                    get(transaction, "set", False),
                    get(challengeWrite, "path", False),
                    get(challengeWrite, "data", False),
                )
            if truth(wrongCode):
                return obj(
                    {"codeAccepted": False},
                    {
                        "message": "That code is not correct. Ask the tenant for the current code."
                    },
                )
            if truth(followUpWrite):
                call(
                    get(transaction, "set", False),
                    get(followUpWrite, "path", False),
                    get(followUpWrite, "data", False),
                )
            saved = obj(
                get(current, "state", False),
                patch,
                {
                    "version": binary(
                        "+", get(get(current, "state", False), "version", False), 1
                    )
                },
                {"updatedAtMs": call(now)},
                {"agreementId": get(current, "agreementId", False)},
                {
                    "propertyId": get(
                        get(current, "agreement", False), "propertyId", False
                    )
                },
                {
                    "participantUids": get(
                        get(current, "agreement", False), "participantUids", False
                    )
                },
            )
            call(
                get(transaction, "set", False),
                ("tenancies/" + string(get(current, "agreementId", False)) + ""),
                saved,
            )
            if truth(binary("===", get(patch, "phase", False), "active")):
                call(
                    get(transaction, "update", False),
                    ("agreements/" + string(get(current, "agreementId", False)) + ""),
                    obj({"status": "active"}, {"updatedAtMs": call(now)}),
                )
                call(
                    get(transaction, "update", False),
                    (
                        "properties/"
                        + string(
                            get(get(current, "agreement", False), "propertyId", False)
                        )
                        + ""
                    ),
                    obj(
                        {"activeAgreementId": get(current, "agreementId", False)},
                        {"occupancyStatus": "rented"},
                        {"nextInspectionDate": get(patch, "nextInspectionDate", False)},
                        {"updatedAtMs": call(now)},
                    ),
                )
            if truth(get(patch, "notice", False)):
                call(
                    get(transaction, "set", False),
                    ("moveOuts/" + string(get(current, "agreementId", False)) + ""),
                    obj(
                        get(patch, "notice", False),
                        {"agreementId": get(current, "agreementId", False)},
                        {
                            "propertyAddress": get(
                                get(current, "snapshot", False),
                                "propertyAddress",
                                False,
                            )
                        },
                        {"version": 1},
                    ),
                )
            call(
                get(transaction, "set", False),
                operationPath,
                obj(
                    {"fingerprint": fingerprint},
                    {"actorUid": get(auth, "uid", False)},
                    {"action": get(input, "action", False)},
                    {"createdAtMs": call(now)},
                ),
            )
            call(
                get(transaction, "set", False),
                (
                    "agreements/"
                    + string(get(current, "agreementId", False))
                    + "/events/"
                    + string(call(eventId))
                    + ""
                ),
                obj(
                    {"action": ("tenancy." + string(get(input, "action", False)) + "")},
                    {"actorUid": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                    {
                        "revision": get(
                            get(current, "agreement", False), "revision", False
                        )
                    },
                    {"version": get(saved, "version", False)},
                ),
            )
            return obj(
                {"saved": True},
                {"version": get(saved, "version", False)},
                {"phase": get(saved, "phase", False)},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn151)
        return UNDEFINED

    @async_function
    async def _fn229(input=UNDEFINED, *_extra):
        call(
            requireValue,
            binary("===", get(input, "countsConfirmed", False), True),
            "Confirm the displayed key count before sharing a code.",
            "invalid-argument",
        )

        @async_function
        async def _fn230(transaction=UNDEFINED, *_extra):
            current = await resolve(call(context, transaction, input))
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(
                            get(get(current, "state", False), "challenge", False),
                            "uid",
                            False,
                        ),
                        get(auth, "uid", False),
                    )
                    if truth(
                        _v234 := (
                            binary(
                                "===",
                                chain_end(
                                    get(
                                        get(
                                            get(current, "state", False),
                                            "challenge",
                                            False,
                                        ),
                                        "personId",
                                        True,
                                    )
                                ),
                                get(get(current, "person", False), "id", False),
                            )
                            if truth(
                                _v233 := (
                                    binary(
                                        "!==",
                                        get(
                                            get(current, "state", False), "phase", False
                                        ),
                                        "active",
                                    )
                                    if truth(
                                        _v232 := (
                                            get(current, "gate", False)
                                            if truth(
                                                _v231 := binary(
                                                    "===",
                                                    get(current, "role", False),
                                                    "tenant",
                                                )
                                            )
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
                ),
                "Only the selected verified tenant can confirm these keys.",
                "permission-denied",
            )
            challenge = await resolve(
                call(
                    get(transaction, "get", False),
                    (
                        "keyHandoverChallenges/"
                        + string(
                            get(
                                get(get(current, "state", False), "challenge", False),
                                "id",
                                False,
                            )
                        )
                        + ""
                    ),
                )
            )
            call(
                requireValue,
                (
                    binary(
                        "<=",
                        (
                            0
                            if nullish(_v237 := get(challenge, "lockedUntilMs", False))
                            else _v237
                        ),
                        call(now),
                    )
                    if truth(
                        _v238 := (
                            binary(">", get(challenge, "expiresAtMs", False), call(now))
                            if truth(
                                _v236 := (
                                    call(
                                        get(
                                            array(
                                                ["waiting_tenant", "issued", "locked"]
                                            ),
                                            "includes",
                                            False,
                                        ),
                                        get(challenge, "status", False),
                                    )
                                    if truth(_v235 := challenge)
                                    else _v235
                                )
                            )
                            else _v236
                        )
                    )
                    else _v238
                ),
                "This handover expired or is locked. Ask the property agent to prepare it again.",
            )
            call(
                requireValue,
                (
                    _v239
                    if truth(_v239 := unary("!", get(challenge, "issuedAtMs", False)))
                    else binary(
                        ">=",
                        binary("-", call(now), get(challenge, "issuedAtMs", False)),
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
                "A confirmation code could not be created.",
                "internal",
            )
            call(
                get(transaction, "update", False),
                (
                    "keyHandoverChallenges/"
                    + string(
                        get(
                            get(get(current, "state", False), "challenge", False),
                            "id",
                            False,
                        )
                    )
                    + ""
                ),
                obj(
                    {"status": "issued"},
                    {
                        "codeHash": call(
                            hash,
                            array(
                                [
                                    get(
                                        get(
                                            get(current, "state", False),
                                            "challenge",
                                            False,
                                        ),
                                        "id",
                                        False,
                                    ),
                                    value,
                                ]
                            ),
                        )
                    },
                    {"issuedAtMs": call(now)},
                    {
                        "expiresAtMs": call(
                            get(Math, "min", False),
                            get(
                                get(get(current, "state", False), "challenge", False),
                                "expiresAtMs",
                                False,
                            ),
                            binary("+", call(now), binary("*", 5, 60000)),
                        )
                    },
                    {"attempts": 0},
                ),
            )
            call(
                get(transaction, "set", False),
                (
                    "agreements/"
                    + string(get(current, "agreementId", False))
                    + "/events/"
                    + string(call(eventId))
                    + ""
                ),
                obj(
                    {"action": "tenancy.key_count_confirmed"},
                    {"actorUid": get(auth, "uid", False)},
                    {"createdAtMs": call(now)},
                    {
                        "revision": get(
                            get(current, "agreement", False), "revision", False
                        )
                    },
                    {
                        "challengeId": get(
                            get(get(current, "state", False), "challenge", False),
                            "id",
                            False,
                        )
                    },
                ),
            )
            return obj(
                {"code": value},
                {
                    "expiresAtMs": call(
                        get(Math, "min", False),
                        get(
                            get(get(current, "state", False), "challenge", False),
                            "expiresAtMs",
                            False,
                        ),
                        binary("+", call(now), binary("*", 5, 60000)),
                    )
                },
                {"delivery": "authenticated_tenant_screen"},
                {
                    "challengeId": get(
                        get(get(current, "state", False), "challenge", False),
                        "id",
                        False,
                    )
                },
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn230)
        return UNDEFINED

    return obj(
        {"context": context},
        {"read": _fn144},
        {"record": _fn146},
        {"issueCode": _fn229},
    )
    return UNDEFINED
