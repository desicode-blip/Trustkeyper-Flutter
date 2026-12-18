"""Python port of test/helpers/move-out-fixture.js; callable/data contracts preserved."""

from backend.shared.compat import *
from test_ported.support import assertions as js_assert
from backend.shared.crypto import createHash
from backend.domain.tenancy.move_out_workflow import createMoveOutService, splitMoveOutCost
from backend.domain.tenancy.tenancy_workflow import createTenancyService
from backend.domain.tenancy.move_in_plan import moveInPlan
from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.inspections.property_inspections import createInspectionService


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


def moveOutFixture(*_extra):
    @async_function
    async def inspect(cost=UNDEFINED, *_extra):
        if cost is UNDEFINED:
            cost = 0
        current = await resolve(call(get(call(service, "broker"), "read", False), base))
        for _item2 in iterable(get(current, "rooms", False)):
            room = _item2
            for _item3 in iterable(get(room, "items", False)):
                item = _item3
                id = call(
                    get(
                        call(hash, array(["after", get(item, "id", False)])),
                        "slice",
                        False,
                    ),
                    0,
                    32,
                )
                call(addPhoto, id, "move_out", get(item, "id", False))
                record = call(get(records, "get", False), "moveOuts/move-out-home")
                assign(
                    record,
                    "photoSlots",
                    obj(
                        get(record, "photoSlots", False),
                        {("move_out:" + string(get(item, "id", False)) + ""): id},
                    ),
                    "=",
                )
                (
                    await resolve(
                        call(
                            action,
                            "compare",
                            obj(
                                {"itemId": get(item, "id", False)},
                                {"checkId": id},
                                {
                                    "condition": (
                                        "repair"
                                        if truth(
                                            (
                                                binary(
                                                    "===",
                                                    get(item, "id", False),
                                                    get(
                                                        get(
                                                            get(
                                                                get(
                                                                    get(
                                                                        current,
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
                                                        ),
                                                        "id",
                                                        False,
                                                    ),
                                                )
                                                if truth(_v4 := cost)
                                                else _v4
                                            )
                                        )
                                        else "same"
                                    )
                                },
                                {
                                    "costPaise": (
                                        cost
                                        if truth(
                                            binary(
                                                "===",
                                                get(item, "id", False),
                                                get(
                                                    get(
                                                        get(
                                                            get(
                                                                get(
                                                                    current,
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
                                                    ),
                                                    "id",
                                                    False,
                                                ),
                                            )
                                        )
                                        else 0
                                    )
                                },
                                {"note": "Reviewed actual before and after."},
                            ),
                        )
                    )
                )
        meters = obj()
        for _item5 in iterable(array(["electricity", "water"])):
            kind = _item5
            call(addPhoto, ("after-" + string(kind) + ""), "move_out_meter", kind)
            assign(
                meters,
                kind,
                obj({"reading": "120"}, {"checkId": ("after-" + string(kind) + "")}),
                "=",
            )
        (await resolve(call(action, "meters", meters)))
        (
            await resolve(
                call(
                    action,
                    "keys",
                    obj({"counts": get(state, "keys", False)}, {"personId": "tenant"}),
                )
            )
        )
        issued = await resolve(
            call(
                get(call(service, "tenant"), "issueCode", False),
                obj(base, {"role": "tenant"}, {"countsConfirmed": True}),
            )
        )
        (
            await resolve(
                call(
                    action,
                    "confirm_keys",
                    obj(
                        {"code": get(issued, "code", False)},
                        {"challengeId": get(issued, "challengeId", False)},
                    ),
                )
            )
        )
        return UNDEFINED

    time = call(get(Date, "parse", False), "2026-11-10T12:00:00+05:30")
    operation = 0

    def _fn6(id=UNDEFINED, phone=UNDEFINED, role=UNDEFINED, *_extra):
        return obj(
            {"id": id},
            {"name": ("TEST " + string(id) + "")},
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

    party = _fn6
    agreement = obj(
        {"schemaVersion": 2},
        {"revision": 1},
        {"propertyAddress": "TEST move-out flat"},
        {"propertyId": "move-out-flat"},
        {"propertyDetails": obj({"rooms": "Studio"})},
        {"owners": array([call(party, "owner", "+911111111111", "owner")])},
        {
            "tenants": array(
                [
                    call(party, "tenant", "+912222222222", "tenant"),
                    call(party, "flatmate", "+913333333333", "tenant"),
                ]
            )
        },
        {"monthlyRentPaise": 2200000},
        {"monthlyMaintenancePaise": 0},
        {"securityDepositPaise": 4400000},
        {"startDateISO": "2026-10-01T00:00:00.000Z"},
        {"endDateISO": "2027-08-31T00:00:00.000Z"},
        {"rentDueDay": 5},
        {"lockInMonths": 0},
        {"noticeMonths": 1},
        {"ownerBrokeragePaise": 0},
        {"tenantBrokeragePaise": 0},
        {"brokerUid": "broker"},
        {"participantUids": array(["broker", "owner", "tenant", "flatmate"])},
        {"status": "active"},
    )

    def _fn7(person=UNDEFINED, *_extra):
        return obj(person, {"uid": get(person, "id", False)}, {"role": "owner"})
        return UNDEFINED

    def _fn8(person=UNDEFINED, *_extra):
        return obj(person, {"uid": get(person, "id", False)}, {"role": "tenant"})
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
    layout = obj({"bedrooms": 0}, {"washrooms": 1}, {"balcony": False})
    notice = obj(
        {"date": "2026-11-10"},
        {"personIds": array(["tenant", "flatmate"])},
        {"createdAtMs": binary("-", time, binary("*", 31, 86400000))},
        {"createdBy": "tenant"},
        {"participantUids": get(agreement, "participantUids", False)},
        {"status": "notice_received"},
    )
    records = construct(
        Map,
        call(
            get(Object, "entries", False),
            obj(
                {"agreements/move-out-home": agreement},
                {
                    "properties/move-out-flat": obj(
                        {"brokerUid": "broker"}, {"activeAgreementId": "move-out-home"}
                    )
                },
                {"moveOuts/move-out-home": obj(notice, {"version": 1})},
                {
                    "tenancies/move-out-home": obj(
                        {"version": 1},
                        {"revision": 1},
                        {
                            "digest": get(
                                get(agreement, "agreementCopy", False), "digest", False
                            )
                        },
                        {"phase": "active"},
                        {"notice": notice},
                        {"roomConfiguration": layout},
                        {"photoSlots": obj()},
                        {"baselinePhotoIds": array([])},
                        {"absentItems": obj()},
                        {
                            "keys": obj(
                                {"mainDoor": 2},
                                {"bedrooms": 0},
                                {"letterBox": 1},
                                {"parkingCard": 1},
                            )
                        },
                        {
                            "meters": obj(
                                {"noGas": True},
                                {
                                    "electricity": obj(
                                        {"reading": "100"},
                                        {"checkId": "before-electricity"},
                                    )
                                },
                                {
                                    "water": obj(
                                        {"reading": "100"}, {"checkId": "before-water"}
                                    )
                                },
                            )
                        },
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

    def _fn9(*_extra):
        return construct(Date, time)
        return UNDEFINED

    @async_function
    async def _fn10(handler=UNDEFINED, *_extra):
        wrote = False
        writes = array([])

        @async_function
        async def _fn11(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                wrote,
                False,
                "All Firestore reads precede writes",
            )
            return call(structuredClone, call(get(records, "get", False), path))
            return UNDEFINED

        def _fn12(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn13(*_extra):
                return call(
                    get(records, "set", False), path, call(structuredClone, value)
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn13)
            return UNDEFINED

        def _fn14(path=UNDEFINED, value=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)

            def _fn15(*_extra):
                return call(
                    get(records, "set", False),
                    path,
                    obj(
                        call(get(records, "get", False), path),
                        call(structuredClone, value),
                    ),
                )
                return UNDEFINED

            call(get(writes, "push", False), _fn15)
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn11}, {"set": _fn12}, {"update": _fn14}))
        )

        def _fn16(write=UNDEFINED, *_extra):
            return call(write)
            return UNDEFINED

        call(get(writes, "forEach", False), _fn16)
        return result
        return UNDEFINED

    store = obj({"timestamp": _fn9}, {"transaction": _fn10})

    def _fn17(uid=UNDEFINED, *_extra):
        def _fn18(person=UNDEFINED, *_extra):
            return binary("===", get(person, "uid", False), uid)
            return UNDEFINED

        return (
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
                                                get(agreement, "agreementCopy", False),
                                                "people",
                                                False,
                                            ),
                                            "find",
                                            False,
                                        ),
                                        _fn18,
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
        return UNDEFINED

    auth = _fn17

    def _fn19(uid=UNDEFINED, *_extra):
        def _fn20(*_extra):
            return time
            return UNDEFINED

        def _fn21(*_extra):
            return "654321"
            return UNDEFINED

        def _fn22(*_extra):
            return time
            return UNDEFINED

        return call(
            createMoveOutService,
            obj(
                {"auth": call(auth, uid)},
                {"store": store},
                {"now": _fn20},
                {"code": _fn21},
                {
                    "tenancy": call(
                        createTenancyService,
                        obj(
                            {"auth": call(auth, uid)}, {"store": store}, {"now": _fn22}
                        ),
                    )
                },
            ),
        )
        return UNDEFINED

    service = _fn19
    base = obj({"agreementId": "move-out-home"}, {"role": "broker"})

    def _fn23(name=UNDEFINED, payload=UNDEFINED, uid=UNDEFINED, *_extra):
        nonlocal operation
        if uid is UNDEFINED:
            uid = "broker"
        return call(
            get(call(service, uid), "record", False),
            obj(
                base,
                {"role": ("tenant" if truth(binary("===", uid, "flatmate")) else uid)},
                {
                    "version": get(
                        call(get(records, "get", False), "moveOuts/move-out-home"),
                        "version",
                        False,
                    )
                },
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
                {"action": name},
                {"payload": payload},
            ),
        )
        return UNDEFINED

    action = _fn23

    def _fn24(
        id=UNDEFINED, purpose=UNDEFINED, itemId=UNDEFINED, uid=UNDEFINED, *_extra
    ):
        if uid is UNDEFINED:
            uid = "broker"
        return call(
            get(records, "set", False),
            ("properties/move-out-flat/photoChecks/" + string(id) + ""),
            obj(
                {"agreementId": "move-out-home"},
                {"revision": 1},
                {
                    "actorRole": (
                        "broker" if truth(binary("===", uid, "broker")) else "tenant"
                    )
                },
                {"createdBy": uid},
                {"purpose": purpose},
                {"itemId": itemId},
                {
                    "file": obj(
                        {"generation": "1"},
                        {"sha256": call(get("a", "repeat", False), 64)},
                    )
                },
                {"status": "submitted"},
            ),
        )
        return UNDEFINED

    addPhoto = _fn24
    state = call(get(records, "get", False), "tenancies/move-out-home")
    for _item25 in iterable(call(moveInPlan, agreement, layout)):
        room = _item25
        for _item26 in iterable(get(room, "items", False)):
            item = _item26
            id = call(
                get(
                    call(hash, array(["before", get(item, "id", False)])),
                    "slice",
                    False,
                ),
                0,
                32,
            )
            call(addPhoto, id, "move_in", get(item, "id", False))
            assign(
                get(state, "photoSlots", False),
                ("move_in:" + string(get(item, "id", False)) + ""),
                id,
                "=",
            )
            call(get(get(state, "baselinePhotoIds", False), "push", False), id)
    for _item27 in iterable(array(["electricity", "water"])):
        kind = _item27
        call(addPhoto, ("before-" + string(kind) + ""), "move_in_meter", kind)
        assign(
            get(state, "photoSlots", False),
            ("move_in_meter:" + string(kind) + ""),
            ("before-" + string(kind) + ""),
            "=",
        )
    for _item28 in iterable(get(agreement, "tenants", False)):
        person = _item28
        call(
            get(records, "set", False),
            (
                "rentPaymentAccounts/"
                + string(
                    call(
                        hash,
                        array(["live", "move-out-home", 1, get(person, "id", False)]),
                    )
                )
                + ""
            ),
            obj(
                {"depositPaid": True},
                {"firstPaymentId": ("pay_" + string(get(person, "id", False)) + "")},
                {"firstPaymentMonth": "2026-10"},
                {"paidMonths": array(["2026-10", "2026-11"])},
                {
                    "paymentIdsByMonth": obj(
                        {"2026-11": ("pay_" + string(get(person, "id", False)) + "")}
                    )
                },
            ),
        )
        call(
            get(records, "set", False),
            ("payments/pay_" + string(get(person, "id", False)) + ""),
            obj(
                {"mode": "live"},
                {"status": "paid"},
                {"currency": "INR"},
                {"captured": True},
                {"providerVerified": True},
                {"agreementId": "move-out-home"},
                {"revision": 1},
                {"payerUid": get(person, "id", False)},
                {"depositPaise": get(person, "depositSharePaise", False)},
                {"amountPaise": 4400000},
                {
                    "lines": array(
                        [
                            obj({"month": "2026-10"}, {"totalPaise": 1100000}),
                            obj({"month": "2026-11"}, {"totalPaise": 1100000}),
                        ]
                    )
                },
            ),
        )

    def _fn29(amount=UNDEFINED, *_extra):
        nonlocal time
        (time := binary("+", time, amount))
        return UNDEFINED

    def _fn30(uid=UNDEFINED, *_extra):
        def _fn31(*_extra):
            return time
            return UNDEFINED

        @async_function
        async def _fn32(*_extra):
            return obj(
                {"generation": "1"}, {"sha256": call(get("a", "repeat", False), 64)}
            )
            return UNDEFINED

        @async_function
        async def _fn33(*_extra):
            pass
            return UNDEFINED

        return call(
            createInspectionService,
            obj(
                {"auth": call(auth, uid)},
                {"store": store},
                {"now": _fn31},
                {"files": obj({"snapshot": _fn32}, {"cleanup": _fn33})},
            ),
        )
        return UNDEFINED

    return obj(
        {"records": records},
        {"store": store},
        {"auth": auth},
        {"service": service},
        {"base": base},
        {"action": action},
        {"inspect": inspect},
        {"addPhoto": addPhoto},
        {"advance": _fn29},
        {"photos": _fn30},
    )
    return UNDEFINED
