"""Python port of test/tenant-setup.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(uid=UNDEFINED, *_extra):
    if uid is UNDEFINED:
        uid = "tenant"
    records = construct(
        Map,
        array(
            [
                array(["users/tenant", obj({"roles": array(["tenant"])})]),
                array(["users/admin", obj({"roles": array(["admin"])})]),
                array(["users/stranger", obj({"roles": array(["tenant"])})]),
                array(
                    [
                        "agreements/agreement",
                        obj(
                            {"revision": 1},
                            {"status": "signed"},
                            {"brokerUid": "broker"},
                            {"participantUids": array(["tenant", "other"])},
                            {"propertyAddress": "TEST home"},
                            {"schemaVersion": 2},
                            {"monthlyRentPaise": 2200000},
                            {"monthlyMaintenancePaise": 0},
                            {"securityDepositPaise": 4400000},
                            {"ownerBrokeragePaise": 0},
                            {"tenantBrokeragePaise": 0},
                            {"startDateISO": "2026-10-01T00:00:00.000"},
                            {"endDateISO": "2027-08-31T00:00:00.000"},
                            {"rentDueDay": 5},
                            {"lockInMonths": 6},
                            {"noticeMonths": 1},
                            {
                                "owners": array(
                                    [
                                        obj(
                                            {"id": "owner-one"},
                                            {"name": "TEST owner"},
                                            {"phone": "+913333333333"},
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
                                            {"id": "tenant-one"},
                                            {"uid": "tenant"},
                                            {"name": "TEST tenant"},
                                            {"phone": "+911111111111"},
                                            {"email": ""},
                                            {"rentSharePaise": 1100000},
                                            {"depositSharePaise": 2200000},
                                        ),
                                        obj(
                                            {"id": "tenant-two"},
                                            {"uid": "other"},
                                            {"name": "TEST flatmate"},
                                            {"phone": "+912222222222"},
                                            {"email": ""},
                                            {"rentSharePaise": 1100000},
                                            {"depositSharePaise": 2200000},
                                        ),
                                    ]
                                )
                            },
                        ),
                    ]
                ),
            ]
        ),
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn3(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(get(records, "set", False), path, call(structuredClone, value))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            return call(
                get(records, "set", False),
                path,
                obj(
                    call(get(records, "get", False), path), call(structuredClone, value)
                ),
            )
            return UNDEFINED

        return call(handler, obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}))
        return UNDEFINED

    @async_function
    async def _fn5(*_extra):
        def _fn6(_arg7=UNDEFINED, *_extra):
            _v8 = _arg7
            path = get(_v8, 0)
            value = get(_v8, 1)
            return (
                binary(
                    "===",
                    chain_end(get(get(value, "request", False), "status", True)),
                    "pending",
                )
                if truth(_v9 := call(get(path, "startsWith", False), "tenantSetups/"))
                else _v9
            )
            return UNDEFINED

        def _fn10(_arg11=UNDEFINED, *_extra):
            _v12 = _arg11
            path = get(_v12, 0)
            value = get(_v12, 1)
            return obj(
                {"id": get(call(get(path, "split", False), "/"), 1, False)}, value
            )
            return UNDEFINED

        return call(
            get(
                call(get(array([Spread(records)]), "filter", False), _fn6), "map", False
            ),
            _fn10,
        )
        return UNDEFINED

    store = obj({"transaction": _fn1}, {"pending": _fn5})

    def _fn13(actor=UNDEFINED, *_extra):
        def _fn14(*_extra):
            return 100
            return UNDEFINED

        return call(
            createTenantSetupService,
            obj(
                {"auth": (obj({"uid": actor}) if truth(actor) else None)},
                {"store": store},
                {"now": _fn14},
            ),
        )
        return UNDEFINED

    service = _fn13
    return obj(
        {"records": records},
        {"flow": call(service, uid)},
        {"admin": call(service, "admin")},
        {"service": service},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.tenancy.tenant_setup import createTenantSetupService
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.agreements.agreement_review import reviewSnapshot

input = obj({"agreementId": "agreement"}, {"revision": 1})


@async_function
async def _fn15(*_extra):
    _v16 = call(fixture)
    flow = get(_v16, "flow")
    records = get(_v16, "records")
    original = call(
        structuredClone, call(get(records, "get", False), "agreements/agreement")
    )
    details = await resolve(call(get(flow, "read", False), input))
    call(get(js_assert, "equal", False), get(details, "property", False), "TEST home")
    call(get(js_assert, "equal", False), get(details, "rentSharePaise", False), 1100000)

    def _fn17(tenant=UNDEFINED, *_extra):
        return get(tenant, "you", False)
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(details, "tenants", False), "filter", False), _fn17),
            "length",
            False,
        ),
        1,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "record", False), obj(input, {"action": "complete"})),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (await resolve(call(get(flow, "record", False), obj(input, {"action": "home"}))))
    (
        await resolve(
            call(get(flow, "record", False), obj(input, {"action": "flatmates"}))
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(flow, "record", False), obj(input, {"action": "complete"}))
                )
            ),
            "complete",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(get(flow, "record", False), obj(input, {"action": "complete"}))
                )
            ),
            "complete",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "deepEqual", False),
        call(get(records, "get", False), "agreements/agreement"),
        original,
    )
    return UNDEFINED


call(
    test,
    "tenant confirms the actual home, flatmates and exact shares; repeat is idempotent and terms unchanged",
    _fn15,
)


@async_function
async def _fn18(*_extra):
    fixtureData = call(fixture)
    for _item19 in iterable(array([None, "stranger", "admin"])):
        actor = _item19
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(fixtureData, "service", False), actor),
                            "read",
                            False,
                        ),
                        input,
                    ),
                )
            )
        )
    assign(
        call(get(get(fixtureData, "records", False), "get", False), "users/tenant"),
        "paused",
        True,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(fixtureData, "flow", False), "record", False),
                    obj(input, {"action": "home"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(fixtureData, "records", False), "get", False), "users/tenant"),
        "paused",
        False,
        "=",
    )
    assign(
        get(
            get(
                call(
                    get(get(fixtureData, "records", False), "get", False),
                    "agreements/agreement",
                ),
                "tenants",
                False,
            ),
            1,
            False,
        ),
        "uid",
        "tenant",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(get(fixtureData, "flow", False), "read", False), input),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "anonymous, unlinked, paused, wrong role and ambiguous parties cannot read or write",
    _fn18,
)


@async_function
async def _fn20(*_extra):
    _v21 = call(fixture)
    flow = get(_v21, "flow")
    records = get(_v21, "records")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "record", False),
                    obj(input, {"revision": 9}, {"action": "home"}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    assign(
        call(get(records, "get", False), "agreements/agreement"),
        "monthlyRentPaise",
        1,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "read", False), input),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    assign(
        call(get(records, "get", False), "agreements/agreement"),
        "status",
        "cancelled",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "read", False), input),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "stale revisions, inconsistent totals and cancelled agreements cannot be confirmed",
    _fn20,
)


@async_function
async def _fn22(*_extra):
    _v23 = call(fixture)
    flow = get(_v23, "flow")
    records = get(_v23, "records")
    admin = get(_v23, "admin")
    (await resolve(call(get(flow, "record", False), obj(input, {"action": "home"}))))
    (
        await resolve(
            call(get(flow, "record", False), obj(input, {"action": "flatmates"}))
        )
    )
    for _item24 in iterable(array([unary("-", 1), 0, 1.5, 2200001, 1100000, NaN])):
        amount = _item24
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(flow, "record", False),
                        obj(
                            input,
                            {"action": "request"},
                            {"kind": "share"},
                            {"rentSharePaise": amount},
                        ),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    result = await resolve(
        call(
            get(flow, "record", False),
            obj(
                input,
                {"action": "request"},
                {"kind": "share"},
                {"rentSharePaise": 1200001},
            ),
        )
    )
    call(get(js_assert, "equal", False), get(result, "pending", False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        get(get(result, "request", False), "status", False),
        "pending",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    call(get(records, "get", False), "agreements/agreement"),
                    "tenants",
                    False,
                ),
                0,
                False,
            ),
            "rentSharePaise",
            False,
        ),
        1100000,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get((await resolve(call(get(admin, "list", False)))), "requests", False),
            "length",
            False,
        ),
        1,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "list", False)),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "record", False), obj(input, {"action": "complete"})),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "share request validates exact paise, never edits a signed share, persists queue and cannot be overwritten",
    _fn22,
)


@async_function
async def _fn25(*_extra):
    _v26 = call(fixture)
    flow = get(_v26, "flow")
    admin = get(_v26, "admin")
    records = get(_v26, "records")
    (await resolve(call(get(flow, "record", False), obj(input, {"action": "home"}))))
    (
        await resolve(
            call(get(flow, "record", False), obj(input, {"action": "flatmates"}))
        )
    )
    (
        await resolve(
            call(
                get(flow, "record", False),
                obj(
                    input,
                    {"action": "request"},
                    {"kind": "share"},
                    {"rentSharePaise": 1200000},
                ),
            )
        )
    )
    request = obj(input, {"tenantUid": "tenant"})
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "resolve", False), request),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "resolve", False), request),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    agreement = call(get(records, "get", False), "agreements/agreement")
    assign(agreement, "revision", 2, "=")
    assign(agreement, "status", "signed_copy_received", "=")
    assign(
        agreement,
        "agreementCopy",
        obj(
            {"revision": 2},
            {"mode": "externally_signed"},
            {
                "people": array(
                    [
                        obj(
                            {"id": "tenant-one"},
                            {"role": "tenant"},
                            {"uid": "tenant"},
                            {"phone": "+911111111111"},
                        )
                    ]
                )
            },
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "resolve", False), request),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    assign(
        get(get(agreement, "tenants", False), 0, False), "rentSharePaise", 1200000, "="
    )
    assign(
        get(get(agreement, "tenants", False), 1, False), "rentSharePaise", 1000000, "="
    )
    assign(
        get(agreement, "agreementCopy", False),
        "digest",
        call(approvalDigest, call(reviewSnapshot, agreement)),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (await resolve(call(get(admin, "resolve", False), request))),
            "resolved",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (await resolve(call(get(admin, "resolve", False), request))),
            "resolved",
            False,
        ),
        True,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get((await resolve(call(get(admin, "list", False)))), "requests", False),
            "length",
            False,
        ),
        0,
    )
    revised = await resolve(call(get(flow, "read", False), input))
    call(get(js_assert, "equal", False), get(revised, "complete", False), False)
    call(get(js_assert, "equal", False), get(revised, "rentSharePaise", False), 1200000)
    return UNDEFINED


call(
    test,
    "team resolution requires a newer externally signed matching revision, never a client asserted approval",
    _fn25,
)


@async_function
async def _fn27(*_extra):
    _v28 = call(fixture)
    flow = get(_v28, "flow")
    admin = get(_v28, "admin")
    records = get(_v28, "records")
    (
        await resolve(
            call(
                get(flow, "record", False),
                obj(
                    input,
                    {"action": "request"},
                    {"kind": "home"},
                    {"note": "TEST wrong home"},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(
                get(
                    call(get(records, "get", False), "agreements/agreement"),
                    "participantUids",
                    False,
                ),
                "includes",
                False,
            ),
            "tenant",
        ),
        True,
    )
    agreement = call(get(records, "get", False), "agreements/agreement")
    assign(agreement, "revision", 2, "=")
    assign(agreement, "status", "signed_copy_received", "=")
    assign(
        agreement,
        "agreementCopy",
        obj(
            {"revision": 2},
            {"mode": "externally_signed"},
            {
                "people": array(
                    [
                        obj(
                            {"id": "tenant-one"},
                            {"role": "tenant"},
                            {"uid": "tenant"},
                            {"phone": "+911111111111"},
                        )
                    ]
                )
            },
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(admin, "resolve", False), obj(input, {"tenantUid": "tenant"})),
            )
        )
    )
    assign(agreement, "participantUids", array(["other"]), "=")

    def _fn29(party=UNDEFINED, *_extra):
        return binary("!==", get(party, "uid", False), "tenant")
        return UNDEFINED

    assign(
        agreement,
        "tenants",
        call(get(get(agreement, "tenants", False), "filter", False), _fn29),
        "=",
    )
    assign(get(agreement, "agreementCopy", False), "people", array([]), "=")
    assign(agreement, "monthlyRentPaise", 1100000, "=")
    assign(agreement, "securityDepositPaise", 2200000, "=")
    assign(
        get(agreement, "agreementCopy", False),
        "digest",
        call(approvalDigest, call(reviewSnapshot, agreement)),
        "=",
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(admin, "resolve", False),
                        obj(input, {"tenantUid": "tenant"}),
                    )
                )
            ),
            "resolved",
            False,
        ),
        True,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "read", False), input),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "wrong-home requests do not unlink a user; team resolution needs corrected signed membership",
    _fn27,
)
