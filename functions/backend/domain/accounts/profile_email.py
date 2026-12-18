"""Python port of profile-email.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.accounts.email_otp import normalizeEmail, OtpError


def createProfileEmailBinding(_arg1=UNDEFINED, *_extra):
    _v2 = _arg1
    auth = get(_v2, "auth")
    getProfile = get(_v2, "getProfile")
    updateProfile = get(_v2, "updateProfile")
    uid = get(_v2, "uid")
    authTime = get(_v2, "authTime")
    _v3 = get(_v2, "now")
    if _v3 is UNDEFINED:
        _v3 = get(Date, "now", False)
    now = _v3
    _v4 = get(_v2, "allowEmailChange")
    if _v4 is UNDEFINED:
        _v4 = False
    allowEmailChange = _v4
    _v5 = get(_v2, "expectedIdentity")
    if _v5 is UNDEFINED:
        _v5 = None
    expectedIdentity = _v5

    @async_function
    async def check(value=UNDEFINED, *_extra):
        if truth(
            (
                _v6
                if truth(_v6 := binary("!==", unary("typeof", uid), "string"))
                else unary("!", uid)
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "unauthenticated",
                    "Log in with your phone before verifying your email.",
                )
            )
        age = binary("-", binary("/", call(now), 1000), authTime)
        if truth(
            (
                _v8
                if truth(
                    _v8 := (
                        _v7
                        if truth(
                            _v7 := unary(
                                "!", call(get(Number, "isInteger", False), authTime)
                            )
                        )
                        else binary("<", age, unary("-", 60))
                    )
                )
                else binary(">", age, binary("*", 15, 60))
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "unauthenticated",
                    "For safety, log in again before verifying your email.",
                )
            )
        email = call(normalizeEmail, value)
        user = await resolve(call(get(auth, "getUser", False), uid))
        profile = await resolve(call(getProfile, uid))
        if truth(
            (
                _v13
                if truth(
                    _v13 := (
                        _v12
                        if truth(
                            _v12 := (
                                _v11
                                if truth(
                                    _v11 := (
                                        _v10
                                        if truth(
                                            _v10 := (
                                                _v9
                                                if truth(
                                                    _v9 := get(user, "disabled", False)
                                                )
                                                else binary(
                                                    "===",
                                                    chain_end(
                                                        get(profile, "paused", True)
                                                    ),
                                                    True,
                                                )
                                            )
                                        )
                                        else unary("!", get(user, "phoneNumber", False))
                                    )
                                )
                                else chain_end(
                                    call(
                                        get(
                                            get(profile, "roles", True),
                                            "includes",
                                            True,
                                        ),
                                        "admin",
                                    )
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
                    "This account cannot use profile email verification.",
                )
            )

        def _fn14(role=UNDEFINED, *_extra):
            return call(
                get(array(["broker", "owner", "tenant"]), "includes", False), role
            )
            return UNDEFINED

        if truth(
            (
                unary(
                    "!",
                    chain_end(
                        call(get(get(profile, "roles", True), "some", True), _fn14)
                    ),
                )
                if truth(_v15 := allowEmailChange)
                else _v15
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "permission-denied",
                    "Finish setting up your account before editing its email.",
                )
            )
        identityContext = call(
            get(JSON, "stringify", False),
            array(
                [
                    (
                        ""
                        if nullish(
                            _v16 := chain_end(
                                call(
                                    get(get(user, "email", False), "toLowerCase", True)
                                )
                            )
                        )
                        else _v16
                    ),
                    get(user, "phoneNumber", False),
                ]
            ),
        )
        if truth(
            (
                binary("!==", expectedIdentity, identityContext)
                if truth(_v17 := binary("!==", expectedIdentity, None))
                else _v17
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "aborted",
                    "Your account contact changed. Request a new email code.",
                )
            )
        if truth(
            (
                binary(
                    "!==",
                    call(get(get(user, "email", False), "toLowerCase", False)),
                    email,
                )
                if truth(
                    _v19 := (
                        get(user, "email", False)
                        if truth(_v18 := unary("!", allowEmailChange))
                        else _v18
                    )
                )
                else _v19
            )
        ):
            raise as_exception(
                construct(
                    OtpError,
                    "failed-precondition",
                    "Changing an existing account email requires account recovery. Contact support.",
                )
            )
        try:
            existing = await resolve(call(get(auth, "getUserByEmail", False), email))
            if truth(binary("!==", get(existing, "uid", False), uid)):
                raise as_exception(
                    construct(
                        OtpError,
                        "already-exists",
                        "This email belongs to another account. Use a different email or contact support.",
                    )
                )
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), "auth/user-not-found")):
                raise as_exception(error)
        return obj(
            {"email": email}, {"profile": profile}, {"identityContext": identityContext}
        )
        return UNDEFINED

    @async_function
    async def link(value=UNDEFINED, *_extra):
        _v20 = await resolve(call(check, value))
        email = get(_v20, "email")
        profile = get(_v20, "profile")
        try:
            (
                await resolve(
                    call(
                        get(auth, "updateUser", False),
                        uid,
                        obj({"email": email}, {"emailVerified": True}),
                    )
                )
            )
        except Exception as error:
            if truth(
                binary("===", get(error, "code", False), "auth/email-already-exists")
            ):
                raise as_exception(
                    construct(
                        OtpError,
                        "already-exists",
                        "This email belongs to another account. Contact support.",
                    )
                )
            raise as_exception(error)
        if truth(profile):
            (await resolve(call(updateProfile, uid, email)))
        return obj({"uid": uid}, {"email": email}, {"verified": True})
        return UNDEFINED

    return obj({"uid": uid}, {"check": check}, {"link": link})
    return UNDEFINED
