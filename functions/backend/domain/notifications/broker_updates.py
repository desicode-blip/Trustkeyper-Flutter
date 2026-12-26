"""Python port of broker-updates.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *
from backend.shared.crypto import createHash


def documentSubmittedUpdate(requestId=UNDEFINED, record=UNDEFINED, *_extra):
    id = call(
        get(
            call(
                get(call(createHash, "sha256"), "update", False),
                call(
                    get(JSON, "stringify", False),
                    array(
                        [
                            requestId,
                            get(record, "version", False),
                            get(get(record, "submission", False), "uploadId", False),
                        ]
                    ),
                ),
            ),
            "digest",
            False,
        ),
        "hex",
    )
    paper = get(
        obj(
            {"all": "documents"},
            {"aadhaar": "Aadhaar card"},
            {"pan": "PAN card"},
            {"bank": "bank details"},
            {"linkedin": "LinkedIn profile"},
        ),
        get(record, "type", False),
        False,
    )
    return obj(
        {"id": id},
        {
            "data": obj(
                {"kind": "documents_received"},
                {"brokerUid": get(record, "brokerUid", False)},
                {"requestId": requestId},
                {"requestVersion": get(record, "version", False)},
                {"draftId": get(record, "draftId", False)},
                {"revision": get(record, "revision", False)},
                {"partyId": get(record, "partyId", False)},
                {"role": get(record, "role", False)},
                {
                    "title": (
                        ""
                        + string(get(record, "partyName", False))
                        + " added "
                        + string(paper)
                        + ""
                    )
                },
                {"address": get(record, "address", False)},
                {"atMs": get(get(record, "submission", False), "atMs", False)},
                {"readAt": None},
                {"pushState": "pending"},
                {"pushAcceptedDeviceIds": array([])},
            )
        },
    )
    return UNDEFINED


@async_function
async def deliverBrokerUpdate(
    _arg1=UNDEFINED, brokerUid=UNDEFINED, updateId=UNDEFINED, *_extra
):
    _v2 = _arg1
    store = get(_v2, "store")
    messaging = get(_v2, "messaging")
    _v3 = get(_v2, "now")
    if _v3 is UNDEFINED:
        _v3 = get(Date, "now", False)
    now = _v3
    if truth(
        (
            _v4
            if truth(
                _v4 := unary(
                    "!",
                    call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), brokerUid),
                )
            )
            else unary(
                "!", call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), updateId)
            )
        )
    ):
        raise as_exception(construct(Error, "Invalid update reference"))
    path = "users/" + string(brokerUid) + "/updates/" + string(updateId) + ""

    @async_function
    async def _fn5(transaction=UNDEFINED, *_extra):
        profile = await resolve(
            call(get(transaction, "get", False), ("users/" + string(brokerUid) + ""))
        )
        record = await resolve(call(get(transaction, "get", False), path))
        if truth(
            (
                _v7
                if truth(
                    _v7 := (
                        _v6
                        if truth(_v6 := unary("!", record))
                        else binary("!==", get(record, "brokerUid", False), brokerUid)
                    )
                )
                else binary("!==", get(record, "kind", False), "documents_received")
            )
        ):
            return None
        if truth(
            call(
                get(array(["accepted", "no_devices", "blocked"]), "includes", False),
                get(record, "pushState", False),
            )
        ):
            return None
        if truth(
            (
                _v9
                if truth(
                    _v9 := (
                        _v8
                        if truth(
                            _v8 := unary(
                                "!",
                                chain_end(
                                    call(
                                        get(
                                            get(profile, "roles", True),
                                            "includes",
                                            True,
                                        ),
                                        "broker",
                                    )
                                ),
                            )
                        )
                        else not await broker_approved(transaction, brokerUid, profile)
                    )
                )
                else binary("===", get(profile, "paused", False), True)
            )
        ):
            call(get(transaction, "update", False), path, obj({"pushState": "blocked"}))
            return None
        if truth(
            (
                binary(">", get(record, "pushLeaseUntilMs", False), call(now))
                if truth(
                    _v10 := binary("===", get(record, "pushState", False), "sending")
                )
                else _v10
            )
        ):
            raise as_exception(construct(Error, "Push lease active"))
        call(
            get(transaction, "update", False),
            path,
            obj(
                {"pushState": "sending"},
                {"pushLeaseUntilMs": binary("+", call(now), 120000)},
            ),
        )
        return record
        return UNDEFINED

    update = await resolve(call(get(store, "transaction", False), _fn5))
    if truth(unary("!", update)):
        return UNDEFINED
    try:
        accepted = construct(
            Set,
            (
                array([])
                if nullish(_v11 := get(update, "pushAcceptedDeviceIds", False))
                else _v11
            ),
        )

        def _fn12(device=UNDEFINED, *_extra):
            return (
                unary("!", call(get(accepted, "has", False), get(device, "id", False)))
                if truth(
                    _v17 := (
                        binary(
                            ">",
                            get(device, "updatedAtMs", False),
                            binary("-", call(now), binary("*", 30, 86400000)),
                        )
                        if truth(
                            _v16 := (
                                binary(
                                    "<=",
                                    get(get(device, "token", False), "length", False),
                                    4096,
                                )
                                if truth(
                                    _v15 := (
                                        binary(
                                            ">=",
                                            get(
                                                get(device, "token", False),
                                                "length",
                                                False,
                                            ),
                                            20,
                                        )
                                        if truth(
                                            _v14 := (
                                                binary(
                                                    "===",
                                                    unary(
                                                        "typeof",
                                                        get(device, "token", False),
                                                    ),
                                                    "string",
                                                )
                                                if truth(
                                                    _v13 := binary(
                                                        "===",
                                                        get(device, "enabled", False),
                                                        True,
                                                    )
                                                )
                                                else _v13
                                            )
                                        )
                                        else _v14
                                    )
                                )
                                else _v15
                            )
                        )
                        else _v16
                    )
                )
                else _v17
            )
            return UNDEFINED

        devices = call(
            get(
                (await resolve(call(get(store, "devices", False), brokerUid))),
                "filter",
                False,
            ),
            _fn12,
        )
        if truth(binary("===", get(devices, "length", False), 0)):
            (
                await resolve(
                    call(
                        get(store, "update", False),
                        path,
                        obj(
                            {
                                "pushState": (
                                    "accepted"
                                    if truth(get(accepted, "size", False))
                                    else "no_devices"
                                )
                            },
                            {"pushLeaseUntilMs": 0},
                        ),
                    )
                )
            )
            return UNDEFINED

        def _fn18(device=UNDEFINED, *_extra):
            return get(device, "token", False)
            return UNDEFINED

        result = await resolve(
            call(
                get(messaging, "sendEachForMulticast", False),
                obj(
                    {"tokens": call(get(devices, "map", False), _fn18)},
                    {
                        "notification": obj(
                            {"title": "TrustKeyper · documents received"},
                            {
                                "body": "Documents were uploaded. Open TrustKeyper to review them."
                            },
                        )
                    },
                    {
                        "data": obj(
                            {"kind": "broker_update"},
                            {"brokerUid": brokerUid},
                            {"updateId": updateId},
                        )
                    },
                    {
                        "android": obj(
                            {"priority": "high"},
                            {"notification": obj({"tag": updateId})},
                        )
                    },
                ),
            )
        )
        retry = False
        if truth(
            (
                _v19
                if truth(
                    _v19 := unary(
                        "!",
                        call(
                            get(Array, "isArray", False),
                            get(result, "responses", False),
                        ),
                    )
                )
                else binary(
                    "!==",
                    get(get(result, "responses", False), "length", False),
                    get(devices, "length", False),
                )
            )
        ):
            raise as_exception(construct(Error, "Incomplete push response"))
        for _item20 in iterable(
            call(get(get(result, "responses", False), "entries", False))
        ):
            _v21 = _item20
            index = get(_v21, 0)
            response = get(_v21, 1)
            device = get(devices, index, False)
            if truth(get(response, "success", False)):
                call(get(accepted, "add", False), get(device, "id", False))
            else:
                if truth(
                    call(
                        get(
                            array(
                                [
                                    "messaging/registration-token-not-registered",
                                    "messaging/invalid-registration-token",
                                ]
                            ),
                            "includes",
                            False,
                        ),
                        chain_end(get(get(response, "error", False), "code", True)),
                    )
                ):
                    (
                        await resolve(
                            call(
                                get(store, "disableDevice", False),
                                brokerUid,
                                get(device, "id", False),
                            )
                        )
                    )
                else:
                    (retry := True)
        (
            await resolve(
                call(
                    get(store, "update", False),
                    path,
                    obj(
                        {
                            "pushState": (
                                "retry"
                                if truth(retry)
                                else (
                                    "accepted"
                                    if truth(get(accepted, "size", False))
                                    else "no_devices"
                                )
                            )
                        },
                        {"pushAcceptedDeviceIds": array([Spread(accepted)])},
                        {"pushLeaseUntilMs": 0},
                        {"pushAttemptedAtMs": call(now)},
                    ),
                )
            )
        )
        if truth(retry):
            raise as_exception(construct(Error, "Push delivery needs retry"))
    except Exception as error:
        (
            await resolve(
                call(
                    get(store, "update", False),
                    path,
                    obj({"pushState": "retry"}, {"pushLeaseUntilMs": 0}),
                )
            )
        )
        raise as_exception(error)
    return UNDEFINED
