"""Python port of email-identity.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.accounts.email_otp import OtpError


def createEmailTokenIssuer(_arg1=UNDEFINED, *_extra):
    _v2 = _arg1
    auth = get(_v2, "auth")
    getProfile = get(_v2, "getProfile")

    @async_function
    async def _fn3(email=UNDEFINED, *_extra):
        user = UNDEFINED
        try:
            (user := (await resolve(call(get(auth, "getUserByEmail", False), email))))
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), "auth/user-not-found")):
                raise as_exception(error)
            try:
                (
                    user := (
                        await resolve(
                            call(
                                get(auth, "createUser", False),
                                obj({"email": email}, {"emailVerified": True}),
                            )
                        )
                    )
                )
            except Exception as creationError:
                if truth(
                    binary(
                        "!==",
                        get(creationError, "code", False),
                        "auth/email-already-exists",
                    )
                ):
                    raise as_exception(creationError)
                (
                    user := (
                        await resolve(call(get(auth, "getUserByEmail", False), email))
                    )
                )
        profile = await resolve(call(getProfile, get(user, "uid", False)))
        if truth(
            (
                _v4
                if truth(_v4 := get(user, "disabled", False))
                else binary("===", chain_end(get(profile, "paused", True)), True)
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "permission-denied",
                    "This account is paused. Contact support.",
                )
            )
        if truth(
            (
                _v6
                if truth(
                    _v6 := (
                        _v5
                        if truth(
                            _v5 := chain_end(
                                call(
                                    get(get(profile, "roles", True), "includes", True),
                                    "admin",
                                )
                            )
                        )
                        else binary(
                            "===",
                            chain_end(
                                get(get(user, "customClaims", False), "admin", True)
                            ),
                            True,
                        )
                    )
                )
                else chain_end(
                    call(
                        get(
                            get(get(user, "customClaims", False), "roles", True),
                            "includes",
                            True,
                        ),
                        "admin",
                    )
                )
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "permission-denied",
                    "Administrators must use the admin sign-in page.",
                )
            )
        if truth(unary("!", get(user, "emailVerified", False))):
            (
                await resolve(
                    call(
                        get(auth, "updateUser", False),
                        get(user, "uid", False),
                        obj({"emailVerified": True}),
                    )
                )
            )
        claims = obj({"trustkeyper_email_otp": True})
        if truth(
            (
                call(
                    get(Regex("^\\+[1-9]\\d{7,14}$", ""), "test", False),
                    get(user, "phoneNumber", False),
                )
                if truth(
                    _v7 := binary(
                        "===",
                        unary("typeof", get(user, "phoneNumber", False)),
                        "string",
                    )
                )
                else _v7
            )
        ):
            assign(
                claims,
                "trustkeyper_verified_phone",
                get(user, "phoneNumber", False),
                "=",
            )
        return obj(
            {
                "customToken": (
                    await resolve(
                        call(
                            get(auth, "createCustomToken", False),
                            get(user, "uid", False),
                            claims,
                        )
                    )
                )
            }
        )
        return UNDEFINED

    return _fn3
    return UNDEFINED
