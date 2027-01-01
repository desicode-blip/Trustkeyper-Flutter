"""Python port of tk2.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.domain.accounts.broker_access import broker_approved
from backend.domain.payments import visit_policy
from backend.domain.notifications.reminders import queue_visit
from backend.domain.payments.visit_payments import completion_fields
from backend.domain.payments.finance.visit_bridge import enqueue_earned_visit


class Tk2Error(DomainError):
    pass


CODE_WINDOW_MS = binary("*", binary("*", binary("*", 24, 60), 60), 1000)
MAX_FAILED_CODES = 5
CODE_LOCK_MS = binary("*", binary("*", 15, 60), 1000)


def tk2CheckCode(_arg3=UNDEFINED, *_extra):
    _v4 = _arg3
    visit = get(_v4, "visit")
    secret = get(_v4, "secret")
    code = get(_v4, "code")
    nowMs = get(_v4, "nowMs")
    if truth(
        (
            _v8
            if truth(
                _v8 := (
                    _v6
                    if truth(
                        _v6 := (
                            _v5
                            if truth(_v5 := unary("!", visit))
                            else binary("!==", get(visit, "status", False), "booked")
                        )
                    )
                    else unary("!", secret)
                )
            )
            else binary(
                "!==",
                call(
                    get(
                        call(String, ("" if nullish(_v7 := code) else _v7)),
                        "trim",
                        False,
                    )
                ),
                get(secret, "code", False),
            )
        )
    ):
        return "wrong"
    if truth(
        binary(
            ">",
            call(get(Math, "abs", False), binary("-", nowMs, get(visit, "at", False))),
            CODE_WINDOW_MS,
        )
    ):
        return "window"
    return None
    return UNDEFINED


def createTk2Service(_arg9=UNDEFINED, *_extra):
    _v10 = _arg9
    store = get(_v10, "store")
    _v11 = get(_v10, "now")

    def _fn12(*_extra):
        return call(get(Date, "now", False))
        return UNDEFINED

    if _v11 is UNDEFINED:
        _v11 = _fn12
    now = _v11

    @async_function
    async def confirmVisit(auth=UNDEFINED, data=UNDEFINED, *_extra):
        uid = chain_end(get(auth, "uid", True))
        visitId = chain_end(get(data, "visitId", True))
        if truth(unary("!", uid)):
            raise as_exception(construct(Tk2Error, "unauthenticated", "Log in again."))
        if truth(
            (
                _v13
                if truth(_v13 := binary("!==", unary("typeof", visitId), "string"))
                else unary(
                    "!",
                    call(
                        get(Regex("^[A-Za-z0-9_-]{1,64}$", ""), "test", False), visitId
                    ),
                )
            )
        ):
            raise as_exception(
                construct(Tk2Error, "invalid-argument", "Unknown visit.")
            )
        code = (
            call(get(get(data, "code", False), "trim", False))
            if truth(
                binary(
                    "===", unary("typeof", chain_end(get(data, "code", True))), "string"
                )
            )
            else ""
        )
        if truth(unary("!", call(get(Regex("^[0-9]{4}$", ""), "test", False), code))):
            raise as_exception(
                construct(
                    Tk2Error, "invalid-argument", "Enter the four-digit visit code."
                )
            )

        @async_function
        async def _fn14(tx=UNDEFINED, *_extra):
            visitPath = "tk2Visits/" + string(visitId) + ""
            visit = await resolve(call(get(tx, "get", False), visitPath))
            if truth(
                (
                    _v15
                    if truth(_v15 := unary("!", visit))
                    else binary("!==", get(visit, "brokerUid", False), uid)
                )
            ):
                raise as_exception(
                    construct(Tk2Error, "permission-denied", "This is not your visit.")
                )
            if getattr(tx, "requires_live_bank", False) is True:
                if not await broker_approved(tx, uid, await tx.get("users/" + uid)):
                    raise Tk2Error("permission-denied", "Complete property agent and bank verification in Payments.")
            nowMs = call(now)
            if truth(binary("===", get(visit, "status", False), "done")):
                return obj({"result": "done"})
            if visit.get("brokerAbsence") == "reported":
                raise Tk2Error("failed-precondition", "This visit is under review.")
            if truth(binary("!==", get(visit, "status", False), "booked")):
                return obj({"result": "wrong"})
            if truth(
                (
                    _v17
                    if truth(
                        _v17 := (
                            _v16
                            if truth(
                                _v16 := binary(
                                    "!==",
                                    unary("typeof", get(visit, "at", False)),
                                    "number",
                                )
                            )
                            else unary(
                                "!",
                                call(
                                    get(Number, "isFinite", False),
                                    get(visit, "at", False),
                                ),
                            )
                        )
                    )
                    else binary(
                        ">",
                        call(
                            get(Math, "abs", False),
                            binary("-", nowMs, get(visit, "at", False)),
                        ),
                        CODE_WINDOW_MS,
                    )
                )
            ):
                return obj({"result": "window"})
            if truth(
                binary(
                    ">",
                    (
                        0
                        if nullish(_v18 := get(visit, "codeLockUntil", False))
                        else _v18
                    ),
                    nowMs,
                )
            ):
                return obj({"result": "locked"})
            secret = await resolve(
                call(get(tx, "get", False), ("" + string(visitPath) + "/secret/code"))
            )
            result = call(
                tk2CheckCode,
                obj(
                    {"visit": visit},
                    {"secret": secret},
                    {"code": code},
                    {"nowMs": nowMs},
                ),
            )
            if truth(binary("===", result, None)):
                adjustment = {}
                if visit.get("allocationPolicy") == visit_policy.POLICY:
                    adjustment = await visit_policy.penalty(tx, visit, "done", nowMs)
                earned = {**adjustment, **completion_fields({**visit, **adjustment})}
                call(
                    get(tx, "update", False),
                    visitPath,
                    obj(
                        {"status": "done"},
                        earned,
                        {"doneAt": nowMs},
                        {"failedCodes": 0},
                        {"codeLockUntil": 0},
                    ),
                )
                completed = {**visit, **earned, "status": "done"}
                enqueue_earned_visit(tx, visitId, completed, nowMs)
                if visit.get("allocationPolicy") == visit_policy.POLICY:
                    queue_visit(tx, visitId, completed, nowMs)
            else:
                if truth(binary("===", result, "wrong")):
                    failedCodes = (
                        1
                        if truth(get(visit, "codeLockUntil", False))
                        else binary(
                            "+",
                            (
                                0
                                if nullish(_v19 := get(visit, "failedCodes", False))
                                else _v19
                            ),
                            1,
                        )
                    )
                    codeLockUntil = (
                        binary("+", nowMs, CODE_LOCK_MS)
                        if truth(binary(">=", failedCodes, MAX_FAILED_CODES))
                        else 0
                    )
                    call(
                        get(tx, "update", False),
                        visitPath,
                        obj(
                            {"failedCodes": failedCodes},
                            {"codeLockUntil": codeLockUntil},
                        ),
                    )
                    if truth(codeLockUntil):
                        return obj({"result": "locked"})
            return obj({"result": ("done" if nullish(_v20 := result) else _v20)})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn14)
        return UNDEFINED

    return obj({"confirmVisit": confirmVisit})
    return UNDEFINED
