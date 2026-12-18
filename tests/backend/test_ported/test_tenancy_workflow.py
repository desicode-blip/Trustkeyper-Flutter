"""Python port of test/tenancy-workflow.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


@async_function
async def activeRentFixture(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
    code = await resolve(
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
                get(flow, "action", False),
                "confirm",
                obj(
                    {"challengeId": get(code, "challengeId", False)},
                    {"code": get(code, "code", False)},
                ),
            )
        )
    )
    call(get(flow, "advance", False), binary("*", 30, 86400000))
    return flow
    return UNDEFINED


from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.shared.crypto import createHash
from backend.domain.tenancy.tenancy_workflow import createTenancyService
from backend.domain.tenancy.move_in_plan import moveInPlan
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest


def _fn1(value=UNDEFINED, *_extra):
    return call(
        get(
            call(
                get(call(createHash, "sha256"), "update", False),
                call(get(JSON, "stringify", False), value),
            ),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


hash = _fn1
initialTime = call(get(Date, "parse", False), "2026-10-10T12:00:00+05:30")


def tenancyFixture(*_extra):
    def addPayments(mode=UNDEFINED, *_extra):
        if mode is UNDEFINED:
            mode = "live"
        for _item2 in iterable(get(agreement, "tenants", False)):
            person = _item2
            accountId = call(
                hash, array([mode, "tenancy-home", 1, get(person, "id", False)])
            )
            call(
                get(records, "set", False),
                ("rentPaymentAccounts/" + string(accountId) + ""),
                obj(
                    {"depositPaid": True},
                    {"paidMonths": array(["2026-10"])},
                    {
                        "firstPaymentId": (
                            "pay_" + string(get(person, "id", False)) + ""
                        )
                    },
                    {"firstPaymentMonth": "2026-10"},
                ),
            )
            call(
                get(records, "set", False),
                ("payments/pay_" + string(get(person, "id", False)) + ""),
                obj(
                    {"mode": mode},
                    {"currency": "INR"},
                    {"status": "paid"},
                    {"providerVerified": True},
                    {"captured": True},
                    {"agreementId": "tenancy-home"},
                    {"revision": 1},
                    {"payerUid": get(person, "id", False)},
                    {"amountPaise": 3300000},
                    {"depositPaise": 2200000},
                    {
                        "lines": array(
                            [obj({"month": "2026-10"}, {"totalPaise": 1100000})]
                        )
                    },
                ),
            )
        return UNDEFINED

    def addPhotos(*_extra):
        slots = get(
            call(get(records, "get", False), "tenancies/tenancy-home"),
            "photoSlots",
            False,
        )
        for _item3 in iterable(call(moveInPlan, agreement)):
            room = _item3
            for _item4 in iterable(get(room, "items", False)):
                item = _item4
                assign(
                    slots,
                    ("move_in:" + string(get(item, "id", False)) + ""),
                    get(item, "id", False),
                    "=",
                )
                call(
                    get(records, "set", False),
                    (
                        "properties/tenancy-flat/photoChecks/"
                        + string(get(item, "id", False))
                        + ""
                    ),
                    obj(
                        {"agreementId": "tenancy-home"},
                        {"revision": 1},
                        {"actorRole": "broker"},
                        {"createdBy": "broker"},
                        {"purpose": "move_in"},
                        {"itemId": get(item, "id", False)},
                        {"status": "submitted"},
                        {"file": obj({"generation": "1"})},
                    ),
                )
        for _item5 in iterable(array(["electricity", "water", "gas"])):
            kind = _item5
            assign(
                slots,
                ("move_in_meter:" + string(kind) + ""),
                ("meter-" + string(kind) + ""),
                "=",
            )
            call(
                get(records, "set", False),
                ("properties/tenancy-flat/photoChecks/meter-" + string(kind) + ""),
                obj(
                    {"agreementId": "tenancy-home"},
                    {"revision": 1},
                    {"actorRole": "broker"},
                    {"createdBy": "broker"},
                    {"purpose": "move_in_meter"},
                    {"itemId": kind},
                    {"status": "submitted"},
                    {"file": obj({"generation": "1"})},
                ),
            )
        return UNDEFINED

    @async_function
    async def ready(*_extra):
        call(addPayments)
        call(addPhotos)
        (await resolve(call(action, "meters", meters)))
        return UNDEFINED

    def _fn6(id=UNDEFINED, phone=UNDEFINED, role=UNDEFINED, *_extra):
        return obj(
            {"id": id},
            {"name": ("Test " + string(id) + "")},
            {"phone": phone},
            {"email": ""},
            {
                "rentSharePaise": (
                    1100000 if truth(binary("===", role, "tenant")) else 2200000
                )
            },
            {
                "depositSharePaise": (
                    2200000 if truth(binary("===", role, "tenant")) else 4400000
                )
            },
        )
        return UNDEFINED

    person = _fn6
    agreement = obj(
        {"schemaVersion": 2},
        {"revision": 1},
        {"propertyAddress": "Emulator Test Flat 402"},
        {"propertyId": "tenancy-flat"},
        {"propertyDetails": obj({"rooms": "2 BHK"})},
        {"owners": array([call(person, "owner", "+911111111111", "owner")])},
        {
            "tenants": array(
                [
                    call(person, "tenant", "+912222222222", "tenant"),
                    call(person, "flatmate", "+913333333333", "tenant"),
                ]
            )
        },
        {"monthlyRentPaise": 2200000},
        {"monthlyMaintenancePaise": 0},
        {"securityDepositPaise": 4400000},
        {"startDateISO": "2026-10-01T00:00:00.000Z"},
        {"endDateISO": "2027-08-31T00:00:00.000Z"},
        {"rentDueDay": 5},
        {"lockInMonths": 6},
        {"noticeMonths": 1},
        {"ownerBrokeragePaise": 0},
        {"tenantBrokeragePaise": 0},
        {"brokerUid": "broker"},
        {"participantUids": array(["broker", "owner", "tenant", "flatmate"])},
        {"status": "signed_copy_received"},
    )

    def _fn7(person=UNDEFINED, *_extra):
        return obj(person, {"role": "owner"}, {"uid": get(person, "id", False)})
        return UNDEFINED

    def _fn8(person=UNDEFINED, *_extra):
        return obj(person, {"role": "tenant"}, {"uid": get(person, "id", False)})
        return UNDEFINED

    assign(
        agreement,
        "agreementCopy",
        obj(
            {"mode": "externally_signed"},
            {"revision": 1},
            {"digest": call(approvalDigest, call(reviewSnapshot, agreement))},
            {
                "people": array(
                    [
                        Spread(
                            call(
                                get(get(agreement, "owners", False), "map", False), _fn7
                            )
                        ),
                        Spread(
                            call(
                                get(get(agreement, "tenants", False), "map", False),
                                _fn8,
                            )
                        ),
                    ]
                )
            },
        ),
        "=",
    )
    records = construct(
        Map,
        call(
            get(Object, "entries", False),
            obj(
                {"agreements/tenancy-home": agreement},
                {
                    "properties/tenancy-flat": obj(
                        {"brokerUid": "broker"},
                        {"address": get(agreement, "propertyAddress", False)},
                    )
                },
                {
                    "users/broker": obj(
                        {"roles": array(["broker"])}, {"approvalStatus": "approved"}
                    )
                },
                {"users/owner": obj({"roles": array(["owner"])})},
                {"users/tenant": obj({"roles": array(["tenant"])})},
                {"users/flatmate": obj({"roles": array(["tenant"])})},
                {"users/outsider": obj({"roles": array(["tenant"])})},
                {"users/admin": obj({"roles": array(["admin"])})},
            ),
        ),
    )
    call(
        get(records, "set", False),
        "tenancies/tenancy-home",
        obj(
            {"version": 0},
            {"phase": "preparing"},
            {"revision": 1},
            {"digest": get(get(agreement, "agreementCopy", False), "digest", False)},
            {"absentItems": obj()},
            {
                "roomConfiguration": obj(
                    {"bedrooms": 2}, {"washrooms": 2}, {"balcony": True}
                )
            },
            {"photoSlots": obj()},
        ),
    )
    time = initialTime

    @async_function
    async def _fn9(handler=UNDEFINED, *_extra):
        wrote = False
        writes = array([])

        @async_function
        async def _fn10(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                wrote,
                False,
                "Firestore reads must precede writes",
            )
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        @async_function
        async def _fn11(path=UNDEFINED, *_extra):
            call(get(js_assert, "equal", False), wrote, False)

            def _fn12(_arg13=UNDEFINED, *_extra):
                _v14 = _arg13
                key = get(_v14, 0)
                return call(get(key, "startsWith", False), ("" + string(path) + "/"))
                return UNDEFINED

            def _fn15(_arg16=UNDEFINED, *_extra):
                _v17 = _arg16
                key = get(_v17, 0)
                value = get(_v17, 1)
                return obj(
                    call(structuredClone, value),
                    {
                        "id": call(
                            get(call(get(key, "split", False), "/"), "at", False),
                            unary("-", 1),
                        )
                    },
                )
                return UNDEFINED

            return call(
                get(
                    call(get(array([Spread(records)]), "filter", False), _fn12),
                    "map",
                    False,
                ),
                _fn15,
            )
            return UNDEFINED

        def _fn18(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn19(*_extra):
                return call(
                    get(records, "set", False), path, call(structuredClone, value)
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn19)
            return UNDEFINED

        def _fn20(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn21(*_extra):
                return call(
                    get(records, "set", False),
                    path,
                    obj(
                        call(get(records, "get", False), path),
                        call(structuredClone, value),
                    ),
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn21)
            return UNDEFINED

        result = await resolve(
            call(
                handler,
                obj({"get": _fn10}, {"list": _fn11}, {"set": _fn18}, {"update": _fn20}),
            )
        )

        def _fn22(write=UNDEFINED, *_extra):
            return call(write)
            return UNDEFINED

        call(get(writes, "forEach", False), _fn22)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn9})

    def _fn23(uid=UNDEFINED, *_extra):
        def _fn24(*_extra):
            return time
            return UNDEFINED

        def _fn25(*_extra):
            return "654321"
            return UNDEFINED

        def _fn26(person=UNDEFINED, *_extra):
            return binary("===", get(person, "uid", False), uid)
            return UNDEFINED

        return call(
            createTenancyService,
            obj(
                {"store": store},
                {"now": _fn24},
                {"code": _fn25},
                {
                    "auth": (
                        obj(
                            {"uid": uid},
                            {
                                "token": obj(
                                    {
                                        "phone_number": chain_end(
                                            get(
                                                call(
                                                    get(
                                                        get(
                                                            get(
                                                                agreement,
                                                                "agreementCopy",
                                                                False,
                                                            ),
                                                            "people",
                                                            False,
                                                        ),
                                                        "find",
                                                        False,
                                                    ),
                                                    _fn26,
                                                ),
                                                "phone",
                                                True,
                                            )
                                        )
                                    },
                                    {"firebase": obj({"sign_in_provider": "phone"})},
                                )
                            },
                        )
                        if truth(uid)
                        else None
                    )
                },
            ),
        )
        return UNDEFINED

    service = _fn23
    base = obj({"agreementId": "tenancy-home"}, {"role": "broker"})
    operation = 0

    @async_function
    async def _fn27(
        name=UNDEFINED, payload=UNDEFINED, uid=UNDEFINED, role=UNDEFINED, *_extra
    ):
        nonlocal operation
        if uid is UNDEFINED:
            uid = "broker"
        if role is UNDEFINED:
            role = uid
        return call(
            get(call(service, uid), "record", False),
            obj(
                base,
                {"role": role},
                {
                    "version": (
                        0
                        if nullish(
                            _v28 := chain_end(
                                get(
                                    call(
                                        get(records, "get", False),
                                        "tenancies/tenancy-home",
                                    ),
                                    "version",
                                    True,
                                )
                            )
                        )
                        else _v28
                    )
                },
                {"action": name},
                {"payload": payload},
                {
                    "operationId": call(
                        get(
                            call(
                                get(
                                    (operation := binary("+", operation, 1)),
                                    "toString",
                                    False,
                                ),
                                16,
                            ),
                            "padStart",
                            False,
                        ),
                        32,
                        "0",
                    )
                },
            ),
        )
        return UNDEFINED

    action = _fn27
    meters = obj(
        {"noGas": True},
        {"electricity": obj({"reading": "14582"}, {"checkId": "meter-electricity"})},
        {"water": obj({"reading": "3210.5"}, {"checkId": "meter-water"})},
    )
    keys = obj(
        {"personId": "tenant"},
        {
            "counts": obj(
                {"mainDoor": 2}, {"bedrooms": 2}, {"letterBox": 1}, {"parkingCard": 1}
            )
        },
    )

    def _fn29(milliseconds=UNDEFINED, *_extra):
        nonlocal time
        (time := binary("+", time, milliseconds))
        return UNDEFINED

    return obj(
        {"records": records},
        {"service": service},
        {"base": base},
        {"action": action},
        {"addPayments": addPayments},
        {"addPhotos": addPhotos},
        {"meters": meters},
        {"keys": keys},
        {"ready": ready},
        {"advance": _fn29},
    )
    return UNDEFINED


def _fn30(*_extra):
    plan = call(moveInPlan, obj({"propertyDetails": obj({"rooms": "2 BHK"})}))

    def _fn31(room=UNDEFINED, *_extra):
        return get(get(room, "items", False), "length", False)
        return UNDEFINED

    call(
        get(js_assert, "deepEqual", False),
        call(get(plan, "map", False), _fn31),
        array([10, 12, 9, 8, 8, 7, 4, 6]),
    )

    def _fn32(room=UNDEFINED, *_extra):
        return get(room, "items", False)
        return UNDEFINED

    call(
        get(js_assert, "equal", False),
        get(call(get(plan, "flatMap", False), _fn32), "length", False),
        64,
    )
    call(
        get(js_assert, "equal", False), get(call(moveInPlan, obj()), "length", False), 0
    )
    return UNDEFINED


call(
    test,
    "2 BHK move-in plan has the approved 64 room items, not invented progress",
    _fn30,
)


@async_function
async def _fn33(*_extra):
    flow = call(tenancyFixture)
    delete(
        call(get(get(flow, "records", False), "get", False), "tenancies/tenancy-home"),
        "roomConfiguration",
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
            "photoComplete",
            False,
        ),
        False,
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "rooms",
                obj(
                    {"bedrooms": 1},
                    {"washrooms": 1},
                    {"balcony": False},
                    {"confirmedPhysicalLayout": True},
                ),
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
            "length",
            False,
        ),
        5,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "rooms",
                    obj(
                        {"bedrooms": unary("-", 1)},
                        {"washrooms": 1},
                        {"balcony": True},
                        {"confirmedPhysicalLayout": True},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(get(flow, "addPhotos", False))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "rooms",
                    obj(
                        {"bedrooms": 2},
                        {"washrooms": 2},
                        {"balcony": True},
                        {"confirmedPhysicalLayout": True},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "ok", False),
        binary(
            ">",
            get(
                call(moveInPlan, obj({"propertyDetails": obj({"rooms": "1 RK"})})),
                "length",
                False,
            ),
            0,
        ),
    )
    call(
        get(js_assert, "ok", False),
        binary(
            ">",
            get(
                call(moveInPlan, obj({"propertyDetails": obj({"rooms": "1.5 BHK"})})),
                "length",
                False,
            ),
            0,
        ),
    )
    return UNDEFINED


call(
    test,
    "the physical room plan is explicit, supports studio/half rooms, and freezes when evidence is received",
    _fn33,
)


@async_function
async def _fn34(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
    tenant = call(get(flow, "service", False), "tenant")
    code = await resolve(
        call(
            get(tenant, "issueCode", False),
            obj(
                get(flow, "base", False), {"role": "tenant"}, {"countsConfirmed": True}
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(code, "delivery", False),
        "authenticated_tenant_screen",
    )
    call(
        get(js_assert, "equal", False),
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
                "challenge",
                False,
            ),
            "code",
            False,
        ),
        UNDEFINED,
    )
    state = call(
        get(get(flow, "records", False), "get", False), "tenancies/tenancy-home"
    )
    operation = obj(
        get(flow, "base", False),
        {"action": "confirm"},
        {"version": get(state, "version", False)},
        {"operationId": call(get("f", "repeat", False), 32)},
        {
            "payload": obj(
                {"code": get(code, "code", False)},
                {"challengeId": get(code, "challengeId", False)},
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
                        operation,
                    )
                )
            ),
            "phase",
            False,
        ),
        "active",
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
                        operation,
                    )
                )
            ),
            "phase",
            False,
        ),
        "active",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "properties/tenancy-flat",
            ),
            "occupancyStatus",
            False,
        ),
        "rented",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "properties/tenancy-flat",
            ),
            "nextInspectionDate",
            False,
        ),
        "2027-01-10",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                (
                    "keyHandoverChallenges/"
                    + string(get(code, "challengeId", False))
                    + ""
                ),
            ),
            "status",
            False,
        ),
        "used",
    )

    def _fn35(path=UNDEFINED, *_extra):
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
            _fn35,
        ),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "action", False), "meters", get(flow, "meters", False)),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "normal authenticated single-use key flow activates only after every live gate and schedules a quarterly check",
    _fn34,
)


@async_function
async def _fn36(*_extra):
    for _item37 in iterable(
        array(["test", "flatmate", "refunded", "payer", "uncaptured", "currency"])
    ):
        variant = _item37
        flow = call(tenancyFixture)
        call(get(flow, "addPhotos", False))
        call(
            get(flow, "addPayments", False),
            ("test" if truth(binary("===", variant, "test")) else "live"),
        )
        (
            await resolve(
                call(get(flow, "action", False), "meters", get(flow, "meters", False))
            )
        )
        accountId = call(hash, array(["live", "tenancy-home", 1, "flatmate"]))
        if truth(binary("===", variant, "flatmate")):
            call(
                get(get(flow, "records", False), "delete", False),
                ("rentPaymentAccounts/" + string(accountId) + ""),
            )
        if truth(binary("===", variant, "refunded")):
            assign(
                call(
                    get(get(flow, "records", False), "get", False),
                    "payments/pay_flatmate",
                ),
                "refundedPaise",
                100,
                "=",
            )
        if truth(binary("===", variant, "payer")):
            assign(
                call(
                    get(get(flow, "records", False), "get", False),
                    "payments/pay_flatmate",
                ),
                "payerUid",
                "tenant",
                "=",
            )
        if truth(binary("===", variant, "uncaptured")):
            assign(
                call(
                    get(get(flow, "records", False), "get", False),
                    "payments/pay_flatmate",
                ),
                "captured",
                False,
                "=",
            )
        if truth(binary("===", variant, "currency")):
            assign(
                call(
                    get(get(flow, "records", False), "get", False),
                    "payments/pay_flatmate",
                ),
                "currency",
                "USD",
                "=",
            )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(get(flow, "action", False), "keys", get(flow, "keys", False)),
                    obj({"code": "failed-precondition"}),
                )
            )
        )
        call(
            get(js_assert, "equal", False),
            get(
                call(
                    get(get(flow, "records", False), "get", False),
                    "properties/tenancy-flat",
                ),
                "occupancyStatus",
                False,
            ),
            UNDEFINED,
        )
    return UNDEFINED


call(
    test,
    "TEST payments, missing flatmate payment, refunded money and reused another tenant payment cannot release keys",
    _fn36,
)


@async_function
async def _fn38(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    photo = call(
        get(get(flow, "records", False), "get", False),
        "properties/tenancy-flat/photoChecks/room-0-item-0",
    )
    assign(photo, "actorRole", "tenant", "=")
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
            "photoComplete",
            False,
        ),
        False,
    )
    assign(photo, "actorRole", "broker", "=")
    assign(photo, "revision", 2, "=")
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
            "photoComplete",
            False,
        ),
        False,
    )
    assign(photo, "revision", 1, "=")
    assign(photo, "status", "flagged", "=")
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
            "photoComplete",
            False,
        ),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "meters",
                    obj(
                        get(flow, "meters", False),
                        {
                            "electricity": obj(
                                {"reading": "12"}, {"checkId": "room-0-item-0"}
                            )
                        },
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
                    "absent",
                    obj(
                        {"itemId": "room-0-item-0"},
                        {"reason": "No entrance door here."},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "absent",
                obj(
                    {"itemId": "room-0-item-8"},
                    {"reason": "No ceiling fans installed."},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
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
                                        obj(
                                            get(flow, "base", False), {"role": "owner"}
                                        ),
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
                8,
                False,
            ),
            "absentReason",
            False,
        ),
        "No ceiling fans installed.",
    )
    return UNDEFINED


call(
    test,
    "tenant photo, wrong revision, flagged item, unrelated meter and unknown room plan do not satisfy official evidence",
    _fn38,
)


@async_function
async def _fn39(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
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
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "keys",
                    get(flow, "keys", False),
                    "owner",
                    "owner",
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
                    "keys",
                    get(flow, "keys", False),
                    "tenant",
                    "broker",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "users/broker"),
        "paused",
        True,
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
        "paused",
        False,
        "=",
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "agreements/tenancy-home"),
        "monthlyRentPaise",
        2400000,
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
            )
        )
    )
    return UNDEFINED


call(
    test,
    "ownership, phone binding, paused profiles and changed signed terms are checked for every action",
    _fn39,
)


@async_function
async def _fn40(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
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
    code = await resolve(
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
    index = 0
    while truth(binary("<", index, 5)):
        call(
            get(js_assert, "equal", False),
            get(
                (
                    await resolve(
                        call(
                            get(flow, "action", False),
                            "confirm",
                            obj(
                                {"challengeId": get(code, "challengeId", False)},
                                {"code": "000000"},
                            ),
                        )
                    )
                ),
                "codeAccepted",
                False,
            ),
            False,
        )
        update_local(index, (index := binary("+", index, 1)))
    call(get(flow, "advance", False), 31000)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "action", False), "keys", get(flow, "keys", False)),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(get(flow, "advance", False), binary("*", 16, 60000))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
    replacement = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "issueCode", False),
            obj(
                get(flow, "base", False), {"role": "tenant"}, {"countsConfirmed": True}
            ),
        )
    )
    call(get(flow, "advance", False), binary("*", 6, 60000))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "confirm",
                    obj(
                        {"challengeId": get(replacement, "challengeId", False)},
                        {"code": get(replacement, "code", False)},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "code expiry, recipient isolation, cooldown and five attempts are server enforced across new challenges",
    _fn40,
)


@async_function
async def _fn41(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
    code = await resolve(
        call(
            get(call(get(flow, "service", False), "tenant"), "issueCode", False),
            obj(
                get(flow, "base", False), {"role": "tenant"}, {"countsConfirmed": True}
            ),
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "payments/pay_tenant"),
        "refundedPaise",
        3300000,
        "=",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "confirm",
                    obj(
                        {"challengeId": get(code, "challengeId", False)},
                        {"code": get(code, "code", False)},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "payments/pay_tenant"),
        "refundedPaise",
        0,
        "=",
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "properties/tenancy-flat"),
        "activeAgreementId",
        "another-home",
        "=",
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
            "canHandOver",
            False,
        ),
        False,
    )
    assign(
        call(get(get(flow, "records", False), "get", False), "properties/tenancy-flat"),
        "activeAgreementId",
        None,
        "=",
    )
    call(get(flow, "advance", False), binary("*", unary("-", 15), 86400000))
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
            "canHandOver",
            False,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "revoked payment, occupied property and pre-start date block even a valid tenant code",
    _fn41,
)


@async_function
async def _fn42(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    request = obj(
        get(flow, "base", False),
        {"version": 1},
        {"action": "keys"},
        {"payload": get(flow, "keys", False)},
        {"operationId": call(get("a", "repeat", False), 32)},
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "record", False),
                request,
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "record", False),
                request,
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "record", False),
                    obj(
                        request,
                        {
                            "payload": obj(
                                get(flow, "keys", False), {"personId": "flatmate"}
                            )
                        },
                    ),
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
                    get(call(get(flow, "service", False), "broker"), "record", False),
                    obj(request, {"operationId": call(get("b", "repeat", False), 32)}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "optimistic version and payload replay prevent stale meters and changed key counts",
    _fn42,
)


@async_function
async def _fn43(*_extra):
    flow = call(tenancyFixture)
    (await resolve(call(get(flow, "ready", False))))
    (await resolve(call(get(flow, "action", False), "keys", get(flow, "keys", False))))
    code = await resolve(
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
                get(flow, "action", False),
                "confirm",
                obj(
                    {"challengeId": get(code, "challengeId", False)},
                    {"code": get(code, "code", False)},
                ),
            )
        )
    )
    notice = obj(
        {"date": "2026-11-10"},
        {"personIds": array(["tenant"])},
        {"requestedBy": "tenant"},
        {"reason": "Moving for work."},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "notice",
                    obj(notice, {"date": "2026-11-09"}),
                    "tenant",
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
                call(get(flow, "action", False), "notice", notice, "tenant", "tenant"),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "notice",
                obj(notice, {"lockInAcknowledged": True}),
                "tenant",
                "tenant",
            )
        )
    )
    saved = call(
        get(get(flow, "records", False), "get", False), "moveOuts/tenancy-home"
    )
    call(
        get(js_assert, "equal", False),
        get(saved, "deliveryStatus", False),
        "in_app_only",
    )
    call(
        get(js_assert, "equal", False), get(saved, "refundStatus", False), "not_started"
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(get(flow, "records", False), "get", False),
                "properties/tenancy-flat",
            ),
            "occupancyStatus",
            False,
        ),
        "rented",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "notice",
                    obj(notice, {"lockInAcknowledged": True}),
                    "tenant",
                    "tenant",
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "move-out notice uses calendar-month notice, warns for lock-in and records in-app delivery without claiming a refund",
    _fn43,
)


@async_function
async def _fn44(*_extra):
    flow = await resolve(call(activeRentFixture))
    original = get(
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "tenant"), "read", False),
                        obj(get(flow, "base", False), {"role": "tenant"}),
                    )
                )
            ),
            "rent",
            False,
        ),
        0,
        False,
    )
    call(get(js_assert, "equal", False), get(original, "month", False), "2026-11")
    call(get(js_assert, "equal", False), get(original, "amountPaise", False), 1100000)
    call(get(js_assert, "equal", False), get(original, "deadline", False), "2026-11-05")
    call(get(js_assert, "equal", False), get(original, "daysLate", False), 4)
    call(get(js_assert, "equal", False), get(original, "lateFeePaise", False), 0)
    payload = obj(
        {"personId": "tenant"},
        {"month": "2026-11"},
        {"note": "Salary will arrive on Friday."},
        {"date": "2026-11-13"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(flow, "action", False),
                    "rent_promise",
                    payload,
                    "flatmate",
                    "tenant",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False), "rent_promise", payload, "tenant", "tenant"
            )
        )
    )
    saved = get(
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "owner"), "read", False),
                        obj(get(flow, "base", False), {"role": "owner"}),
                    )
                )
            ),
            "rent",
            False,
        ),
        0,
        False,
    )
    call(get(js_assert, "equal", False), get(saved, "status", False), "unpaid")
    call(
        get(js_assert, "equal", False),
        get(saved, "deadline", False),
        get(original, "deadline", False),
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(saved, "followUp", False), "promise", False), "status", False),
        "requested",
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(saved, "followUp", False), "promise", False), "date", False),
        "2026-11-13",
    )
    call(
        get(js_assert, "equal", False),
        get(saved, "manualNoticeReviewRequired", False),
        False,
    )
    return UNDEFINED


call(
    test,
    "rent follows exact verified unpaid shares, while a tenant promise never pays rent or changes the deadline",
    _fn44,
)


@async_function
async def _fn45(*_extra):
    flow = await resolve(call(activeRentFixture))
    payload = obj(
        {"personId": "tenant"},
        {"month": "2026-11"},
        {"note": "Tenant confirmed a salary delay."},
        {"date": "2026-11-13"},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "action", False), "rent_call", payload),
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
                    "rent_call",
                    obj(payload, {"contacted": True}),
                    "owner",
                    "owner",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(flow, "action", False),
                "rent_call",
                obj(payload, {"contacted": True}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(get(flow, "action", False), "rent_extension", payload),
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
                    "rent_extension",
                    obj(payload, {"ownerInformed": True}),
                    "tenant",
                    "tenant",
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    state = call(
        get(get(flow, "records", False), "get", False), "tenancies/tenancy-home"
    )
    request = obj(
        get(flow, "base", False),
        {"action": "rent_extension"},
        {"version": get(state, "version", False)},
        {"payload": obj(payload, {"ownerInformed": True})},
        {"operationId": call(get("e", "repeat", False), 32)},
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "record", False),
                request,
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "broker"), "record", False),
                request,
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "broker"), "record", False),
                    obj(
                        request,
                        {
                            "payload": obj(
                                get(request, "payload", False), {"date": "2026-11-20"}
                            )
                        },
                    ),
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
                    get(flow, "action", False),
                    "rent_extension",
                    obj(payload, {"date": "2026-11-12"}),
                    "owner",
                    "owner",
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    saved = get(
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "owner"), "read", False),
                        obj(get(flow, "base", False), {"role": "owner"}),
                    )
                )
            ),
            "rent",
            False,
        ),
        0,
        False,
    )
    call(get(js_assert, "equal", False), get(saved, "deadline", False), "2026-11-13")
    call(get(js_assert, "equal", False), get(saved, "daysLate", False), 0)
    call(get(js_assert, "equal", False), get(saved, "status", False), "unpaid")
    call(
        get(js_assert, "equal", False),
        get(get(get(saved, "followUp", False), "history", False), "length", False),
        2,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(get(saved, "followUp", False), "extension", False),
            "deliveryStatus",
            False,
        ),
        "in_app_only",
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(saved, "followUp", False), "lastCall", False), "actorUid", False),
        "broker",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "records", False), "get", False), "payments/pay_tenant"),
            "amountPaise",
            False,
        ),
        3300000,
    )

    def _fn46(path=UNDEFINED, *_extra):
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
            _fn46,
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "rent call notes and extensions require actual role, attestation, current versions and preserve the payment ledger",
    _fn45,
)


@async_function
async def _fn47(*_extra):
    flow = await resolve(call(activeRentFixture))
    path = (
        "rentPaymentAccounts/"
        + string(call(hash, array(["live", "tenancy-home", 1, "tenant"])))
        + ""
    )
    assign(
        call(get(get(flow, "records", False), "get", False), path),
        "paymentIdsByMonth",
        obj({"2026-11": "pay_november"}),
        "=",
    )
    payment = obj(
        {"mode": "test"},
        {"currency": "INR"},
        {"status": "paid"},
        {"captured": True},
        {"providerVerified": True},
        {"agreementId": "tenancy-home"},
        {"revision": 1},
        {"payerUid": "tenant"},
        {"amountPaise": 1100000},
        {"depositPaise": 0},
        {"lines": array([obj({"month": "2026-11"}, {"totalPaise": 1100000})])},
    )
    call(
        get(get(flow, "records", False), "set", False), "payments/pay_november", payment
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
                                    call(get(flow, "service", False), "broker"),
                                    "read",
                                    False,
                                ),
                                get(flow, "base", False),
                            )
                        )
                    ),
                    "rent",
                    False,
                ),
                0,
                False,
            ),
            "status",
            False,
        ),
        "unpaid",
    )
    assign(payment, "mode", "live", "=")
    assign(payment, "payerUid", "flatmate", "=")
    call(
        get(js_assert, "equal", False),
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
                    "rent",
                    False,
                ),
                0,
                False,
            ),
            "status",
            False,
        ),
        "unpaid",
    )
    assign(payment, "payerUid", "tenant", "=")
    assign(payment, "amountPaise", 1, "=")
    call(
        get(js_assert, "equal", False),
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
                    "rent",
                    False,
                ),
                0,
                False,
            ),
            "status",
            False,
        ),
        "unpaid",
    )
    assign(payment, "amountPaise", 1100000, "=")
    call(
        get(js_assert, "equal", False),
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
                    "rent",
                    False,
                ),
                0,
                False,
            ),
            "status",
            False,
        ),
        "paid",
    )
    assign(payment, "refundedPaise", 1100000, "=")
    call(get(flow, "advance", False), binary("*", 30, 86400000))
    late = get(
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), "broker"), "read", False),
                        get(flow, "base", False),
                    )
                )
            ),
            "rent",
            False,
        ),
        0,
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(late, "manualNoticeReviewRequired", False),
        True,
    )
    call(get(js_assert, "equal", False), get(late, "lateFeePaise", False), 0)
    call(
        get(js_assert, "equal", False),
        call(get(get(flow, "records", False), "get", False), "moveOuts/tenancy-home"),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "rent payment evidence cannot borrow another share or a TEST capture, and thirty days only requests human review",
    _fn47,
)
