"""Python port of account-roles.js; callable/data contracts preserved."""

from backend.shared.compat import *


class AccountRoleError(DomainError):
    pass


clientRoles = array(["broker", "owner", "tenant"])


def _fn1(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(AccountRoleError, code, message))
    return UNDEFINED


requireValue = _fn1


def createAccountRoleService(_arg2=UNDEFINED, *_extra):
    _v3 = _arg2
    auth = get(_v3, "auth")
    store = get(_v3, "store")
    _v4 = get(_v3, "now")
    if _v4 is UNDEFINED:
        _v4 = get(Date, "now", False)
    now = _v4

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
        call(
            requireValue,
            (
                binary("!==", get(current, "paused", False), True)
                if truth(_v5 := current)
                else _v5
            ),
            "This account is unavailable.",
            "permission-denied",
        )
        call(
            requireValue,
            unary(
                "!",
                chain_end(
                    call(get(get(current, "roles", False), "includes", True), "admin")
                ),
            ),
            "Use the team login for this account.",
            "permission-denied",
        )
        return current
        return UNDEFINED

    def route(current=UNDEFINED, role=UNDEFINED, *_extra):
        return (
            (
                "/broker"
                if truth(
                    binary("===", get(current, "approvalStatus", False), "approved")
                )
                else "/broker/approval"
            )
            if truth(binary("===", role, "broker"))
            else ("/" + string(role) + "")
        )
        return UNDEFINED

    @async_function
    async def deskAccess(transaction=UNDEFINED, current=UNDEFINED, *_extra):
        if truth(binary("===", get(current, "approvalStatus", False), "approved")):
            return True
        keys = array([])
        phone = call(
            get(
                call(
                    get(
                        call(
                            String,
                            (
                                ""
                                if nullish(
                                    _v6 := chain_end(
                                        get(
                                            get(auth, "token", True),
                                            "phone_number",
                                            True,
                                        )
                                    )
                                )
                                else _v6
                            ),
                        ),
                        "replace",
                        False,
                    ),
                    Regex("\\D", "g"),
                    "",
                ),
                "slice",
                False,
            ),
            unary("-", 10),
        )
        if truth(call(get(Regex("^[6-9]\\d{9}$", ""), "test", False), phone)):
            call(get(keys, "push", False), phone)
        email = call(
            get(
                call(
                    get(
                        call(
                            String,
                            (
                                ""
                                if nullish(
                                    _v7 := chain_end(
                                        get(get(auth, "token", True), "email", True)
                                    )
                                )
                                else _v7
                            ),
                        ),
                        "trim",
                        False,
                    )
                ),
                "toLowerCase",
                False,
            )
        )
        if truth(
            (
                binary(
                    "===",
                    chain_end(get(get(auth, "token", True), "email_verified", True)),
                    True,
                )
                if truth(_v8 := email)
                else _v8
            )
        ):
            call(get(keys, "push", False), email)
        for _item9 in iterable(keys):
            key = _item9
            entry = await resolve(
                call(
                    get(transaction, "get", False),
                    ("brokerDeskAllowlist/" + string(key) + ""),
                )
            )
            if truth(binary("===", chain_end(get(entry, "status", True)), "approved")):
                return True
        return False
        return UNDEFINED

    @async_function
    async def _fn10(*_extra):
        @async_function
        async def _fn11(transaction=UNDEFINED, *_extra):
            current = await resolve(call(profile, transaction))

            def _fn13(role=UNDEFINED, *_extra):
                return chain_end(
                    call(get(get(current, "roles", False), "includes", True), role)
                )
                return UNDEFINED

            return obj(
                {
                    "displayName": (
                        ""
                        if nullish(_v12 := get(current, "displayName", False))
                        else _v12
                    )
                },
                {"roles": call(get(clientRoles, "filter", False), _fn13)},
                {
                    "brokerApproved": binary(
                        "===", get(current, "approvalStatus", False), "approved"
                    )
                },
                {"deskAccess": (await resolve(call(deskAccess, transaction, current)))},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn11)
        return UNDEFINED

    @async_function
    async def _fn14(input=UNDEFINED, *_extra):
        call(
            requireValue,
            call(get(clientRoles, "includes", False), get(input, "role", False)),
            "Choose your role.",
            "invalid-argument",
        )

        @async_function
        async def _fn15(transaction=UNDEFINED, *_extra):
            current = await resolve(call(profile, transaction))
            call(
                requireValue,
                chain_end(
                    call(
                        get(get(current, "roles", False), "includes", True),
                        get(input, "role", False),
                    )
                ),
                "This role is not linked to your account.",
                "permission-denied",
            )
            return obj(
                {"role": get(input, "role", False)},
                {"route": call(route, current, get(input, "role", False))},
                {
                    "deskAccess": (
                        (await resolve(call(deskAccess, transaction, current)))
                        if truth(
                            _v16 := binary("===", get(input, "role", False), "broker")
                        )
                        else _v16
                    )
                },
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn15)
        return UNDEFINED

    @async_function
    async def _fn17(input=UNDEFINED, *_extra):
        call(
            requireValue,
            call(get(clientRoles, "includes", False), get(input, "role", False)),
            "Choose a customer role, not a team role.",
            "invalid-argument",
        )

        @async_function
        async def _fn18(transaction=UNDEFINED, *_extra):
            current = await resolve(call(profile, transaction))
            if truth(
                unary(
                    "!",
                    chain_end(
                        call(
                            get(get(current, "roles", False), "includes", True),
                            get(input, "role", False),
                        )
                    ),
                )
            ):
                roles = array(
                    [
                        Spread(
                            construct(
                                Set,
                                array(
                                    [
                                        Spread(
                                            (
                                                array([])
                                                if nullish(
                                                    _v19 := get(current, "roles", False)
                                                )
                                                else _v19
                                            )
                                        ),
                                        get(input, "role", False),
                                    ]
                                ),
                            )
                        )
                    ]
                )

                def _fn20(role=UNDEFINED, *_extra):
                    return call(get(clientRoles, "includes", False), role)
                    return UNDEFINED

                call(
                    requireValue,
                    call(get(roles, "every", False), _fn20),
                    "The role profile needs team review.",
                )
                call(
                    get(transaction, "update", False),
                    ("users/" + string(get(auth, "uid", False)) + ""),
                    obj(
                        {"roles": roles},
                        {"updatedAtMs": call(now)},
                        (
                            obj({"approvalStatus": "pending"})
                            if truth(
                                (
                                    binary(
                                        "!==",
                                        get(current, "approvalStatus", False),
                                        "approved",
                                    )
                                    if truth(
                                        _v21 := binary(
                                            "===", get(input, "role", False), "broker"
                                        )
                                    )
                                    else _v21
                                )
                            )
                            else obj()
                        ),
                    ),
                )
                call(
                    get(transaction, "set", False),
                    (
                        "users/"
                        + string(get(auth, "uid", False))
                        + "/roleEvents/"
                        + string(get(input, "role", False))
                        + ""
                    ),
                    obj(
                        {"action": "customer_role_added"},
                        {"role": get(input, "role", False)},
                        {"actorUid": get(auth, "uid", False)},
                        {"createdAtMs": call(now)},
                        {"grantsHomeAccess": False},
                    ),
                )
            return obj(
                {"role": get(input, "role", False)},
                {"route": call(route, current, get(input, "role", False))},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn18)
        return UNDEFINED

    return obj({"read": _fn10}, {"select": _fn14}, {"add": _fn17})
    return UNDEFINED
