"""Python port of test/broker-updates.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(*_extra):
    data = construct(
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
                        path,
                        obj(
                            {"brokerUid": "broker"},
                            {"kind": "documents_received"},
                            {"pushState": "pending"},
                        ),
                    ]
                ),
            ]
        ),
    )
    devices = array(
        [
            obj(
                {"id": "first"},
                {"token": "TEST_ONLY_device_token_first"},
                {"enabled": True},
                {"updatedAtMs": 1000},
            ),
            obj(
                {"id": "second"},
                {"token": "TEST_ONLY_device_token_second"},
                {"enabled": True},
                {"updatedAtMs": 1000},
            ),
        ]
    )
    sent = array([])
    disabled = array([])

    def _fn1(*_extra):
        return obj({"success": True})
        return UNDEFINED

    responses = call(get(devices, "map", False), _fn1)

    @async_function
    async def _fn2(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn3(reference=UNDEFINED, *_extra):
            return call(get(data, "get", False), reference)
            return UNDEFINED

        def _fn4(reference=UNDEFINED, values=UNDEFINED, *_extra):
            return call(
                get(data, "set", False),
                reference,
                obj(call(get(data, "get", False), reference), values),
            )
            return UNDEFINED

        return call(handler, obj({"get": _fn3}, {"update": _fn4}))
        return UNDEFINED

    @async_function
    async def _fn5(*_extra):
        return devices
        return UNDEFINED

    @async_function
    async def _fn6(reference=UNDEFINED, values=UNDEFINED, *_extra):
        return call(
            get(data, "set", False),
            reference,
            obj(call(get(data, "get", False), reference), values),
        )
        return UNDEFINED

    @async_function
    async def _fn7(_=UNDEFINED, id=UNDEFINED, *_extra):
        call(get(disabled, "push", False), id)

        def _fn8(device=UNDEFINED, *_extra):
            return binary("===", get(device, "id", False), id)
            return UNDEFINED

        assign(call(get(devices, "find", False), _fn8), "enabled", False, "=")
        return UNDEFINED

    store = obj(
        {"transaction": _fn2},
        {"devices": _fn5},
        {"update": _fn6},
        {"disableDevice": _fn7},
    )

    @async_function
    async def _fn9(message=UNDEFINED, *_extra):
        call(get(sent, "push", False), message)
        return obj({"responses": responses})
        return UNDEFINED

    messaging = obj({"sendEachForMulticast": _fn9})

    def _fn10(value=UNDEFINED, *_extra):
        nonlocal responses
        return (responses := value)
        return UNDEFINED

    def _fn11(*_extra):
        def _fn12(*_extra):
            return 2000
            return UNDEFINED

        return call(
            deliverBrokerUpdate,
            obj({"store": store}, {"messaging": messaging}, {"now": _fn12}),
            "broker",
            updateId,
        )
        return UNDEFINED

    return obj(
        {"data": data},
        {"devices": devices},
        {"sent": sent},
        {"disabled": disabled},
        {"responses": _fn10},
        {"send": _fn11},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.notifications.broker_updates import deliverBrokerUpdate, documentSubmittedUpdate

updateId = call(get("a", "repeat", False), 64)
path = "users/broker/updates/" + string(updateId) + ""


def _fn13(*_extra):
    record = obj(
        {"type": "all"},
        {"brokerUid": "broker"},
        {"partyName": "TEST Tenant"},
        {"role": "tenant"},
        {"partyId": "tenant-2"},
        {"draftId": "draft"},
        {"revision": 3},
        {"version": 2},
        {"address": "TEST Property"},
        {"token": "PRIVATE"},
        {"phone": "PRIVATE"},
        {
            "submission": obj(
                {"uploadId": "upload"},
                {"atMs": 1000},
                {"bankDetails": obj({"accountNumber": "PRIVATE"})},
            )
        },
    )
    update = call(documentSubmittedUpdate, "request", record)
    call(
        get(js_assert, "deepEqual", False),
        call(documentSubmittedUpdate, "request", record),
        update,
    )
    call(
        get(js_assert, "equal", False),
        get(get(update, "data", False), "title", False),
        "TEST Tenant added documents",
    )
    call(
        get(js_assert, "equal", False),
        get(get(update, "data", False), "partyId", False),
        "tenant-2",
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(call(get(JSON, "stringify", False), update), "includes", False),
            "PRIVATE",
        ),
        False,
    )
    call(
        get(js_assert, "notEqual", False),
        get(
            call(
                documentSubmittedUpdate,
                "request",
                obj(record, {"submission": obj({"uploadId": "replacement"})}),
            ),
            "id",
            False,
        ),
        get(update, "id", False),
    )
    return UNDEFINED


call(
    test,
    "upload notices are deterministic, owner/tenant scoped and contain no document or bank secrets",
    _fn13,
)


@async_function
async def _fn14(*_extra):
    flow = call(fixture)
    (await resolve(call(get(flow, "send", False))))
    (await resolve(call(get(flow, "send", False))))
    call(
        get(js_assert, "equal", False),
        get(get(flow, "sent", False), "length", False),
        1,
    )
    call(
        get(js_assert, "deepEqual", False),
        get(get(get(flow, "sent", False), 0, False), "data", False),
        obj({"kind": "broker_update"}, {"brokerUid": "broker"}, {"updateId": updateId}),
    )
    call(
        get(js_assert, "equal", False),
        get(
            get(
                get(get(get(flow, "sent", False), 0, False), "android", False),
                "notification",
                False,
            ),
            "tag",
            False,
        ),
        updateId,
    )
    call(
        get(js_assert, "equal", False),
        call(
            get(
                get(
                    get(get(get(flow, "sent", False), 0, False), "notification", False),
                    "body",
                    False,
                ),
                "includes",
                False,
            ),
            "TEST Tenant",
        ),
        False,
    )
    return UNDEFINED


call(
    test,
    "push has generic lock-screen text and retried event never repeats accepted delivery",
    _fn14,
)


@async_function
async def _fn15(*_extra):
    flow = call(fixture)
    call(
        get(flow, "responses", False),
        array(
            [
                obj({"success": True}),
                obj(
                    {"success": False},
                    {"error": obj({"code": "messaging/internal-error"})},
                ),
            ]
        ),
    )
    (
        await resolve(
            call(get(js_assert, "rejects", False), call(get(flow, "send", False)))
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "data", False), "get", False), path), "pushState", False
        ),
        "retry",
    )
    call(get(flow, "responses", False), array([obj({"success": True})]))
    (await resolve(call(get(flow, "send", False))))
    call(
        get(js_assert, "deepEqual", False),
        get(get(get(flow, "sent", False), 1, False), "tokens", False),
        array(["TEST_ONLY_device_token_second"]),
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "data", False), "get", False), path), "pushState", False
        ),
        "accepted",
    )
    return UNDEFINED


call(test, "transient failures retry only unaccepted devices", _fn15)


@async_function
async def _fn16(*_extra):
    flow = call(fixture)
    call(
        get(flow, "responses", False),
        array(
            [
                obj(
                    {"success": False},
                    {
                        "error": obj(
                            {"code": "messaging/registration-token-not-registered"}
                        )
                    },
                ),
                obj({"success": True}),
            ]
        ),
    )
    (await resolve(call(get(flow, "send", False))))
    call(
        get(js_assert, "deepEqual", False),
        get(flow, "disabled", False),
        array(["first"]),
    )
    paused = call(fixture)
    call(
        get(get(paused, "data", False), "set", False),
        "users/broker",
        obj(
            {"roles": array(["broker"])},
            {"approvalStatus": "approved"},
            {"paused": True},
        ),
    )
    (await resolve(call(get(paused, "send", False))))
    call(
        get(js_assert, "equal", False),
        get(get(paused, "sent", False), "length", False),
        0,
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(paused, "data", False), "get", False), path),
            "pushState",
            False,
        ),
        "blocked",
    )
    empty = call(fixture)
    call(get(get(empty, "devices", False), "splice", False), 0)
    (await resolve(call(get(empty, "send", False))))
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(empty, "data", False), "get", False), path), "pushState", False
        ),
        "no_devices",
    )
    call(
        get(js_assert, "ok", False),
        call(get(get(empty, "data", False), "get", False), path),
    )
    return UNDEFINED


call(
    test,
    "invalid tokens are disabled; paused property agents and stale devices receive no push but keep inbox",
    _fn16,
)


@async_function
async def _fn17(*_extra):
    flow = call(fixture)
    call(
        get(get(flow, "data", False), "set", False),
        path,
        obj(
            call(get(get(flow, "data", False), "get", False), path),
            {"pushState": "sending"},
            {"pushLeaseUntilMs": 2001},
        ),
    )
    (
        await resolve(
            call(get(js_assert, "rejects", False), call(get(flow, "send", False)))
        )
    )
    call(
        get(js_assert, "equal", False),
        get(get(flow, "sent", False), "length", False),
        0,
    )
    call(
        get(get(flow, "data", False), "set", False),
        path,
        obj(
            call(get(get(flow, "data", False), "get", False), path),
            {"pushLeaseUntilMs": 0},
        ),
    )
    call(get(flow, "responses", False), array([]))
    (
        await resolve(
            call(get(js_assert, "rejects", False), call(get(flow, "send", False)))
        )
    )
    call(
        get(js_assert, "equal", False),
        get(
            call(get(get(flow, "data", False), "get", False), path), "pushState", False
        ),
        "retry",
    )
    return UNDEFINED


call(
    test,
    "active lease and incomplete gateway responses fail safely rather than reporting success",
    _fn17,
)
