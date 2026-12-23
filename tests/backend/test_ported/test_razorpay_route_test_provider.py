"""Python port of test/razorpay-route-test-provider.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(reply=UNDEFINED, status=UNDEFINED, *_extra):
    if status is UNDEFINED:
        status = 200
    calls = array([])

    @async_function
    async def _fn1(url=UNDEFINED, options=UNDEFINED, *_extra):
        call(get(calls, "push", False), obj({"url": url}, options))

        @async_function
        async def _fn2(*_extra):
            return call(structuredClone, reply)
            return UNDEFINED

        return obj(
            {"ok": binary("===", status, 200)}, {"status": status}, {"json": _fn2}
        )
        return UNDEFINED

    provider = call(razorpayRouteTestProvider, key, secret, _fn1)
    return obj({"provider": provider}, {"calls": calls})
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.infrastructure.payments.razorpay_route_test_provider import razorpayRouteTestProvider, routeTransferState

key = "rzp_test_FixtureOnly"
secret = "fixture-only-secret-not-a-real-credential"


@async_function
async def _fn3(*_extra):
    def _fn4(*_extra):
        return call(razorpayRouteTestProvider, "rzp_live_FixtureOnly", secret)
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn4)
    _v5 = call(fixture, obj())
    provider = get(_v5, "provider")
    calls = get(_v5, "calls")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(provider, "linkedAccount", False), "../accounts"),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(provider, "transfer", False), "trf_one/unsafe"),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(provider, "createHeldTransfers", False),
                    "pay_one",
                    array(
                        [
                            obj(
                                {"accountId": "acc_one"},
                                {"amountPaise": 1.2},
                                {"operationId": "fixture"},
                            )
                        ]
                    ),
                ),
            )
        )
    )
    call(get(js_assert, "equal", False), get(calls, "length", False), 0)
    return UNDEFINED


call(
    test,
    "Route adapter rejects live credentials and invalid IDs without a network write",
    _fn3,
)


@async_function
async def _fn6(*_extra):
    replies = array(
        [
            obj({"id": "acc_one"}, {"type": "route"}, {"status": "created"}),
            obj(
                {"id": "acc_prd_one"},
                {"account_id": "acc_one"},
                {"product_name": "route"},
                {"activation_status": "needs_clarification"},
            ),
        ]
    )

    @async_function
    async def _fn7(*_extra):
        @async_function
        async def _fn8(*_extra):
            return call(get(replies, "shift", False))
            return UNDEFINED

        return obj({"ok": True}, {"json": _fn8})
        return UNDEFINED

    provider = call(razorpayRouteTestProvider, key, secret, _fn7)
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(provider, "readiness", False), "acc_one", "acc_prd_one")
                )
            ),
            "ready",
            False,
        ),
        False,
    )
    mismatch = call(fixture, obj({"id": "acc_other"}, {"type": "route"}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(mismatch, "provider", False), "linkedAccount", False),
                    "acc_one",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "readiness requires the actual activated Route configuration, not a client assertion",
    _fn6,
)


@async_function
async def _fn9(*_extra):
    for status, verification, expected in [
        ("created", "verified", True),
        ("created", "pending", False),
        ("created", "failed", False),
        ("suspended", "verified", False),
        (UNDEFINED, "verified", False),
    ]:
        replies = array(
            [
                obj(
                    {"id": "acc_one"},
                    {"type": "route"},
                    (obj({"status": status}) if truth(status) else obj()),
                ),
                obj(
                    {"id": "acc_prd_one"},
                    {"account_id": "acc_one"},
                    {"product_name": "route"},
                    {"activation_status": "activated"},
                    {"active_configuration": {"settlement_accounts": [
                        {"method": "bank_account", "active": True, "verification_status": verification},
                    ]}},
                ),
            ]
        )

        @async_function
        async def _fn11(*_extra):
            @async_function
            async def _fn12(*_extra):
                return call(get(replies, "shift", False))
                return UNDEFINED

            return obj({"ok": True}, {"json": _fn12})
            return UNDEFINED

        provider = call(razorpayRouteTestProvider, key, secret, _fn11)
        call(
            get(js_assert, "equal", False),
            get(
                (
                    await resolve(
                        call(
                            get(provider, "readiness", False), "acc_one", "acc_prd_one"
                        )
                    )
                ),
                "ready",
                False,
            ),
            expected,
        )
    return UNDEFINED


call(
    test,
    "activated configuration requires a created account and verified bank",
    _fn9,
)


@async_function
async def _fn13(*_extra):
    _v14 = call(
        fixture,
        obj(
            {"entity": "collection"},
            {"items": array([obj({"id": "trf_one"}, {"status": "pending"})])},
        ),
    )
    provider = get(_v14, "provider")
    calls = get(_v14, "calls")
    result = await resolve(
        call(
            get(provider, "createHeldTransfers", False),
            "pay_one",
            array(
                [
                    obj(
                        {"accountId": "acc_one"},
                        {"amountPaise": 12345},
                        {"operationId": "reserved-operation"},
                    )
                ]
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(result, 0, False), "status", False),
        "pending",
    )
    call(
        get(js_assert, "equal", False),
        get(get(calls, 0, False), "url", False),
        "https://api.razorpay.com/v1/payments/pay_one/transfers",
    )
    call(
        get(js_assert, "equal", False),
        get(get(calls, 0, False), "method", False),
        "POST",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            get(
                call(
                    get(JSON, "parse", False), get(get(calls, 0, False), "body", False)
                ),
                "transfers",
                False,
            ),
            0,
            False,
        ),
        obj(
            {"account": "acc_one"},
            {"amount": 12345},
            {"currency": "INR"},
            {"on_hold": True},
            {"notes": obj({"tk_route_operation": "reserved-operation"})},
        ),
    )
    return UNDEFINED


call(
    test,
    "payment transfers are held and INR with a reserved operation; no auto-release or payout claim",
    _fn13,
)


@async_function
async def _fn15(*_extra):
    _v16 = call(fixture, obj({"id": "trf_one"}, {"on_hold": False}))
    provider = get(_v16, "provider")
    calls = get(_v16, "calls")
    (await resolve(call(get(provider, "hold", False), "trf_one", False)))
    call(
        get(js_assert, "equal", False),
        get(get(calls, 0, False), "method", False),
        "PATCH",
    )
    call(
        get(js_assert, "deepEqual", False),
        call(get(JSON, "parse", False), get(get(calls, 0, False), "body", False)),
        obj({"on_hold": False}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        get(call(fixture, obj(), 503), "provider", False),
                        "transfer",
                        False,
                    ),
                    "trf_one",
                ),
                obj({"code": "unavailable"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        get(call(fixture, obj(), 403), "provider", False),
                        "linkedAccount",
                        False,
                    ),
                    "acc_one",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        get(call(fixture, obj()), "provider", False), "transfers", False
                    ),
                    "pay_one",
                ),
                obj({"code": "unavailable"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "settlement hold changes use PATCH; uncertain responses do not encourage another transfer",
    _fn15,
)


def _fn17(*_extra):
    transfer = obj(
        {"id": "trf_one"},
        {"entity": "transfer"},
        {"status": "processed"},
        {"currency": "INR"},
        {"amount": 10000},
        {"amount_reversed": 0},
        {"on_hold": False},
        {"recipient_settlement_id": "setl_one"},
    )
    call(
        get(js_assert, "equal", False),
        call(routeTransferState, transfer),
        "awaiting_settlement",
    )
    call(
        get(js_assert, "equal", False),
        call(routeTransferState, obj(transfer, {"on_hold": True})),
        "held",
    )
    call(
        get(js_assert, "equal", False),
        call(
            routeTransferState,
            transfer,
            obj(
                {"id": "setl_other"}, {"entity": "settlement"}, {"status": "processed"}
            ),
        ),
        "awaiting_settlement",
    )
    call(
        get(js_assert, "equal", False),
        call(
            routeTransferState,
            transfer,
            obj({"id": "setl_one"}, {"entity": "settlement"}, {"status": "processed"}),
        ),
        "settled",
    )
    call(
        get(js_assert, "equal", False),
        call(routeTransferState, obj(transfer, {"amount_reversed": 1})),
        "partially_reversed",
    )
    call(
        get(js_assert, "equal", False),
        call(routeTransferState, obj(transfer, {"amount_reversed": 10000})),
        "reversed",
    )
    return UNDEFINED


call(
    test,
    "a processed transfer is not money in the bank until the matching settlement is processed",
    _fn17,
)
