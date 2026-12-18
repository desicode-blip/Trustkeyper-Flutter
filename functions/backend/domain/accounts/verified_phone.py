"""Python port of verified-phone.js; callable/data contracts preserved."""

from backend.shared.compat import *


def verifiedPhone(auth=UNDEFINED, *_extra):
    if truth(unary("!", chain_end(get(auth, "uid", True)))):
        return None
    token = get(auth, "token", False)
    phone = chain_end(get(token, "phone_number", True))
    if truth(
        (
            _v1
            if truth(_v1 := binary("!==", unary("typeof", phone), "string"))
            else unary(
                "!", call(get(Regex("^\\+[1-9]\\d{7,14}$", ""), "test", False), phone)
            )
        )
    ):
        return None
    if truth(
        binary(
            "===",
            chain_end(get(get(token, "firebase", False), "sign_in_provider", True)),
            "phone",
        )
    ):
        return phone
    if truth(
        (
            binary("===", get(token, "trustkeyper_verified_phone", False), phone)
            if truth(
                _v6 := (
                    binary(">", get(get(token, "email", False), "length", False), 0)
                    if truth(
                        _v5 := (
                            binary(
                                "===",
                                unary("typeof", get(token, "email", False)),
                                "string",
                            )
                            if truth(
                                _v4 := (
                                    binary(
                                        "===", get(token, "email_verified", False), True
                                    )
                                    if truth(
                                        _v3 := (
                                            binary(
                                                "===",
                                                get(
                                                    token,
                                                    "trustkeyper_email_otp",
                                                    False,
                                                ),
                                                True,
                                            )
                                            if truth(
                                                _v2 := binary(
                                                    "===",
                                                    chain_end(
                                                        get(
                                                            get(
                                                                token, "firebase", False
                                                            ),
                                                            "sign_in_provider",
                                                            True,
                                                        )
                                                    ),
                                                    "custom",
                                                )
                                            )
                                            else _v2
                                        )
                                    )
                                    else _v3
                                )
                            )
                            else _v4
                        )
                    )
                    else _v5
                )
            )
            else _v6
        )
    ):
        return phone
    return None
    return UNDEFINED
