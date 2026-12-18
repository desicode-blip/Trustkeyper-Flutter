"""Python port of test/verified-phone.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.accounts.verified_phone import verifiedPhone

phone = "+911111111111"
proof = obj(
    {"phone_number": phone},
    {"firebase": obj({"sign_in_provider": "custom"})},
    {"email": "owner@example.com"},
    {"email_verified": True},
    {"trustkeyper_email_otp": True},
    {"trustkeyper_verified_phone": phone},
)


def _fn1(*_extra):
    call(
        get(js_assert, "equal", False),
        call(
            verifiedPhone,
            obj(
                {"uid": "owner"},
                {
                    "token": obj(
                        {"phone_number": phone},
                        {"firebase": obj({"sign_in_provider": "phone"})},
                    )
                },
            ),
        ),
        phone,
    )
    call(
        get(js_assert, "equal", False),
        call(verifiedPhone, obj({"uid": "owner"}, {"token": proof})),
        phone,
    )
    return UNDEFINED


call(
    test,
    "verified phone accepts the phone provider and this server email session only",
    _fn1,
)


def _fn2(*_extra):
    for _item3 in iterable(
        array(
            [
                obj({"trustkeyper_email_otp": False}),
                obj({"email_verified": False}),
                obj({"email": ""}),
                obj({"trustkeyper_verified_phone": "+912222222222"}),
                obj({"phone_number": UNDEFINED}),
                obj({"firebase": obj({"sign_in_provider": "password"})}),
                obj({"phone_number": "1111111111"}),
            ]
        )
    ):
        change = _item3
        call(
            get(js_assert, "equal", False),
            call(verifiedPhone, obj({"uid": "owner"}, {"token": obj(proof, change)})),
            None,
        )
    call(
        get(js_assert, "equal", False), call(verifiedPhone, obj({"token": proof})), None
    )
    call(get(js_assert, "equal", False), call(verifiedPhone, None), None)
    return UNDEFINED


call(
    test,
    "email proof rejects missing, unverified, mismatched and unrelated custom credentials",
    _fn2,
)
