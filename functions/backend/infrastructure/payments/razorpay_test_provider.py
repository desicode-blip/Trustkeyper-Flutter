"""Python port of razorpay-test-provider.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.infrastructure.http import fetch
from backend.domain.payments.rent_payments import PaymentError


def razorpayTestProvider(
    keyId=UNDEFINED, keySecret=UNDEFINED, fetcher=UNDEFINED, *_extra
):
    if fetcher is UNDEFINED:
        fetcher = fetch

    @async_function
    async def request(path=UNDEFINED, body=UNDEFINED, *_extra):
        response = await resolve(
            call(
                fetcher,
                ("https://api.razorpay.com/v1/" + string(path) + ""),
                obj(
                    {"method": ("POST" if truth(body) else "GET")},
                    {"signal": call(get(AbortSignal, "timeout", False), 20000)},
                    {
                        "headers": obj(
                            {
                                "Authorization": (
                                    "Basic "
                                    + string(
                                        call(
                                            get(
                                                call(
                                                    get(Buffer, "from", False),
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
                        obj({"body": call(get(JSON, "stringify", False), body)})
                        if truth(body)
                        else obj()
                    ),
                ),
            )
        )
        if truth(unary("!", get(response, "ok", False))):
            error = construct(
                PaymentError,
                "unavailable",
                "The test gateway could not confirm this request.",
            )
            assign(
                error,
                "definitive",
                (
                    binary("!==", get(response, "status", False), 429)
                    if truth(
                        _v3 := (
                            binary("!==", get(response, "status", False), 408)
                            if truth(
                                _v2 := (
                                    binary("<", get(response, "status", False), 500)
                                    if truth(
                                        _v1 := binary(
                                            ">=", get(response, "status", False), 400
                                        )
                                    )
                                    else _v1
                                )
                            )
                            else _v2
                        )
                    )
                    else _v3
                ),
                "=",
            )
            raise as_exception(error)
        return call(get(response, "json", False))
        return UNDEFINED

    @async_function
    async def collection(path=UNDEFINED, *_extra):
        result = await resolve(call(request, path))
        if truth(
            (
                _v4
                if truth(
                    _v4 := binary("!==", get(result, "entity", False), "collection")
                )
                else unary(
                    "!", call(get(Array, "isArray", False), get(result, "items", False))
                )
            )
        ):
            raise as_exception(
                construct(PaymentError, "internal", "Unexpected gateway collection.")
            )
        return get(result, "items", False)
        return UNDEFINED

    if truth(
        (
            _v7
            if truth(
                _v7 := (
                    _v6
                    if truth(
                        _v6 := unary(
                            "!",
                            call(
                                get(
                                    Regex("^rzp_test_[A-Za-z0-9]+$", ""), "test", False
                                ),
                                ("" if nullish(_v5 := keyId) else _v5),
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
                "Only configured Razorpay test credentials are enabled.",
            )
        )

    def _fn8(body=UNDEFINED, *_extra):
        return call(request, "orders", body)
        return UNDEFINED

    def _fn9(receipt=UNDEFINED, *_extra):
        return call(
            collection,
            (
                "orders?receipt="
                + string(call(encodeURIComponent, receipt))
                + "&count=100"
            ),
        )
        return UNDEFINED

    def _fn10(id=UNDEFINED, *_extra):
        return call(request, ("payments/" + string(call(encodeURIComponent, id)) + ""))
        return UNDEFINED

    def _fn11(id=UNDEFINED, *_extra):
        return call(
            collection, ("orders/" + string(call(encodeURIComponent, id)) + "/payments")
        )
        return UNDEFINED

    return obj(
        {"keyId": keyId},
        {"keySecret": keySecret},
        {"createOrder": _fn8},
        {"findOrders": _fn9},
        {"payment": _fn10},
        {"orderPayments": _fn11},
    )
    return UNDEFINED
