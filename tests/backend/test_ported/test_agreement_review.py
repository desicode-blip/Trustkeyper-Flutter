"""Python port of test/agreement-review.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def draft(*_extra):
    return obj(
        {"schemaVersion": 2},
        {"propertyAddress": "Demo Test Flat 402, Test Towers"},
        {
            "owners": array(
                [
                    obj(
                        {"id": "owner-1"},
                        {"name": "Demo Owner"},
                        {"phone": "+919000000001"},
                        {"email": ""},
                        {"rentSharePaise": 0},
                        {"depositSharePaise": 0},
                    )
                ]
            )
        },
        {
            "tenants": array(
                [
                    obj(
                        {"id": "tenant-1"},
                        {"name": "Demo Tenant"},
                        {"phone": "+919000000002"},
                        {"email": ""},
                        {"rentSharePaise": 2200000},
                        {"depositSharePaise": 4400000},
                    )
                ]
            )
        },
        {"monthlyRentPaise": 2200000},
        {"monthlyMaintenancePaise": 0},
        {"securityDepositPaise": 4400000},
        {"ownerBrokeragePaise": 1100000},
        {"tenantBrokeragePaise": 2200000},
        {"startDateISO": "2026-10-01T00:00:00.000"},
        {"endDateISO": "2027-08-31T00:00:00.000"},
        {"rentDueDay": 5},
        {"lockInMonths": 6},
        {"noticeMonths": 1},
        {"status": "draft"},
        {"revision": 1},
        {"brokerUid": "broker"},
        {"participantUids": array(["broker"])},
    )
    return UNDEFINED


def fixture(*_extra):
    def approve(revision=UNDEFINED, *_extra):
        snapshot = call(
            reviewSnapshot, call(get(data, "get", False), "agreements/test")
        )
        digest = call(
            get(
                call(
                    get(call(createHash, "sha256"), "update", False),
                    call(get(JSON, "stringify", False), snapshot),
                ),
                "digest",
                False,
            ),
            "hex",
        )
        roundId = call(
            get(
                call(
                    get(call(createHash, "sha256"), "update", False),
                    call(get(JSON, "stringify", False), array(["test", revision])),
                ),
                "digest",
                False,
            ),
            "hex",
        )

        def _fn1(party=UNDEFINED, *_extra):
            return array(
                [
                    get(party, "id", False),
                    obj(
                        {"status": "agreed"}, {"revision": revision}, {"digest": digest}
                    ),
                ]
            )
            return UNDEFINED

        call(
            get(data, "set", False),
            ("agreementApprovalRounds/" + string(roundId) + ""),
            obj(
                {"revision": revision},
                {"digest": digest},
                {
                    "replies": call(
                        get(Object, "fromEntries", False),
                        call(
                            get(
                                array(
                                    [
                                        Spread(get(snapshot, "owners", False)),
                                        Spread(get(snapshot, "tenants", False)),
                                    ]
                                ),
                                "map",
                                False,
                            ),
                            _fn1,
                        ),
                    )
                },
            ),
        )
        return UNDEFINED

    data = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/broker",
                        obj(
                            {"roles": array(["broker"])}, {"approvalStatus": "approved"}
                        ),
                    ]
                ),
                array(["users/admin", obj({"roles": array(["admin"])})]),
                array(["users/tenant", obj({"roles": array(["tenant"])})]),
                array(["agreements/test", call(draft)]),
            ]
        ),
    )
    sequence = 0
    call(approve, 1)

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        nonlocal data
        next = call(structuredClone, data)
        written = False

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                written,
                False,
                "Firestore reads must precede writes",
            )
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(get(next, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn5(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, value)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn3}, {"set": _fn4}, {"update": _fn5}))
        )
        (data := next)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn2})

    def _fn6(path=UNDEFINED, *_extra):
        return call(get(data, "get", False), path)
        return UNDEFINED

    def _fn7(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(data, "set", False), path, value)
        return UNDEFINED

    def _fn8(*_extra):
        return get(data, "size", False)
        return UNDEFINED

    def _fn9(uid=UNDEFINED, *_extra):
        def _fn10(*_extra):
            return 1000
            return UNDEFINED

        def _fn11(*_extra):
            nonlocal sequence
            return "event-" + string((sequence := binary("+", sequence, 1))) + ""
            return UNDEFINED

        return call(
            createAgreementReviewService,
            obj({"store": store}, {"uid": uid}, {"now": _fn10}, {"eventId": _fn11}),
        )
        return UNDEFINED

    return obj(
        {"approve": approve},
        {"get": _fn6},
        {"set": _fn7},
        {"size": _fn8},
        {"service": _fn9},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHash
from backend.domain.agreements.agreement_review import createAgreementReviewService, reviewSnapshot


def _fn12(*_extra):
    for _item13 in iterable(array(["", "   ", "rjh", "1", "402", "A", "22/B", "घर"])):
        address = _item13
        call(
            get(js_assert, "equal", False),
            get(
                call(reviewSnapshot, obj(call(draft), {"propertyAddress": address})),
                "propertyAddress",
                False,
            ),
            call(get(address, "trim", False)),
        )
    return UNDEFINED


call(
    test,
    "review accepts short flat names and addresses without a formatting requirement",
    _fn12,
)


@async_function
async def _fn14(*_extra):
    flow = call(fixture)
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                )
            )
        ),
        obj({"agreementId": "test"}, {"revision": 1}, {"status": "review_requested"}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "review_requested",
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "reviewSignable", False),
        False,
    )
    review = call(get(flow, "get", False), "agreements/test/reviews/1")
    call(
        get(js_assert, "equal", False),
        get(get(review, "snapshot", False), "signable", False),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(get(review, "snapshot", False), "templateVersion", False),
        "demo-v1",
    )
    call(
        get(js_assert, "equal", False),
        get(get(review, "digest", False), "length", False),
        64,
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "adminAuditLogs/event-1"), "actorUid", False),
        "broker",
    )
    assign(
        get(
            get(call(get(flow, "get", False), "agreements/test"), "owners", False),
            0,
            False,
        ),
        "name",
        "Changed original",
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(get(get(review, "snapshot", False), "owners", False), 0, False),
            "name",
            False,
        ),
        "Demo Owner",
    )
    return UNDEFINED


call(
    test,
    "review freezes a non-signable snapshot and atomically records evidence",
    _fn14,
)


def _fn15(*_extra):
    value = call(draft)
    assign(get(get(value, "owners", False), 0, False), "phone", "+911111111111", "=")
    assign(get(get(value, "tenants", False), 0, False), "phone", "+912222222222", "=")

    def _fn16(*_extra):
        return call(reviewSnapshot, value)
        return UNDEFINED

    call(get(js_assert, "doesNotThrow", False), _fn16)
    return UNDEFINED


call(
    test,
    "configured Indian test-phone contacts pass structural validation without creating authentication proof",
    _fn15,
)


@async_function
async def _fn17(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False),
                obj({"agreementId": "test"}, {"revision": 1}),
            )
        )
    )
    size = call(get(flow, "size", False))
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False),
                obj({"agreementId": "test"}, {"revision": 1}),
            )
        )
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    return UNDEFINED


call(
    test,
    "repeated submission returns current status without duplicate audit or snapshots",
    _fn17,
)


@async_function
async def _fn18(*_extra):
    for _item19 in iterable(array([None, "tenant", "another-broker"])):
        uid = _item19
        flow = call(fixture)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "submit", False),
                        obj({"agreementId": "test"}, {"revision": 1}),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(call(get(flow, "get", False), "agreements/test"), "status", False),
            "draft",
        )
    for _item20 in iterable(
        array([obj({"approvalStatus": "pending"}), obj({"paused": True})])
    ):
        changes = _item20
        flow = call(fixture)
        call(
            get(flow, "set", False),
            "users/broker",
            obj(call(get(flow, "get", False), "users/broker"), changes),
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "submit", False
                        ),
                        obj({"agreementId": "test"}, {"revision": 1}),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(call(fixture), "service", False), "broker"),
                        "submit",
                        False,
                    ),
                    obj({"agreementId": "test"}, {"revision": 2}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "rejects unsigned sessions, other property agents, unapproved agents and stale revisions",
    _fn18,
)


def _fn21(*_extra):
    changes = array(
        [
            obj({"monthlyRentPaise": "2200000"}),
            obj({"securityDepositPaise": 1.5}),
            obj({"owners": array([])}),
            obj({"monthlyRentPaise": 100}),
            obj({"startDateISO": "2026-02-30T00:00:00.000"}),
            obj({"noticeMonths": 12}),
            obj({"rentDueDay": 4}),
            obj({"ownerBrokeragePaise": unary("-", 1)}),
            obj(
                {
                    "tenants": array(
                        [
                            obj(
                                get(get(call(draft), "tenants", False), 0, False),
                                {"id": "owner-1"},
                            )
                        ]
                    )
                }
            ),
        ]
    )
    for _item22 in iterable(changes):
        change = _item22

        def _fn23(*_extra):
            return call(reviewSnapshot, obj(call(draft), change))
            return UNDEFINED

        call(get(js_assert, "throws", False), _fn23)

    def _fn24(*_extra):
        return call(
            reviewSnapshot,
            obj(
                call(draft),
                {"startDateISO": "2026-01-31T00:00:00.000"},
                {"endDateISO": "2026-02-27T00:00:00.000"},
                {"noticeMonths": 1},
                {"lockInMonths": 1},
            ),
        )
        return UNDEFINED

    call(get(js_assert, "doesNotThrow", False), _fn24)
    return UNDEFINED


call(
    test,
    "rejects malformed contracts, money coercion, mismatched shares and impossible dates",
    _fn21,
)


@async_function
async def _fn25(*_extra):
    flow = call(fixture)
    input = obj({"agreementId": "test"}, {"revision": 1})
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), input
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    obj(input, {"step": "reviewed"}),
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "record", False),
                    obj(input, {"step": "request_received"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                obj(input, {"step": "request_received"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                obj(input, {"step": "reviewed"}),
            )
        )
    )
    for _item26 in iterable(
        array(["signed", "sent_to_sign", "stamp_paper", "printed", "final_check"])
    ):
        step = _item26
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "admin"), "record", False
                        ),
                        obj(input, {"step": step}),
                    ),
                    obj({"code": "failed-precondition"}),
                )
            )
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    obj(input, {"step": "request_received"}),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "reviewed",
    )
    return UNDEFINED


call(
    test,
    "admin review records only permitted transitions; demo signing is always rejected",
    _fn25,
)


@async_function
async def _fn27(*_extra):
    flow = call(fixture)
    input = obj({"agreementId": "test"}, {"revision": 1})
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False), input
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "record", False),
                    obj(input, {"step": "return_to_broker"}, {"reason": "x"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "record", False),
                obj(
                    input,
                    {"step": "return_to_broker"},
                    {"reason": "Please correct the property address."},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "draft",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(flow, "get", False), "agreements/test"),
            "reviewReturnReason",
            False,
        ),
        "Please correct the property address.",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    input,
                ),
            )
        )
    )
    assign(call(get(flow, "get", False), "agreements/test"), "revision", 2, "=")
    call(get(flow, "approve", False), 2)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "submit", False),
                obj(input, {"revision": 2}),
            )
        )
    )
    call(
        get(js_assert, "ok", False),
        call(get(flow, "get", False), "agreements/test/reviews/1"),
    )
    call(
        get(js_assert, "ok", False),
        call(get(flow, "get", False), "agreements/test/reviews/2"),
    )
    return UNDEFINED


call(
    test,
    "corrections require a reason and a newly saved revision before resubmission",
    _fn27,
)


@async_function
async def _fn28(*_extra):
    for _item29 in iterable(array(["evidence", "admin"])):
        tamper = _item29
        flow = call(fixture)
        input = obj({"agreementId": "test"}, {"revision": 1})
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    input,
                )
            )
        )
        if truth(binary("===", tamper, "evidence")):
            call(
                get(flow, "set", False),
                "agreements/test/reviews/1",
                obj({"digest": "wrong"}),
            )
        else:
            call(
                get(flow, "set", False),
                "users/admin",
                obj({"roles": array(["admin"])}, {"paused": True}),
            )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "admin"), "record", False
                        ),
                        obj(input, {"step": "request_received"}),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(call(get(flow, "get", False), "agreements/test"), "status", False),
            "review_requested",
        )
    return UNDEFINED


call(test, "missing or altered evidence and paused admins cannot review", _fn28)


@async_function
async def _fn30(*_extra):
    for _item31 in iterable(array(["../test", "test/path", "", None])):
        agreementId = _item31
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(call(fixture), "service", False), "broker"),
                            "submit",
                            False,
                        ),
                        obj({"agreementId": agreementId}, {"revision": 1}),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    flow = call(fixture)
    call(
        get(
            get(
                call(get(flow, "get", False), "agreements/test"),
                "participantUids",
                False,
            ),
            "push",
            False,
        ),
        "tenant",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
            )
        )
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(test, "invalid IDs and linked participants are rejected with no writes", _fn30)
