"""Python port of email-functions.js; callable/data contracts preserved."""

from backend.compat import *


def service(binding=UNDEFINED, purpose=UNDEFINED, *_extra):
    if binding is UNDEFINED:
        binding = None
    if purpose is UNDEFINED:
        purpose = "profile-email" if truth(binding) else "sign-in"
    database = call(getFirestore)
    auth = call(getAuth)

    def _fn3(handler=UNDEFINED, *_extra):
        def _fn4(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn5(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn6(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "set", False),
                    call(get(database, "doc", False), path),
                    data,
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn5}, {"set": _fn6}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn4)
        return UNDEFINED

    @async_function
    async def _fn7(uid=UNDEFINED, *_extra):
        return call(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(
                                    get(database, "doc", False),
                                    ("users/" + string(uid) + ""),
                                ),
                                "get",
                                False,
                            )
                        )
                    )
                ),
                "data",
                False,
            )
        )
        return UNDEFINED

    return call(
        createEmailOtpService,
        obj(
            {"purpose": purpose},
            {
                "subjectUid": (
                    None
                    if nullish(_v1 := chain_end(get(binding, "uid", True)))
                    else _v1
                )
            },
            {
                "subjectContext": (
                    None
                    if nullish(_v2 := chain_end(get(binding, "identityContext", True)))
                    else _v2
                )
            },
            {"secret": call(get(otpSecret, "value", False))},
            {"store": obj({"transaction": _fn3})},
            {
                "sendMail": call(
                    createResendEmailSender,
                    obj(
                        {"apiKey": call(get(resendApiKey, "value", False))},
                        {"from": emailFrom},
                    ),
                )
            },
            {
                "issueToken": (
                    get(binding, "link", False)
                    if truth(binding)
                    else call(
                        createEmailTokenIssuer,
                        obj({"auth": auth}, {"getProfile": _fn7}),
                    )
                )
            },
        ),
    )
    return UNDEFINED


@async_function
async def execute(name=UNDEFINED, operation=UNDEFINED, *_extra):
    try:
        return await resolve(call(operation))
    except Exception as error:
        if truth(binary("instanceof", error, OtpError)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        call(
            logError,
            "Email OTP operation failed",
            call(emailFailureMetadata, name, error),
        )
        raise as_exception(
            construct(
                HttpsError,
                "internal",
                "Email sign-in could not be completed. Request a new code and try again.",
            )
        )
    return UNDEFINED


def profileBindingOptions(request=UNDEFINED, *_extra):
    database = call(getFirestore)

    @async_function
    async def _fn8(uid=UNDEFINED, *_extra):
        return call(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(
                                    get(database, "doc", False),
                                    ("users/" + string(uid) + ""),
                                ),
                                "get",
                                False,
                            )
                        )
                    )
                ),
                "data",
                False,
            )
        )
        return UNDEFINED

    def _fn9(uid=UNDEFINED, email=UNDEFINED, *_extra):
        return call(
            get(
                call(get(database, "doc", False), ("users/" + string(uid) + "")),
                "update",
                False,
            ),
            obj(
                {"email": email},
                {"emailVerifiedAt": call(get(FieldValue, "serverTimestamp", False))},
                {"updatedAt": call(get(FieldValue, "serverTimestamp", False))},
            ),
        )
        return UNDEFINED

    return obj(
        {"auth": call(getAuth)},
        {"uid": chain_end(get(get(request, "auth", False), "uid", True))},
        {
            "authTime": chain_end(
                get(get(get(request, "auth", False), "token", True), "auth_time", False)
            )
        },
        {"getProfile": _fn8},
        {"updateProfile": _fn9},
    )
    return UNDEFINED


def profileBinding(request=UNDEFINED, *_extra):
    return call(createProfileEmailBinding, call(profileBindingOptions, request))
    return UNDEFINED


from backend.firebase_bridge import getAuth
from backend.firebase_bridge import FieldValue, getFirestore
from backend.firebase_bridge import defineSecret
from backend.firebase_bridge import HttpsError, onCall
from backend.firebase_bridge import error as logError
from backend.email_diagnostics import emailFailureMetadata
from backend.email_otp import createEmailOtpService, OtpError
from backend.email_identity import createEmailTokenIssuer
from backend.profile_email import createProfileEmailBinding
from backend.account_email import createAccountEmailBinding
from backend.resend_email import createResendEmailSender

