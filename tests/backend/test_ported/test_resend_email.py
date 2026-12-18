"""Python port of test/resend-email.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.infrastructure.email.resend_email import createResendEmailSender

input = obj(
    {"email": "owner@example.com"},
    {"code": "012345"},
    {"challengeId": "single-use-challenge"},
)
settings = obj(
    {"apiKey": "provider-test-fixture"},
    {"from": "TrustKeyper <noreply@trustkeyper.com>"},
)


@async_function
async def _fn1(*_extra):
    @async_function
    async def _fn2(url=UNDEFINED, request=UNDEFINED, *_extra):
        call(get(js_assert, "equal", False), url, "https://api.resend.com/emails")
        call(get(js_assert, "equal", False), get(request, "method", False), "POST")
        call(
            get(js_assert, "equal", False),
            get(get(request, "headers", False), "Idempotency-Key", False),
            get(input, "challengeId", False),
        )
        call(
            get(js_assert, "equal", False),
            get(get(request, "headers", False), "Authorization", False),
            ("Bearer " + string(get(settings, "apiKey", False)) + ""),
        )
        body = call(get(JSON, "parse", False), get(request, "body", False))
        call(
            get(js_assert, "deepEqual", False),
            get(body, "to", False),
            array([get(input, "email", False)]),
        )
        call(
            get(js_assert, "equal", False),
            get(body, "from", False),
            get(settings, "from", False),
        )
        call(
            get(js_assert, "ok", False),
            call(
                get(get(body, "text", False), "includes", False),
                get(input, "code", False),
            ),
        )
        call(
            get(js_assert, "ok", False),
            call(
                get(get(body, "html", False), "includes", False),
                get(input, "code", False),
            ),
        )
        call(
            get(js_assert, "ok", False),
            binary("instanceof", get(request, "signal", False), AbortSignal),
        )

        @async_function
        async def _fn3(*_extra):
            return obj({"id": "provider-message-id"})
            return UNDEFINED

        return obj({"ok": True}, {"json": _fn3})
        return UNDEFINED

    send = call(createResendEmailSender, obj(settings, {"fetchRequest": _fn2}))
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(send, input))),
        obj({"id": "provider-message-id"}),
    )
    return UNDEFINED


call(
    test,
    "email provider sends the complete code with a bounded request and idempotency",
    _fn1,
)


@async_function
async def _fn4(*_extra):
    @async_function
    async def _fn5(*_extra):
        return obj({"ok": False})
        return UNDEFINED

    send = call(createResendEmailSender, obj(settings, {"fetchRequest": _fn5}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(send, input),
                obj({"message": "Email provider rejected delivery."}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "provider rejection does not expose credentials or claim successful sending",
    _fn4,
)


@async_function
async def _fn6(*_extra):
    for _item7 in iterable(array([obj(), obj({"id": ""}), obj({"id": 123})])):
        result = _item7

        @async_function
        async def _fn8(*_extra):
            @async_function
            async def _fn9(*_extra):
                return result
                return UNDEFINED

            return obj({"ok": True}, {"json": _fn9})
            return UNDEFINED

        send = call(createResendEmailSender, obj(settings, {"fetchRequest": _fn8}))
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(send, input),
                    obj({"message": "Email provider did not confirm acceptance."}),
                )
            )
        )
    return UNDEFINED


call(test, "malformed successful response is not delivery acceptance", _fn6)


@async_function
async def _fn10(*_extra):
    requests = 0

    @async_function
    async def _fn11(*_extra):
        nonlocal requests
        update_local(requests, (requests := binary("+", requests, 1)))
        raise as_exception(construct(Error, "Should not send"))
        return UNDEFINED

    fetchRequest = _fn11
    for _item12 in iterable(
        array(
            [
                array([obj(settings, {"apiKey": ""}), input]),
                array([settings, obj(input, {"code": "12345"})]),
                array([settings, obj(input, {"challengeId": ""})]),
            ]
        )
    ):
        _v13 = _item12
        configuration = get(_v13, 0)
        request = get(_v13, 1)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        call(
                            createResendEmailSender,
                            obj(configuration, {"fetchRequest": fetchRequest}),
                        ),
                        request,
                    ),
                )
            )
        )
    call(get(js_assert, "equal", False), requests, 0)
    return UNDEFINED


call(test, "invalid OTP and missing configuration never reach the provider", _fn10)
