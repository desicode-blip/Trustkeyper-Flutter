"""Python port of test/tk2-preview.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.api.presenters.tk2_preview import tk2PreviewId, tk2PreviewPage, tk2PreviewTags

listing = obj(
    {"id": "pabc123"},
    {"t": "Prestige High Fields"},
    {"a": "Nanakramguda, Hyderabad"},
    {"r": "2 BHK"},
    {"rent": 56870},
    {"mi": 1},
    {"m": 0},
    {"f": "Unfurnished"},
    {"active": True},
    {
        "ph": array(
            [
                "/local/file.jpg",
                "https://firebasestorage.googleapis.com/v0/b/x/o/a.jpg?alt=media&token=t",
            ]
        )
    },
)


def _fn1(*_extra):
    call(get(js_assert, "equal", False), call(tk2PreviewId, "/p/pabc123"), "pabc123")
    call(
        get(js_assert, "equal", False),
        call(tk2PreviewId, "/p/pabc123/4jc8lii"),
        "pabc123",
    )
    call(get(js_assert, "equal", False), call(tk2PreviewId, "/p/../x"), None)
    call(get(js_assert, "equal", False), call(tk2PreviewId, "/"), None)
    return UNDEFINED


call(test, "preview id: short property paths only", _fn1)


def _fn2(*_extra):
    tags = call(
        tk2PreviewTags,
        obj(listing, {"door": "Flat 9"}, {"ownerName": "X"}),
        "https://site/p/pabc123",
    )
    call(
        get(js_assert, "match", False),
        tags,
        Regex('og:title" content="2 BHK for ₹56,870 in Prestige High Fields"', ""),
    )
    call(get(js_assert, "doesNotMatch", False), tags, Regex("og:description", ""))
    call(
        get(js_assert, "match", False),
        tags,
        Regex(
            'og:image" content="https:\\/\\/firebasestorage.googleapis.com\\/v0\\/b\\/x\\/o\\/a.jpg\\?alt=media&amp;token=t"',
            "",
        ),
    )
    call(get(js_assert, "doesNotMatch", False), tags, Regex("Flat 9|ownerName", ""))
    return UNDEFINED


call(
    test,
    "preview tags: title, rent line and first uploaded photo; nothing private",
    _fn2,
)


def _fn3(*_extra):
    for _item4 in iterable(array([None, obj(listing, {"active": False})])):
        l = _item4
        tags = call(tk2PreviewTags, l, "https://site/p/x")
        call(
            get(js_assert, "match", False),
            tags,
            Regex('og:title" content="TrustKeyper"', ""),
        )
        call(get(js_assert, "doesNotMatch", False), tags, Regex("og:image", ""))
    return UNDEFINED


call(
    test,
    "preview tags: off-market or missing house shows the plain TrustKeyper card",
    _fn3,
)


def _fn5(*_extra):
    page = call(
        tk2PreviewPage,
        '<html><head><meta name="description" content="TrustKeyper Flutter application"><meta property="og:title" content="old"><base href="/"></head></html>',
        call(tk2PreviewTags, obj(listing, {"t": '<b>"x"</b>'}), "u"),
    )
    call(
        get(js_assert, "doesNotMatch", False),
        page,
        Regex('content="old"|Flutter application', ""),
    )
    call(
        get(js_assert, "match", False),
        page,
        Regex("in &lt;b&gt;&quot;x&quot;&lt;\\/b&gt;", ""),
    )
    call(get(js_assert, "match", False), page, Regex('<base href="\\/">', ""))
    return UNDEFINED


call(
    test,
    "preview page: tags at the top of head, old og tags dropped, text escaped",
    _fn5,
)
