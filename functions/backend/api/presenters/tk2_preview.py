"""Public property preview rendering; no database access."""

from backend.shared.compat import *


def _fn34(value=UNDEFINED, *_extra):
    def _fn36(ch=UNDEFINED, *_extra):
        return get(
            obj(
                {"&": "&amp;"},
                {"<": "&lt;"},
                {">": "&gt;"},
                {'"': "&quot;"},
                {"'": "&#39;"},
            ),
            ch,
            False,
        )
        return UNDEFINED

    return call(
        get(call(String, ("" if nullish(_v35 := value) else _v35)), "replace", False),
        Regex("[&<>\"']", "g"),
        _fn36,
    )
    return UNDEFINED


escapeHtml = _fn34


def _fn37(n=UNDEFINED, *_extra):
    return (
        "₹" + string(call(get(call(Number, n), "toLocaleString", False), "en-IN")) + ""
    )
    return UNDEFINED


rupees = _fn37


def tk2PreviewId(path=UNDEFINED, *_extra):
    js_match = call(
        get(
            Regex("^\\/p\\/([A-Za-z0-9]{4,40})(?:\\/[0-9a-z]{1,12})?\\/?$", ""),
            "exec",
            False,
        ),
        call(String, ("" if nullish(_v38 := path) else _v38)),
    )
    return get(js_match, 1, False) if truth(js_match) else None
    return UNDEFINED


def tk2Headline(listing=UNDEFINED, *_extra):
    place = call(
        get(
            call(
                String,
                ("" if nullish(_v39 := chain_end(get(listing, "t", True))) else _v39),
            ),
            "trim",
            False,
        )
    )
    return call(
        get(
            call(
                get(
                    array(
                        [
                            (
                                _v40
                                if truth(_v40 := chain_end(get(listing, "r", True)))
                                else "Home"
                            ),
                            (
                                (
                                    "for "
                                    + string(call(rupees, get(listing, "rent", False)))
                                    + ""
                                )
                                if truth(
                                    binary(
                                        ">",
                                        call(
                                            Number,
                                            chain_end(get(listing, "rent", True)),
                                        ),
                                        0,
                                    )
                                )
                                else ""
                            ),
                            (("in " + string(place) + "") if truth(place) else ""),
                        ]
                    ),
                    "filter",
                    False,
                ),
                Boolean,
            ),
            "join",
            False,
        ),
        " ",
    )
    return UNDEFINED


def tk2PreviewTags(listing=UNDEFINED, url=UNDEFINED, *_extra):
    live = (
        binary("!==", get(listing, "active", False), False)
        if truth(_v41 := listing)
        else _v41
    )
    title = call(tk2Headline, listing) if truth(live) else "TrustKeyper"

    def _fn43(p=UNDEFINED, *_extra):
        return (
            call(get(p, "startsWith", False), "https://")
            if truth(_v44 := binary("===", unary("typeof", p), "string"))
            else _v44
        )
        return UNDEFINED

    photo = (
        call(get(get(listing, "ph", False), "find", False), _fn43)
        if truth(
            (
                call(get(Array, "isArray", False), get(listing, "ph", False))
                if truth(_v42 := live)
                else _v42
            )
        )
        else None
    )
    return call(
        get(
            array(
                [
                    ('<meta property="og:type" content="website">'),
                    (
                        '<meta property="og:title" content="'
                        + string(call(escapeHtml, title))
                        + '">'
                    ),
                    Spread(
                        (
                            array([])
                            if truth(live)
                            else array(
                                [
                                    (
                                        '<meta property="og:description" content="Homes shared by your property agent on TrustKeyper.">'
                                    )
                                ]
                            )
                        )
                    ),
                    (
                        '<meta property="og:url" content="'
                        + string(call(escapeHtml, url))
                        + '">'
                    ),
                    Spread(
                        (
                            array(
                                [
                                    (
                                        '<meta property="og:image" content="'
                                        + string(call(escapeHtml, photo))
                                        + '">'
                                    ),
                                    (
                                        '<meta name="twitter:card" content="summary_large_image">'
                                    ),
                                ]
                            )
                            if truth(photo)
                            else array([])
                        )
                    ),
                ]
            ),
            "join",
            False,
        ),
        "\n    ",
    )
    return UNDEFINED


def tk2PreviewPage(indexHtml=UNDEFINED, tags=UNDEFINED, *_extra):
    cleaned = call(
        get(call(String, indexHtml), "replace", False),
        Regex('\\s*<meta[^>]+(?:property="og:[^"]*"|name="description")[^>]*>', "g"),
        "",
    )
    return call(
        get(cleaned, "replace", False),
        Regex("<head>", "i"),
        ("<head>\n    " + string(tags) + ""),
    )
    return UNDEFINED
