"""Python port of test/linkedin-profile.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.documents.linkedin_profile import linkedInProfile


def _fn1(*_extra):
    call(
        get(js_assert, "deepEqual", False),
        call(
            linkedInProfile, obj({"url": "linkedin.com/in/test-person/?tracking=one"})
        ),
        obj({"url": "https://www.linkedin.com/in/test-person"}, {"skipped": False}),
    )
    call(
        get(js_assert, "deepEqual", False),
        call(linkedInProfile, obj({"url": ""}, {"skipped": True})),
        obj({"url": ""}, {"skipped": True}),
    )
    return UNDEFINED


call(
    test,
    "LinkedIn normalizes personal URLs and accepts an explicit optional skip",
    _fn1,
)


def _fn2(*_extra):
    for _item3 in iterable(
        array(
            [
                "",
                "example.com/in/test",
                "linkedin.com.evil.test/in/test",
                "https://user@linkedin.com/in/test",
                "linkedin.com/company/test",
                "javascript:alert(1)",
            ]
        )
    ):
        url = _item3

        def _fn4(*_extra):
            return call(linkedInProfile, obj({"url": url}))
            return UNDEFINED

        call(get(js_assert, "throws", False), _fn4)
    return UNDEFINED


call(test, "LinkedIn rejects credential URLs, other hosts and non-person pages", _fn2)
