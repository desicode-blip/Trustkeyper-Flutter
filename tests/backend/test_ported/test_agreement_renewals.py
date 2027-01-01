"""Python port of test/agreement-renewals.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    owner = obj(
        {"id": "owner-1"},
        {"name": "TEST Owner"},
        {"phone": "+911111111111"},
        {"email": ""},
        {"rentSharePaise": 0},
        {"depositSharePaise": 0},
    )
    tenant = obj(
        {"id": "tenant-1"},
        {"name": "TEST Tenant"},
        {"phone": "+912222222222"},
        {"email": ""},
        {"rentSharePaise": 2200000},
        {"depositSharePaise": 4400000},
    )
    source = obj(
        {"schemaVersion": 2},
        {"propertyId": "home"},
        {"propertyAddress": "TEST 402, Test Towers"},
        {"owners": array([owner])},
        {"tenants": array([tenant])},
        {"monthlyRentPaise": 2200000},
        {"monthlyMaintenancePaise": 100000},
        {"securityDepositPaise": 4400000},
        {"ownerBrokeragePaise": 0},
        {"tenantBrokeragePaise": 2200000},
        {"startDateISO": "2025-11-01T00:00:00.000"},
        {"endDateISO": "2026-09-30T00:00:00.000"},
        {"rentDueDay": 5},
        {"lockInMonths": 6},
        {"noticeMonths": 1},
        {"status": "active"},
        {"revision": 3},
        {"brokerUid": "broker"},
        {"participantUids": array(["broker", "owner", "tenant"])},
        {"rentPaid": True},
        {"reviewDigest": "SOURCE REVIEW MUST NOT CARRY"},
        {"photoSlots": obj({"private": "source-evidence"})},
    )
    digest = call(approvalDigest, call(reviewSnapshot, source))
    assign(
        source,
        "agreementCopy",
        obj(
            {"mode": "externally_signed"},
            {"agreementId": "source"},
            {"revision": 3},
            {"digest": digest},
            {"uploadId": "original"},
            {
                "file": obj(
                    {"generation": "123"},
                    {"sha256": call(get("a", "repeat", False), 64)},
                )
            },
        ),
        "=",
    )
    records = construct(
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
                array(
                    [
                        "users/other",
                        obj(
                            {"roles": array(["broker"])}, {"approvalStatus": "approved"}
                        ),
                    ]
                ),
                array(["users/owner", obj({"roles": array(["owner"])})]),
                array(["agreements/source", source]),
                array(
                    [
                        "properties/home",
                        obj(
                            {"brokerUid": "broker"},
                            {"participantUids": array(["broker", "owner", "tenant"])},
                            {"activeAgreementId": "source"},
                        ),
                    ]
                ),
            ]
        ),
    )

    def _fn1(*_extra):
        return construct(Date, 1000)
        return UNDEFINED

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        nonlocal records
        next = call(structuredClone, records)
        written = False

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), written, False)
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn4(path=UNDEFINED, data=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(get(next, "set", False), path, call(structuredClone, data))
            return UNDEFINED

        def _fn5(path=UNDEFINED, data=UNDEFINED, *_extra):
            nonlocal written
            (written := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, data)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn3}, {"set": _fn4}, {"update": _fn5}))
        )
        (records := next)
        return result
        return UNDEFINED

    store = obj({"timestamp": _fn1}, {"transaction": _fn2})

    def _fn6(path=UNDEFINED, *_extra):
        return call(get(records, "get", False), path)
        return UNDEFINED

    def _fn7(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(records, "set", False), path, value)
        return UNDEFINED

    def _fn8(*_extra):
        return get(records, "size", False)
        return UNDEFINED

    def _fn9(uid=UNDEFINED, *_extra):
        def _fn10(*_extra):
            return 1000
            return UNDEFINED

        return call(
            createAgreementRenewalService,
            obj(
                {"store": store},
                {"auth": (obj({"uid": uid}) if truth(uid) else None)},
                {"now": _fn10},
            ),
        )
        return UNDEFINED

    return obj(
        {"get": _fn6},
        {"set": _fn7},
        {"size": _fn8},
        {
            "input": obj(
                {"sourceAgreementId": "source"},
                {"revision": 3},
                {"digest": digest},
                {"operationId": call(get("b", "repeat", False), 32)},
            )
        },
        {"service": _fn9},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.agreements.agreement_renewals import createAgreementRenewalService
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest


@async_function
async def _fn11(*_extra):
    flow = call(fixture)
    original = call(structuredClone, call(get(flow, "get", False), "agreements/source"))
    result = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "create", False),
            get(flow, "input", False),
        )
    )
    draft = call(
        get(flow, "get", False),
        ("agreements/" + string(get(result, "agreementId", False)) + ""),
    )
    call(
        get(js_assert, "equal", False),
        get(draft, "startDateISO", False),
        "2026-10-01T00:00:00.000",
    )
    call(
        get(js_assert, "equal", False),
        get(draft, "endDateISO", False),
        "2027-08-31T00:00:00.000",
    )
    call(get(js_assert, "equal", False), get(draft, "renewalSourceId", False), "source")
    call(
        get(js_assert, "equal", False),
        get(draft, "renewalSourceDigest", False),
        get(get(flow, "input", False), "digest", False),
    )
    call(get(js_assert, "equal", False), get(draft, "revision", False), 1)
    call(
        get(js_assert, "deepEqual", False),
        get(draft, "participantUids", False),
        array(["broker"]),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(draft, "tenants", False),
        get(original, "tenants", False),
    )
    for _item12 in iterable(
        array(
            [
                "agreementCopy",
                "reviewDigest",
                "rentPaid",
                "photoSlots",
                "activeRenewalId",
            ]
        )
    ):
        field = _item12
        call(get(js_assert, "equal", False), get(draft, field, False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/source"), "status", False),
        "active",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    call(get(flow, "get", False), "agreements/source"),
                    "agreementCopy",
                    False,
                ),
                "file",
                False,
            ),
            "generation",
            False,
        ),
        "123",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(flow, "get", False), "properties/home"), "activeAgreementId", False
        ),
        "source",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "adminAuditLogs/renewal-"
                    + string(get(result, "agreementId", False))
                    + ""
                ),
            ),
            "action",
            False,
        ),
        "renewal_draft_created",
    )

    def _fn13(*_extra):
        return call(reviewSnapshot, draft)
        return UNDEFINED

    call(get(js_assert, "doesNotThrow", False), _fn13)
    return UNDEFINED


call(
    test,
    "renewal clones only reviewed terms into a new private unsigned draft with calendar dates and audit",
    _fn11,
)


@async_function
async def _fn14(*_extra):
    flow = call(fixture)
    first = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "create", False),
            get(flow, "input", False),
        )
    )
    size = call(get(flow, "size", False))
    for _item15 in iterable(
        array(
            [
                get(get(flow, "input", False), "operationId", False),
                call(get("c", "repeat", False), 32),
            ]
        )
    ):
        operationId = _item15
        replay = await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "create", False),
                obj(get(flow, "input", False), {"operationId": operationId}),
            )
        )
        call(
            get(js_assert, "equal", False),
            get(replay, "agreementId", False),
            get(first, "agreementId", False),
        )
        call(get(js_assert, "equal", False), get(replay, "resumed", False), True)
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), size)
    return UNDEFINED


call(
    test,
    "same operation and another device resume the same renewal without duplicate documents",
    _fn14,
)


@async_function
async def _fn16(*_extra):
    flow = call(fixture)
    assign(
        call(get(flow, "get", False), "agreements/source"),
        "endDateISO",
        "2026-01-30T00:00:00.000",
        "=",
    )
    assign(
        call(get(flow, "get", False), "agreements/source"),
        "startDateISO",
        "2025-02-01T00:00:00.000",
        "=",
    )
    digest = call(
        approvalDigest,
        call(reviewSnapshot, call(get(flow, "get", False), "agreements/source")),
    )
    assign(
        get(call(get(flow, "get", False), "agreements/source"), "agreementCopy", False),
        "digest",
        digest,
        "=",
    )
    result = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "create", False),
            obj(get(flow, "input", False), {"digest": digest}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreements/" + string(get(result, "agreementId", False)) + ""),
            ),
            "startDateISO",
            False,
        ),
        "2026-01-31T00:00:00.000",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreements/" + string(get(result, "agreementId", False)) + ""),
            ),
            "endDateISO",
            False,
        ),
        "2026-12-30T00:00:00.000",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                ("agreements/" + string(get(result, "agreementId", False)) + ""),
            ),
            "monthlyRentPaise",
            False,
        ),
        2200000,
    )
    return UNDEFINED


call(
    test, "renewal clamps month-end and leap-year dates without fractional paise", _fn16
)


@async_function
async def _fn17(*_extra):
    for _item18 in iterable(array([None, "other", "owner", "missing"])):
        uid = _item18
        flow = call(fixture)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "create", False),
                        get(flow, "input", False),
                    ),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    for _item19 in iterable(
        array([obj({"paused": True}), obj({"approvalStatus": "pending"})])
    ):
        change = _item19
        flow = call(fixture)
        call(
            get(Object, "assign", False),
            call(get(flow, "get", False), "users/broker"),
            change,
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "create", False
                        ),
                        get(flow, "input", False),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(
    test,
    "missing, unrelated, owner and anonymous identities cannot create renewal drafts",
    _fn17,
)


@async_function
async def _fn20(*_extra):
    def _fn21(source=UNDEFINED, *_extra):
        assign(source, "status", "draft", "=")
        return UNDEFINED

    def _fn22(source=UNDEFINED, *_extra):
        assign(get(source, "agreementCopy", False), "mode", "demo", "=")
        return UNDEFINED

    def _fn23(source=UNDEFINED, *_extra):
        assign(
            get(source, "agreementCopy", False),
            "digest",
            call(get("f", "repeat", False), 64),
            "=",
        )
        return UNDEFINED

    def _fn24(source=UNDEFINED, *_extra):
        assign(get(source, "agreementCopy", False), "revision", 2, "=")
        return UNDEFINED

    def _fn25(source=UNDEFINED, *_extra):
        assign(get(source, "agreementCopy", False), "agreementId", "another", "=")
        return UNDEFINED

    def _fn26(source=UNDEFINED, *_extra):
        delete(get(get(source, "agreementCopy", False), "file", False), "generation")
        return UNDEFINED

    def _fn27(source=UNDEFINED, *_extra):
        assign(source, "monthlyRentPaise", 1, "+=")
        return UNDEFINED

    def _fn28(source=UNDEFINED, *_extra):
        assign(source, "revision", 1, "+=")
        return UNDEFINED

    def _fn29(source=UNDEFINED, *_extra):
        assign(source, "startDateISO", "2025-02-30T00:00:00.000", "=")
        return UNDEFINED

    alterations = array([_fn21, _fn22, _fn23, _fn24, _fn25, _fn26, _fn27, _fn28, _fn29])
    for _item30 in iterable(alterations):
        alter = _item30
        flow = call(fixture)
        call(alter, call(get(flow, "get", False), "agreements/source"))
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "create", False
                        ),
                        get(flow, "input", False),
                    ),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(
    test, "demo, stale, changed or incomplete signed originals cannot be renewed", _fn20
)


@async_function
async def _fn31(*_extra):
    for _item32 in iterable(
        array(
            [
                obj({"brokerUid": "other"}),
                obj({"activeAgreementId": "another"}),
                obj({"participantUids": array(["owner"])}),
            ]
        )
    ):
        change = _item32
        flow = call(fixture)
        call(
            get(Object, "assign", False),
            call(get(flow, "get", False), "properties/home"),
            change,
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "create", False
                        ),
                        get(flow, "input", False),
                    ),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(
    test,
    "changed home ownership or a different active agreement rejects renewal",
    _fn31,
)


@async_function
async def _fn33(*_extra):
    flow = call(fixture)
    result = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "create", False),
            get(flow, "input", False),
        )
    )
    assign(
        call(
            get(flow, "get", False),
            ("agreements/" + string(get(result, "agreementId", False)) + ""),
        ),
        "status",
        "under_review",
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "create", False
                        ),
                        get(flow, "input", False),
                    )
                )
            ),
            "status",
            False,
        ),
        "under_review",
    )
    assign(
        call(
            get(flow, "get", False),
            ("agreements/" + string(get(result, "agreementId", False)) + ""),
        ),
        "status",
        "signed_copy_received",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "create", False),
                    get(flow, "input", False),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "existing sent renewal returns progress but a completed renewal cannot be cloned again",
    _fn33,
)


@async_function
async def _fn34(*_extra):
    flow = call(fixture)
    assign(
        call(get(flow, "get", False), "agreements/source"),
        "activeRenewalId",
        "missing",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "create", False),
                    get(flow, "input", False),
                ),
            )
        )
    )
    call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(
    test,
    "corrupt renewal pointer never creates a second draft or overwrites another property agent",
    _fn34,
)


@async_function
async def _fn35(*_extra):
    for _item36 in iterable(
        array(
            [
                obj({"sourceAgreementId": "../source"}),
                obj({"revision": 0}),
                obj({"revision": "3"}),
                obj({"digest": "wrong"}),
                obj({"operationId": "not-a-replay-key"}),
            ]
        )
    ):
        input = _item36
        flow = call(fixture)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "create", False
                        ),
                        obj(get(flow, "input", False), input),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
        call(get(js_assert, "equal", False), call(get(flow, "size", False)), 5)
    return UNDEFINED


call(
    test, "malformed operations, IDs, digests and revisions have no side effects", _fn35
)
