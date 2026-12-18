"""Python port of razorpay-route-test-provider.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.infrastructure.http import fetch
from backend.domain.payments.rent_payments import PaymentError


def _fn1(condition=UNDEFINED, message=UNDEFINED, *_extra):
    if truth(unary("!", condition)):
        raise as_exception(construct(PaymentError, "invalid-argument", message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, prefix=UNDEFINED, *_extra):
    return (
        call(
            get(
                construct(RegExp, ("^" + string(prefix) + "_[A-Za-z0-9]{1,64}$")),
                "test",
                False,
            ),
            value,
        )
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


identifier = _fn2


def _fn4(value=UNDEFINED, *_extra):
    return (
        binary(">", value, 0)
        if truth(_v5 := call(get(Number, "isSafeInteger", False), value))
        else _v5
    )
    return UNDEFINED


amount = _fn4


def razorpayRouteTestProvider(
    keyId=UNDEFINED, keySecret=UNDEFINED, fetcher=UNDEFINED, *_extra
):
    if fetcher is UNDEFINED:
        fetcher = fetch

    @async_function
    async def request(path=UNDEFINED, _arg6=UNDEFINED, *_extra):
        if _arg6 is UNDEFINED:
            _arg6 = obj()
        _v7 = _arg6
        _v8 = get(_v7, "method")
        if _v8 is UNDEFINED:
            _v8 = "GET"
        method = _v8
        body = get(_v7, "body")
        _v9 = get(_v7, "headers")
        if _v9 is UNDEFINED:
            _v9 = obj()
        headers = _v9
        response = UNDEFINED
        try:
            (
                response := (
                    await resolve(
                        call(
                            fetcher,
                            ("https://api.razorpay.com/" + string(path) + ""),
                            obj(
                                {"method": method},
                                {
                                    "signal": call(
                                        get(AbortSignal, "timeout", False), 20000
                                    )
                                },
                                {
                                    "headers": obj(
                                        headers,
                                        {
                                            "Authorization": (
                                                "Basic "
                                                + string(
                                                    call(
                                                        get(
                                                            call(
                                                                get(
                                                                    Buffer,
                                                                    "from",
                                                                    False,
                                                                ),
                                                                (
                                                                    ""
                                                                    + string(keyId)
                                                                    + ":"
                                                                    + string(keySecret)
                                                                    + ""
                                                                ),
                                                            ),
                                                            "toString",
                                                            False,
                                                        ),
                                                        "base64",
                                                    )
                                                )
                                                + ""
                                            )
                                        },
                                        {"Content-Type": "application/json"},
                                    )
                                },
                                (
                                    obj(
                                        {
                                            "body": call(
                                                get(JSON, "stringify", False), body
                                            )
                                        }
                                    )
                                    if truth(body)
                                    else obj()
                                ),
                            ),
                        )
                    )
                )
            )
        except Exception as _:
            raise as_exception(
                construct(
                    PaymentError,
                    "unavailable",
                    "Route could not confirm this test request. Reconcile before retrying a transfer.",
                )
            )
        if truth(unary("!", get(response, "ok", False))):
            error = construct(
                PaymentError,
                (
                    "failed-precondition"
                    if truth(
                        (
                            _v10
                            if truth(
                                _v10 := binary(
                                    "===", get(response, "status", False), 401
                                )
                            )
                            else binary("===", get(response, "status", False), 403)
                        )
                    )
                    else "unavailable"
                ),
                "Route could not confirm this test request. Check account activation and reconcile before retrying.",
            )
            assign(
                error,
                "definitive",
                (
                    unary(
                        "!",
                        call(
                            get(array([408, 429]), "includes", False),
                            get(response, "status", False),
                        ),
                    )
                    if truth(
                        _v12 := (
                            binary("<", get(response, "status", False), 500)
                            if truth(
                                _v11 := binary(
                                    ">=", get(response, "status", False), 400
                                )
                            )
                            else _v11
                        )
                    )
                    else _v12
                ),
                "=",
            )
            raise as_exception(error)
        try:
            return await resolve(call(get(response, "json", False)))
        except Exception as _:
            raise as_exception(
                construct(
                    PaymentError,
                    "unavailable",
                    "Route returned an unreadable response. Reconcile before retrying.",
                )
            )
        return UNDEFINED

    @async_function
    async def collection(path=UNDEFINED, options=UNDEFINED, *_extra):
        data = await resolve(call(request, path, options))
        if truth(
            (
                _v13
                if truth(
                    _v13 := binary("!==", get(data, "entity", False), "collection")
                )
                else unary(
                    "!", call(get(Array, "isArray", False), get(data, "items", False))
                )
            )
        ):
            raise as_exception(
                construct(
                    PaymentError,
                    "unavailable",
                    "Route returned an unexpected collection. Reconcile before retrying.",
                )
            )
        return get(data, "items", False)
        return UNDEFINED

    def accountId(value=UNDEFINED, *_extra):
        call(
            requireValue,
            call(identifier, value, "acc"),
            "Choose a real Route Linked Account ID.",
        )
        return UNDEFINED

    def transferId(value=UNDEFINED, *_extra):
        call(
            requireValue,
            call(identifier, value, "trf"),
            "Choose a saved Route transfer.",
        )
        return UNDEFINED

    def paymentId(value=UNDEFINED, *_extra):
        call(
            requireValue,
            call(identifier, value, "pay"),
            "Choose a captured gateway payment.",
        )
        return UNDEFINED

    if truth(
        (
            _v16
            if truth(
                _v16 := (
                    _v15
                    if truth(
                        _v15 := unary(
                            "!",
                            call(
                                get(
                                    Regex("^rzp_test_[A-Za-z0-9]+$", ""), "test", False
                                ),
                                ("" if nullish(_v14 := keyId) else _v14),
                            ),
                        )
                    )
                    else binary("!==", unary("typeof", keySecret), "string")
                )
            )
            else binary("<", get(keySecret, "length", False), 20)
        )
    ):
        raise as_exception(
            construct(
                PaymentError,
                "failed-precondition",
                "Only configured Razorpay Route test credentials are enabled.",
            )
        )

    @async_function
    async def _fn17(id=UNDEFINED, *_extra):
        call(accountId, id)
        data = await resolve(call(request, ("v2/accounts/" + string(id) + "")))
        if truth(
            (
                _v18
                if truth(_v18 := binary("!==", get(data, "id", False), id))
                else binary("!==", get(data, "type", False), "route")
            )
        ):
            raise as_exception(
                construct(
                    PaymentError,
                    "failed-precondition",
                    "The destination is not the requested Route Linked Account.",
                )
            )
        return data
        return UNDEFINED

    @async_function
    async def _fn19(id=UNDEFINED, productId=UNDEFINED, *_extra):
        call(accountId, id)
        call(
            requireValue,
            call(identifier, productId, "acc_prd"),
            "Choose the saved Route product configuration.",
        )
        account = await resolve(call(get(this_value(), "linkedAccount", False), id))
        product = await resolve(
            call(
                request,
                ("v2/accounts/" + string(id) + "/products/" + string(productId) + ""),
            )
        )
        if truth(
            (
                _v21
                if truth(
                    _v21 := (
                        _v20
                        if truth(
                            _v20 := binary("!==", get(product, "id", False), productId)
                        )
                        else binary("!==", get(product, "account_id", False), id)
                    )
                )
                else binary("!==", get(product, "product_name", False), "route")
            )
        ):
            raise as_exception(
                construct(
                    PaymentError,
                    "failed-precondition",
                    "The Route configuration does not match this Linked Account.",
                )
            )
        return obj(
            {"accountId": id},
            {"productId": productId},
            {"mode": "test"},
            {"activationStatus": get(product, "activation_status", False)},
            {
                "ready": (
                    binary("===", get(account, "status", False), "created")
                    if truth(
                        _v22 := binary(
                            "===", get(product, "activation_status", False), "activated"
                        )
                    )
                    else _v22
                )
            },
        )
        return UNDEFINED

    @async_function
    async def _fn23(id=UNDEFINED, *_extra):
        call(paymentId, id)
        return call(collection, ("v1/payments/" + string(id) + "/transfers?count=100"))
        return UNDEFINED

    @async_function
    async def _fn24(id=UNDEFINED, *_extra):
        call(transferId, id)
        data = await resolve(call(request, ("v1/transfers/" + string(id) + "")))
        if truth(
            (
                _v25
                if truth(_v25 := binary("!==", get(data, "id", False), id))
                else binary("!==", get(data, "entity", False), "transfer")
            )
        ):
            raise as_exception(
                construct(
                    PaymentError,
                    "unavailable",
                    "Route could not match this saved transfer.",
                )
            )
        return data
        return UNDEFINED

    @async_function
    async def _fn26(id=UNDEFINED, parts=UNDEFINED, *_extra):
        call(paymentId, id)
        call(
            requireValue,
            (
                binary("<=", get(parts, "length", False), 100)
                if truth(
                    _v28 := (
                        binary(">", get(parts, "length", False), 0)
                        if truth(_v27 := call(get(Array, "isArray", False), parts))
                        else _v27
                    )
                )
                else _v28
            ),
            "Choose the saved allocation of this payment.",
        )
        seen = construct(Set)

        def _fn29(part=UNDEFINED, *_extra):
            call(accountId, get(part, "accountId", False))
            call(
                requireValue,
                (
                    unary(
                        "!",
                        call(get(seen, "has", False), get(part, "operationId", False)),
                    )
                    if truth(
                        _v32 := (
                            call(
                                get(Regex("^[\\w-]{1,128}$", ""), "test", False),
                                get(part, "operationId", False),
                            )
                            if truth(
                                _v31 := (
                                    binary(
                                        "===",
                                        unary(
                                            "typeof", get(part, "operationId", False)
                                        ),
                                        "string",
                                    )
                                    if truth(
                                        _v30 := call(
                                            amount, get(part, "amountPaise", False)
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
                "Each transfer needs an exact amount and a distinct saved operation.",
            )
            call(get(seen, "add", False), get(part, "operationId", False))
            return obj(
                {"account": get(part, "accountId", False)},
                {"amount": get(part, "amountPaise", False)},
                {"currency": "INR"},
                {"on_hold": True},
                {"notes": obj({"tk_route_operation": get(part, "operationId", False)})},
            )
            return UNDEFINED

        transfers = call(get(parts, "map", False), _fn29)
        return call(
            collection,
            ("v1/payments/" + string(id) + "/transfers"),
            obj({"method": "POST"}, {"body": obj({"transfers": transfers})}),
        )
        return UNDEFINED

    @async_function
    async def _fn33(id=UNDEFINED, onHold=UNDEFINED, untilSeconds=UNDEFINED, *_extra):
        if untilSeconds is UNDEFINED:
            untilSeconds = None
        call(transferId, id)
        call(
            requireValue,
            (
                (
                    _v36
                    if truth(_v36 := binary("===", untilSeconds, None))
                    else (
                        binary(">", untilSeconds, 0)
                        if truth(
                            _v35 := (
                                call(get(Number, "isSafeInteger", False), untilSeconds)
                                if truth(_v34 := onHold)
                                else _v34
                            )
                        )
                        else _v35
                    )
                )
                if truth(_v37 := binary("===", unary("typeof", onHold), "boolean"))
                else _v37
            ),
            "Choose the settlement hold.",
        )
        return call(
            request,
            ("v1/transfers/" + string(id) + ""),
            obj(
                {"method": "PATCH"},
                {
                    "body": obj(
                        {"on_hold": onHold},
                        (
                            obj()
                            if truth(binary("===", untilSeconds, None))
                            else obj({"on_hold_until": untilSeconds})
                        ),
                    )
                },
            ),
        )
        return UNDEFINED

    return obj(
        {"mode": "test"},
        {"linkedAccount": _fn17},
        {"readiness": _fn19},
        {"transfers": _fn23},
        {"transfer": _fn24},
        {"createHeldTransfers": _fn26},
        {"hold": _fn33},
    )
    return UNDEFINED


def routeTransferState(transfer=UNDEFINED, settlement=UNDEFINED, *_extra):
    if settlement is UNDEFINED:
        settlement = None
    if truth(
        (
            _v40
            if truth(
                _v40 := (
                    _v39
                    if truth(
                        _v39 := (
                            _v38
                            if truth(
                                _v38 := binary(
                                    "!==",
                                    chain_end(get(transfer, "entity", True)),
                                    "transfer",
                                )
                            )
                            else unary(
                                "!", call(identifier, get(transfer, "id", False), "trf")
                            )
                        )
                    )
                    else unary("!", call(amount, get(transfer, "amount", False)))
                )
            )
            else binary("!==", get(transfer, "currency", False), "INR")
        )
    ):
        raise as_exception(
            construct(
                PaymentError,
                "failed-precondition",
                "A genuine INR Route transfer is required.",
            )
        )
    if truth(
        (
            _v45
            if truth(
                _v45 := (
                    _v43
                    if truth(
                        _v43 := unary(
                            "!",
                            call(
                                get(Number, "isSafeInteger", False),
                                (
                                    0
                                    if nullish(
                                        _v41 := get(transfer, "amount_reversed", False)
                                    )
                                    else _v41
                                ),
                            ),
                        )
                    )
                    else binary(
                        "<",
                        (
                            0
                            if nullish(_v42 := get(transfer, "amount_reversed", False))
                            else _v42
                        ),
                        0,
                    )
                )
            )
            else binary(
                ">",
                (
                    0
                    if nullish(_v44 := get(transfer, "amount_reversed", False))
                    else _v44
                ),
                get(transfer, "amount", False),
            )
        )
    ):
        raise as_exception(
            construct(
                PaymentError,
                "failed-precondition",
                "Route reversal totals need reconciliation.",
            )
        )
    if truth(
        binary(
            "===",
            get(transfer, "amount_reversed", False),
            get(transfer, "amount", False),
        )
    ):
        return "reversed"
    if truth(
        binary(
            ">",
            (0 if nullish(_v46 := get(transfer, "amount_reversed", False)) else _v46),
            0,
        )
    ):
        return "partially_reversed"
    if truth(binary("===", get(transfer, "status", False), "failed")):
        return "failed"
    if truth(
        (
            _v47
            if truth(_v47 := binary("===", get(transfer, "on_hold", False), True))
            else binary("===", get(transfer, "on_hold", False), 1)
        )
    ):
        return "held"
    if truth(
        (
            binary("===", get(settlement, "status", False), "processed")
            if truth(
                _v51 := (
                    binary("===", get(settlement, "entity", False), "settlement")
                    if truth(
                        _v50 := (
                            binary(
                                "===",
                                get(settlement, "id", False),
                                get(transfer, "recipient_settlement_id", False),
                            )
                            if truth(
                                _v49 := (
                                    chain_end(get(settlement, "id", True))
                                    if truth(
                                        _v48 := binary(
                                            "===",
                                            get(transfer, "status", False),
                                            "processed",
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
    ):
        return "settled"
    return (
        "awaiting_settlement"
        if truth(binary("===", get(transfer, "status", False), "processed"))
        else "processing"
    )
    return UNDEFINED
