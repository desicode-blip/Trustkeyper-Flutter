"""Python port of test/email-diagnostics.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.shared.email_diagnostics import emailFailureMetadata


def _fn1(*_extra):
    error = call(
        get(Object, "assign", False),
        construct(Error, "private@example.com code 654321"),
        obj(
            {"code": "auth/insufficient-permission"},
            {"name": "FirebaseAuthError"},
            {"request": obj({"code": "654321"}, {"token": "private-token"})},
        ),
    )
    call(
        get(js_assert, "deepEqual", False),
        call(emailFailureMetadata, "verifyEmailOtp", error),
        obj(
            {"operation": "verifyEmailOtp"},
            {"code": "auth/insufficient-permission"},
            {"type": "FirebaseAuthError"},
        ),
    )
    return UNDEFINED


call(
    test,
    "email diagnostics identify known permission failures without request data",
    _fn1,
)


def _fn2(*_extra):
    metadata = call(
        emailFailureMetadata,
        "private@example.com",
        obj(
            {"name": "private-token"},
            {"code": "654321"},
            {"message": "private-password"},
            {"stack": "private-stack"},
        ),
    )
    call(
        get(js_assert, "deepEqual", False),
        metadata,
        obj({"operation": "unknown"}, {"code": "unknown"}, {"type": "unknown"}),
    )
    return UNDEFINED


call(
    test,
    "email diagnostics never echo arbitrary codes, names, operations or messages",
    _fn2,
)


def _fn3(*_extra):
    call(
        get(js_assert, "deepEqual", False),
        call(emailFailureMetadata, "verifyProfileEmailOtp", None),
        obj(
            {"operation": "verifyProfileEmailOtp"},
            {"code": "unknown"},
            {"type": "unknown"},
        ),
    )
    return UNDEFINED


call(
    test,
    "email diagnostics tolerate non-error throws and preserve approved operation names",
    _fn3,
)
