"""Python port of test/owner-lifecycle.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    @async_function
    async def upload(kind=UNDEFINED, *_extra):
        if kind is UNDEFINED:
            kind = "source"
        grant = await resolve(
            call(
                get(call(service, "admin"), "beginContract", False),
                obj(
                    {"id": id},
                    {"revision": get(call(property), "revision", False)},
                    {
                        "operationId": call(
                            get(
                                ("1" if truth(binary("===", kind, "source")) else "2"),
                                "repeat",
                                False,
                            ),
                            32,
                        )
                    },
                    {"kind": kind},
                    {
                        "spec": (
                            contractSpec
                            if truth(binary("===", kind, "source"))
                            else obj(
                                contractSpec,
                                {"sha256": call(get("c", "repeat", False), 64)},
                            )
                        )
                    },
                    {"reference": "TEST ONLY externally checked PDF"},
                    {"originalChecked": True},
                    {"signaturesChecked": True},
                ),
            )
        )
        return call(
            get(call(service, "admin"), "completeContract", False),
            obj({"uploadId": get(grant, "uploadId", False)}),
        )
        return UNDEFINED

    @async_function
    async def consent(*_extra):
        challenge = await resolve(
            call(
                get(call(service, "owner"), "change", False),
                obj(
                    {"id": id},
                    {"revision": get(call(property), "revision", False)},
                    {"action": "begin_consent"},
                    {"operationId": call(get("3", "repeat", False), 32)},
                ),
            )
        )
        assign(clock, "value", 2000, "+=")
        input = obj(
            {"id": id},
            {"revision": get(call(property), "revision", False)},
            {"action": "confirm_consent"},
            {"challengeId": get(challenge, "challengeId", False)},
            {"readTerms": True},
            {"acceptTerms": True},
        )
        result = await resolve(
            call(get(call(service, "owner"), "change", False), input)
        )
        return obj({"input": input}, {"result": result})
        return UNDEFINED

    @async_function
    async def publish(*_extra):
        (await resolve(call(upload)))
        (await resolve(call(consent)))
        (await resolve(call(upload, "signed")))
        return call(
            get(call(service, "owner"), "change", False),
            obj(
                {"id": id},
                {"revision": get(call(property), "revision", False)},
                {"action": "publish_listing"},
                {"title": "TEST Example apartments"},
                {"locality": "TEST Hyderabad"},
                {"publicDetailsApproved": True},
                {"publicPhotosApproved": True},
            ),
        )
        return UNDEFINED

    clock = obj({"value": call(get(Date, "parse", False), "2026-10-11T06:00:00.250Z")})
    records = construct(
        Map,
        array(
            [
                array(
                    [
                        "users/owner",
                        obj({"phone": "+911111111111"}, {"roles": array(["owner"])}),
                    ]
                ),
                array(
                    [
                        "users/other",
                        obj({"phone": "+912222222222"}, {"roles": array(["owner"])}),
                    ]
                ),
                array(["users/admin", obj({"roles": array(["admin"])})]),
                array(
                    [
                        ("ownerProperties/" + string(id) + ""),
                        obj(
                            {"ownerUid": "owner"},
                            {"revision": 8},
                            {"nextStep": 4},
                            {"status": "fee_offered"},
                            {"plan": "full_service"},
                            {
                                "details": obj(
                                    {"name": "PRIVATE nickname"},
                                    {"address": "PRIVATE door number"},
                                    {"rentPaise": 2000000},
                                    {"depositPaise": 4000000},
                                    {"maintenancePaise": 100000},
                                    {"availableFrom": "2026-11-01"},
                                    {"rooms": "2 BHK"},
                                    {"furnishing": "Semi"},
                                    {"features": array(["Lift"])},
                                    {"whoCanStay": "Family"},
                                    {"pets": "Ask me"},
                                )
                            },
                            {
                                "photos": array(
                                    [
                                        obj(
                                            {"path": "PRIVATE photo"},
                                            {"generation": "1"},
                                            {"size": 20},
                                            {"contentType": "image/png"},
                                            {
                                                "sha256": call(
                                                    get("e", "repeat", False), 64
                                                )
                                            },
                                        )
                                    ]
                                )
                            },
                            {
                                "feeOffer": obj(
                                    {"version": 8},
                                    {"feeBps": 800},
                                    {"effectiveFrom": "2026-11-01"},
                                    {"status": "offered"},
                                )
                            },
                        ),
                    ]
                ),
                array([("properties/" + string(id) + ""), obj({"ownerUid": "owner"})]),
            ]
        ),
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        nonlocal records
        next = call(structuredClone, records)
        wrote = False

        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                wrote,
                False,
                "Firestore reads precede writes",
            )
            return call(get(next, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, data=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(get(next, "set", False), path, call(structuredClone, data))
            return UNDEFINED

        def _fn4(path=UNDEFINED, data=UNDEFINED, *_extra):
            nonlocal wrote
            (wrote := True)
            call(
                get(next, "set", False),
                path,
                obj(call(get(next, "get", False), path), call(structuredClone, data)),
            )
            return UNDEFINED

        result = await resolve(
            call(handler, obj({"get": _fn2}, {"set": _fn3}, {"update": _fn4}))
        )
        (records := next)
        return result
        return UNDEFINED

    store = obj({"transaction": _fn1})

    @async_function
    async def _fn5(*_extra):
        return "TEST_PDF"
        return UNDEFINED

    @async_function
    async def _fn6(*_extra):
        pass
        return UNDEFINED

    @async_function
    async def _fn7(grant=UNDEFINED, *_extra):
        update(files, "count", 1, False)
        return obj(
            get(grant, "spec", False),
            {"pageCount": 2},
            {"path": "PRIVATE contract object"},
            {"generation": "1"},
        )
        return UNDEFINED

    files = obj({"count": 0}, {"read": _fn5}, {"cleanup": _fn6}, {"snapshot": _fn7})

    def _fn8(uid=UNDEFINED, token=UNDEFINED, *_extra):
        @async_function
        async def _fn9(*_extra):
            return "TEST_PHOTO"
            return UNDEFINED

        def _fn10(*_extra):
            return get(clock, "value", False)
            return UNDEFINED

        return call(
            createOwnerLifecycleService,
            obj(
                {"store": store},
                {"files": files},
                {"photos": obj({"read": _fn9})},
                {"now": _fn10},
                {
                    "auth": (
                        obj(
                            {"uid": uid},
                            {
                                "token": (
                                    obj(
                                        {
                                            "phone_number": chain_end(
                                                get(
                                                    call(
                                                        get(records, "get", False),
                                                        ("users/" + string(uid) + ""),
                                                    ),
                                                    "phone",
                                                    True,
                                                )
                                            )
                                        },
                                        {
                                            "firebase": obj(
                                                {"sign_in_provider": "phone"}
                                            )
                                        },
                                        {
                                            "auth_time": call(
                                                get(Math, "floor", False),
                                                binary(
                                                    "/",
                                                    get(clock, "value", False),
                                                    1000,
                                                ),
                                            )
                                        },
                                    )
                                    if nullish(_v11 := token)
                                    else _v11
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

    service = _fn8

    def _fn12(*_extra):
        return call(get(records, "get", False), ("ownerProperties/" + string(id) + ""))
        return UNDEFINED

    property = _fn12

    def _fn13(uid=UNDEFINED, *_extra):
        if uid is UNDEFINED:
            uid = "other"
        return call(
            get(call(service, uid), "enquire", False),
            obj(
                {"id": id},
                {"action": "interest"},
                {"name": "TEST consenting tenant"},
                {"household": 3},
                {"work": "TEST workplace"},
                {"moveIn": "2026-11-01"},
            ),
        )
        return UNDEFINED

    interest = _fn13

    def _fn14(path=UNDEFINED, *_extra):
        return call(get(records, "get", False), path)
        return UNDEFINED

    def _fn15(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(records, "set", False), path, value)
        return UNDEFINED

    return obj(
        {"clock": clock},
        {"property": property},
        {"service": service},
        {"upload": upload},
        {"consent": consent},
        {"publish": publish},
        {"interest": interest},
        {"files": files},
        {"get": _fn14},
        {"set": _fn15},
    )
    return UNDEFINED


from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.domain.properties.owner_lifecycle import createOwnerLifecycleService

id = call(get("a", "repeat", False), 64)
contractSpec = obj(
    {"size": 120},
    {"sha256": call(get("b", "repeat", False), 64)},
    {"contentType": "application/pdf"},
)


@async_function
async def _fn16(*_extra):
    flow = call(fixture)
    terms = await resolve(call(get(flow, "upload", False)))
    call(
        get(js_assert, "equal", False),
        get(get(terms, "contract", False), "status", False),
        "ready",
    )
    call(
        get(js_assert, "equal", False),
        get(get(get(terms, "contract", False), "sourceFile", False), "path", False),
        UNDEFINED,
    )
    _v17 = await resolve(call(get(flow, "consent", False)))
    input = get(_v17, "input")
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "property", False)), "status", False),
        "contract_accepted",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    input,
                )
            )
        ),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    input,
                )
            )
        ),
    )
    signed = await resolve(call(get(flow, "upload", False), "signed"))
    call(
        get(js_assert, "equal", False),
        get(get(signed, "contract", False), "status", False),
        "signed",
    )
    call(get(js_assert, "equal", False), get(signed, "status", False), "plan_active")
    call(
        get(js_assert, "equal", False),
        get(get(signed, "feeOffer", False), "status", False),
        "accepted",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(flow, "get", False), ("properties/" + string(id) + "")),
            "activeAgreementId",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(
                            call(get(flow, "service", False), "owner"),
                            "readContract",
                            False,
                        ),
                        obj({"id": id}, {"signed": True}),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST_PDF",
    )
    return UNDEFINED


call(
    test,
    "actual owner contract has private immutable terms, fresh OTP consent, signed original and no automatic money or tenancy",
    _fn16,
)


@async_function
async def _fn18(*_extra):
    flow = call(fixture)
    request = obj(
        {"id": id},
        {"revision": 8},
        {"operationId": call(get("1", "repeat", False), 32)},
        {"kind": "source"},
        {"spec": contractSpec},
        {"reference": "TEST reference"},
        {"originalChecked": True},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "owner"),
                        "beginContract",
                        False,
                    ),
                    request,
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
                        call(get(flow, "service", False), None),
                        "completeContract",
                        False,
                    ),
                    obj({"uploadId": call(get("d", "repeat", False), 64)}),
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
                    get(
                        call(get(flow, "service", False), "admin"),
                        "beginContract",
                        False,
                    ),
                    obj(request, {"originalChecked": False}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (await resolve(call(get(flow, "upload", False))))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "other"),
                        "readContract",
                        False,
                    ),
                    obj({"id": id}),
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
                        call(get(flow, "service", False), "owner"),
                        "readContract",
                        False,
                    ),
                    obj({"id": id}, {"admin": True}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    _v19 = await resolve(call(get(flow, "consent", False)))
    input = get(_v19, "input")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "other"), "change", False),
                    input,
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
                        call(get(flow, "service", False), "admin"),
                        "beginContract",
                        False,
                    ),
                    obj(
                        request,
                        {
                            "revision": get(
                                call(get(flow, "property", False)), "revision", False
                            )
                        },
                        {"kind": "signed"},
                        {"signaturesChecked": True},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "files", False), "count", False),
        1,
    )
    return UNDEFINED


call(
    test,
    "contract processing rejects impersonation, stale revision, same unsigned file, missing evidence and forged consent",
    _fn18,
)


@async_function
async def _fn20(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "upload", False))))
    challenge = await resolve(
        call(
            get(call(get(flow, "service", False), "owner"), "change", False),
            obj(
                {"id": id},
                {
                    "revision": get(
                        call(get(flow, "property", False)), "revision", False
                    )
                },
                {"action": "begin_consent"},
                {"operationId": call(get("3", "repeat", False), 32)},
            ),
        )
    )
    input = obj(
        {"id": id},
        {"revision": get(call(get(flow, "property", False)), "revision", False)},
        {"action": "confirm_consent"},
        {"challengeId": get(challenge, "challengeId", False)},
        {"readTerms": True},
        {"acceptTerms": True},
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    input,
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    assign(get(flow, "clock", False), "value", 2000, "+=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(
                            get(flow, "service", False),
                            "owner",
                            obj(
                                {"phone_number": "+911111111111"},
                                {"trustkeyper_email_otp": True},
                                {"email_verified": True},
                                {"email": "test@example.invalid"},
                                {"trustkeyper_verified_phone": "+911111111111"},
                                {"firebase": obj({"sign_in_provider": "custom"})},
                                {
                                    "auth_time": call(
                                        get(Math, "floor", False),
                                        binary(
                                            "/",
                                            get(
                                                get(flow, "clock", False),
                                                "value",
                                                False,
                                            ),
                                            1000,
                                        ),
                                    )
                                },
                            ),
                        ),
                        "change",
                        False,
                    ),
                    input,
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    changed = call(get(flow, "property", False))
    call(
        get(flow, "set", False),
        ("ownerProperties/" + string(id) + ""),
        obj(
            changed,
            {
                "contract": obj(
                    get(changed, "contract", False),
                    {
                        "sourceFile": obj(
                            get(get(changed, "contract", False), "sourceFile", False),
                            {"sha256": call(get("f", "repeat", False), 64)},
                        )
                    },
                )
            },
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    input,
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "contract OTP binds to the current terms and only an authentication after the challenge counts",
    _fn20,
)


@async_function
async def _fn21(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "upload", False))))
    challenge = await resolve(
        call(
            get(call(get(flow, "service", False), "owner"), "change", False),
            obj(
                {"id": id},
                {
                    "revision": get(
                        call(get(flow, "property", False)), "revision", False
                    )
                },
                {"action": "begin_consent"},
                {"operationId": call(get("3", "repeat", False), 32)},
            ),
        )
    )
    input = obj(
        {"id": id},
        {"revision": get(call(get(flow, "property", False)), "revision", False)},
        {"action": "confirm_consent"},
        {"challengeId": get(challenge, "challengeId", False)},
        {"readTerms": False},
        {"acceptTerms": True},
    )
    assign(get(flow, "clock", False), "value", 2000, "+=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    input,
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    assign(get(flow, "clock", False), "value", 300000, "+=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    obj(input, {"readTerms": True}),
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
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    obj(
                        {"id": id},
                        {
                            "revision": get(
                                call(get(flow, "property", False)), "revision", False
                            )
                        },
                        {"action": "publish_listing"},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    return UNDEFINED


call(test, "expired OTP and unchecked agreement cannot consent or publish", _fn21)


@async_function
async def _fn22(*_extra):
    flow = call(fixture)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "readPublic", False),
                    obj({"id": id}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    (await resolve(call(get(flow, "publish", False))))
    publicData = await resolve(
        call(
            get(call(get(flow, "service", False), None), "readPublic", False),
            obj({"id": id}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(publicData, "title", False),
        "TEST Example apartments",
    )
    call(get(js_assert, "equal", False), get(publicData, "photoCount", False), 1)
    for _item23 in iterable(
        array(["PRIVATE", "ownerUid", "phone", "contract", "candidate", "generation"])
    ):
        value = _item23
        call(
            get(js_assert, "equal", False),
            call(
                get(call(get(JSON, "stringify", False), publicData), "includes", False),
                value,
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
                            call(get(flow, "service", False), None), "readPublic", False
                        ),
                        obj({"id": id}, {"photoIndex": 0}),
                    )
                )
            ),
            "base64",
            False,
        ),
        "TEST_PHOTO",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "readPublic", False),
                    obj({"id": id}, {"photoIndex": 10}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "owner"), "change", False),
                obj(
                    {"id": id},
                    {
                        "revision": get(
                            call(get(flow, "property", False)), "revision", False
                        )
                    },
                    {"action": "pause_listing"},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "readPublic", False),
                    obj({"id": id}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "readPublic", False),
                    obj({"id": id}, {"photoIndex": 0}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "live Firebase listing publishes approved fields and photos only; pause revokes public access",
    _fn22,
)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "publish", False))))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "enquire", False),
                    obj({"id": id}, {"action": "view"}),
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
                    get(call(get(flow, "service", False), "owner"), "enquire", False),
                    obj({"id": id}, {"action": "view"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "other"), "enquire", False),
                obj({"id": id}, {"action": "view"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "other"), "enquire", False),
                obj({"id": id}, {"action": "view"}),
            )
        )
    )
    result = await resolve(call(get(flow, "interest", False)))
    (await resolve(call(get(flow, "interest", False))))
    call(
        get(js_assert, "equal", False),
        get(get(call(get(flow, "property", False)), "listing", False), "views", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(Object, "keys", False),
                get(call(get(flow, "property", False)), "candidates", False),
            ),
            "length",
            False,
        ),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(call(get(flow, "property", False)), "candidates", False),
                get(result, "candidateId", False),
                False,
            ),
            "identityCheck",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(
                call(
                    get(JSON, "stringify", False),
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(flow, "service", False), None),
                                    "readPublic",
                                    False,
                                ),
                                obj({"id": id}),
                            )
                        )
                    ),
                ),
                "includes",
                False,
            ),
            "+912222222222",
        ),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "other"), "enquire", False),
                    obj(
                        {"id": id},
                        {"action": "interest"},
                        {"name": "TEST"},
                        {"household": 0},
                        {"work": "TEST"},
                        {"moveIn": "2026-02-30"},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "tenant interest and views are real verified-phone events, deduplicated, private and bounded",
    _fn24,
)


@async_function
async def _fn25(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "publish", False))))
    _v26 = await resolve(call(get(flow, "interest", False)))
    candidateId = get(_v26, "candidateId")

    def _fn27(uid=UNDEFINED, action=UNDEFINED, extra=UNDEFINED, *_extra):
        if extra is UNDEFINED:
            extra = obj()
        return call(
            get(call(get(flow, "service", False), uid), "change", False),
            obj(
                {"id": id},
                {
                    "revision": get(
                        call(get(flow, "property", False)), "revision", False
                    )
                },
                {"candidateId": candidateId},
                {"action": action},
                extra,
            ),
        )
        return UNDEFINED

    change = _fn27
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(change, "owner", "choose_tenant"),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    change,
                    "owner",
                    "check_tenant",
                    obj({"identityChecked": True}, {"reference": "TEST proof"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                change,
                "admin",
                "check_tenant",
                obj(
                    {"identityChecked": True},
                    {"reference": "TEST identity reviewed with consent"},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    change,
                    "owner",
                    "visit",
                    obj({"day": "2026-10-10"}, {"slot": "10:00–12:00"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                change,
                "owner",
                "visit",
                obj({"day": "2026-10-12"}, {"slot": "10:00–12:00"}),
            )
        )
    )
    revision = get(call(get(flow, "property", False)), "revision", False)
    (await resolve(call(change, "owner", "choose_tenant")))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    obj(
                        {"id": id},
                        {"revision": revision},
                        {"action": "choose_tenant"},
                        {"candidateId": candidateId},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "property", False)), "status", False),
        "tenant_chosen",
    )
    call(
        get(js_assert, "equal", False),
        get(get(call(get(flow, "property", False)), "listing", False), "status", False),
        "paused",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(flow, "get", False), ("properties/" + string(id) + "")),
            "activeAgreementId",
            False,
        ),
        UNDEFINED,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(change, "admin", "link_agreement", obj({"agreementId": "fake"})),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(flow, "set", False),
        "agreements/real-test",
        obj(
            {"propertyId": id},
            {"owners": array([obj({"phone": "+911111111111"})])},
            {"tenants": array([obj({"phone": "+912222222222"})])},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    change, "admin", "link_agreement", obj({"agreementId": "real-test"})
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(flow, "set", False),
        "agreements/real-test",
        obj(
            call(get(flow, "get", False), "agreements/real-test"),
            {"participantUids": array(["owner", "other"])},
            {"status": "cancelled"},
        ),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    change, "admin", "link_agreement", obj({"agreementId": "real-test"})
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(flow, "set", False),
        "agreements/real-test",
        obj(
            call(get(flow, "get", False), "agreements/real-test"), {"status": "signed"}
        ),
    )
    (
        await resolve(
            call(change, "admin", "link_agreement", obj({"agreementId": "real-test"}))
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "property", False)), "agreementId", False),
        "real-test",
    )
    return UNDEFINED


call(
    test,
    "actual identity check, visit, tenant choice and agreement link have revision guards and never fake activation",
    _fn25,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    input = obj(
        {"id": id},
        {"revision": 8},
        {"operationId": call(get("4", "repeat", False), 32)},
        {"kind": "source"},
        {"spec": contractSpec},
        {"reference": "TEST source"},
        {"originalChecked": True},
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), "admin"), "beginContract", False),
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
                        "beginContract",
                        False,
                    ),
                    input,
                )
            )
        ),
        grant,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "admin"),
                        "beginContract",
                        False,
                    ),
                    obj(input, {"reference": "TEST different source"}),
                ),
                obj({"code": "already-exists"}),
            )
        )
    )
    call(
        get(flow, "set", False),
        ("ownerProperties/" + string(id) + ""),
        obj(call(get(flow, "property", False)), {"revision": 9}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(
                        call(get(flow, "service", False), "admin"),
                        "completeContract",
                        False,
                    ),
                    obj({"uploadId": get(grant, "uploadId", False)}),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "files", False), "count", False),
        0,
    )
    call(
        get(flow, "set", False),
        "users/owner",
        obj({"phone": "+911111111111"}, {"roles": array(["owner"])}, {"paused": True}),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    obj(
                        {"id": id},
                        {"revision": 9},
                        {"action": "begin_consent"},
                        {"operationId": call(get("5", "repeat", False), 32)},
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "paused owners and changed contract upload terms are rejected before processing files",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "publish", False))))
    _v30 = await resolve(call(get(flow, "interest", False)))
    candidateId = get(_v30, "candidateId")
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "change", False),
                obj(
                    {"id": id},
                    {
                        "revision": get(
                            call(get(flow, "property", False)), "revision", False
                        )
                    },
                    {"candidateId": candidateId},
                    {"action": "check_tenant"},
                    {"identityChecked": True},
                    {"reference": "TEST actual check"},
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
                        get(
                            call(get(flow, "service", False), "other"), "enquire", False
                        ),
                        obj({"id": id}, {"action": "status"}),
                    )
                )
            ),
            "identityChecked",
            False,
        ),
        True,
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "other"), "enquire", False),
                obj({"id": id}, {"action": "view"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "other"), "enquire", False),
                obj(
                    {"id": id},
                    {"action": "interest"},
                    {"name": "TEST new identity name"},
                    {"household": 3},
                    {"work": "TEST workplace"},
                    {"moveIn": "2026-11-01"},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(call(get(flow, "property", False)), "candidates", False),
                candidateId,
                False,
            ),
            "identityCheck",
            False,
        ),
        None,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), "owner"), "change", False),
                    obj(
                        {"id": id},
                        {
                            "revision": get(
                                call(get(flow, "property", False)), "revision", False
                            )
                        },
                        {"candidateId": candidateId},
                        {"action": "choose_tenant"},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), "owner"), "enquire", False),
                    obj({"id": id}, {"action": "status"}),
                )
            )
        ),
        obj({"received": False}),
    )
    receipt = await resolve(
        call(
            get(call(get(flow, "service", False), "other"), "enquire", False),
            obj({"id": id}, {"action": "status"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(receipt, "name", False),
        "TEST new identity name",
    )
    call(get(js_assert, "equal", False), get(receipt, "identityChecked", False), False)
    call(
        get(js_assert, "equal", False),
        call(
            get(call(get(JSON, "stringify", False), receipt), "includes", False),
            "PRIVATE",
        ),
        False,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "enquire", False),
                    obj({"id": id}, {"action": "status"}),
                ),
                obj({"code": "unauthenticated"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "changing applicant identity details clears the old check and private receipts never expose another applicant",
    _fn29,
)


@async_function
async def _fn31(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "publish", False))))
    _v32 = await resolve(call(get(flow, "interest", False)))
    candidateId = get(_v32, "candidateId")
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "admin"), "change", False),
                obj(
                    {"id": id},
                    {
                        "revision": get(
                            call(get(flow, "property", False)), "revision", False
                        )
                    },
                    {"candidateId": candidateId},
                    {"action": "check_tenant"},
                    {"identityChecked": True},
                    {"reference": "TEST actual check"},
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), "owner"), "change", False),
                obj(
                    {"id": id},
                    {
                        "revision": get(
                            call(get(flow, "property", False)), "revision", False
                        )
                    },
                    {"candidateId": candidateId},
                    {"action": "choose_tenant"},
                ),
            )
        )
    )
    receipt = await resolve(
        call(
            get(call(get(flow, "service", False), "other"), "enquire", False),
            obj({"id": id}, {"action": "status"}),
        )
    )
    call(get(js_assert, "equal", False), get(receipt, "status", False), "chosen")
    call(get(js_assert, "equal", False), get(receipt, "agreementReady", False), False)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), None), "readPublic", False),
                    obj({"id": id}),
                ),
                obj({"code": "not-found"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "selected tenant can retrieve the actual paused-listing receipt without reviving the public listing",
    _fn31,
)
