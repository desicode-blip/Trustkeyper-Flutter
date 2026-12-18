"""Python port of test/agreement-copies.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    sequence = 0
    time = 10000
    data = construct(
        Map,
        array(
            [
                array(["users/admin", obj({"roles": array(["admin"])})]),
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
                        "users/owner",
                        obj({"roles": array(["owner"])}, {"phone": "+911111111111"}),
                    ]
                ),
                array(
                    [
                        "users/tenant",
                        obj({"roles": array(["tenant"])}, {"phone": "+912222222222"}),
                    ]
                ),
            ]
        ),
    )
    agreement = obj(
        {"schemaVersion": 2},
        {"propertyAddress": "TEST Flat 402"},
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
        {"ownerBrokeragePaise": 0},
        {"tenantBrokeragePaise": 0},
        {"startDateISO": "2026-10-01T00:00:00.000"},
        {"endDateISO": "2027-08-31T00:00:00.000"},
        {"rentDueDay": 5},
        {"lockInMonths": 6},
        {"noticeMonths": 1},
        {"status": "reviewed"},
        {"revision": 1},
        {"brokerUid": "broker"},
        {"participantUids": array(["broker"])},
        {"lastReviewRevision": 1},
        {"reviewTemplateVersion": "demo-v1"},
        {"reviewSignable": False},
    )
    assign(
        agreement,
        "reviewDigest",
        call(approvalDigest, call(reviewSnapshot, agreement)),
        "=",
    )
    call(get(data, "set", False), "agreements/test", agreement)
    roundId = call(approvalRoundId, "test", 1)
    call(
        get(data, "set", False),
        ("agreementApprovalRounds/" + string(roundId) + ""),
        obj(
            {"digest": get(agreement, "reviewDigest", False)},
            {
                "replies": obj(
                    {
                        "owner-1": obj(
                            {"status": "agreed"},
                            {"revision": 1},
                            {"digest": get(agreement, "reviewDigest", False)},
                            {"actorUid": "owner"},
                        )
                    },
                    {
                        "tenant-1": obj(
                            {"status": "agreed"},
                            {"revision": 1},
                            {"digest": get(agreement, "reviewDigest", False)},
                            {"actorUid": "tenant"},
                        )
                    },
                )
            },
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

    @async_function
    async def _fn5(upload=UNDEFINED, id=UNDEFINED, *_extra):
        update(files, "snapshots", 1, False)
        return obj(
            {"path": ("agreementCopies/test/1/" + string(id) + ".pdf")},
            {"generation": "1"},
            {"size": get(upload, "size", False)},
            {"sha256": get(upload, "sha256", False)},
        )
        return UNDEFINED

    @async_function
    async def _fn6(*_extra):
        return "private-pdf-base64"
        return UNDEFINED

    @async_function
    async def _fn7(*_extra):
        update(files, "cleaned", 1, False)
        return UNDEFINED

    files = obj(
        {"snapshots": 0},
        {"cleaned": 0},
        {"snapshot": _fn5},
        {"read": _fn6},
        {"cleanup": _fn7},
    )

    def _fn8(uid=UNDEFINED, phone=UNDEFINED, provider=UNDEFINED, *_extra):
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

    identity = _fn8

    def _fn9(auth=UNDEFINED, *_extra):
        def _fn10(*_extra):
            return time
            return UNDEFINED

        def _fn11(*_extra):
            nonlocal sequence
            return "event-" + string((sequence := binary("+", sequence, 1))) + ""
            return UNDEFINED

        return call(
            createAgreementCopyService,
            obj(
                {"store": store},
                {"files": files},
                {"auth": auth},
                {"now": _fn10},
                {"eventId": _fn11},
            ),
        )
        return UNDEFINED

    service = _fn9
    input = obj(
        {"agreementId": "test"},
        {"revision": 1},
        {"operationId": "copy-one"},
        {"mode": "demo"},
        {"sha256": call(get("a", "repeat", False), 64)},
        {"size": 50},
    )
    external = obj(
        input,
        {"mode": "externally_signed"},
        {"templateName": "Approved external original v1"},
        {"approvedOriginal": True},
        {"allPartiesSigned": True},
        {"matchesReviewedTerms": True},
    )

    def _fn12(path=UNDEFINED, *_extra):
        return call(get(data, "get", False), path)
        return UNDEFINED

    def _fn13(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(data, "set", False), path, value)
        return UNDEFINED

    def _fn14(value=UNDEFINED, *_extra):
        nonlocal time
        (time := value)
        return UNDEFINED

    return obj(
        {"files": files},
        {"input": input},
        {"external": external},
        {"service": service},
        {"identity": identity},
        {"admin": call(service, call(identity, "admin"))},
        {"roundId": roundId},
        {"get": _fn12},
        {"set": _fn13},
        {"clock": _fn14},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.agreements.agreement_copies import createAgreementCopyService
from backend.domain.agreements.agreement_approvals import approvalDigest, approvalRoundId
from backend.domain.agreements.agreement_review import reviewSnapshot


@async_function
async def _fn15(*_extra):
    flow = call(fixture)
    for _item16 in iterable(
        array(
            [
                UNDEFINED,
                call(get(flow, "identity", False), "broker"),
                call(get(flow, "identity", False), "owner"),
            ]
        )
    ):
        auth = _item16
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), auth), "begin", False),
                        get(flow, "input", False),
                    ),
                )
            )
        )
    for _item17 in iterable(
        array(
            [
                obj({"size": 0}),
                obj({"size": binary("*", binary("*", 21, 1024), 1024)}),
                obj({"sha256": "wrong"}),
                obj({"revision": 2}),
            ]
        )
    ):
        invalid = _item17
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "admin", False), "begin", False),
                        obj(get(flow, "input", False), invalid),
                    ),
                )
            )
        )
    for _item18 in iterable(
        array(
            [
                obj({"approvedOriginal": False}),
                obj({"allPartiesSigned": False}),
                obj({"matchesReviewedTerms": False}),
                obj({"templateName": "demo-v1"}),
            ]
        )
    ):
        invalid = _item18
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "admin", False), "begin", False),
                        obj(get(flow, "external", False), invalid),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    round = call(
        get(flow, "get", False),
        ("agreementApprovalRounds/" + string(get(flow, "roundId", False)) + ""),
    )
    assign(
        get(get(round, "replies", False), "tenant-1", False),
        "status",
        "change_requested",
        "=",
    )
    call(
        get(flow, "set", False),
        ("agreementApprovalRounds/" + string(get(flow, "roundId", False)) + ""),
        round,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "begin", False),
                    get(flow, "input", False),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "only enabled admins can begin; exact reviewed approvals and legal attestations are required",
    _fn15,
)


@async_function
async def _fn19(*_extra):
    flow = call(fixture)
    first = await resolve(
        call(get(get(flow, "admin", False), "begin", False), get(flow, "input", False))
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "admin", False), "begin", False),
                    get(flow, "input", False),
                )
            )
        ),
        first,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "begin", False),
                    obj(get(flow, "input", False), {"size": 100}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    result = await resolve(
        call(
            get(get(flow, "admin", False), "complete", False),
            obj({"uploadId": get(first, "uploadId", False)}),
        )
    )
    call(get(js_assert, "equal", False), get(result, "mode", False), "demo")
    call(get(js_assert, "equal", False), get(result, "receivedBy", False), UNDEFINED)
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "status", False),
        "reviewed",
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "agreements/test"), "reviewSignable", False),
        False,
    )
    call(
        get(js_assert, "deepEqual", False),
        get(call(get(flow, "get", False), "agreements/test"), "participantUids", False),
        array(["broker"]),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(get(flow, "admin", False), "complete", False),
                    obj({"uploadId": get(first, "uploadId", False)}),
                )
            )
        ),
        result,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "files", False), "snapshots", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "files", False), "cleaned", False),
        1,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "begin", False),
                    obj(get(flow, "input", False), {"operationId": "different"}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "demo copy remains non-signable; retry publishes one immutable copy and audit",
    _fn19,
)


@async_function
async def _fn20(*_extra):
    flow = call(fixture)
    call(
        get(flow, "set", False),
        "users/owner",
        obj(
            {"roles": array(["broker"])},
            {"approvalStatus": "pending"},
            {"phone": "+911111111111"},
        ),
    )
    grant = await resolve(
        call(
            get(get(flow, "admin", False), "begin", False), get(flow, "external", False)
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "admin", False), "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    agreement = call(get(flow, "get", False), "agreements/test")
    call(
        get(js_assert, "equal", False),
        get(agreement, "status", False),
        "signed_copy_received",
    )
    call(get(js_assert, "equal", False), get(agreement, "reviewSignable", False), False)
    call(
        get(js_assert, "equal", False),
        get(get(agreement, "agreementCopy", False), "source", False),
        "manual_external_portal",
    )
    call(
        get(js_assert, "deepEqual", False),
        get(agreement, "participantUids", False),
        array(["broker", "owner", "tenant"]),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(call(get(flow, "get", False), "users/owner"), "roles", False),
        array(["broker", "owner"]),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), "users/owner"), "approvalStatus", False),
        "pending",
    )
    call(get(js_assert, "equal", False), get(agreement, "paid", False), UNDEFINED)
    call(get(js_assert, "equal", False), get(agreement, "active", False), UNDEFINED)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "begin", False),
                    obj(get(flow, "external", False), {"operationId": "replacement"}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "external completed original is distinct from demo; verified recipients are linked without payment or legal-template mutation",
    _fn20,
)


@async_function
async def _fn21(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(
            get(get(flow, "admin", False), "begin", False), get(flow, "external", False)
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "admin", False), "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    input = obj({"agreementId": "test"}, {"revision": 1})
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(
                                get(flow, "service", False),
                                call(
                                    get(flow, "identity", False),
                                    "owner",
                                    "+911111111111",
                                ),
                            ),
                            "read",
                            False,
                        ),
                        input,
                    )
                )
            ),
            "base64",
            False,
        ),
        "private-pdf-base64",
    )
    for _item22 in iterable(
        array(
            [
                call(get(flow, "identity", False), "outsider", "+911111111111"),
                call(get(flow, "identity", False), "owner", "+912222222222"),
                call(
                    get(flow, "identity", False), "owner", "+911111111111", "password"
                ),
                UNDEFINED,
            ]
        )
    ):
        auth = _item22
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), auth), "read", False),
                        input,
                    ),
                )
            )
        )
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
                    get(
                        call(
                            get(flow, "service", False),
                            call(
                                get(flow, "identity", False), "owner", "+911111111111"
                            ),
                        ),
                        "read",
                        False,
                    ),
                    input,
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "read", False),
                    obj(input, {"revision": 2}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "matching verified recipient can read; wrong identity/phone/provider, paused accounts and outsiders cannot",
    _fn21,
)


@async_function
async def _fn23(*_extra):
    for _item24 in iterable(array(["expiry", "checksum", "withdrawn"])):
        scenario = _item24
        flow = call(fixture)
        grant = await resolve(
            call(
                get(get(flow, "admin", False), "begin", False),
                get(flow, "input", False),
            )
        )
        if truth(binary("===", scenario, "expiry")):
            call(get(flow, "clock", False), binary("+", 10000, binary("*", 16, 60000)))
        if truth(binary("===", scenario, "checksum")):

            @async_function
            async def _fn25(upload=UNDEFINED, *_extra):
                return obj(
                    {"size": get(upload, "size", False)},
                    {"sha256": call(get("b", "repeat", False), 64)},
                )
                return UNDEFINED

            assign(get(flow, "files", False), "snapshot", _fn25, "=")
        if truth(binary("===", scenario, "withdrawn")):
            snapshot = get(get(flow, "files", False), "snapshot", False)

            @async_function
            async def _fn26(*args):
                result = await resolve(call(snapshot, *iterable(args)))
                round = call(
                    get(flow, "get", False),
                    (
                        "agreementApprovalRounds/"
                        + string(get(flow, "roundId", False))
                        + ""
                    ),
                )
                assign(
                    get(get(round, "replies", False), "owner-1", False),
                    "status",
                    "change_requested",
                    "=",
                )
                call(
                    get(flow, "set", False),
                    (
                        "agreementApprovalRounds/"
                        + string(get(flow, "roundId", False))
                        + ""
                    ),
                    round,
                )
                return result
                return UNDEFINED

            assign(get(flow, "files", False), "snapshot", _fn26, "=")
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(get(flow, "admin", False), "complete", False),
                        obj({"uploadId": get(grant, "uploadId", False)}),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(get(flow, "get", False), "agreements/test"), "agreementCopy", False
            ),
            UNDEFINED,
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(
                    get(flow, "get", False),
                    (
                        "agreementCopyUploads/"
                        + string(get(grant, "uploadId", False))
                        + ""
                    ),
                ),
                "status",
                False,
            ),
            "uploading",
        )
    return UNDEFINED


call(
    test,
    "expiry, failed checksum and a changed approval during upload cannot publish",
    _fn23,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    first = await resolve(
        call(get(get(flow, "admin", False), "begin", False), get(flow, "input", False))
    )
    (
        await resolve(
            call(
                get(get(flow, "admin", False), "complete", False),
                obj({"uploadId": get(first, "uploadId", False)}),
            )
        )
    )
    final = await resolve(
        call(
            get(get(flow, "admin", False), "begin", False),
            obj(get(flow, "external", False), {"operationId": "external-final"}),
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "admin", False), "complete", False),
                obj({"uploadId": get(final, "uploadId", False)}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(get(flow, "get", False), "agreements/test"), "agreementCopy", False
            ),
            "mode",
            False,
        ),
        "externally_signed",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(get(flow, "admin", False), "complete", False),
                    obj({"uploadId": get(first, "uploadId", False)}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "completed external copy may supersede a demo but never another external original",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    grant = await resolve(
        call(
            get(get(flow, "admin", False), "begin", False), get(flow, "external", False)
        )
    )
    (
        await resolve(
            call(
                get(get(flow, "admin", False), "complete", False),
                obj({"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )

    @async_function
    async def _fn30(*_extra):
        call(
            get(flow, "set", False),
            "users/owner",
            obj({"roles": array(["owner"])}, {"paused": True}),
        )
        return "must-not-deliver"
        return UNDEFINED

    assign(get(flow, "files", False), "read", _fn30, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "service", False),
                            call(
                                get(flow, "identity", False), "owner", "+911111111111"
                            ),
                        ),
                        "read",
                        False,
                    ),
                    obj({"agreementId": "test"}, {"revision": 1}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "account access and exact copy are rechecked after downloading private bytes",
    _fn29,
)
