"""Python port of test/rent-payments.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    def payment(intent=UNDEFINED, overrides=UNDEFINED, *_extra):
        if overrides is UNDEFINED:
            overrides = obj()
        record = obj(
            {
                "id": (
                    "pay_test"
                    + string(
                        binary(
                            "+",
                            get(get(provider, "payments", False), "length", False),
                            1,
                        )
                    )
                    + ""
                )
            },
            {"order_id": get(intent, "orderId", False)},
            {"amount": get(intent, "amountPaise", False)},
            {"currency": "INR"},
            {"status": "captured"},
            {"captured": True},
            {"method": "upi"},
            overrides,
        )
        call(get(get(provider, "payments", False), "push", False), record)
        signature = call(
            get(
                call(
                    get(
                        call(createHmac, "sha256", get(provider, "keySecret", False)),
                        "update",
                        False,
                    ),
                    (
                        ""
                        + string(get(intent, "orderId", False))
                        + "|"
                        + string(get(record, "id", False))
                        + ""
                    ),
                ),
                "digest",
                False,
            ),
            "hex",
        )
        return obj(
            {"intentId": get(intent, "intentId", False)},
            {"paymentId": get(record, "id", False)},
            {"signature": signature},
        )
        return UNDEFINED

    time = call(get(Date, "parse", False), "2026-10-10T00:00:00Z")
    events = 0
    agreement = obj(
        {"schemaVersion": 2},
        {"revision": 1},
        {"status": "reviewed"},
        {"brokerUid": "broker"},
        {"propertyAddress": "TEST Flat 402"},
        {
            "owners": array(
                [
                    obj(
                        {"id": "owner"},
                        {"name": "Test Owner"},
                        {"phone": "+911111111111"},
                        {"email": ""},
                        {"rentSharePaise": 0},
                        {"depositSharePaise": 0},
                    )
                ]
            )
        },
        {
            "tenants": array(
                [
                    obj(
                        {"id": "tenant"},
                        {"name": "Test Tenant"},
                        {"phone": "+912222222222"},
                        {"email": ""},
                        {"rentSharePaise": 1100000},
                        {"depositSharePaise": 2200000},
                    ),
                    obj(
                        {"id": "tenant2"},
                        {"name": "Test Tenant Two"},
                        {"phone": "+913333333333"},
                        {"email": ""},
                        {"rentSharePaise": 1100000},
                        {"depositSharePaise": 2200000},
                    ),
                ]
            )
        },
        {"monthlyRentPaise": 2200000},
        {"monthlyMaintenancePaise": 20001},
        {"securityDepositPaise": 4400000},
        {"ownerBrokeragePaise": 1100000},
        {"tenantBrokeragePaise": 2200000},
        {"startDateISO": "2026-10-01T00:00:00.000"},
        {"endDateISO": "2027-08-31T00:00:00.000"},
        {"rentDueDay": 5},
        {"lockInMonths": 6},
        {"noticeMonths": 1},
    )
    assign(
        agreement,
        "agreementCopy",
        obj(
            {"mode": "demo"},
            {"revision": 1},
            {"digest": call(approvalDigest, call(reviewSnapshot, agreement))},
            {
                "people": array(
                    [
                        obj(
                            {"id": "owner"},
                            {"uid": "owner"},
                            {"phone": "+911111111111"},
                            {"role": "owner"},
                        ),
                        obj(
                            {"id": "tenant"},
                            {"uid": "tenant"},
                            {"phone": "+912222222222"},
                            {"role": "tenant"},
                        ),
                        obj(
                            {"id": "tenant2"},
                            {"uid": "tenant2"},
                            {"phone": "+913333333333"},
                            {"role": "tenant"},
                        ),
                    ]
                )
            },
        ),
        "=",
    )
    data = construct(
        Map,
        array(
            [
                array(["agreements/test", agreement]),
                array(["users/tenant", obj({"roles": array(["tenant"])})]),
            ]
        ),
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        nonlocal data
        next = call(structuredClone, data)
        written = False

        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                written,
                False,
                "all reads precede writes",
            )
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(get(next, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, value)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}))
        )
        (data := next)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn1})

    @async_function
    async def _fn5(body=UNDEFINED, *_extra):
        order = obj(
            body,
            {
                "id": (
                    "order_test"
                    + string(
                        binary(
                            "+", get(get(provider, "orders", False), "length", False), 1
                        )
                    )
                    + ""
                )
            },
        )
        call(get(get(provider, "orders", False), "push", False), order)
        if truth(get(provider, "error", False)):
            raise as_exception(get(provider, "error", False))
        return order
        return UNDEFINED

    @async_function
    async def _fn6(receipt=UNDEFINED, *_extra):
        def _fn7(order=UNDEFINED, *_extra):
            return binary("===", get(order, "receipt", False), receipt)
            return UNDEFINED

        return call(get(get(provider, "orders", False), "filter", False), _fn7)
        return UNDEFINED

    @async_function
    async def _fn8(id=UNDEFINED, *_extra):
        def _fn9(payment=UNDEFINED, *_extra):
            return binary("===", get(payment, "id", False), id)
            return UNDEFINED

        return call(get(get(provider, "payments", False), "find", False), _fn9)
        return UNDEFINED

    @async_function
    async def _fn10(id=UNDEFINED, *_extra):
        def _fn11(payment=UNDEFINED, *_extra):
            return binary("===", get(payment, "order_id", False), id)
            return UNDEFINED

        return call(get(get(provider, "payments", False), "filter", False), _fn11)
        return UNDEFINED

    provider = obj(
        {"keyId": "rzp_test_example"},
        {"keySecret": "test-secret-at-least-24-characters"},
        {"orders": array([])},
        {"payments": array([])},
        {"createOrder": _fn5},
        {"findOrders": _fn6},
        {"payment": _fn8},
        {"orderPayments": _fn10},
    )

    def _fn12(uid=UNDEFINED, phone=UNDEFINED, signInProvider=UNDEFINED, *_extra):
        if uid is UNDEFINED:
            uid = "tenant"
        if phone is UNDEFINED:
            phone = "+912222222222"
        if signInProvider is UNDEFINED:
            signInProvider = "phone"
        return obj(
            {"uid": uid},
            {
                "token": obj(
                    {"phone_number": phone},
                    {"firebase": obj({"sign_in_provider": signInProvider})},
                )
            },
        )
        return UNDEFINED

    identity = _fn12

    def _fn13(auth=UNDEFINED, *_extra):
        def _fn14(*_extra):
            return time
            return UNDEFINED

        def _fn15(*_extra):
            nonlocal events
            return "event" + string((events := binary("+", events, 1))) + ""
            return UNDEFINED

        return call(
            createRentPaymentService,
            obj(
                {"store": store},
                {"provider": provider},
                {"auth": auth},
                {"now": _fn14},
                {"eventId": _fn15},
            ),
        )
        return UNDEFINED

    service = _fn13
    flow = call(service, call(identity))
    input = obj(
        {"agreementId": "test"},
        {"revision": 1},
        {"operationId": "one"},
        {"months": array(["2026-10"])},
    )

    def _fn16(path=UNDEFINED, *_extra):
        return call(get(data, "get", False), path)
        return UNDEFINED

    def _fn17(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(data, "set", False), path, value)
        return UNDEFINED

    def _fn18(*_extra):
        return array([Spread(data)])
        return UNDEFINED

    def _fn19(value=UNDEFINED, *_extra):
        nonlocal time
        (time := value)
        return UNDEFINED

    return obj(
        {"agreement": agreement},
        {"flow": flow},
        {"input": input},
        {"payment": payment},
        {"provider": provider},
        {"service": service},
        {"identity": identity},
        {"store": store},
        {"get": _fn16},
        {"set": _fn17},
        {"all": _fn18},
        {"clock": _fn19},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHmac
from backend.domain.payments.rent_payments import (
    createRentPaymentService,
    rentPeriods,
    validPaymentSignature,
)
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.infrastructure.payments.razorpay_test_provider import razorpayTestProvider


@async_function
async def _fn20(*_extra):
    value = call(fixture)
    for _item21 in iterable(
        array(
            [
                UNDEFINED,
                call(get(value, "identity", False), "owner", "+911111111111"),
                call(get(value, "identity", False), "tenant", "+919999999999"),
                call(
                    get(value, "identity", False), "tenant", "+912222222222", "password"
                ),
            ]
        )
    ):
        identity = _item21
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(value, "service", False), identity), "quote", False
                        ),
                        get(value, "input", False),
                    ),
                )
            )
        )
    call(get(value, "set", False), "users/tenant", obj({"paused": True}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "quote", False),
                    get(value, "input", False),
                ),
            )
        )
    )
    call(get(value, "set", False), "users/tenant", obj({"roles": array(["tenant"])}))
    update(get(value, "agreement", False), "monthlyMaintenancePaise", 1, False)
    call(get(value, "set", False), "agreements/test", get(value, "agreement", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "quote", False),
                    get(value, "input", False),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "tenant OTP, exact copy/digest and enabled profile required; owners cannot pay tenant shares",
    _fn20,
)


@async_function
async def _fn22(*_extra):
    value = call(fixture)
    quote = await resolve(
        call(get(get(value, "flow", False), "quote", False), get(value, "input", False))
    )
    call(get(js_assert, "equal", False), get(quote, "firstPayment", False), True)
    call(get(js_assert, "equal", False), get(quote, "legalReady", False), False)
    intent = await resolve(
        call(
            get(get(value, "flow", False), "begin", False),
            obj(get(value, "input", False), {"amountPaise": 100}),
        )
    )
    call(get(js_assert, "equal", False), get(intent, "amountPaise", False), 3310001)
    call(get(js_assert, "equal", False), get(intent, "depositPaise", False), 2200000)
    call(get(js_assert, "equal", False), get(intent, "mode", False), "test")
    call(
        get(js_assert, "equal", False),
        get(
            get(get(get(value, "provider", False), "orders", False), 0, False),
            "partial_payment",
            False,
        ),
        False,
    )
    call(get(js_assert, "equal", False), get(intent, "keySecret", False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        get(get(get(value, "provider", False), "orders", False), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(value, "flow", False), "begin", False),
                        get(value, "input", False),
                    )
                )
            ),
            "orderId",
            False,
        ),
        get(intent, "orderId", False),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "begin", False),
                    obj(get(value, "input", False), {"months": array(["2026-11"])}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "begin", False),
                    obj(get(value, "input", False), {"operationId": "two"}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "first invoice uses exact shares plus maintenance, no brokerage or client-controlled amounts",
    _fn22,
)


@async_function
async def _fn23(*_extra):
    value = call(fixture)
    for _item24 in iterable(
        array(
            [
                array([]),
                array(["2026-11"]),
                array(["2026-10", "2026-11"]),
                array(["2026-10", "2026-10"]),
                array(["2029-01"]),
            ]
        )
    ):
        months = _item24
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(value, "flow", False), "begin", False),
                        obj(get(value, "input", False), {"months": months}),
                    ),
                )
            )
        )
    return UNDEFINED


call(
    test, "deposit and initial month must be collected before any advance months", _fn23
)


@async_function
async def _fn25(*_extra):
    value = call(fixture)
    intent = await resolve(
        call(get(get(value, "flow", False), "begin", False), get(value, "input", False))
    )
    confirmation = call(
        get(value, "payment", False),
        intent,
        obj({"status": "authorized"}, {"captured": False}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "confirm", False),
                    obj(
                        confirmation, {"signature": call(get("0", "repeat", False), 64)}
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(get(value, "flow", False), "confirm", False), confirmation)
                )
            ),
            "status",
            False,
        ),
        "awaiting_payment",
    )

    def _fn26(_arg27=UNDEFINED, *_extra):
        _v28 = _arg27
        path = get(_v28, 0)
        return call(get(path, "startsWith", False), "payments/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(call(get(value, "all", False)), "filter", False), _fn26),
            "length",
            False,
        ),
        0,
    )
    assign(
        get(get(get(value, "provider", False), "payments", False), 0, False),
        "status",
        "captured",
        "=",
    )
    assign(
        get(get(get(value, "provider", False), "payments", False), 0, False),
        "captured",
        True,
        "=",
    )
    receipt = await resolve(
        call(get(get(value, "flow", False), "confirm", False), confirmation)
    )
    call(get(js_assert, "equal", False), get(receipt, "status", False), "paid")
    call(
        get(js_assert, "match", False),
        get(receipt, "receiptNumber", False),
        Regex("^TK-TEST-", ""),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(value, "get", False), "agreements/test"), "status", False),
        "reviewed",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(get(get(value, "flow", False), "confirm", False), confirmation)
            )
        ),
        receipt,
    )

    def _fn29(_arg30=UNDEFINED, *_extra):
        _v31 = _arg30
        path = get(_v31, 0)
        return call(get(path, "startsWith", False), "payments/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(call(get(value, "all", False)), "filter", False), _fn29),
            "length",
            False,
        ),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(value, "get", False),
                ("payments/" + string(get(confirmation, "paymentId", False)) + ""),
            ),
            "deliveryStatus",
            False,
        ),
        "not_sent",
    )
    return UNDEFINED


call(
    test,
    "signature alone or authorized payment never reduces balances; exact captured API response required",
    _fn25,
)


@async_function
async def _fn32(*_extra):
    for _item33 in iterable(
        array(
            [
                obj({"amount": 1}),
                obj({"currency": "USD"}),
                obj({"order_id": "order_outside"}),
                obj({"amount_refunded": 1}),
            ]
        )
    ):
        overrides = _item33
        value = call(fixture)
        intent = await resolve(
            call(
                get(get(value, "flow", False), "begin", False),
                get(value, "input", False),
            )
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(value, "flow", False), "confirm", False),
                        call(get(value, "payment", False), intent, overrides),
                    ),
                )
            )
        )

        def _fn34(_arg35=UNDEFINED, *_extra):
            _v36 = _arg35
            path = get(_v36, 0)
            return call(get(path, "startsWith", False), "payments/")
            return UNDEFINED

        call(
            get(js_assert, "equal", False),
            get(
                call(get(call(get(value, "all", False)), "filter", False), _fn34),
                "length",
                False,
            ),
            0,
        )
    value = call(fixture)
    intent = await resolve(
        call(get(get(value, "flow", False), "begin", False), get(value, "input", False))
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(value, "service", False),
                            call(
                                get(value, "identity", False),
                                "tenant2",
                                "+913333333333",
                            ),
                        ),
                        "reconcile",
                        False,
                    ),
                    obj({"intentId": get(intent, "intentId", False)}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "captured amount, currency, order, refund and UID mismatches cannot be credited",
    _fn32,
)


@async_function
async def _fn37(*_extra):
    value = call(fixture)
    initial = await resolve(
        call(get(get(value, "flow", False), "begin", False), get(value, "input", False))
    )
    call(get(value, "payment", False), initial)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(get(value, "flow", False), "reconcile", False),
                        obj({"intentId": get(initial, "intentId", False)}),
                    )
                )
            ),
            "status",
            False,
        ),
        "paid",
    )
    quote = await resolve(
        call(get(get(value, "flow", False), "quote", False), get(value, "input", False))
    )
    call(get(js_assert, "equal", False), get(quote, "firstPayment", False), False)
    call(get(js_assert, "equal", False), get(quote, "depositPaise", False), 0)
    call(
        get(js_assert, "equal", False),
        get(get(get(quote, "periods", False), 0, False), "paid", False),
        True,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "begin", False),
                    obj(get(value, "input", False), {"operationId": "again"}),
                ),
            )
        )
    )
    advance = await resolve(
        call(
            get(get(value, "flow", False), "begin", False),
            obj(
                get(value, "input", False),
                {"operationId": "advance"},
                {"months": array(["2026-11", "2026-12", "2027-01"])},
            ),
        )
    )
    call(get(js_assert, "equal", False), get(advance, "depositPaise", False), 0)
    call(get(js_assert, "equal", False), get(advance, "amountPaise", False), 3330003)
    (
        await resolve(
            call(
                get(get(value, "flow", False), "confirm", False),
                call(get(value, "payment", False), advance),
            )
        )
    )

    def _fn38(period=UNDEFINED, *_extra):
        return get(period, "paid", False)
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(
                    get(
                        (
                            await resolve(
                                call(
                                    get(get(value, "flow", False), "quote", False),
                                    get(value, "input", False),
                                )
                            )
                        ),
                        "periods",
                        False,
                    ),
                    "filter",
                    False,
                ),
                _fn38,
            ),
            "length",
            False,
        ),
        4,
    )
    return UNDEFINED


call(
    test,
    "reconcile recovers a lost callback, marks each month once and permits advance payments only within term",
    _fn37,
)


@async_function
async def _fn39(*_extra):
    value = call(fixture)
    assign(
        get(value, "provider", False), "error", construct(Error, "network timeout"), "="
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "begin", False),
                    get(value, "input", False),
                ),
            )
        )
    )
    call(
        get(value, "clock", False),
        call(get(Date, "parse", False), "2026-10-10T00:00:30Z"),
    )

    def _fn40(_arg41=UNDEFINED, *_extra):
        _v42 = _arg41
        path = get(_v42, 0)
        return call(get(path, "startsWith", False), "rentPaymentIntents/")
        return UNDEFINED

    saved = get(
        call(get(call(get(value, "all", False)), "find", False), _fn40), 1, False
    )
    recovered = await resolve(
        call(
            get(get(value, "flow", False), "reconcile", False),
            obj({"intentId": get(saved, "id", False)}),
        )
    )
    call(
        get(js_assert, "equal", False), get(recovered, "orderId", False), "order_test1"
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(value, "provider", False), "orders", False), "length", False),
        1,
    )
    return UNDEFINED


call(
    test,
    "unknown order creation is reconciled by its private receipt, never blindly created twice",
    _fn39,
)


@async_function
async def _fn43(*_extra):
    value = call(fixture)
    intent = await resolve(
        call(get(get(value, "flow", False), "begin", False), get(value, "input", False))
    )
    confirmation = call(get(value, "payment", False), intent)
    body = call(
        get(Buffer, "from", False),
        call(
            get(JSON, "stringify", False),
            obj(
                {"event": "payment.captured"},
                {
                    "payload": obj(
                        {
                            "payment": obj(
                                {
                                    "entity": get(
                                        get(
                                            get(value, "provider", False),
                                            "payments",
                                            False,
                                        ),
                                        0,
                                        False,
                                    )
                                }
                            )
                        }
                    )
                },
            ),
        ),
    )
    secret = "different-webhook-secret"
    signature = call(
        get(
            call(get(call(createHmac, "sha256", secret), "update", False), body),
            "digest",
            False,
        ),
        "hex",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "webhook", False),
                    call(
                        get(Buffer, "concat", False),
                        array([body, call(get(Buffer, "from", False), " ")]),
                    ),
                    signature,
                    secret,
                    "event-one",
                ),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(value, "flow", False), "webhook", False),
                    body,
                    signature,
                    secret,
                    "event-one",
                )
            )
        ),
        obj({"processed": True}),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(value, "flow", False), "webhook", False),
                    body,
                    signature,
                    secret,
                    "event-one",
                )
            )
        ),
        obj({"duplicate": True}),
    )
    late = call(
        get(Buffer, "from", False),
        call(
            get(JSON, "stringify", False),
            obj(
                {"event": "payment.failed"},
                {
                    "payload": obj(
                        {
                            "payment": obj(
                                {
                                    "entity": get(
                                        get(
                                            get(value, "provider", False),
                                            "payments",
                                            False,
                                        ),
                                        0,
                                        False,
                                    )
                                }
                            )
                        }
                    )
                },
            ),
        ),
    )
    (
        await resolve(
            call(
                get(get(value, "flow", False), "webhook", False),
                late,
                call(
                    get(
                        call(
                            get(call(createHmac, "sha256", secret), "update", False),
                            late,
                        ),
                        "digest",
                        False,
                    ),
                    "hex",
                ),
                secret,
                "event-two",
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(value, "get", False),
                ("payments/" + string(get(confirmation, "paymentId", False)) + ""),
            ),
            "status",
            False,
        ),
        "paid",
    )

    def _fn44(_arg45=UNDEFINED, *_extra):
        _v46 = _arg45
        path = get(_v46, 0)
        return call(get(path, "startsWith", False), "payments/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(call(get(value, "all", False)), "filter", False), _fn44),
            "length",
            False,
        ),
        1,
    )
    return UNDEFINED


call(
    test,
    "webhook signs raw bytes and is idempotent even when a failed event arrives after capture",
    _fn43,
)


@async_function
async def _fn47(*_extra):
    value = call(fixture)
    intent = await resolve(
        call(get(get(value, "flow", False), "begin", False), get(value, "input", False))
    )
    call(get(value, "payment", False), intent)
    assign(get(value, "agreement", False), "revision", 2, "=")
    call(get(value, "set", False), "agreements/test", get(value, "agreement", False))
    body = call(
        get(Buffer, "from", False),
        call(
            get(JSON, "stringify", False),
            obj(
                {"event": "payment.captured"},
                {
                    "payload": obj(
                        {
                            "payment": obj(
                                {
                                    "entity": get(
                                        get(
                                            get(value, "provider", False),
                                            "payments",
                                            False,
                                        ),
                                        0,
                                        False,
                                    )
                                }
                            )
                        }
                    )
                },
            ),
        ),
    )
    (
        await resolve(
            call(
                get(get(value, "flow", False), "webhook", False),
                body,
                call(
                    get(
                        call(
                            get(call(createHmac, "sha256", "secret"), "update", False),
                            body,
                        ),
                        "digest",
                        False,
                    ),
                    "hex",
                ),
                "secret",
                "changed",
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(value, "get", False), "payments/pay_test1"), "status", False),
        "reconciliation_required",
    )
    (
        await resolve(
            call(
                get(get(value, "flow", False), "webhook", False),
                body,
                call(
                    get(
                        call(
                            get(call(createHmac, "sha256", "secret"), "update", False),
                            body,
                        ),
                        "digest",
                        False,
                    ),
                    "hex",
                ),
                "secret",
                "changed-again",
            )
        )
    )

    def _fn48(_arg49=UNDEFINED, *_extra):
        _v50 = _arg49
        path = get(_v50, 0)
        return call(get(path, "startsWith", False), "payments/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(call(get(value, "all", False)), "filter", False), _fn48),
            "length",
            False,
        ),
        1,
    )
    return UNDEFINED


call(
    test,
    "capture after changed terms is recorded for reconciliation, not lost or credited to new balances",
    _fn47,
)


@async_function
async def _fn51(*_extra):
    value = call(fixture)
    call(
        get(value, "clock", False),
        call(get(Date, "parse", False), "2026-10-31T18:30:00Z"),
    )
    quote = await resolve(
        call(get(get(value, "flow", False), "quote", False), get(value, "input", False))
    )
    call(
        get(js_assert, "equal", False),
        get(quote, "firstPaymentMonth", False),
        "2026-11",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(value, "flow", False), "begin", False),
                    get(value, "input", False),
                ),
            )
        )
    )
    current = await resolve(
        call(
            get(get(value, "flow", False), "begin", False),
            obj(get(value, "input", False), {"months": array(["2026-11"])}),
        )
    )
    (
        await resolve(
            call(
                get(get(value, "flow", False), "confirm", False),
                call(get(value, "payment", False), current),
            )
        )
    )
    after = await resolve(
        call(get(get(value, "flow", False), "quote", False), get(value, "input", False))
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(after, "periods", False), 0, False), "paid", False),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(after, "periods", False), 1, False), "paid", False),
        True,
    )
    call(get(js_assert, "equal", False), get(after, "depositPaise", False), 0)
    expired = call(fixture)
    call(
        get(expired, "clock", False),
        call(get(Date, "parse", False), "2027-09-01T00:00:00Z"),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(expired, "flow", False), "begin", False),
                    get(expired, "input", False),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "first payment selects the current Indian calendar month, not old unpaid rent or advance months",
    _fn51,
)


@async_function
async def _fn52(*_extra):
    for _item53 in iterable(array(["paused", "snapshot", "membership"])):
        change = _item53
        value = call(fixture)
        intent = await resolve(
            call(
                get(get(value, "flow", False), "begin", False),
                get(value, "input", False),
            )
        )
        call(get(value, "payment", False), intent)
        if truth(binary("===", change, "paused")):
            call(get(value, "set", False), "users/tenant", obj({"paused": True}))
        if truth(binary("===", change, "snapshot")):
            update(get(value, "agreement", False), "monthlyMaintenancePaise", 1, False)
        if truth(binary("===", change, "membership")):
            assign(
                get(get(value, "agreement", False), "agreementCopy", False),
                "people",
                array([]),
                "=",
            )
        call(
            get(value, "set", False), "agreements/test", get(value, "agreement", False)
        )
        body = call(
            get(Buffer, "from", False),
            call(
                get(JSON, "stringify", False),
                obj(
                    {"event": "payment.captured"},
                    {
                        "payload": obj(
                            {
                                "payment": obj(
                                    {
                                        "entity": get(
                                            get(
                                                get(value, "provider", False),
                                                "payments",
                                                False,
                                            ),
                                            0,
                                            False,
                                        )
                                    }
                                )
                            }
                        )
                    },
                ),
            ),
        )
        (
            await resolve(
                call(
                    get(get(value, "flow", False), "webhook", False),
                    body,
                    call(
                        get(
                            call(
                                get(
                                    call(createHmac, "sha256", "secret"),
                                    "update",
                                    False,
                                ),
                                body,
                            ),
                            "digest",
                            False,
                        ),
                        "hex",
                    ),
                    "secret",
                    change,
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(call(get(value, "get", False), "payments/pay_test1"), "status", False),
            "reconciliation_required",
        )

        def _fn54(_arg55=UNDEFINED, *_extra):
            _v56 = _arg55
            path = get(_v56, 0)
            return call(get(path, "startsWith", False), "rentPaymentAccounts/")
            return UNDEFINED

        account = get(
            call(get(call(get(value, "all", False)), "find", False), _fn54), 1, False
        )
        call(
            get(js_assert, "deepEqual", False),
            get(account, "paidMonths", False),
            array([]),
        )
        call(get(js_assert, "equal", False), get(account, "depositPaid", False), False)
    return UNDEFINED


call(
    test,
    "capture races recheck paused profiles, actual snapshot and verified tenant membership",
    _fn52,
)


def _fn57(*_extra):
    value = call(fixture)
    assign(
        get(value, "agreement", False), "startDateISO", "2026-10-16T00:00:00.000", "="
    )
    first = get(
        call(
            rentPeriods, call(reviewSnapshot, get(value, "agreement", False)), "tenant"
        ),
        0,
        False,
    )
    call(get(js_assert, "equal", False), get(first, "days", False), 16)
    call(
        get(js_assert, "equal", False),
        get(first, "rentPaise", False),
        call(get(Math, "round", False), binary("/", binary("*", 1100000, 16), 31)),
    )
    firstTenant = get(
        call(
            rentPeriods,
            call(reviewSnapshot, get(call(fixture), "agreement", False)),
            "tenant",
        ),
        0,
        False,
    )
    secondTenant = get(
        call(
            rentPeriods,
            call(reviewSnapshot, get(call(fixture), "agreement", False)),
            "tenant2",
        ),
        0,
        False,
    )
    call(
        get(js_assert, "equal", False),
        binary(
            "+",
            get(firstTenant, "maintenancePaise", False),
            get(secondTenant, "maintenancePaise", False),
        ),
        20001,
    )
    second = get(
        call(
            rentPeriods, call(reviewSnapshot, get(value, "agreement", False)), "tenant2"
        ),
        0,
        False,
    )
    call(
        get(js_assert, "equal", False),
        binary("+", get(first, "rentPaise", False), get(second, "rentPaise", False)),
        call(get(Math, "round", False), binary("/", binary("*", 2200000, 16), 31)),
    )
    call(
        get(js_assert, "equal", False),
        binary(
            "+",
            get(first, "maintenancePaise", False),
            get(second, "maintenancePaise", False),
        ),
        call(get(Math, "round", False), binary("/", binary("*", 20001, 16), 31)),
    )
    call(
        get(js_assert, "equal", False),
        call(validPaymentSignature, "x", "bad", "secret"),
        False,
    )

    def _fn58(*_extra):
        return call(
            razorpayTestProvider, "rzp_live_not_allowed", "long-test-secret-123456789"
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn58)
    return UNDEFINED


call(
    test,
    "calendar months prorate actual days, bound the term and distribute maintenance without losing paise",
    _fn57,
)
