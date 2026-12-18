"""Python port of account-profile.js; callable/data contracts preserved."""

from backend.shared.compat import *


class AccountProfileError(DomainError):
    pass


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(AccountProfileError, code, message))
    return UNDEFINED


requireValue = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(value, "trim", False))
        if truth(binary("===", unary("typeof", value), "string"))
        else ""
    )
    return UNDEFINED


clean = _fn2


def createAccountProfileService(_arg3=UNDEFINED, *_extra):
    _v4 = _arg3
    auth = get(_v4, "auth")
    identity = get(_v4, "identity")
    store = get(_v4, "store")
    _v5 = get(_v4, "now")
    if _v5 is UNDEFINED:
        _v5 = get(Date, "now", False)
    now = _v5

    @async_function
    async def profile(transaction=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        current = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )

        def _fn7(role=UNDEFINED, *_extra):
            return call(
                get(array(["broker", "owner", "tenant"]), "includes", False), role
            )
            return UNDEFINED

        call(
            requireValue,
            (
                chain_end(call(get(get(current, "roles", False), "some", True), _fn7))
                if truth(
                    _v8 := (
                        binary("!==", get(current, "paused", False), True)
                        if truth(_v6 := current)
                        else _v6
                    )
                )
                else _v8
            ),
            "This account cannot edit its profile.",
            "permission-denied",
        )
        return current
        return UNDEFINED

    def details(current=UNDEFINED, person=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("!==", get(person, "disabled", False), True)
                if truth(
                    _v9 := binary(
                        "===", get(person, "uid", False), get(auth, "uid", False)
                    )
                )
                else _v9
            ),
            "This login is unavailable.",
            "permission-denied",
        )
        return obj(
            {
                "displayName": (
                    _v10
                    if truth(_v10 := call(clean, get(current, "displayName", False)))
                    else call(clean, get(person, "displayName", False))
                )
            },
            {"phone": call(clean, get(person, "phoneNumber", False))},
            {
                "phoneVerified": unary(
                    "!", unary("!", get(person, "phoneNumber", False))
                )
            },
            {"email": call(clean, get(person, "email", False))},
            {"emailVerified": binary("===", get(person, "emailVerified", False), True)},
            {"city": call(clean, get(current, "city", False))},
            {"reraNumber": call(clean, get(current, "reraNumber", False))},
            {"language": "en"},
            {"bankName": call(clean, get(current, "bankName", False))},
            {
                "bankAccountLast4": call(
                    clean,
                    (
                        get(current, "payoutBankAccountLast4", False)
                        if nullish(_v11 := get(current, "bankAccountLast4", False))
                        else _v11
                    ),
                )
            },
            {"bankVerified": False},
        )
        return UNDEFINED

    @async_function
    async def _fn12(*_extra):
        current = await resolve(call(get(store, "transaction", False), profile))
        return call(
            details,
            current,
            (
                await resolve(
                    call(get(identity, "read", False), get(auth, "uid", False))
                )
            ),
        )
        return UNDEFINED

    @async_function
    async def _fn13(input=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        name = call(clean, get(input, "displayName", False))
        city = call(clean, get(input, "city", False))
        reraNumber = call(clean, get(input, "reraNumber", False))
        call(
            requireValue,
            (
                binary("<=", get(name, "length", False), 120)
                if truth(_v14 := binary(">", get(name, "length", False), 0))
                else _v14
            ),
            "Enter your full name, up to 120 characters.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                binary("<=", get(reraNumber, "length", False), 100)
                if truth(_v15 := binary("<=", get(city, "length", False), 100))
                else _v15
            ),
            "Keep city and RERA number within 100 characters.",
            "invalid-argument",
        )
        person = await resolve(
            call(get(identity, "read", False), chain_end(get(auth, "uid", True)))
        )
        call(
            requireValue,
            (
                binary("!==", get(person, "disabled", False), True)
                if truth(
                    _v16 := binary(
                        "===", get(person, "uid", False), get(auth, "uid", False)
                    )
                )
                else _v16
            ),
            "This login is unavailable.",
            "permission-denied",
        )
        requestedEmail = call(
            get(call(clean, get(input, "email", False)), "toLowerCase", False)
        )
        call(
            requireValue,
            (
                _v18
                if truth(_v18 := unary("!", requestedEmail))
                else (
                    binary(
                        "===",
                        requestedEmail,
                        call(
                            get(
                                call(clean, get(person, "email", False)),
                                "toLowerCase",
                                False,
                            )
                        ),
                    )
                    if truth(
                        _v17 := binary("===", get(person, "emailVerified", False), True)
                    )
                    else _v17
                )
            ),
            "Verify this email before saving it.",
            "failed-precondition",
        )
        (await resolve(call(get(store, "transaction", False), profile)))
        (
            await resolve(
                call(get(identity, "updateName", False), get(auth, "uid", False), name)
            )
        )

        @async_function
        async def _fn19(transaction=UNDEFINED, *_extra):
            current = await resolve(call(profile, transaction))
            next = obj(
                current,
                {"displayName": name},
                {"city": city},
                {"reraNumber": reraNumber},
                {
                    "email": (
                        call(
                            get(
                                call(clean, get(person, "email", False)),
                                "toLowerCase",
                                False,
                            )
                        )
                        if truth(
                            binary("===", get(person, "emailVerified", False), True)
                        )
                        else call(clean, get(current, "email", False))
                    )
                },
                {"updatedAtMs": call(now)},
            )
            call(
                get(transaction, "update", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
                obj(
                    {"displayName": get(next, "displayName", False)},
                    {"city": city},
                    {"reraNumber": reraNumber},
                    {"email": get(next, "email", False)},
                    {"updatedAtMs": get(next, "updatedAtMs", False)},
                ),
            )
            return call(details, next, obj(person, {"displayName": name}))
            return UNDEFINED

        return call(get(store, "transaction", False), _fn19)
        return UNDEFINED

    return obj({"read": _fn12}, {"save": _fn13})
    return UNDEFINED
