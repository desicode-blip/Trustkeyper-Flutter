"""Python port of resend-email.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.infrastructure.http import fetch


def createResendEmailSender(_arg1=UNDEFINED, *_extra):
    _v2 = _arg1
    apiKey = get(_v2, "apiKey")
    js_from = get(_v2, "from")
    _v3 = get(_v2, "fetchRequest")
    if _v3 is UNDEFINED:
        _v3 = fetch
    fetchRequest = _v3

    @async_function
    async def _fn4(_arg5=UNDEFINED, *_extra):
        _v6 = _arg5
        email = get(_v6, "email")
        code = get(_v6, "code")
        challengeId = get(_v6, "challengeId")
        if truth(
            (
                _v9
                if truth(
                    _v9 := (
                        _v8
                        if truth(
                            _v8 := (
                                _v7
                                if truth(_v7 := unary("!", apiKey))
                                else unary("!", js_from)
                            )
                        )
                        else unary(
                            "!", call(get(Regex("^\\d{6}$", ""), "test", False), code)
                        )
                    )
                )
                else unary("!", challengeId)
            )
        ):
            raise as_exception(construct(Error, "Email delivery is not configured."))
        response = await resolve(
            call(
                fetchRequest,
                "https://api.resend.com/emails",
                obj(
                    {"method": "POST"},
                    {
                        "headers": obj(
                            {"Authorization": ("Bearer " + string(apiKey) + "")},
                            {"Content-Type": "application/json"},
                            {"Idempotency-Key": challengeId},
                        )
                    },
                    {
                        "body": call(
                            get(JSON, "stringify", False),
                            obj(
                                {"from": js_from},
                                {"to": array([email])},
                                {"subject": "Your TrustKeyper verification code"},
                                {
                                    "text": (
                                        "Your TrustKeyper verification code is "
                                        + string(code)
                                        + ". It expires in 5 minutes. Do not share this code. If you did not request it, ignore this email."
                                    )
                                },
                                {
                                    "html": (
                                        '<h2>Verify your TrustKeyper email</h2><p>Your verification code:</p><p style="font-size:32px;font-weight:bold;letter-spacing:8px">'
                                        + string(code)
                                        + "</p><p>Expires in 5 minutes. Do not share this code.</p><p>If you did not request it, ignore this email.</p>"
                                    )
                                },
                            ),
                        )
                    },
                    {"signal": call(get(AbortSignal, "timeout", False), 10000)},
                ),
            )
        )
        if truth(unary("!", get(response, "ok", False))):
            raise as_exception(construct(Error, "Email provider rejected delivery."))
        result = await resolve(call(get(response, "json", False)))
        if truth(
            (
                _v10
                if truth(
                    _v10 := binary(
                        "!==", unary("typeof", get(result, "id", False)), "string"
                    )
                )
                else unary("!", get(result, "id", False))
            )
        ):
            raise as_exception(
                construct(Error, "Email provider did not confirm acceptance.")
            )
        return obj({"id": get(result, "id", False)})
        return UNDEFINED

    return _fn4
    return UNDEFINED
