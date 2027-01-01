"""Python port of test/agreement-approvals.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    clock = 100000
    sequence = 0
    data = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/broker",
                        obj(
                            {"roles": array(["broker"])},
                            {"approvalStatus": "approved"},
                            {"displayName": "Test Agent"},
                        ),
                    ]
                ),
                array(["users/owner", obj({"roles": array(["owner"])})]),
                array(
                    [
                        "agreements/test",
                        obj(
                            {"schemaVersion": 2},
                            {"propertyAddress": "TEST Flat 402, Test Towers"},
                            {
                                "owners": array(
                                    [
                                        obj(
                                            {"id": "owner-1"},
                                            {"name": "Test Owner"},
                                            {"phone": "+911111111111"},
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
                                            {"name": "Test Tenant"},
                                            {"phone": "+912222222222"},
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
                        ),
                    ]
                ),
            ]
        ),
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        nonlocal data
        next = call(structuredClone, data)
        written = False

        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), written, False)
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(get(next, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, value)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}))
        )
        (data := next)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn1})

    def _fn5(uid=UNDEFINED, phone=UNDEFINED, provider=UNDEFINED, *_extra):
        if provider is UNDEFINED:
            provider = "phone"
        return obj(
            {"uid": uid},
            {
                "token": obj(
                    {"phone_number": phone},
                    {"firebase": obj({"sign_in_provider": provider})},
                )
            },
        )
        return UNDEFINED

    identity = _fn5

    def _fn6(auth=UNDEFINED, *_extra):
        def _fn7(*_extra):
            return clock
            return UNDEFINED

        def _fn8(*_extra):
            nonlocal sequence
            return call(
                get(
                    ("" + string((sequence := binary("+", sequence, 1))) + ""),
                    "padStart",
                    False,
                ),
                43,
                "a",
            )
            return UNDEFINED

        def _fn9(*_extra):
            nonlocal sequence
            return "event-" + string((sequence := binary("+", sequence, 1))) + ""
            return UNDEFINED

        return call(
            createAgreementApprovalService,
            obj(
                {"store": store},
                {"auth": auth},
                {"now": _fn7},
                {"nonce": _fn8},
                {"eventId": _fn9},
            ),
        )
        return UNDEFINED

    service = _fn6

    def _fn10(path=UNDEFINED, *_extra):
        return call(get(data, "get", False), path)
        return UNDEFINED

    def _fn11(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(data, "set", False), path, value)
        return UNDEFINED

    def _fn12(*_extra):
        return get(data, "size", False)
        return UNDEFINED

    def _fn13(value=UNDEFINED, *_extra):
        nonlocal clock
        (clock := value)
        return UNDEFINED

    def _fn14(*_extra):
        return call(service, call(identity, "broker", "+919999999999"))
        return UNDEFINED

    def _fn15(*_extra):
        return call(service, call(identity, "owner", "+911111111111"))
        return UNDEFINED

    def _fn16(*_extra):
        return call(service, call(identity, "tenant", "+912222222222"))
        return UNDEFINED

    def _fn17(revision=UNDEFINED, extra=UNDEFINED, *_extra):
        if revision is UNDEFINED:
            revision = 1
        if extra is UNDEFINED:
            extra = obj()
        return call(
            get(
                call(service, call(identity, "broker", "+919999999999")),
                "prepare",
                False,
            ),
            obj(
                {"agreementId": "test"},
                {"revision": revision},
                {"operationId": ("op-" + string(revision) + "")},
                extra,
            ),
        )
        return UNDEFINED

    def _fn18(*_extra):
        def _fn19(*_extra):
            return clock
            return UNDEFINED

        def _fn20(*_extra):
            nonlocal sequence
            return "review-" + string((sequence := binary("+", sequence, 1))) + ""
            return UNDEFINED

        return call(
            createAgreementReviewService,
            obj(
                {"store": store}, {"uid": "broker"}, {"now": _fn19}, {"eventId": _fn20}
            ),
        )
        return UNDEFINED

    return obj(
        {"get": _fn10},
        {"set": _fn11},
        {"size": _fn12},
        {"clock": _fn13},
        {"service": service},
        {"identity": identity},
        {"broker": _fn14},
        {"owner": _fn15},
        {"tenant": _fn16},
        {"prepare": _fn17},
        {"review": _fn18},
    )
    return UNDEFINED


@async_function
async def yes(flow=UNDEFINED, link=UNDEFINED, operationId=UNDEFINED, *_extra):
    if operationId is UNDEFINED:
        operationId = "reply-1"
    service = (
        call(get(flow, "owner", False))
        if truth(binary("===", get(link, "role", False), "owner"))
        else call(get(flow, "tenant", False))
    )
    read = await resolve(
        call(get(service, "read", False), obj({"token": get(link, "token", False)}))
    )
    return call(
        get(service, "reply", False),
        obj(
            {"token": get(link, "token", False)},
            {"revision": get(read, "revision", False)},
            {"digest": get(read, "digest", False)},
            {"decision": "agreed"},
            {"readAll": True},
            {"agreeTerms": True},
            {"operationId": operationId},
        ),
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.agreements.agreement_approvals import createAgreementApprovalService, approvalRoundId
from backend.domain.agreements.agreement_review import createAgreementReviewService


@async_function
async def _fn21(*_extra):
    flow = call(fixture)
    _v22 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v22, "links")
    (await resolve(call(yes, flow, get(links, 0, False))))
    (await resolve(call(yes, flow, get(links, 1, False))))
    agreement = call(get(flow, "get", False), "agreements/test")
    call(
        get(flow, "set", False),
        "agreements/test",
        obj(
            agreement,
            {"status": "signed_copy_received"},
            {"agreementCopy": obj({"revision": 1}, {"mode": "externally_signed"})},
        ),
    )
    read = await resolve(
        call(
            get(call(get(flow, "owner", False)), "read", False),
            obj({"token": get(get(links, 0, False), "token", False)}),
        )
    )
    call(get(js_assert, "equal", False), get(read, "copyReady", False), True)
    call(
        get(js_assert, "equal", False),
        get(read, "copyMode", False),
        "externally_signed",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "reply", False),
                    obj(
                        {"token": get(get(links, 0, False), "token", False)},
                        {"revision": 1},
                        {"digest": get(read, "digest", False)},
                        {"decision": "change_requested"},
                        {"category": "Dates"},
                        {"note": "Change the date please."},
                        {"operationId": "withdraw-final"},
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "signed_copy_received",
    )
    return UNDEFINED


call(
    test,
    "published signed copy is readable from the verified link but cannot be withdrawn as a draft",
    _fn21,
)


@async_function
async def _fn23(*_extra):
    flow = call(fixture)
    first = await resolve(call(get(flow, "prepare", False)))
    size = call(get(flow, "size", False))
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "prepare", False)))),
        first,
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    call(
        get(js_assert, "equal", False),
        get(get(first, "links", False), "length", False),
        2,
    )
    call(
        get(js_assert, "notEqual", False),
        get(get(get(first, "links", False), 0, False), "token", False),
        get(get(get(first, "links", False), 1, False), "token", False),
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(first, "links", False), 0, False), "expiresAtMs", False),
        binary("+", 100000, binary("*", 7, 86400000)),
    )
    call(get(js_assert, "equal", False), get(first, "signable", False), False)
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "draft",
    )
    return UNDEFINED


call(
    test,
    "prepares private per-person seven-day links; retry preserves tokens and audit",
    _fn23,
)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    _v25 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v25, "links")
    for _item26 in iterable(
        array(
            [
                call(get(flow, "service", False), None),
                call(get(flow, "tenant", False)),
                call(
                    get(flow, "service", False),
                    call(
                        get(flow, "identity", False),
                        "owner",
                        "+911111111111",
                        "password",
                    ),
                ),
            ]
        )
    ):
        service = _item26
        read = await resolve(
            call(
                get(service, "read", False),
                obj({"token": get(get(links, 0, False), "token", False)}),
            )
        )
        call(get(js_assert, "equal", False), get(read, "verified", False), False)
        for _item27 in iterable(
            array(["snapshot", "partyName", "agreementId", "reply", "people", "digest"])
        ):
            key = _item27
            call(get(js_assert, "equal", False), get(read, key, False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "agreementInvitations/"
                    + string(get(get(links, 0, False), "invitationId", False))
                    + ""
                ),
            ),
            "status",
            False,
        ),
        "not_opened",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "tenant", False)), "reply", False),
                    obj(
                        {"token": get(get(links, 0, False), "token", False)},
                        {"decision": "agreed"},
                        {"readAll": True},
                        {"agreeTerms": True},
                        {"operationId": "wrong"},
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "unverified and wrong-phone reads reveal no property, snapshot, name or reply",
    _fn24,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    _v29 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v29, "links")
    read = await resolve(
        call(
            get(call(get(flow, "tenant", False)), "read", False),
            obj({"token": get(get(links, 1, False), "token", False)}),
        )
    )
    size = call(get(flow, "size", False))
    call(get(js_assert, "equal", False), get(read, "verified", False), True)
    call(get(js_assert, "equal", False), get(read, "status", False), "seen")
    call(
        get(js_assert, "equal", False),
        get(
            get(get(get(read, "snapshot", False), "tenants", False), 0, False),
            "rentSharePaise",
            False,
        ),
        2200000,
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "tenant", False)), "read", False),
                    obj({"token": get(get(links, 1, False), "token", False)}),
                )
            )
        ),
        read,
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    call(
        get(js_assert, "equal", False),
        call(get(flow, "get", False), "users/tenant"),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "phone proof without profile opens the correct snapshot; seen is recorded only once",
    _fn28,
)


@async_function
async def _fn30(*_extra):
    flow = call(fixture)
    _v31 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v31, "links")
    read = await resolve(
        call(
            get(call(get(flow, "owner", False)), "read", False),
            obj({"token": get(get(links, 0, False), "token", False)}),
        )
    )
    input = obj(
        {"token": get(get(links, 0, False), "token", False)},
        {"revision": get(read, "revision", False)},
        {"digest": get(read, "digest", False)},
        {"decision": "agreed"},
        {"readAll": True},
        {"agreeTerms": True},
        {"operationId": "yes"},
    )
    for _item32 in iterable(
        array(
            [
                obj({"readAll": False}),
                obj({"agreeTerms": False}),
                obj({"readAll": "true"}),
                obj({"revision": 2}),
                obj({"digest": call(get("a", "repeat", False), 64)}),
            ]
        )
    ):
        change = _item32
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "owner", False)), "reply", False),
                        obj(input, change),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(
                    get(flow, "get", False),
                    (
                        "agreementInvitations/"
                        + string(get(get(links, 0, False), "invitationId", False))
                        + ""
                    ),
                ),
                "status",
                False,
            ),
            "seen",
        )
    return UNDEFINED


call(
    test,
    "two confirmations, exact version and digest are mandatory; invalid replies do not write",
    _fn30,
)


@async_function
async def _fn33(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "review", False)), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
            )
        )
    )
    _v34 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v34, "links")
    (await resolve(call(yes, flow, get(links, 0, False))))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "review", False)), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
            )
        )
    )
    reply = await resolve(call(yes, flow, get(links, 1, False)))
    size = call(get(flow, "size", False))
    call(get(js_assert, "equal", False), get(reply, "allAgreed", False), True)
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(yes, flow, get(links, 1, False)))),
        reply,
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    call(get(js_assert, "equal", False), get(reply, "signable", False), False)
    call(
        get(js_assert, "equal", False),
        get(get(reply, "reply", False), "evidenceVersion", False),
        "demo-reply-v1",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "review", False)), "submit", False),
                        obj({"agreementId": "test"}, {"revision": 1}),
                    )
                )
            ),
            "status",
            False,
        ),
        "review_requested",
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "reviewSignable", False),
        False,
    )
    return UNDEFINED


call(
    test,
    "same-version replies gate team review; retries are idempotent and demo cannot become signable",
    _fn33,
)


@async_function
async def _fn35(*_extra):
    flow = call(fixture)
    _v36 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v36, "links")
    read = await resolve(call(yes, flow, get(links, 0, False)))
    (await resolve(call(yes, flow, get(links, 1, False))))
    request = obj(
        {"token": get(get(links, 0, False), "token", False)},
        {"revision": 1},
        {"digest": get(read, "digest", False)},
        {"decision": "change_requested"},
        {"category": "Rent or deposit"},
        {"note": "Please increase the deposit."},
        {"operationId": "change-1"},
    )
    for _item37 in iterable(array([obj({"note": "x"}), obj({"category": "forged"})])):
        change = _item37
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "owner", False)), "reply", False),
                        obj(request, change),
                    ),
                )
            )
        )
    reply = await resolve(
        call(get(call(get(flow, "owner", False)), "reply", False), request)
    )
    call(get(js_assert, "equal", False), get(reply, "allAgreed", False), False)
    call(
        get(js_assert, "equal", False),
        get(get(reply, "reply", False), "note", False),
        get(request, "note", False),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(get(call(get(flow, "owner", False)), "reply", False), request)
            )
        ),
        reply,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "reply", False),
                    obj(request, {"note": "Another note with same ID"}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(yes, flow, get(links, 0, False), "again"),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "review", False)), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "change request after yes removes all-yes gate, preserves old audit and requires revision",
    _fn35,
)


@async_function
async def _fn38(*_extra):
    flow = call(fixture)
    old = await resolve(call(get(flow, "prepare", False)))
    (await resolve(call(yes, flow, get(get(old, "links", False), 0, False))))
    (await resolve(call(yes, flow, get(get(old, "links", False), 1, False))))
    agreement = call(get(flow, "get", False), "agreements/test")
    assign(agreement, "revision", 2, "=")
    assign(agreement, "rentDueDay", 10, "=")
    for _item39 in iterable(get(old, "links", False)):
        link = _item39
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "owner", False)), "read", False),
                        obj({"token": get(link, "token", False)}),
                    ),
                )
            )
        )
    next = await resolve(call(get(flow, "prepare", False), 2))
    read = await resolve(
        call(
            get(call(get(flow, "owner", False)), "read", False),
            obj(
                {"token": get(get(get(next, "links", False), 0, False), "token", False)}
            ),
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(read, "changedFields", False),
        array(["rentDueDay"]),
    )
    call(get(js_assert, "equal", False), get(read, "status", False), "seen")
    call(get(js_assert, "equal", False), get(read, "allAgreed", False), False)
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    call(
                        get(flow, "get", False),
                        (
                            "agreementApprovalRounds/"
                            + string(call(approvalRoundId, "test", 1))
                            + ""
                        ),
                    ),
                    "replies",
                    False,
                ),
                "owner-1",
                False,
            ),
            "status",
            False,
        ),
        "agreed",
    )
    return UNDEFINED


call(
    test,
    "changed terms revoke every old link and reset every reply; changed fields are server derived",
    _fn38,
)


@async_function
async def _fn40(*_extra):
    flow = call(fixture)
    _v41 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v41, "links")
    agreed = await resolve(call(yes, flow, get(links, 0, False)))
    (await resolve(call(yes, flow, get(links, 1, False))))
    (
        await resolve(
            call(
                get(call(get(flow, "review", False)), "submit", False),
                obj({"agreementId": "test"}, {"revision": 1}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "owner", False)), "reply", False),
                obj(
                    {"token": get(get(links, 0, False), "token", False)},
                    {"revision": 1},
                    {"digest": get(agreed, "digest", False)},
                    {"decision": "change_requested"},
                    {"category": "Dates"},
                    {"note": "Please change the starting date."},
                    {"operationId": "after-review"},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "draft",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "review", False)), "submit", False),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "a later change request stops an in-progress demo review and reopens property agent editing",
    _fn40,
)


@async_function
async def _fn42(*_extra):
    flow = call(fixture)
    old = await resolve(call(get(flow, "prepare", False)))
    call(
        get(flow, "clock", False),
        get(get(get(old, "links", False), 0, False), "expiresAtMs", False),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "read", False),
                    obj(
                        {
                            "token": get(
                                get(get(old, "links", False), 0, False), "token", False
                            )
                        }
                    ),
                ),
            )
        )
    )
    extra = obj({"refreshPartyId": "owner-1"}, {"operationId": "refresh-1"})
    next = await resolve(call(get(flow, "prepare", False), 1, extra))
    call(
        get(js_assert, "notEqual", False),
        get(get(get(next, "links", False), 0, False), "token", False),
        get(get(get(old, "links", False), 0, False), "token", False),
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(next, "links", False), 1, False), "token", False),
        get(get(get(old, "links", False), 1, False), "token", False),
    )
    call(
        get(js_assert, "deepEqual", False),
        (await resolve(call(get(flow, "prepare", False), 1, extra))),
        next,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "read", False),
                    obj(
                        {
                            "token": get(
                                get(get(old, "links", False), 0, False), "token", False
                            )
                        }
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "owner", False)), "read", False),
                        obj(
                            {
                                "token": get(
                                    get(get(next, "links", False), 0, False),
                                    "token",
                                    False,
                                )
                            }
                        ),
                    )
                )
            ),
            "verified",
            False,
        ),
        True,
    )
    return UNDEFINED


call(
    test,
    "expiry and reissue invalidate only the selected old link; retries do not rotate again",
    _fn42,
)


@async_function
async def _fn43(*_extra):
    for _item44 in iterable(
        array(
            [
                obj({"revision": 2}),
                obj({"status": "cancelled"}),
                obj({"monthlyRentPaise": 2300000}),
            ]
        )
    ):
        change = _item44
        flow = call(fixture)
        _v45 = await resolve(call(get(flow, "prepare", False)))
        links = get(_v45, "links")
        call(
            get(Object, "assign", False),
            call(get(flow, "get", False), "agreements/test"),
            change,
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "owner", False)), "read", False),
                        obj({"token": get(get(links, 0, False), "token", False)}),
                    ),
                )
            )
        )
    flow = call(fixture)
    _v46 = await resolve(call(get(flow, "prepare", False)))
    links = get(_v46, "links")
    call(
        get(flow, "set", False),
        "users/owner",
        obj({"roles": array(["owner"])}, {"paused": True}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "read", False),
                    obj({"token": get(get(links, 0, False), "token", False)}),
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
                    get(call(get(flow, "tenant", False)), "prepare", False),
                    obj(
                        {"agreementId": "test"}, {"revision": 1}, {"operationId": "bad"}
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    for _item47 in iterable(
        array(
            [
                "",
                "../../test",
                (
                    ""
                    + string(
                        call(
                            get(
                                get(get(links, 0, False), "token", False),
                                "slice",
                                False,
                            ),
                            0,
                            unary("-", 1),
                        )
                    )
                    + "z"
                ),
            ]
        )
    ):
        token = _item47
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "owner", False)), "read", False),
                        obj({"token": token}),
                    ),
                )
            )
        )
    assign(
        get(
            get(call(get(flow, "get", False), "agreements/test"), "owners", False),
            0,
            False,
        ),
        "phone",
        "+913333333333",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "owner", False)), "read", False),
                    obj({"token": get(get(links, 0, False), "token", False)}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "disabled actors, changed contacts, tampered snapshots, other property agents and malformed links fail closed",
    _fn43,
)
