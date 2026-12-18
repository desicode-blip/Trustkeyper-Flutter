"""Python port of linkedin-profile.js; callable/data contracts preserved."""

from backend.shared.compat import *


def linkedInProfile(value=UNDEFINED, *_extra):
    if truth(
        (
            unary("!", get(value, "url", False))
            if truth(_v1 := binary("===", chain_end(get(value, "skipped", True)), True))
            else _v1
        )
    ):
        return obj({"skipped": True}, {"url": ""})
    if truth(
        (
            _v2
            if truth(
                _v2 := binary(
                    "!==", unary("typeof", chain_end(get(value, "url", True))), "string"
                )
            )
            else binary(">", get(get(value, "url", False), "length", False), 500)
        )
    ):
        raise as_exception(construct(Error, "Invalid LinkedIn profile"))
    url = construct(
        URL,
        (
            call(get(get(value, "url", False), "trim", False))
            if truth(
                call(
                    get(Regex("^https?:\\/\\/", "i"), "test", False),
                    call(get(get(value, "url", False), "trim", False)),
                )
            )
            else (
                "https://"
                + string(call(get(get(value, "url", False), "trim", False)))
                + ""
            )
        ),
    )
    if truth(
        (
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
                                                _v3 := unary(
                                                    "!",
                                                    call(
                                                        get(
                                                            array(["https:", "http:"]),
                                                            "includes",
                                                            False,
                                                        ),
                                                        get(url, "protocol", False),
                                                    ),
                                                )
                                            )
                                            else unary(
                                                "!",
                                                call(
                                                    get(
                                                        array(
                                                            [
                                                                "linkedin.com",
                                                                "www.linkedin.com",
                                                            ]
                                                        ),
                                                        "includes",
                                                        False,
                                                    ),
                                                    call(
                                                        get(
                                                            get(url, "hostname", False),
                                                            "toLowerCase",
                                                            False,
                                                        )
                                                    ),
                                                ),
                                            )
                                        )
                                    )
                                    else get(url, "username", False)
                                )
                            )
                            else get(url, "password", False)
                        )
                    )
                    else get(url, "port", False)
                )
            )
            else unary(
                "!",
                call(
                    get(Regex("^\\/in\\/[a-z0-9_%.-]+\\/?$", "i"), "test", False),
                    get(url, "pathname", False),
                ),
            )
        )
    ):
        raise as_exception(construct(Error, "Invalid LinkedIn profile"))
    return obj(
        {"skipped": False},
        {
            "url": (
                "https://www.linkedin.com"
                + string(
                    call(
                        get(get(url, "pathname", False), "replace", False),
                        Regex("\\/$", ""),
                        "",
                    )
                )
                + ""
            )
        },
    )
    return UNDEFINED
