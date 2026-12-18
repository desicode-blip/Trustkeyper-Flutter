"""Python port of test/repair-workflow.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    records = construct(
        Map,
        call(
            get(Object, "entries", False),
            obj(
                {"users/admin": obj({"roles": array(["admin"])})},
                {"users/owner": obj({"roles": array(["owner"])})},
                {"users/coowner": obj({"roles": array(["owner"])})},
                {"users/tenant": obj({"roles": array(["tenant"])})},
                {
                    "users/broker": obj(
                        {"roles": array(["broker"])}, {"approvalStatus": "approved"}
                    )
                },
                {"users/outsider": obj({"roles": array(["owner"])})},
                {
                    "agreements/home": obj(
                        {"revision": 2},
                        {"brokerUid": "broker"},
                        {
                            "participantUids": array(
                                ["broker", "owner", "coowner", "tenant"]
                            )
                        },
                        {
                            "agreementCopy": obj(
                                {"mode": "externally_signed"},
                                {"revision": 2},
                                {
                                    "people": array(
                                        [
                                            obj({"uid": "owner"}, {"role": "owner"}),
                                            obj({"uid": "coowner"}, {"role": "owner"}),
                                            obj({"uid": "tenant"}, {"role": "tenant"}),
                                        ]
                                    )
                                },
                            )
                        },
                    )
                },
                {
                    ("issues/" + string(issueId) + ""): obj(
                        {"status": "open"},
                        {"agreementId": "home"},
                        {
                            "participantUids": array(
                                ["broker", "owner", "coowner", "tenant"]
                            )
                        },
                        {"photos": array([obj({"path": "TEST-before"})])},
                    )
                },
            ),
        ),
    )

    def _fn1(*_extra):
        return "SERVER_TIME"
        return UNDEFINED

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        writes = array([])
        wrote = False

        @async_function
        async def _fn3(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                wrote,
                False,
                "All transaction reads precede writes",
            )
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn4(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn5(*_extra):
                return call(
                    get(records, "set", False), path, call(structuredClone, value)
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn5)
            return UNDEFINED

        def _fn6(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn7(*_extra):
                return call(
                    get(records, "set", False),
                    path,
                    obj(
                        call(get(records, "get", False), path),
                        call(structuredClone, value),
                    ),
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn7)
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn3}, {"set": _fn4}, {"update": _fn6}))
        )

        def _fn8(write=UNDEFINED, *_extra):
            return call(write)
            return UNDEFINED

        call(get(writes, "forEach", False), _fn8)
        return result
        return UNDEFINED

    store = obj({"timestamp": _fn1}, {"transaction": _fn2})
    snapshots = 0

    @async_function
    async def _fn9(*_extra):
        nonlocal snapshots
        update_local(snapshots, (snapshots := binary("+", snapshots, 1)))
        return obj(
            {"bill": obj({"path": "private-bill"})},
            {"after": obj({"path": "private-after"})},
        )
        return UNDEFINED

    @async_function
    async def _fn10(*_extra):
        pass
        return UNDEFINED

    @async_function
    async def _fn11(file=UNDEFINED, *_extra):
        return obj({"path": get(file, "path", False)}, {"base64": "TEST"})
        return UNDEFINED

    files = obj({"snapshot": _fn9}, {"cleanup": _fn10}, {"read": _fn11})

    def _fn12(uid=UNDEFINED, *_extra):
        def _fn13(*_extra):
            return time
            return UNDEFINED

        return call(
            createRepairWorkflowService,
            obj(
                {"auth": (obj({"uid": uid}) if truth(uid) else obj())},
                {"store": store},
                {"files": files},
                {"now": _fn13},
            ),
        )
        return UNDEFINED

    service = _fn12

    def _fn14(*_extra):
        return snapshots
        return UNDEFINED

    def _fn15(*_extra):
        return call(get(records, "get", False), ("issues/" + string(issueId) + ""))
        return UNDEFINED

    def _fn16(extra=UNDEFINED, *_extra):
        return obj(
            {"issueId": issueId},
            {"operationId": operationId},
            {
                "version": (
                    0
                    if nullish(
                        _v17 := get(
                            call(
                                get(records, "get", False),
                                ("issues/" + string(issueId) + ""),
                            ),
                            "workflowVersion",
                            False,
                        )
                    )
                    else _v17
                )
            },
            extra,
        )
        return UNDEFINED

    return obj(
        {"records": records},
        {"service": service},
        {"files": files},
        {"snapshots": _fn14},
        {"issue": _fn15},
        {"input": _fn16},
    )
    return UNDEFINED


@async_function
async def approved(flow=UNDEFINED, amountPaise=UNDEFINED, *_extra):
    if amountPaise is UNDEFINED:
        amountPaise = 280000
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "quote", False),
                call(
                    get(flow, "input", False), obj(quote, {"amountPaise": amountPaise})
                ),
            )
        )
    )
    if truth(binary(">", amountPaise, 200000)):
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "owner"), "approve", False),
                    call(get(flow, "input", False), obj({"quoteVersion": 1})),
                )
            )
        )
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "coowner"), "approve", False),
                    call(get(flow, "input", False), obj({"quoteVersion": 1})),
                )
            )
        )
    return UNDEFINED


@async_function
async def scheduled(flow=UNDEFINED, *_extra):
    (await resolve(call(approved, flow)))
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "schedule", False),
                call(
                    get(flow, "input", False),
                    obj(
                        {"operationId": call(get("b", "repeat", False), 32)},
                        {"startsAtMs": time},
                        {"endsAtMs": binary("+", time, 3600000)},
                    ),
                ),
            )
        )
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.repairs.repair_workflow import createRepairWorkflowService

time = call(get(Date, "parse", False), "2026-10-10T10:00:00+05:30")
operationId = call(get("a", "repeat", False), 32)
issueId = "test-repair"


@async_function
async def _fn18(*_extra):
    flow = call(fixture)
    photoPath = "properties/photo-property/photoChecks/check-1"
    call(
        get(get(flow, "records", False), "set", False),
        photoPath,
        obj({"status": "needs_repair"}),
    )
    call(
        get(get(flow, "records", False), "set", False),
        "properties/photo-property",
        obj({"agreementId": "home"}),
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "propertyId",
        "photo-property",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "tenant"), "fromPhoto", False
                    ),
                    obj({"photoPath": photoPath}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    created = await resolve(
        call(
            get(call(get(flow, "service", False), "admin"), "fromPhoto", False),
            obj({"photoPath": photoPath}),
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "admin"), "fromPhoto", False),
                    obj({"photoPath": photoPath}),
                )
            )
        ),
        created,
    )
    record = call(
        get(get(flow, "records", False), "get", False),
        ("issues/" + string(get(created, "issueId", False)) + ""),
    )
    call(get(js_assert, "equal", False), get(record, "agreementId", False), "home")
    call(
        get(js_assert, "deepEqual", False),
        get(record, "participantUids", False),
        array(["broker", "owner", "coowner", "tenant"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), photoPath),
            "issueId",
            False,
        ),
        get(created, "issueId", False),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "fromPhoto", False),
                    obj({"photoPath": "../private"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False),
        "properties/orphan/photoChecks/check-1",
        obj({"status": "pending"}),
    )
    call(get(get(flow, "records", False), "set", False), "properties/orphan", obj())
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "fromPhoto", False),
                    obj({"photoPath": "properties/orphan/photoChecks/check-1"}),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "inspection repair creation binds its agreement on the server and repeats without orphan or duplicate repairs",
    _fn18,
)
quote = obj(
    {"amountPaise": 280000},
    {"vendorName": "TEST Plumbing"},
    {"vendorPhone": "+919000090000"},
    {"description": "Replace the faulty geyser element."},
)
completion = obj(
    {"operationId": call(get("c", "repeat", False), 32)},
    {"amountPaise": 280000},
    {"invoiceNumber": "TEST-2091"},
    {"payoutDateISO": "2026-11-07"},
    {"includeBefore": False},
    {"visitDone": True},
)


@async_function
async def _fn19(*_extra):
    flow = call(fixture)
    (await resolve(call(scheduled, flow)))
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "assigned",
    )
    upload = await resolve(
        call(
            get(call(get(flow, "service", False), "admin"), "beginCompletion", False),
            call(get(flow, "input", False), completion),
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "complete", False),
                obj({"uploadId": get(upload, "uploadId", False)}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "resolved",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(call(get(flow, "issue", False)), "completion", False),
            "amountPaise",
            False,
        ),
        280000,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                ("repairCharges/" + string(issueId) + ""),
            ),
            "status",
            False,
        ),
        "pending_reconciliation",
    )

    def _fn20(path=UNDEFINED, *_extra):
        return call(get(path, "startsWith", False), "payouts/")
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        call(
            get(
                array([Spread(call(get(get(flow, "records", False), "keys", False)))]),
                "some",
                False,
            ),
            _fn20,
        ),
        False,
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "tenant"), "confirm", False),
                call(get(flow, "input", False), obj({"outcome": "working"})),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "closed",
    )

    def _fn21(path=UNDEFINED, *_extra):
        return call(
            get(path, "startsWith", False), ("issues/" + string(issueId) + "/events/")
        )
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(
                    array(
                        [Spread(call(get(get(flow, "records", False), "keys", False)))]
                    ),
                    "filter",
                    False,
                ),
                _fn21,
            ),
            "length",
            False,
        ),
        6,
    )
    return UNDEFINED


call(
    test,
    "quote, every-owner approval, scheduled visit, immutable bill and tenant confirmation form an audited workflow",
    _fn19,
)


@async_function
async def _fn22(*_extra):
    for _item23 in iterable(array([100, 199999, 200000])):
        amount = _item23
        flow = call(fixture)
        (await resolve(call(approved, flow, amount)))
        call(
            get(js_assert, "equal", False),
            get(call(get(flow, "issue", False)), "status", False),
            "approved",
        )
    flow = call(fixture)
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "quote", False),
                call(get(flow, "input", False), quote),
            )
        )
    )
    for _item24 in iterable(array(["tenant", "broker", "outsider"])):
        uid = _item24
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "approve", False),
                        call(get(flow, "input", False), obj({"quoteVersion": 1})),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "owner"), "approve", False),
                call(get(flow, "input", False), obj({"quoteVersion": 1})),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "waiting_owner",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "schedule", False),
                    call(
                        get(flow, "input", False),
                        obj(
                            {"operationId": call(get("d", "repeat", False), 32)},
                            {"startsAtMs": binary("+", time, 60000)},
                            {"endsAtMs": binary("+", time, 3600000)},
                        ),
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "exactly ₹2000 is auto-approved; above ₹2000 requires all co-owners and rejects tenant/broker approval",
    _fn22,
)


@async_function
async def _fn25(*_extra):
    flow = call(fixture)
    (await resolve(call(approved, flow)))
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "quote", False),
                call(
                    get(flow, "input", False),
                    obj(
                        quote,
                        {"operationId": call(get("b", "repeat", False), 32)},
                        {"amountPaise": 300000},
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(call(get(flow, "issue", False)), "quote", False), "version", False),
        2,
    )
    call(
        get(js_assert, "deepEqual", False),
        get(call(get(flow, "issue", False)), "ownerApprovals", False),
        obj(),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "approve", False),
                    call(
                        get(flow, "input", False),
                        obj(
                            {"operationId": call(get("b", "repeat", False), 32)},
                            {"quoteVersion": 1},
                        ),
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "revision",
        3,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "approve", False),
                    call(
                        get(flow, "input", False),
                        obj(
                            {"operationId": call(get("c", "repeat", False), 32)},
                            {"quoteVersion": 2},
                        ),
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "a replacement quote resets owner approvals; stale approvals, owners and revisions cannot authorise work",
    _fn25,
)


@async_function
async def _fn26(*_extra):
    flow = call(fixture)
    input = call(get(flow, "input", False), quote)
    first = await resolve(
        call(get(call(get(flow, "service", False), "admin"), "quote", False), input)
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "admin"), "quote", False),
                    input,
                )
            )
        ),
        first,
    )
    call(
        get(js_assert, "equal", False),
        get(get(call(get(flow, "issue", False)), "quote", False), "version", False),
        1,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "quote", False),
                    obj(input, {"amountPaise": 200000}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "quote", False),
                    obj(input, {"operationId": call(get("b", "repeat", False), 32)}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "mutation retries are idempotent and revision conflicts never overwrite another device",
    _fn26,
)


@async_function
async def _fn27(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False)), "read", False),
                    obj({"issueId": issueId}),
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "outsider"), "read", False),
                    obj({"issueId": issueId}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    for _item28 in iterable(array(["owner", "tenant", "broker"])):
        uid = _item28
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), uid), "quote", False),
                        call(get(flow, "input", False), quote),
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/admin"),
        "paused",
        True,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "quote", False),
                    call(get(flow, "input", False), quote),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/home"),
        "participantUids",
        array(["owner"]),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "tenant"), "read", False),
                    obj({"issueId": issueId}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "anonymous, paused, removed members and non-admins cannot mutate or read another repair",
    _fn27,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    for _item30 in iterable(
        array(
            [
                obj({"amountPaise": 0}),
                obj({"amountPaise": 1.5}),
                obj({"amountPaise": 100000001}),
                obj({"vendorPhone": "not-a-phone"}),
                obj({"vendorName": ""}),
                obj({"description": "short"}),
            ]
        )
    ):
        change = _item30
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), "admin"), "quote", False),
                        call(get(flow, "input", False), obj(quote, change)),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    (await resolve(call(scheduled, flow)))
    for _item31 in iterable(
        array(
            [
                obj({"amountPaise": 280001}),
                obj({"payoutDateISO": "2026-11-06"}),
                obj({"payoutDateISO": "2026-02-30"}),
            ]
        )
    ):
        change = _item31
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "admin"),
                            "beginCompletion",
                            False,
                        ),
                        call(get(flow, "input", False), obj(completion, change)),
                    ),
                )
            )
        )
    assign(call(get(flow, "issue", False)), "photos", array([]), "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "admin"),
                        "beginCompletion",
                        False,
                    ),
                    call(get(flow, "input", False), completion),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(get(flow, "records", False), "has", False),
            ("repairCharges/" + string(issueId) + ""),
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "invalid money, vendor, dates, proof and over-budget bills fail before creating charges",
    _fn29,
)


@async_function
async def _fn32(*_extra):
    for _item33 in iterable(array(["expired", "failed", "changed"])):
        scenario = _item33
        flow = call(fixture)
        (await resolve(call(scheduled, flow)))
        upload = await resolve(
            call(
                get(
                    call(get(flow, "service", False), "admin"), "beginCompletion", False
                ),
                call(get(flow, "input", False), completion),
            )
        )
        if truth(binary("===", scenario, "expired")):
            assign(
                call(
                    get(get(flow, "records", False), "get", False),
                    (
                        "repairCompletionUploads/"
                        + string(get(upload, "uploadId", False))
                        + ""
                    ),
                ),
                "expiresAtMs",
                binary("-", time, 1),
                "=",
            )
        if truth(binary("===", scenario, "failed")):

            @async_function
            async def _fn34(*_extra):
                raise as_exception(construct(Error, "upload interrupted"))
                return UNDEFINED

            assign(get(flow, "files", False), "snapshot", _fn34, "=")
        if truth(binary("===", scenario, "changed")):

            @async_function
            async def _fn35(*_extra):
                update(call(get(flow, "issue", False)), "workflowVersion", 1, False)
                return obj()
                return UNDEFINED

            assign(get(flow, "files", False), "snapshot", _fn35, "=")
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), "admin"),
                            "complete",
                            False,
                        ),
                        obj({"uploadId": get(upload, "uploadId", False)}),
                    ),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(call(get(flow, "issue", False)), "status", False),
            "assigned",
        )
        call(
            get(js_assert, "equal", False),
            call(
                get(get(flow, "records", False), "has", False),
                ("repairCharges/" + string(issueId) + ""),
            ),
            False,
        )
    return UNDEFINED


call(
    test,
    "expired upload, failed proof and changed approval during upload never close a repair",
    _fn32,
)


@async_function
async def _fn36(*_extra):
    flow = call(fixture)
    (await resolve(call(scheduled, flow)))
    input = call(get(flow, "input", False), completion)
    upload = await resolve(
        call(
            get(call(get(flow, "service", False), "admin"), "beginCompletion", False),
            input,
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(
                        call(get(flow, "service", False), "admin"),
                        "beginCompletion",
                        False,
                    ),
                    input,
                )
            )
        ),
        upload,
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "complete", False),
                obj({"uploadId": get(upload, "uploadId", False)}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "complete", False),
                obj({"uploadId": get(upload, "uploadId", False)}),
            )
        )
    )
    call(get(js_assert, "equal", False), call(get(flow, "snapshots", False)), 1)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "admin"), "quote", False),
                    call(
                        get(flow, "input", False),
                        obj(
                            quote, {"operationId": call(get("f", "repeat", False), 32)}
                        ),
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "completion retries do not duplicate charges or replace the original evidence",
    _fn36,
)


@async_function
async def _fn37(*_extra):
    flow = call(fixture)
    (await resolve(call(scheduled, flow)))
    upload = await resolve(
        call(
            get(call(get(flow, "service", False), "admin"), "beginCompletion", False),
            call(get(flow, "input", False), completion),
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "complete", False),
                obj({"uploadId": get(upload, "uploadId", False)}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "confirm", False),
                    call(
                        get(flow, "input", False),
                        obj(
                            {"operationId": call(get("e", "repeat", False), 32)},
                            {"outcome": "working"},
                        ),
                    ),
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
                    get(call(get(flow, "service", False), "tenant"), "confirm", False),
                    call(
                        get(flow, "input", False),
                        obj({"outcome": "not_working"}, {"note": "short"}),
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "tenant"), "confirm", False),
                call(
                    get(flow, "input", False),
                    obj(
                        {"outcome": "not_working"},
                        {"note": "The geyser still does not heat water."},
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "needs_attention",
    )
    call(
        get(get(flow, "records", False), "set", False),
        "users/cotenant",
        obj({"roles": array(["tenant"])}),
    )
    call(
        get(
            get(
                call(get(get(flow, "records", False), "get", False), "agreements/home"),
                "participantUids",
                False,
            ),
            "push",
            False,
        ),
        "cotenant",
    )
    call(
        get(
            get(
                get(
                    call(
                        get(get(flow, "records", False), "get", False),
                        "agreements/home",
                    ),
                    "agreementCopy",
                    False,
                ),
                "people",
                False,
            ),
            "push",
            False,
        ),
        obj({"uid": "cotenant"}, {"role": "tenant"}),
    )
    call(
        get(
            get(call(get(flow, "issue", False)), "participantUids", False),
            "push",
            False,
        ),
        "cotenant",
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "cotenant"), "confirm", False),
                call(
                    get(flow, "input", False),
                    obj(
                        {"operationId": call(get("e", "repeat", False), 32)},
                        {"outcome": "working"},
                    ),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "issue", False)), "status", False),
        "needs_attention",
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(call(get(flow, "issue", False)), "tenantConfirmations", False),
                "tenant",
                False,
            ),
            "outcome",
            False,
        ),
        "not_working",
    )
    return UNDEFINED


call(
    test,
    "tenant rejects a repair with a note; another tenant cannot silently erase that concern",
    _fn37,
)


@async_function
async def _fn38(*_extra):
    flow = call(fixture)
    assign(
        call(get(flow, "issue", False)),
        "completion",
        obj(
            {
                "evidence": obj(
                    {"bill": obj({"path": "private-bill"}, {"generation": "1"})}
                )
            }
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "outsider"), "readFile", False
                    ),
                    obj({"issueId": issueId}, {"slot": "bill"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )

    @async_function
    async def _fn39(*_extra):
        assign(
            call(get(get(flow, "records", False), "get", False), "users/tenant"),
            "paused",
            True,
            "=",
        )
        return obj({"base64": "TEST"})
        return UNDEFINED

    assign(get(flow, "files", False), "read", _fn39, "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "tenant"), "readFile", False),
                    obj({"issueId": issueId}, {"slot": "bill"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "private evidence is read only with current membership, and revocation is rechecked after download",
    _fn38,
)
