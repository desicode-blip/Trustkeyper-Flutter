"""Python port of account-email.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.accounts.email_otp import OtpError
from backend.domain.accounts.profile_email import createProfileEmailBinding


@async_function
async def createAccountEmailBinding(options=UNDEFINED, email=UNDEFINED, *_extra):
    initial = call(createProfileEmailBinding, obj(options, {"allowEmailChange": True}))
    context = await resolve(call(get(initial, "check", False), email))
    binding = call(
        createProfileEmailBinding,
        obj(
            options,
            {"allowEmailChange": True},
            {"expectedIdentity": get(context, "identityContext", False)},
        ),
    )

    @async_function
    async def _fn1(address=UNDEFINED, *_extra):
        result = await resolve(call(get(binding, "link", False), address))
        person = await resolve(
            call(
                get(get(options, "auth", False), "getUser", False),
                get(binding, "uid", False),
            )
        )
        profile = await resolve(
            call(get(options, "getProfile", False), get(binding, "uid", False))
        )
        if truth(
            (
                _v8
                if truth(
                    _v8 := (
                        _v7
                        if truth(
                            _v7 := (
                                _v6
                                if truth(
                                    _v6 := (
                                        _v5
                                        if truth(
                                            _v5 := (
                                                _v4
                                                if truth(
                                                    _v4 := (
                                                        _v3
                                                        if truth(
                                                            _v3 := (
                                                                _v2
                                                                if truth(
                                                                    _v2 := get(
                                                                        person,
                                                                        "disabled",
                                                                        False,
                                                                    )
                                                                )
                                                                else binary(
                                                                    "===",
                                                                    chain_end(
                                                                        get(
                                                                            profile,
                                                                            "paused",
                                                                            True,
                                                                        )
                                                                    ),
                                                                    True,
                                                                )
                                                            )
                                                        )
                                                        else binary(
                                                            "!==",
                                                            chain_end(
                                                                call(
                                                                    get(
                                                                        get(
                                                                            person,
                                                                            "email",
                                                                            False,
                                                                        ),
                                                                        "toLowerCase",
                                                                        True,
                                                                    )
                                                                )
                                                            ),
                                                            get(result, "email", False),
                                                        )
                                                    )
                                                )
                                                else binary(
                                                    "!==",
                                                    get(person, "emailVerified", False),
                                                    True,
                                                )
                                            )
                                        )
                                        else unary(
                                            "!", get(person, "phoneNumber", False)
                                        )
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
                                get(get(person, "customClaims", False), "admin", True)
                            ),
                            True,
                        )
                    )
                )
                else chain_end(
                    call(
                        get(
                            get(get(person, "customClaims", False), "roles", True),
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
                    "aborted",
                    "Your account changed. Log in again before continuing.",
                )
            )
        return obj(
            result,
            {
                "customToken": (
                    await resolve(
                        call(
                            get(
                                get(options, "auth", False), "createCustomToken", False
                            ),
                            get(binding, "uid", False),
                            obj(
                                {"trustkeyper_email_otp": True},
                                {
                                    "trustkeyper_verified_phone": get(
                                        person, "phoneNumber", False
                                    )
                                },
                            ),
                        )
                    )
                )
            },
        )
        return UNDEFINED

    return obj(
        {"uid": get(binding, "uid", False)},
        {"identityContext": get(context, "identityContext", False)},
        {"link": _fn1},
    )
    return UNDEFINED