resendApiKey = call(defineSecret, "RESEND_API_KEY")
otpSecret = call(defineSecret, "EMAIL_OTP_SECRET")
emailFrom = "TrustKeyper <noreply@trustkeyper.com>"
options = obj(
    {"region": "asia-south1"},
    {"maxInstances": 3},
    {"timeoutSeconds": 60},
    {"cpu": "gcf_gen1"},
    {"concurrency": 1},
    {"memory": "256MiB"},
    {"secrets": array([resendApiKey, otpSecret])},
)


def _fn10(request=UNDEFINED, *_extra):
    def _fn11(*_extra):
        return call(
            get(call(service), "request", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {"ip": get(get(request, "rawRequest", False), "ip", False)},
            ),
        )
        return UNDEFINED

    return call(execute, "requestEmailOtp", _fn11)
    return UNDEFINED


requestEmailOtp = call(onCall, options, _fn10)


def _fn12(request=UNDEFINED, *_extra):
    def _fn13(*_extra):
        return call(
            get(call(service), "verify", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {
                    "challengeId": chain_end(
                        get(get(request, "data", False), "challengeId", True)
                    )
                },
                {"code": chain_end(get(get(request, "data", False), "code", True))},
            ),
        )
        return UNDEFINED

    return call(execute, "verifyEmailOtp", _fn13)
    return UNDEFINED


verifyEmailOtp = call(onCall, options, _fn12)


def _fn14(request=UNDEFINED, *_extra):
    @async_function
    async def _fn15(*_extra):
        binding = call(profileBinding, request)
        (
            await resolve(
                call(
                    get(binding, "check", False),
                    chain_end(get(get(request, "data", False), "email", True)),
                )
            )
        )
        return call(
            get(call(service, binding), "request", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {"ip": get(get(request, "rawRequest", False), "ip", False)},
            ),
        )
        return UNDEFINED

    return call(execute, "requestProfileEmailOtp", _fn15)
    return UNDEFINED


requestProfileEmailOtp = call(onCall, options, _fn14)


def _fn16(request=UNDEFINED, *_extra):
    @async_function
    async def _fn17(*_extra):
        binding = call(profileBinding, request)
        (
            await resolve(
                call(
                    get(binding, "check", False),
                    chain_end(get(get(request, "data", False), "email", True)),
                )
            )
        )
        return call(
            get(call(service, binding), "verify", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {
                    "challengeId": chain_end(
                        get(get(request, "data", False), "challengeId", True)
                    )
                },
                {"code": chain_end(get(get(request, "data", False), "code", True))},
            ),
        )
        return UNDEFINED

    return call(execute, "verifyProfileEmailOtp", _fn17)
    return UNDEFINED


verifyProfileEmailOtp = call(onCall, options, _fn16)


def _fn18(request=UNDEFINED, *_extra):
    @async_function
    async def _fn19(*_extra):
        binding = await resolve(
            call(
                createAccountEmailBinding,
                call(profileBindingOptions, request),
                chain_end(get(get(request, "data", False), "email", True)),
            )
        )
        return call(
            get(call(service, binding, "account-email"), "request", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {"ip": get(get(request, "rawRequest", False), "ip", False)},
            ),
        )
        return UNDEFINED

    return call(execute, "requestAccountEmailOtp", _fn19)
    return UNDEFINED


requestAccountEmailOtp = call(onCall, options, _fn18)


def _fn20(request=UNDEFINED, *_extra):
    @async_function
    async def _fn21(*_extra):
        binding = await resolve(
            call(
                createAccountEmailBinding,
                call(profileBindingOptions, request),
                chain_end(get(get(request, "data", False), "email", True)),
            )
        )
        return call(
            get(call(service, binding, "account-email"), "verify", False),
            obj(
                {"email": chain_end(get(get(request, "data", False), "email", True))},
                {
                    "challengeId": chain_end(
                        get(get(request, "data", False), "challengeId", True)
                    )
                },
                {"code": chain_end(get(get(request, "data", False), "code", True))},
            ),
        )
        return UNDEFINED

    return call(execute, "verifyAccountEmailOtp", _fn21)
    return UNDEFINED


verifyAccountEmailOtp = call(onCall, options, _fn20)
