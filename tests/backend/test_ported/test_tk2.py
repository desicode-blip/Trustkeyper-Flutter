"""Python port of test/tk2.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def fixture(visit=UNDEFINED, code=UNDEFINED, *_extra):
    if visit is UNDEFINED:
        visit = obj(
            {"brokerUid": "broker"},
            {"customerUid": "tenant"},
            {"status": "booked"},
            {"at": at},
        )
    if code is UNDEFINED:
        code = "4821"
    data = construct(
        Map,
        array(
            [
                array(["tk2Visits/v1", visit]),
                array(["tk2Visits/v1/secret/code", obj({"code": code})]),
            ]
        ),
    )

    @async_function
    async def _fn1(handler=UNDEFINED, *_extra):
        @async_function
        async def _fn2(path=UNDEFINED, *_extra):
            return call(get(data, "get", False), path)
            return UNDEFINED

        def _fn3(path=UNDEFINED, values=UNDEFINED, *_extra):
            return call(
                get(data, "set", False),
                path,
                obj(call(get(data, "get", False), path), values),
            )
            return UNDEFINED

        return call(handler, obj({"get": _fn2}, {"update": _fn3}))
        return UNDEFINED

    store = obj({"transaction": _fn1})
    nowMs = binary("+", at, 60000)

    def _fn4(*_extra):
        return nowMs
        return UNDEFINED

    def _fn5(ms=UNDEFINED, *_extra):
        nonlocal nowMs
        (nowMs := binary("+", nowMs, ms))
        return UNDEFINED

    return obj(
        {"data": data},
        {"service": call(createTk2Service, obj({"store": store}, {"now": _fn4}))},
        {"advance": _fn5},
    )
    return UNDEFINED


from test_ported.support import test
from test_ported.support import assertions as js_assert
from backend.domain.tk2.tk2 import createTk2Service, tk2CheckCode, CODE_WINDOW_MS

at = 1800000000000


def _fn6(*_extra):
    visit = obj({"status": "booked"}, {"at": at})
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": visit},
                {"secret": obj({"code": "1234"})},
                {"code": " 1234 "},
                {"nowMs": at},
            ),
        ),
        None,
    )
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": visit},
                {"secret": obj({"code": "1234"})},
                {"code": "1235"},
                {"nowMs": at},
            ),
        ),
        "wrong",
    )
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": visit},
                {"secret": obj({"code": "1234"})},
                {"code": "1234"},
                {"nowMs": binary("+", binary("+", at, CODE_WINDOW_MS), 1)},
            ),
        ),
        "window",
    )
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": visit},
                {"secret": obj({"code": "1234"})},
                {"code": "1234"},
                {"nowMs": binary("-", binary("-", at, CODE_WINDOW_MS), 1)},
            ),
        ),
        "window",
    )
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": obj(visit, {"status": "cancelled"})},
                {"secret": obj({"code": "1234"})},
                {"code": "1234"},
                {"nowMs": at},
            ),
        ),
        "wrong",
    )
    call(
        get(js_assert, "equal", False),
        call(
            tk2CheckCode,
            obj(
                {"visit": visit}, {"secret": UNDEFINED}, {"code": "1234"}, {"nowMs": at}
            ),
        ),
        "wrong",
    )
    return UNDEFINED


call(test, "code check: right code inside 24 h only, booked visits only", _fn6)


@async_function
async def _fn7(*_extra):
    _v8 = call(fixture)
    data = get(_v8, "data")
    service = get(_v8, "service")
    (
        await resolve(
            call(
                get(js_assert, "rejects", False),
                call(
                    get(service, "confirmVisit", False),
                    None,
                    obj({"visitId": "v1"}, {"code": "4821"}),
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
                    get(service, "confirmVisit", False),
                    obj({"uid": "tenant"}),
                    obj({"visitId": "v1"}, {"code": "4821"}),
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
                    get(service, "confirmVisit", False),
                    obj({"uid": "broker"}),
                    obj({"visitId": "../x"}, {"code": "4821"}),
                ),
                obj({"code": "invalid-argument"}),
            )
        )
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    obj({"uid": "broker"}),
                    obj({"visitId": "v1"}, {"code": "0000"}),
                )
            )
        ),
        obj({"result": "wrong"}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(data, "get", False), "tk2Visits/v1"), "status", False),
        "booked",
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    obj({"uid": "broker"}),
                    obj({"visitId": "v1"}, {"code": "4821"}),
                )
            )
        ),
        obj({"result": "done"}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(data, "get", False), "tk2Visits/v1"), "status", False),
        "done",
    )
    doneAt = get(call(get(data, "get", False), "tk2Visits/v1"), "doneAt", False)
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    obj({"uid": "broker"}),
                    obj({"visitId": "v1"}, {"code": "4821"}),
                )
            )
        ),
        obj({"result": "done"}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(data, "get", False), "tk2Visits/v1"), "doneAt", False),
        doneAt,
    )
    return UNDEFINED


call(test, "only the property agent of the visit can confirm; success marks it done", _fn7)


@async_function
async def _fn9(*_extra):
    _v10 = call(fixture)
    advance = get(_v10, "advance")
    data = get(_v10, "data")
    service = get(_v10, "service")
    broker = obj({"uid": "broker"})
    attempt = 0
    while truth(binary("<", attempt, 4)):
        call(
            get(js_assert, "deepEqual", False),
            (
                await resolve(
                    call(
                        get(service, "confirmVisit", False),
                        broker,
                        obj({"visitId": "v1"}, {"code": "0000"}),
                    )
                )
            ),
            obj({"result": "wrong"}),
        )
        update_local(attempt, (attempt := binary("+", attempt, 1)))
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    broker,
                    obj({"visitId": "v1"}, {"code": "0000"}),
                )
            )
        ),
        obj({"result": "locked"}),
    )
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    broker,
                    obj({"visitId": "v1"}, {"code": "4821"}),
                )
            )
        ),
        obj({"result": "locked"}),
    )
    call(
        get(js_assert, "equal", False),
        get(call(get(data, "get", False), "tk2Visits/v1"), "status", False),
        "booked",
    )
    call(advance, binary("*", binary("*", 15, 60), 1000))
    call(
        get(js_assert, "deepEqual", False),
        (
            await resolve(
                call(
                    get(service, "confirmVisit", False),
                    broker,
                    obj({"visitId": "v1"}, {"code": "4821"}),
                )
            )
        ),
        obj({"result": "done"}),
    )
    return UNDEFINED


call(test, "wrong visit codes lock confirmation until the cooldown expires", _fn9)
