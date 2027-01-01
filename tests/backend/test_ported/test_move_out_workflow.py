"""Python port of test/move-out-workflow.test.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.domain.tenancy.move_out_workflow import splitMoveOutCost
from test_ported.helpers.move_out_fixture import moveOutFixture


def _fn1(*_extra):
    call(
        get(js_assert, "deepEqual", False),
        call(
            splitMoveOutCost,
            101,
            array(
                [
                    obj({"personId": "first"}, {"depositPaise": 1}),
                    obj({"personId": "second"}, {"depositPaise": 1}),
                ]
            ),
        ),
        obj({"first": 51}, {"second": 50}),
    )

    def _fn2(*_extra):
        return call(
            splitMoveOutCost,
            unary("-", 1),
            array([obj({"personId": "first"}, {"depositPaise": 1})]),
        )
        return UNDEFINED

    call(get(js_assert, "throws", False), _fn2)
    return UNDEFINED


call(
    test, "move-out cost allocation preserves paise and deterministic remainders", _fn1
)


@async_function
async def _fn3(*_extra):
    flow = call(moveOutFixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "read", False),
                    get(flow, "base", False),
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
                    obj(get(flow, "base", False), {"role": "tenant"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/broker"),
        "approvalStatus",
        "pending",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "read", False),
                    get(flow, "base", False),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/broker"),
        "approvalStatus",
        "approved",
        "=",
    )
    update(
        call(get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"),
        "createdAtMs",
        1,
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "read", False),
                    get(flow, "base", False),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "move-out requires signed current home, verified identity, active notice and approved property agent",
    _fn3,
)


@async_function
async def _fn4(*_extra):
    flow = call(moveOutFixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "book",
                    obj({"date": "2026-11-09"}, {"slot": "09:00–12:00"}),
                    "tenant",
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "book",
                obj({"date": "2026-11-10"}, {"slot": "09:00–12:00"}),
                "tenant",
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                (
                    await resolve(
                        call(
                            get(
                                call(get(flow, "service", False), "owner"),
                                "read",
                                False,
                            ),
                            obj(get(flow, "base", False), {"role": "owner"}),
                        )
                    )
                ),
                "booking",
                False,
            ),
            "status",
            False,
        ),
        "requested",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "record", False),
                    obj(
                        get(flow, "base", False),
                        {"version": 1},
                        {"operationId": call(get("a", "repeat", False), 32)},
                        {"action": "meters"},
                        {"payload": obj()},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    item = get(
        get(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(flow, "service", False), "broker"),
                                    "read",
                                    False,
                                ),
                                get(flow, "base", False),
                            )
                        )
                    ),
                    "rooms",
                    False,
                ),
                0,
                False,
            ),
            "items",
            False,
        ),
        0,
        False,
    )
    call(get(flow, "addPhoto", False), "wrong-photo", "move_in", get(item, "id", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "compare",
                    obj(
                        {"itemId": get(item, "id", False)},
                        {"checkId": "wrong-photo"},
                        {"condition": "same"},
                        {"costPaise": 0},
                        {"note": ""},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "compare",
                    obj(
                        {"itemId": get(item, "id", False)},
                        {"checkId": "wrong-photo"},
                        {"condition": "same"},
                        {"costPaise": 0},
                        {"note": ""},
                    ),
                    "owner",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "booking respects notice date; physical records reject stale versions and forged evidence",
    _fn4,
)


@async_function
async def _fn5(*_extra):
    flow = call(moveOutFixture)
    (
        await resolve(
            call(
                get(flow, "action", False),
                "keys",
                obj(
                    {
                        "counts": obj(
                            {"mainDoor": 2},
                            {"bedrooms": 0},
                            {"letterBox": 1},
                            {"parkingCard": 1},
                        )
                    },
                    {"personId": "tenant"},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "tenant"), "issueCode", False
                    ),
                    obj(
                        get(flow, "base", False),
                        {"role": "tenant"},
                        {"countsConfirmed": False},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "flatmate"),
                        "issueCode",
                        False,
                    ),
                    obj(
                        get(flow, "base", False),
                        {"role": "tenant"},
                        {"countsConfirmed": True},
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    issued = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "issueCode", False),
            obj(
                get(flow, "base", False), {"role": "tenant"}, {"countsConfirmed": True}
            ),
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "tenant"), "issueCode", False
                    ),
                    obj(
                        get(flow, "base", False),
                        {"role": "tenant"},
                        {"countsConfirmed": True},
                    ),
                ),
                obj({"code": "resource-exhausted"}),
            )
        )
    )
    input = obj(
        get(flow, "base", False),
        {
            "version": get(
                call(
                    get(get(flow, "records", False), "get", False),
                    "moveOuts/move-out-home",
                ),
                "version",
                False,
            )
        },
        {"operationId": call(get("d", "repeat", False), 32)},
        {"action": "confirm_keys"},
        {
            "payload": obj(
                {"code": "000000"}, {"challengeId": get(issued, "challengeId", False)}
            )
        },
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "record", False
                        ),
                        input,
                    )
                )
            ),
            "codeAccepted",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "broker"), "record", False
                        ),
                        input,
                    )
                )
            ),
            "codeAccepted",
            False,
        ),
        False,
    )
    attempt = 0
    while truth(binary("<", attempt, 4)):
        (
            await resolve(
                call(
                    get(flow, "action", False),
                    "confirm_keys",
                    obj(
                        {"code": "000000"},
                        {"challengeId": get(issued, "challengeId", False)},
                    ),
                )
            )
        )
        update_local(attempt, (attempt := binary("+", attempt, 1)))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "confirm_keys",
                    obj(
                        {"code": get(issued, "code", False)},
                        {"challengeId": get(issued, "challengeId", False)},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(get(flow, "advance", False), 31000)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "keys",
                    obj(
                        {
                            "counts": obj(
                                {"mainDoor": 1},
                                {"bedrooms": 0},
                                {"letterBox": 1},
                                {"parkingCard": 1},
                            )
                        },
                        {"personId": "tenant"},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "key return has tenant count consent, scoped codes, replay-safe errors and persistent lockout",
    _fn5,
)


@async_function
async def _fn6(*_extra):
    flow = call(moveOutFixture)
    (await resolve(call(get(flow, "inspect", False), 350001)))
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    published = get(
        call(get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"),
        "report",
        False,
    )
    line = get(get(published, "lines", False), 0, False)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "compare",
                    obj(
                        {"itemId": get(line, "id", False)},
                        {"checkId": get(line, "afterId", False)},
                        {"condition": "same"},
                        {"costPaise": 0},
                        {"note": ""},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "owner_approve",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"reviewedAllItems": True},
                ),
                "owner",
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "respond",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"itemId": get(line, "id", False)},
                    {"status": "agreed"},
                ),
                "flatmate",
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "respond",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"itemId": get(line, "id", False)},
                    {"status": "disputed"},
                    {"reason": "These marks were present at move-in."},
                ),
                "tenant",
            )
        )
    )
    before = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(before, "shares", False), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(before, "shares", False), 0, False), "heldPaise", False),
        175000,
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "decide",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"itemId": get(line, "id", False)},
                    {"amountPaise": 100001},
                    {"reason": "Photos show only some new marks."},
                ),
                "admin",
            )
        )
    )
    decided = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(decided, "shares", False), 0, False), "heldPaise", False),
        0,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(decided, "shares", False), 0, False), "deductionsPaise", False),
        50000,
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "complete",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"confirmedPhysicalHandover": True},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "destination",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"method": "bank_review"},
                    {"name": "TEST tenant"},
                    {"account": "12345678901"},
                    {"ifsc": "HDFC0001234"},
                    {"inMyName": True},
                ),
                "tenant",
            )
        )
    )
    tenant = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(tenant, "destination", False), "maskedAccount", False),
        "•••• 8901",
    )
    call(
        get(js_assert, "equal", False),
        get(get(tenant, "destination", False), "account", False),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "broker"), "read", False),
                        get(flow, "base", False),
                    )
                )
            ),
            "destination",
            False,
        ),
        None,
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "refund_request",
                obj(
                    {"reportVersion": get(published, "version", False)},
                    {"personId": "tenant"},
                ),
                "admin",
            )
        )
    )
    requested = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(requested, "shares", False), 0, False), "refundStatus", False),
        "awaiting_provider",
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(requested, "shares", False), 0, False), "requestedPaise", False),
        2150000,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "destination",
                    obj(
                        {"reportVersion": get(published, "version", False)},
                        {"method": "original_payment"},
                    ),
                    "tenant",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "moveOuts/move-out-home/destinations/tenant",
            ),
            "method",
            False,
        ),
        "bank_review",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "properties/move-out-flat",
            ),
            "activeAgreementId",
            False,
        ),
        "move-out-home",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "refund_request",
                    obj(
                        {"reportVersion": get(published, "version", False)},
                        {"personId": "tenant"},
                    ),
                    "admin",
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
                    get(flow, "action", False),
                    "decide",
                    obj(
                        {"reportVersion": get(published, "version", False)},
                        {"itemId": get(line, "id", False)},
                        {"amountPaise": 200000},
                        {"reason": "Trying to increase an agreed item."},
                    ),
                    "owner",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "actual room comparison, final meters, tenant key confirmation, decisions and refund queue never fabricate a transfer",
    _fn6,
)


@async_function
async def _fn7(*_extra):
    flow = call(moveOutFixture)
    original = call(
        structuredClone,
        call(get(get(flow, "records", False), "get", False), "tenancies/move-out-home"),
    )
    room = get(
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "broker"), "read", False),
                        get(flow, "base", False),
                    )
                )
            ),
            "rooms",
            False,
        ),
        0,
        False,
    )
    item = get(get(room, "items", False), 0, False)
    service = call(get(flow, "photos", False), "broker")
    upload = await resolve(
        call(
            get(service, "begin", False),
            obj(
                {"propertyId": "move-out-flat"},
                {"agreementId": "move-out-home"},
                {"role": "broker"},
                {"room": get(room, "room", False)},
                {"title": get(item, "title", False)},
                {"note": ""},
                {"itemId": get(item, "id", False)},
                {"purpose": "move_out"},
                {"source": "camera"},
                {"operationId": call(get("f", "repeat", False), 32)},
            ),
        )
    )
    (
        await resolve(
            call(
                get(service, "submit", False),
                obj({"checkId": get(upload, "checkId", False)}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        call(get(get(flow, "records", False), "get", False), "tenancies/move-out-home"),
        original,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(
                    get(get(flow, "records", False), "get", False),
                    "moveOuts/move-out-home",
                ),
                "photoSlots",
                False,
            ),
            ("move_out:" + string(get(item, "id", False)) + ""),
            False,
        ),
        get(upload, "checkId", False),
    )
    saved = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "read", False),
            get(flow, "base", False),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(get(get(saved, "rooms", False), 0, False), "items", False), 0, False
            ),
            "afterId",
            False,
        ),
        get(upload, "checkId", False),
    )
    call(get(js_assert, "equal", False), get(saved, "inspectionComplete", False), False)
    return UNDEFINED


call(
    test,
    "official move-out uploads are bound to current room; completed move-in baseline remains unchanged",
    _fn7,
)


@async_function
async def _fn8(*_extra):
    flow = call(moveOutFixture)
    original = call(
        structuredClone,
        call(get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"),
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"),
        "personIds",
        array(["tenant"]),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "read", False),
                    get(flow, "base", False),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False),
        "moveOuts/move-out-home",
        original,
    )
    call(get(flow, "advance", False), unary("-", 86400000))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "keys",
                    obj(
                        {"personId": "tenant"},
                        {
                            "counts": get(
                                call(
                                    get(get(flow, "records", False), "get", False),
                                    "tenancies/move-out-home",
                                ),
                                "keys",
                                False,
                            )
                        },
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(get(flow, "advance", False), 86400000)
    (await resolve(call(get(flow, "inspect", False))))
    assign(
        call(get(get(flow, "records", False), "get", False), "payments/pay_tenant"),
        "mode",
        "test",
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "action", False), "publish", obj()),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "payments/pay_tenant"),
        "mode",
        "live",
        "=",
    )
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    reportVersion = get(
        get(
            call(
                get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"
            ),
            "report",
            False,
        ),
        "version",
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "destination",
                    obj(
                        {"reportVersion": reportVersion},
                        {"method": "bank_review"},
                        {"name": "TEST tenant"},
                        {"account": "12345678901"},
                        {"ifsc": "HDFC0001234"},
                        {"inMyName": False},
                    ),
                    "tenant",
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "refund_request",
                    obj({"reportVersion": reportVersion}, {"personId": "tenant"}),
                    "broker",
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
                    get(flow, "action", False),
                    "destination",
                    obj(
                        {"reportVersion": binary("-", reportVersion, 1)},
                        {"method": "original_payment"},
                    ),
                    "tenant",
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "move-out rejects stale notices, other tenants, future physical handover, missing live deposits and unwitnessed money",
    _fn8,
)


@async_function
async def _fn9(*_extra):
    flow = call(moveOutFixture)
    (await resolve(call(get(flow, "inspect", False), 350000)))
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    report = get(
        call(get(get(flow, "records", False), "get", False), "moveOuts/move-out-home"),
        "report",
        False,
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "complete",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"confirmedPhysicalHandover": True},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "destination",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"method": "original_payment"},
                ),
                "tenant",
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "refund_request",
                    obj(
                        {"reportVersion": get(report, "version", False)},
                        {"personId": "tenant"},
                    ),
                    "admin",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "owner_approve",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"reviewedAllItems": True},
                ),
                "owner",
            )
        )
    )
    state = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(state, "shares", False), 0, False), "heldPaise", False),
        175000,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(state, "shares", False), 0, False), "refundableNowPaise", False),
        2025000,
    )
    payment = call(
        structuredClone,
        call(get(get(flow, "records", False), "get", False), "payments/pay_flatmate"),
    )
    call(
        get(
            get(
                call(
                    get(get(flow, "records", False), "get", False),
                    "payments/pay_flatmate",
                ),
                "lines",
                False,
            ),
            "pop",
            False,
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "refund_request",
                    obj(
                        {"reportVersion": get(report, "version", False)},
                        {"personId": "tenant"},
                    ),
                    "admin",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(get(flow, "records", False), "set", False), "payments/pay_flatmate", payment
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "refund_request",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"personId": "tenant"},
                ),
                "admin",
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(flow, "service", False), "tenant"),
                                    "read",
                                    False,
                                ),
                                obj(get(flow, "base", False), {"role": "tenant"}),
                            )
                        )
                    ),
                    "shares",
                    False,
                ),
                0,
                False,
            ),
            "refundStatus",
            False,
        ),
        "awaiting_provider",
    )
    return UNDEFINED


call(
    test,
    "owner review, unagreed deductions and all rent are independent refund gates",
    _fn9,
)


@async_function
async def _fn10(*_extra):
    flow = call(moveOutFixture)
    (await resolve(call(get(flow, "inspect", False), 350000)))
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    state = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "read", False),
            get(flow, "base", False),
        )
    )
    report = get(state, "report", False)
    (
        await resolve(
            call(
                get(flow, "action", False),
                "owner_approve",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"reviewedAllItems": True},
                ),
                "owner",
            )
        )
    )
    item = get(get(get(get(state, "rooms", False), 0, False), "items", False), 1, False)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "propose",
                    obj(
                        {"reportVersion": get(report, "version", False)},
                        {"itemId": get(item, "id", False)},
                        {"amountPaise": 80000},
                        {"reason": "TEST lock replacement was missed."},
                    ),
                    "tenant",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "propose",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"itemId": get(item, "id", False)},
                    {"amountPaise": 80000},
                    {"reason": "TEST lock replacement was missed."},
                ),
                "owner",
            )
        )
    )
    proposal = get(
        call(
            get(Object, "values", False),
            get(
                call(
                    get(get(flow, "records", False), "get", False),
                    "moveOuts/move-out-home",
                ),
                "proposals",
                False,
            ),
        ),
        0,
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "review_proposal",
                    obj(
                        {"reportVersion": get(report, "version", False)},
                        {"proposalId": get(proposal, "id", False)},
                        {"amountPaise": 90000},
                        {"decision": "accept"},
                        {"reason": "TEST proposed too much money."},
                    ),
                    "admin",
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "review_proposal",
                obj(
                    {"reportVersion": get(report, "version", False)},
                    {"proposalId": get(proposal, "id", False)},
                    {"amountPaise": 70000},
                    {"decision": "accept"},
                    {"reason": "TEST before and after justify partial cost."},
                ),
                "admin",
            )
        )
    )
    revised = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "read", False),
            get(flow, "base", False),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(revised, "report", False), "lines", False), "length", False),
        2,
    )
    call(
        get(js_assert, "notEqual", False),
        get(get(revised, "report", False), "version", False),
        get(report, "version", False),
    )
    call(get(js_assert, "equal", False), get(revised, "ownersApproved", False), False)
    call(get(js_assert, "deepEqual", False), get(revised, "responses", False), obj())
    call(
        get(js_assert, "equal", False),
        get(
            get(
                call(
                    get(get(flow, "records", False), "get", False),
                    (
                        "moveOuts/move-out-home/reports/"
                        + string(get(report, "version", False))
                        + ""
                    ),
                ),
                "lines",
                False,
            ),
            "length",
            False,
        ),
        1,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "owner_approve",
                    obj(
                        {"reportVersion": get(report, "version", False)},
                        {"reviewedAllItems": True},
                    ),
                    "owner",
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "owner missed-item proposals require team evidence review, re-consent and immutable report history",
    _fn10,
)


@async_function
async def _fn11(*_extra):
    delayed = call(moveOutFixture)
    call(get(delayed, "advance", False), binary("*", 40, 86400000))

    def _fn12(row=UNDEFINED, *_extra):
        return binary("===", get(row, "status", False), "unpaid")
        return UNDEFINED

    call(
        get(js_assert, "ok", False),
        call(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(delayed, "service", False), "broker"),
                                    "read",
                                    False,
                                ),
                                get(delayed, "base", False),
                            )
                        )
                    ),
                    "rent",
                    False,
                ),
                "every",
                False,
            ),
            _fn12,
        ),
    )
    flow = call(moveOutFixture)
    (await resolve(call(get(flow, "inspect", False))))
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    (
        await resolve(
            call(
                get(flow, "action", False),
                "complete",
                obj(
                    {
                        "reportVersion": get(
                            get(
                                call(
                                    get(get(flow, "records", False), "get", False),
                                    "moveOuts/move-out-home",
                                ),
                                "report",
                                False,
                            ),
                            "version",
                            False,
                        )
                    },
                    {"confirmedPhysicalHandover": True},
                ),
            )
        )
    )
    call(get(flow, "advance", False), binary("*", 40, 86400000))
    moveOut = await resolve(
        call(
            get(call(get(flow, "service", False), "broker"), "read", False),
            get(flow, "base", False),
        )
    )

    def _fn13(row=UNDEFINED, *_extra):
        return binary("===", get(row, "status", False), "paid")
        return UNDEFINED

    call(
        get(js_assert, "ok", False),
        call(get(get(moveOut, "rent", False), "every", False), _fn13),
    )

    def _fn14(person=UNDEFINED, *_extra):
        return binary("!==", get(person, "role", False), "owner")
        return UNDEFINED

    assign(
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "agreements/move-out-home",
            ),
            "agreementCopy",
            False,
        ),
        "people",
        call(
            get(
                get(
                    get(
                        call(
                            get(get(flow, "records", False), "get", False),
                            "agreements/move-out-home",
                        ),
                        "agreementCopy",
                        False,
                    ),
                    "people",
                    False,
                ),
                "filter",
                False,
            ),
            _fn14,
        ),
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "read", False),
                    get(flow, "base", False),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "rent continues until actual physical handover, then delayed settlement never invents later rent",
    _fn11,
)


@async_function
async def _fn15(*_extra):
    flow = call(moveOutFixture)
    (await resolve(call(get(flow, "inspect", False))))
    (await resolve(call(get(flow, "action", False), "publish", obj())))
    current = await resolve(
        call(
            get(call(get(flow, "service", False), "owner"), "read", False),
            obj(get(flow, "base", False), {"role": "owner"}),
        )
    )
    reportVersion = get(get(current, "report", False), "version", False)
    (
        await resolve(
            call(
                get(flow, "action", False),
                "complete",
                obj(
                    {"reportVersion": reportVersion},
                    {"confirmedPhysicalHandover": True},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "owner_approve",
                obj({"reportVersion": reportVersion}, {"reviewedAllItems": True}),
                "owner",
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "destination",
                obj({"reportVersion": reportVersion}, {"method": "original_payment"}),
                "tenant",
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "propose",
                obj(
                    {"reportVersion": reportVersion},
                    {
                        "itemId": get(
                            get(
                                get(
                                    get(get(current, "rooms", False), 0, False),
                                    "items",
                                    False,
                                ),
                                0,
                                False,
                            ),
                            "id",
                            False,
                        )
                    },
                    {"amountPaise": 80000},
                    {"reason": "Actual lock replacement was missed."},
                ),
                "owner",
            )
        )
    )
    pending = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "read", False),
            obj(get(flow, "base", False), {"role": "tenant"}),
        )
    )
    call(
        get(js_assert, "equal", False), get(pending, "pendingOwnerReview", False), True
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(pending, "shares", False), 0, False), "refundableNowPaise", False),
        0,
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(pending, "shares", False), 0, False), "deductionsPaise", False),
        0,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "refund_request",
                    obj({"reportVersion": reportVersion}, {"personId": "tenant"}),
                    "admin",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "review_proposal",
                obj(
                    {"reportVersion": reportVersion},
                    {
                        "proposalId": get(
                            get(get(pending, "proposals", False), 0, False), "id", False
                        )
                    },
                    {"decision": "reject"},
                    {"reason": "The original comparison shows no damage."},
                ),
                "admin",
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "refund_request",
                obj({"reportVersion": reportVersion}, {"personId": "tenant"}),
                "admin",
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(flow, "service", False), "tenant"),
                                    "read",
                                    False,
                                ),
                                obj(get(flow, "base", False), {"role": "tenant"}),
                            )
                        )
                    ),
                    "shares",
                    False,
                ),
                0,
                False,
            ),
            "refundStatus",
            False,
        ),
        "awaiting_provider",
    )
    return UNDEFINED


call(
    test,
    "an unresolved owner proposal blocks premature refunds without becoming an accepted deduction",
    _fn15,
)
