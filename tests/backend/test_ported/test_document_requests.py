"""Python port of test/document-requests.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    clock = 1000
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
                array(
                    [
                        "users/broker/draftProgress/test",
                        obj(
                            {"brokerUid": "broker"},
                            {
                                "draft": obj(
                                    {"revision": 0},
                                    {"propertyAddress": "TEST ONLY Property 101"},
                                    {
                                        "owners": array(
                                            [
                                                obj(
                                                    {"id": "owner-1"},
                                                    {"name": "Test Owner"},
                                                    {"phone": "+911111111111"},
                                                    {"email": ""},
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
                                                )
                                            ]
                                        )
                                    },
                                )
                            },
                        ),
                    ]
                ),
            ]
        ),
    )
    snapshot = obj(
        {"aadhaarFront": obj({"path": "front"})}, {"aadhaarBack": obj({"path": "back"})}
    )
    failed = False

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        nonlocal data
        next = call(structuredClone, data)
        written = False

        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            call(
                get(js_assert, "equal", False),
                written,
                False,
                "Firestore reads must precede writes",
            )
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

    def _fn5(path=UNDEFINED, *_extra):
        return call(get(data, "get", False), path)
        return UNDEFINED

    def _fn6(path=UNDEFINED, value=UNDEFINED, *_extra):
        return call(get(data, "set", False), path, value)
        return UNDEFINED

    def _fn7(*_extra):
        def _fn8(_arg9=UNDEFINED, *_extra):
            _v10 = _arg9
            path = get(_v10, 0)
            return call(get(path, "startsWith", False), "users/broker/updates/")
            return UNDEFINED

        def _fn11(_arg12=UNDEFINED, *_extra):
            _v13 = _arg12
            value = get(_v13, 1)
            return value
            return UNDEFINED

        return call(
            get(call(get(array([Spread(data)]), "filter", False), _fn8), "map", False),
            _fn11,
        )
        return UNDEFINED

    def _fn14(delta=UNDEFINED, *_extra):
        nonlocal clock
        return (clock := binary("+", clock, delta))
        return UNDEFINED

    def _fn15(value=UNDEFINED, *_extra):
        nonlocal snapshot
        return (snapshot := value)
        return UNDEFINED

    def _fn16(value=UNDEFINED, *_extra):
        nonlocal failed
        return (failed := value)
        return UNDEFINED

    def _fn17(auth=UNDEFINED, *_extra):
        def _fn18(*_extra):
            return clock
            return UNDEFINED

        def _fn19(*_extra):
            return call(get(call(randomBytes, 32), "toString", False), "base64url")
            return UNDEFINED

        def _fn20(*_extra):
            nonlocal sequence
            return "event-" + string((sequence := binary("+", sequence, 1))) + ""
            return UNDEFINED

        @async_function
        async def _fn21(*_extra):
            if truth(failed):
                raise as_exception(construct(Error, "fixture unavailable"))
            return snapshot
            return UNDEFINED

        return call(
            createDocumentRequestService,
            obj(
                {"store": store},
                {"auth": auth},
                {"now": _fn18},
                {"nonce": _fn19},
                {"eventId": _fn20},
                {"files": obj({"snapshot": _fn21})},
            ),
        )
        return UNDEFINED

    return obj(
        {"get": _fn5},
        {"set": _fn6},
        {"notices": _fn7},
        {"advance": _fn14},
        {"snapshot": _fn15},
        {"fail": _fn16},
        {"service": _fn17},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.shared.crypto import randomBytes
from backend.domain.documents.document_requests import createDocumentRequestService
from backend.domain.notifications.broker_updates import documentSubmittedUpdate

input = obj(
    {"draftId": "test"},
    {"revision": 1},
    {"partyId": "owner-1"},
    {"type": "aadhaar"},
    {"operationId": "first"},
)
broker = obj(
    {"uid": "broker"},
    {
        "token": obj(
            {"firebase": obj({"sign_in_provider": "phone"})},
            {"phone_number": "+919999999999"},
        )
    },
)
owner = obj(
    {"uid": "owner"},
    {
        "token": obj(
            {"firebase": obj({"sign_in_provider": "phone"})},
            {"phone_number": "+911111111111"},
        )
    },
)


@async_function
async def _fn22(*_extra):
    flow = call(fixture)
    link = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    for _item23 in iterable(array(["WhatsApp", "SMS", "Email"])):
        channel = _item23
        call(get(flow, "advance", False), 1000)
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(link, {"action": "shared"}, {"channel": channel}),
                )
            )
        )
        record = call(
            get(flow, "get", False),
            ("brokerDocumentRequests/" + string(get(link, "requestId", False)) + ""),
        )
        call(get(js_assert, "equal", False), get(record, "channel", False), channel)
        call(
            get(js_assert, "equal", False),
            get(record, "sharedAtMs", False),
            binary("+", 1000, binary("*", get(record, "shareCount", False), 1000)),
        )
        call(
            get(js_assert, "equal", False),
            get(record, "delivery", False),
            "broker_reported_not_provider_confirmed",
        )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "record", False),
                    obj(link, {"action": "shared"}, {"channel": "SMS"}),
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
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(link, {"action": "shared"}, {"channel": "pretend"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "sharing persists the chosen channel, broker-only confirmation and resend clock",
    _fn22,
)


@async_function
async def _fn24(*_extra):
    flow = call(fixture)
    link = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "all"}),
        )
    )
    before = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), link)
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(link, {"action": "paper_taken_over"}, {"paper": "pan"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(link, {"uploadId": get(before, "uploadId", False)}),
                ),
            )
        )
    )
    invitation = await resolve(
        call(get(call(get(flow, "service", False), owner), "read", False), link)
    )
    call(
        get(js_assert, "deepEqual", False),
        get(invitation, "slots", False),
        array(["aadhaarFront", "aadhaarBack", "bankProof"]),
    )
    grant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), link)
    )
    call(
        get(js_assert, "deepEqual", False),
        get(grant, "slots", False),
        get(invitation, "slots", False),
    )

    def _fn25(kind=UNDEFINED, *_extra):
        return array([kind, obj({"path": kind})])
        return UNDEFINED

    call(
        get(flow, "snapshot", False),
        call(
            get(Object, "fromEntries", False),
            call(get(get(grant, "slots", False), "map", False), _fn25),
        ),
    )
    received = await resolve(
        call(
            get(call(get(flow, "service", False), owner), "complete", False),
            obj(link, {"uploadId": get(grant, "uploadId", False)}),
        )
    )
    call(get(js_assert, "equal", False), get(received, "status", False), "added")
    call(
        get(js_assert, "equal", False),
        get(get(get(received, "submission", False), "files", False), "pan", False),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "notices", False)), "length", False),
        1,
    )
    return UNDEFINED


call(
    test,
    "property agent takeover closes one bundle paper, cancels racing uploads and preserves other requests",
    _fn24,
)


@async_function
async def _fn26(*_extra):
    flow = call(fixture)
    link = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "all"}),
        )
    )
    grant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), link)
    )

    def _fn27(kind=UNDEFINED, *_extra):
        return array([kind, obj({"path": kind})])
        return UNDEFINED

    call(
        get(flow, "snapshot", False),
        call(
            get(Object, "fromEntries", False),
            call(get(get(grant, "slots", False), "map", False), _fn27),
        ),
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), owner), "complete", False),
                obj(link, {"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    saved = call(
        structuredClone,
        get(
            call(
                get(flow, "get", False),
                (
                    "brokerDocumentRequests/"
                    + string(get(link, "requestId", False))
                    + ""
                ),
            ),
            "submission",
            False,
        ),
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(link, {"action": "paper_deleted"}, {"paper": "aadhaar"}),
            )
        )
    )
    result = await resolve(
        call(get(call(get(flow, "service", False), owner), "read", False), link)
    )
    call(
        get(js_assert, "deepEqual", False),
        get(result, "slots", False),
        array(["pan", "bankProof"]),
    )
    call(get(js_assert, "equal", False), get(result, "status", False), "added")
    call(get(js_assert, "deepEqual", False), get(result, "submission", False), saved)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "begin", False), link
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(link, {"action": "paper_deleted"}, {"paper": "pan"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(link, {"action": "paper_deleted"}, {"paper": "bank"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "read", False), link
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "deleting a received bundle paper keeps immutable files and other uploaded papers",
    _fn26,
)


@async_function
async def _fn28(*_extra):
    flow = call(fixture)
    link = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "all"}),
        )
    )
    oldGrant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), link)
    )
    path = "brokerDocumentRequests/" + string(get(link, "requestId", False)) + ""
    call(
        get(flow, "set", False),
        path,
        obj(call(get(flow, "get", False), path), {"status": "finalizing"}),
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(link, {"action": "paper_taken_over"}, {"paper": "pan"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), path), "status", False),
        "seen",
    )
    nextGrant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), link)
    )
    call(
        get(js_assert, "notEqual", False),
        get(nextGrant, "uploadId", False),
        get(oldGrant, "uploadId", False),
    )
    call(
        get(js_assert, "deepEqual", False),
        get(nextGrant, "slots", False),
        array(["aadhaarFront", "aadhaarBack", "bankProof"]),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(link, {"uploadId": get(oldGrant, "uploadId", False)}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "takeover cancels a finalizing grant without blocking the remaining bundle papers",
    _fn28,
)


@async_function
async def _fn29(*_extra):
    flow = call(fixture)
    link = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "record", False),
                    obj(link, {"action": "paper_deleted"}, {"paper": "aadhaar"}),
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
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(link, {"action": "paper_deleted"}, {"paper": "pan"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "create", False),
                obj(input, {"operationId": "new"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(
                        {"requestId": get(link, "requestId", False)},
                        {"version": get(link, "version", False)},
                        {"action": "paper_deleted"},
                        {"paper": "aadhaar"},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "paper closure rejects wrong property agents, unrelated scopes and changed request versions",
    _fn29,
)


@async_function
async def _fn30(*_extra):
    for _item31 in iterable(array(["", "rjh", "1", "402", "A", "22/B", "घर"])):
        address = _item31
        flow = call(fixture)
        path = "users/broker/draftProgress/test"
        progress = call(get(flow, "get", False), path)
        call(
            get(flow, "set", False),
            path,
            obj(
                progress,
                {
                    "draft": obj(
                        get(progress, "draft", False), {"propertyAddress": address}
                    )
                },
            ),
        )
        link = await resolve(
            call(get(call(get(flow, "service", False), broker), "create", False), input)
        )
        call(
            get(js_assert, "equal", False),
            get(
                (
                    await resolve(
                        call(
                            get(call(get(flow, "service", False), None), "read", False),
                            link,
                        )
                    )
                ),
                "address",
                False,
            ),
            address,
        )
    flow = call(fixture)
    path = "users/broker/draftProgress/test"
    progress = call(get(flow, "get", False), path)
    call(
        get(flow, "set", False),
        path,
        obj(
            progress,
            {"draft": obj(get(progress, "draft", False), {"propertyAddress": "   "})},
        ),
    )
    link = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), None), "read", False),
                        link,
                    )
                )
            ),
            "address",
            False,
        ),
        "",
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "notices", False)), "length", False),
        0,
    )
    return UNDEFINED


call(
    test, "document invitations accept blank labels and arbitrary property names", _fn30
)


@async_function
async def _fn32(*_extra):
    flow = call(fixture)
    tenant = obj(
        {"uid": "tenant"},
        {
            "token": obj(
                {"firebase": obj({"sign_in_provider": "phone"})},
                {"phone_number": "+912222222222"},
            )
        },
    )
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"partyId": "tenant-1"}, {"type": "linkedin"}),
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "begin", False),
                    obj(
                        created,
                        {"linkedInDetails": obj({"url": "linkedin.com/in/test"})},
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
                    get(call(get(flow, "service", False), broker), "create", False),
                    obj(input, {"type": "linkedin"}),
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
                    get(call(get(flow, "service", False), tenant), "begin", False),
                    obj(
                        created,
                        {"linkedInDetails": obj({"url": "example.com/in/test"})},
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), tenant), "begin", False),
            obj(
                created,
                {
                    "linkedInDetails": obj(
                        {"url": "linkedin.com/in/test-person/?tracking=remove"}
                    )
                },
            ),
        )
    )
    call(get(js_assert, "deepEqual", False), get(grant, "paths", False), obj())
    call(get(flow, "snapshot", False), obj())
    received = await resolve(
        call(
            get(call(get(flow, "service", False), tenant), "complete", False),
            obj(created, {"uploadId": get(grant, "uploadId", False)}),
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(get(received, "submission", False), "linkedInDetails", False),
        obj({"url": "https://www.linkedin.com/in/test-person"}, {"skipped": False}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "notices", False)), "length", False),
        1,
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), None), "read", False),
                        created,
                    )
                )
            ),
            "submission",
            False,
        ),
        UNDEFINED,
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(created, {"action": "paper_deleted"}, {"paper": "linkedin"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), tenant), "read", False),
                    created,
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "optional tenant LinkedIn is phone-protected, URL-normalized and sends a property agent update",
    _fn32,
)


@async_function
async def _fn33(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"partyId": "tenant-1"}, {"type": "linkedin"}),
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "record", False),
                    obj(
                        created,
                        {"action": "linkedin_added"},
                        {"linkedInDetails": obj({"skipped": True})},
                    ),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(
                    created,
                    {"action": "linkedin_added"},
                    {"linkedInDetails": obj({"skipped": True})},
                ),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            get(
                call(
                    get(flow, "get", False),
                    (
                        "brokerDocumentRequests/"
                        + string(get(created, "requestId", False))
                        + ""
                    ),
                ),
                "submission",
                False,
            ),
            "linkedInDetails",
            False,
        ),
        obj({"skipped": True}, {"url": ""}),
    )
    changed = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(
                input,
                {"partyId": "tenant-1"},
                {"type": "linkedin"},
                {"operationId": "changed"},
            ),
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(
                        created,
                        {"action": "linkedin_added"},
                        {"linkedInDetails": obj({"skipped": True})},
                    ),
                ),
                obj({"code": "failed-precondition"}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(
                    changed,
                    {"action": "linkedin_added"},
                    {"linkedInDetails": obj({"url": "linkedin.com/in/changed"})},
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(
                    call(
                        get(flow, "get", False),
                        (
                            "brokerDocumentRequests/"
                            + string(get(changed, "requestId", False))
                            + ""
                        ),
                    ),
                    "submission",
                    False,
                ),
                "linkedInDetails",
                False,
            ),
            "url",
            False,
        ),
        "https://www.linkedin.com/in/changed",
    )
    return UNDEFINED


call(
    test,
    "property agent can save or skip LinkedIn but other users cannot impersonate the agent",
    _fn33,
)


@async_function
async def _fn34(*_extra):
    flow = call(fixture)
    tenant = obj(
        {"uid": "tenant"},
        {
            "token": obj(
                {"firebase": obj({"sign_in_provider": "phone"})},
                {"phone_number": "+912222222222"},
            )
        },
    )
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"partyId": "tenant-1"}, {"type": "all"}),
        )
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), tenant), "begin", False),
            obj(
                created, {"linkedInDetails": obj({"url": "linkedin.com/in/test-only"})}
            ),
        )
    )

    def _fn35(kind=UNDEFINED, *_extra):
        return array([kind, obj({"path": kind})])
        return UNDEFINED

    call(
        get(flow, "snapshot", False),
        call(
            get(Object, "fromEntries", False),
            call(get(get(grant, "slots", False), "map", False), _fn35),
        ),
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), tenant), "complete", False),
                obj(created, {"uploadId": get(grant, "uploadId", False)}),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(created, {"action": "paper_deleted"}, {"paper": "linkedin"}),
            )
        )
    )
    record = call(
        get(flow, "get", False),
        ("brokerDocumentRequests/" + string(get(created, "requestId", False)) + ""),
    )
    call(get(js_assert, "equal", False), get(record, "status", False), "added")
    call(
        get(js_assert, "equal", False),
        get(
            get(get(record, "closedPapers", False), "linkedin", False), "action", False
        ),
        "paper_deleted",
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(Object, "keys", False),
                get(get(record, "submission", False), "files", False),
            ),
            "length",
            False,
        ),
        4,
    )
    call(
        get(js_assert, "deepEqual", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), tenant), "read", False),
                        created,
                    )
                )
            ),
            "slots",
            False,
        ),
        array(["aadhaarFront", "aadhaarBack", "pan", "bankProof"]),
    )
    return UNDEFINED


call(
    test,
    "deleting optional LinkedIn from a bundle preserves every required document scope",
    _fn34,
)


@async_function
async def _fn36(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "all"}),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), None), "read", False),
                        created,
                    )
                )
            ),
            "submission",
            False,
        ),
        UNDEFINED,
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), broker), "begin", False),
                    created,
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    grant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), created)
    )
    call(
        get(js_assert, "deepEqual", False),
        get(grant, "slots", False),
        array(["aadhaarFront", "aadhaarBack", "pan", "bankProof"]),
    )

    def _fn37(kind=UNDEFINED, *_extra):
        return array([kind, obj({"path": kind})])
        return UNDEFINED

    call(
        get(flow, "snapshot", False),
        call(
            get(Object, "fromEntries", False),
            call(get(get(grant, "slots", False), "map", False), _fn37),
        ),
    )
    received = await resolve(
        call(
            get(call(get(flow, "service", False), owner), "complete", False),
            obj(created, {"uploadId": get(grant, "uploadId", False)}),
        )
    )
    call(get(js_assert, "equal", False), get(received, "status", False), "added")
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(Object, "keys", False),
                get(get(received, "submission", False), "files", False),
            ),
            "length",
            False,
        ),
        4,
    )
    return UNDEFINED


call(
    test,
    "bundle link grants all four document pages without recipient app profile",
    _fn36,
)


@async_function
async def _fn38(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "all"}),
        )
    )
    bankDetails = obj(
        {"method": "bank"},
        {"name": "Test Owner"},
        {"bank": "TEST bank"},
        {"accountType": "savings"},
        {"accountNumber": "123456789012"},
        {"ifsc": "SBIN0001234"},
        {"verified": True},
        {"untrusted": "ignored"},
    )
    grant = await resolve(
        call(
            get(call(get(flow, "service", False), owner), "begin", False),
            obj(created, {"bankDetails": bankDetails}),
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        get(grant, "slots", False),
        array(["aadhaarFront", "aadhaarBack", "pan"]),
    )

    def _fn39(kind=UNDEFINED, *_extra):
        return array([kind, obj({"path": kind})])
        return UNDEFINED

    call(
        get(flow, "snapshot", False),
        call(
            get(Object, "fromEntries", False),
            call(get(get(grant, "slots", False), "map", False), _fn39),
        ),
    )
    received = await resolve(
        call(
            get(call(get(flow, "service", False), owner), "complete", False),
            obj(
                created,
                {"uploadId": get(grant, "uploadId", False)},
                {"bankDetails": obj({"method": "upi"}, {"upiId": "attacker@bank"})},
            ),
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(get(received, "submission", False), "bankDetails", False),
            "accountNumber",
            False,
        ),
        get(bankDetails, "accountNumber", False),
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(get(received, "submission", False), "bankDetails", False),
            "verified",
            False,
        ),
        False,
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(get(received, "submission", False), "bankDetails", False),
            "untrusted",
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
                        get(call(get(flow, "service", False), None), "read", False),
                        created,
                    )
                )
            ),
            "submission",
            False,
        ),
        UNDEFINED,
    )
    return UNDEFINED


call(
    test,
    "typed bank details are server validated, scoped, private and never marked bank verified",
    _fn38,
)


@async_function
async def _fn40(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"type": "bank"}),
        )
    )
    for _item41 in iterable(
        array(
            [
                obj({"method": "upi"}, {"upiId": "invalid"}),
                obj({"method": "bank"}, {"accountNumber": "1"}),
                obj({"method": "upi"}, {"upiId": "valid@bank"}, {"verified": True}),
            ]
        )
    ):
        bankDetails = _item41
        if truth(binary("===", get(bankDetails, "upiId", False), "valid@bank")):
            grant = await resolve(
                call(
                    get(call(get(flow, "service", False), owner), "begin", False),
                    obj(created, {"bankDetails": bankDetails}),
                )
            )
            call(
                get(js_assert, "deepEqual", False),
                get(grant, "slots", False),
                array([]),
            )
            call(get(flow, "snapshot", False), obj())
            received = await resolve(
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(created, {"uploadId": get(grant, "uploadId", False)}),
                )
            )
            call(
                get(js_assert, "equal", False),
                get(
                    get(get(received, "submission", False), "bankDetails", False),
                    "verified",
                    False,
                ),
                False,
            )
        else:
            (
                await resolve(
                    call(
                        get(js_assert, "rejects", False),
                        call(
                            get(
                                call(get(flow, "service", False), owner), "begin", False
                            ),
                            obj(created, {"bankDetails": bankDetails}),
                        ),
                        obj({"code": "invalid-argument"}),
                    )
                )
            )
    aadhaar = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "begin", False),
                    obj(
                        aadhaar,
                        {
                            "bankDetails": obj(
                                {"method": "upi"}, {"upiId": "valid@bank"}
                            )
                        },
                    ),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "invalid bank details and bank details injected into Aadhaar-only link are rejected before grants",
    _fn40,
)


@async_function
async def _fn42(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    call(
        get(js_assert, "equal", False),
        get(get(created, "token", False), "length", False),
        108,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "brokerDocumentRequests/"
                    + string(get(created, "requestId", False))
                    + ""
                ),
            ),
            "token",
            False,
        ),
        UNDEFINED,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "documentRequestSecrets/"
                    + string(get(created, "requestId", False))
                    + ""
                ),
            ),
            "token",
            False,
        ),
        get(created, "token", False),
    )
    invitation = await resolve(
        call(get(call(get(flow, "service", False), None), "read", False), created)
    )
    call(get(js_assert, "equal", False), get(invitation, "verified", False), False)
    call(
        get(js_assert, "equal", False), get(invitation, "submission", False), UNDEFINED
    )
    call(get(js_assert, "equal", False), get(invitation, "status", False), "created")
    seen = await resolve(
        call(get(call(get(flow, "service", False), owner), "read", False), created)
    )
    call(get(js_assert, "equal", False), get(seen, "verified", False), True)
    call(get(js_assert, "equal", False), get(seen, "status", False), "seen")
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "brokerDocumentRequests/"
                    + string(get(created, "requestId", False))
                    + ""
                ),
            ),
            "recipientUid",
            False,
        ),
        "owner",
    )
    return UNDEFINED


call(
    test,
    "scoped private links expose no files before phone proof and never require a recipient profile",
    _fn42,
)


@async_function
async def _fn43(*_extra):
    for _item44 in iterable(array([None, obj({"uid": "other"})])):
        auth = _item44
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(call(fixture), "service", False), auth),
                            "create",
                            False,
                        ),
                        input,
                    ),
                )
            )
        )
    for _item45 in iterable(
        array([obj({"approvalStatus": "pending"}), obj({"paused": True})])
    ):
        changes = _item45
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
                        get(call(get(flow, "service", False), broker), "create", False),
                        input,
                    ),
                    obj({"code": "permission-denied"}),
                )
            )
        )
    for _item46 in iterable(
        array(
            [
                obj({"partyId": "../owner"}),
                obj({"type": "everything"}),
                obj({"revision": 0}),
                obj({"operationId": ""}),
            ]
        )
    ):
        change = _item46
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(call(fixture), "service", False), broker),
                            "create",
                            False,
                        ),
                        obj(input, change),
                    ),
                    obj({"code": "invalid-argument"}),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "unapproved, paused and cross-broker creation and invalid identifiers are denied",
    _fn43,
)


@async_function
async def _fn47(*_extra):
    flow = call(fixture)
    original = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), broker), "create", False),
                        input,
                    )
                )
            ),
            "token",
            False,
        ),
        get(original, "token", False),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), broker), "create", False),
                        obj(input, {"operationId": "remind"}, {"remind": True}),
                    )
                )
            ),
            "token",
            False,
        ),
        get(original, "token", False),
    )
    newer = await resolve(
        call(
            get(call(get(flow, "service", False), broker), "create", False),
            obj(input, {"operationId": "resend"}),
        )
    )
    call(
        get(js_assert, "notEqual", False),
        get(newer, "token", False),
        get(original, "token", False),
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "read", False),
                    original,
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(
                        {"requestId": get(original, "requestId", False)},
                        {"version": get(original, "version", False)},
                        {"action": "shared"},
                    ),
                ),
                obj({"code": "aborted"}),
            )
        )
    )
    call(get(flow, "advance", False), binary("*", 7, 86400000))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "read", False), newer
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), broker), "create", False),
                    obj(input, {"remind": True}, {"operationId": "expired"}),
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "operation retries and reminders preserve a token; resend rotates and expires the old capability",
    _fn47,
)


@async_function
async def _fn48(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    for _item49 in iterable(
        array(
            [
                None,
                broker,
                obj(
                    owner,
                    {
                        "token": obj(
                            get(owner, "token", False),
                            {"firebase": obj({"sign_in_provider": "custom"})},
                        )
                    },
                ),
            ]
        )
    ):
        auth = _item49
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), auth), "begin", False),
                        created,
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
                    get(call(get(flow, "service", False), owner), "record", False),
                    obj(created, {"action": "shared"}),
                ),
                obj({"code": "permission-denied"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "brokerDocumentRequests/"
                    + string(get(created, "requestId", False))
                    + ""
                ),
            ),
            "status",
            False,
        ),
        "created",
    )
    return UNDEFINED


call(
    test,
    "anonymous, wrong phone and non-phone credentials cannot obtain upload grants or mark shared",
    _fn48,
)


@async_function
async def _fn50(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    grant = await resolve(
        call(get(call(get(flow, "service", False), owner), "begin", False), created)
    )
    call(
        get(js_assert, "deepEqual", False),
        get(grant, "slots", False),
        array(["aadhaarFront", "aadhaarBack"]),
    )
    call(get(flow, "snapshot", False), obj({"aadhaarFront": obj({"path": "front"})}))
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(created, {"uploadId": get(grant, "uploadId", False)}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(
                get(flow, "get", False),
                (
                    "brokerDocumentRequests/"
                    + string(get(created, "requestId", False))
                    + ""
                ),
            ),
            "status",
            False,
        ),
        "seen",
    )

    def _fn51(record=UNDEFINED, *_extra):
        return (
            "users/broker/updates/"
            + string(
                get(
                    call(
                        documentSubmittedUpdate,
                        get(created, "requestId", False),
                        record,
                    ),
                    "id",
                    False,
                )
            )
            + ""
        )
        return UNDEFINED

    updatePath = _fn51
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "notices", False)), "length", False),
        0,
    )
    call(get(flow, "fail", False), True)
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(created, {"uploadId": get(grant, "uploadId", False)}),
                ),
            )
        )
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "notices", False)), "length", False),
        0,
    )
    call(get(flow, "fail", False), False)
    call(
        get(flow, "snapshot", False),
        obj(
            {"aadhaarFront": obj({"path": "front"})},
            {"aadhaarBack": obj({"path": "back"})},
        ),
    )
    result = await resolve(
        call(
            get(call(get(flow, "service", False), owner), "complete", False),
            obj(created, {"uploadId": get(grant, "uploadId", False)}),
        )
    )
    call(get(js_assert, "equal", False), get(result, "status", False), "added")
    call(
        get(js_assert, "equal", False),
        get(get(result, "submission", False), "verified", False),
        False,
    )
    path = call(
        updatePath,
        call(
            get(flow, "get", False),
            ("brokerDocumentRequests/" + string(get(created, "requestId", False)) + ""),
        ),
    )
    notice = call(get(flow, "get", False), path)
    call(
        get(js_assert, "equal", False), get(notice, "kind", False), "documents_received"
    )
    call(get(js_assert, "equal", False), get(notice, "partyId", False), "owner-1")
    call(get(js_assert, "equal", False), get(notice, "role", False), "owner")
    call(
        get(js_assert, "equal", False),
        get(notice, "requestId", False),
        get(created, "requestId", False),
    )
    call(
        get(js_assert, "equal", False),
        get(notice, "title", False),
        "Test Owner added Aadhaar card",
    )
    call(get(js_assert, "equal", False), get(notice, "phone", False), UNDEFINED)
    call(get(js_assert, "equal", False), get(notice, "token", False), UNDEFINED)
    call(get(flow, "set", False), path, obj(notice, {"readAt": 123}))
    call(
        get(js_assert, "equal", False),
        get(get(result, "submission", False), "addedByName", False),
        "Test Owner",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), owner), "complete", False),
                    obj(created, {"uploadId": get(grant, "uploadId", False)}),
                )
            )
        ),
        result,
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(flow, "get", False), path), "readAt", False),
        123,
        "idempotent completion must not reset an already read notice",
    )
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "begin", False),
                    created,
                ),
            )
        )
    )
    (
        await resolve(
            call(
                get(call(get(flow, "service", False), broker), "record", False),
                obj(
                    {"requestId": get(created, "requestId", False)},
                    {"version": get(created, "version", False)},
                    {"action": "unclear"},
                    {"reason": "Back page is not readable."},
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
                        get(call(get(flow, "service", False), owner), "read", False),
                        created,
                    )
                )
            ),
            "reason",
            False,
        ),
        "Back page is not readable.",
    )
    call(
        get(js_assert, "notEqual", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), owner), "begin", False),
                        created,
                    )
                )
            ),
            "uploadId",
            False,
        ),
        get(grant, "uploadId", False),
    )
    return UNDEFINED


call(
    test,
    "finalization requires both pages, fails safely and confirms exactly one immutable submission",
    _fn50,
)


@async_function
async def _fn52(*_extra):
    for _item53 in iterable(
        array(["phone", "name", "remove", "revision", "pause", "closed"])
    ):
        change = _item53
        flow = call(fixture)
        created = await resolve(
            call(get(call(get(flow, "service", False), broker), "create", False), input)
        )
        draft = get(
            call(get(flow, "get", False), "users/broker/draftProgress/test"),
            "draft",
            False,
        )
        if truth(binary("===", change, "phone")):
            assign(
                get(get(draft, "owners", False), 0, False),
                "phone",
                "+912222222222",
                "=",
            )
        if truth(binary("===", change, "name")):
            assign(
                get(get(draft, "owners", False), 0, False), "name", "Other Owner", "="
            )
        if truth(binary("===", change, "remove")):
            assign(draft, "owners", array([]), "=")
        if truth(binary("===", change, "revision")):
            assign(draft, "revision", 1, "=")
        if truth(binary("===", change, "pause")):
            assign(call(get(flow, "get", False), "users/broker"), "paused", True, "=")
        if truth(binary("===", change, "closed")):
            call(
                get(flow, "set", False),
                "agreements/test",
                obj(
                    draft,
                    {"brokerUid": "broker"},
                    {"revision": 1},
                    {"status": "signed"},
                ),
            )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), owner), "read", False),
                        created,
                    ),
                )
            )
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), owner), "begin", False),
                        created,
                    ),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "identity edits, property agent pause, removed people, new revisions and closed agreements invalidate links",
    _fn52,
)


@async_function
async def _fn54(*_extra):
    flow = call(fixture)
    created = await resolve(
        call(get(call(get(flow, "service", False), broker), "create", False), input)
    )
    draft = get(
        call(get(flow, "get", False), "users/broker/draftProgress/test"), "draft", False
    )
    call(
        get(flow, "set", False),
        "agreements/test",
        obj(
            call(structuredClone, draft),
            {"brokerUid": "broker"},
            {"revision": 1},
            {"status": "draft"},
        ),
    )
    call(
        get(js_assert, "equal", False),
        get(
            (
                await resolve(
                    call(
                        get(call(get(flow, "service", False), owner), "read", False),
                        created,
                    )
                )
            ),
            "verified",
            False,
        ),
        True,
    )
    pending = get(
        call(get(flow, "get", False), "users/broker/draftProgress/test"), "draft", False
    )
    assign(pending, "revision", 1, "=")
    assign(get(get(pending, "owners", False), 0, False), "phone", "+912222222222", "=")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(call(get(flow, "service", False), owner), "read", False),
                    created,
                ),
            )
        )
    )
    return UNDEFINED


call(
    test,
    "saving the exact agreement keeps a link usable; an unsaved changed identity invalidates it",
    _fn54,
)


@async_function
async def _fn55(*_extra):
    flow = call(fixture)
    tenant = obj(
        {"uid": "tenant"},
        {
            "token": obj(
                {"phone_number": "+912222222222"},
                {"firebase": obj({"sign_in_provider": "phone"})},
            )
        },
    )
    for _item56 in iterable(
        array([array(["pan", "pan"]), array(["bank", "bankProof"])])
    ):
        _v57 = _item56
        type = get(_v57, 0)
        slot = get(_v57, 1)
        created = await resolve(
            call(
                get(call(get(flow, "service", False), broker), "create", False),
                obj(input, {"type": type}, {"partyId": "tenant-1"}),
            )
        )
        grant = await resolve(
            call(
                get(call(get(flow, "service", False), tenant), "begin", False), created
            )
        )
        call(
            get(js_assert, "deepEqual", False),
            get(grant, "slots", False),
            array([slot]),
        )
        call(get(flow, "snapshot", False), obj({slot: obj({"path": slot})}))
        call(get(flow, "advance", False), 600001)
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(
                            call(get(flow, "service", False), tenant), "complete", False
                        ),
                        obj(created, {"uploadId": get(grant, "uploadId", False)}),
                    ),
                )
            )
        )
        (
            await resolve(
                call(
                    get(call(get(flow, "service", False), broker), "record", False),
                    obj(
                        {"requestId": get(created, "requestId", False)},
                        {"version": get(created, "version", False)},
                        {"action": "revoked"},
                    ),
                )
            )
        )
        (
            await resolve(
                call(
                    get(js_assert, "rejects", False),
                    call(
                        get(call(get(flow, "service", False), tenant), "read", False),
                        created,
                    ),
                )
            )
        )
    return UNDEFINED


call(
    test,
    "tenant, PAN and bank links grant only their exact paper; grants time out and revoked links fail",
    _fn55,
)
