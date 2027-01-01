"""Python port of agreement-approvals.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *


def requireValue(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(ApprovalError, code, message))
    return UNDEFINED


def matches(first=UNDEFINED, second=UNDEFINED, *_extra):
    return (
        call(
            timingSafeEqual,
            call(get(Buffer, "from", False), first, "hex"),
            call(get(Buffer, "from", False), second, "hex"),
        )
        if truth(
            _v4 := (
                call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), second)
                if truth(
                    _v3 := (
                        call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), first)
                        if truth(
                            _v2 := (
                                binary("===", unary("typeof", second), "string")
                                if truth(
                                    _v1 := binary(
                                        "===", unary("typeof", first), "string"
                                    )
                                )
                                else _v1
                            )
                        )
                        else _v2
                    )
                )
                else _v3
            )
        )
        else _v4
    )
    return UNDEFINED


def changedFields(previous=UNDEFINED, current=UNDEFINED, *_extra):
    if truth(unary("!", previous)):
        return array([])

    def _fn5(key=UNDEFINED, *_extra):
        return (
            unary(
                "!",
                call(
                    get(array(["templateVersion", "signable"]), "includes", False), key
                ),
            )
            if truth(
                _v6 := binary(
                    "!==",
                    call(get(JSON, "stringify", False), get(previous, key, False)),
                    call(get(JSON, "stringify", False), get(current, key, False)),
                )
            )
            else _v6
        )
        return UNDEFINED

    return call(get(call(get(Object, "keys", False), current), "filter", False), _fn5)
    return UNDEFINED


from backend.shared.crypto import createHash, randomBytes, randomUUID, timingSafeEqual
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.agreements.agreement_review import reviewSnapshot


class ApprovalError(DomainError):
    pass


def _fn7(value=UNDEFINED, *_extra):
    return call(
        get(
            call(get(call(createHash, "sha256"), "update", False), value),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


hash = _fn7


def _fn8(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), value)
        if truth(_v9 := binary("===", unary("typeof", value), "string"))
        else _v9
    )
    return UNDEFINED


safe = _fn8
lifetime = binary("*", 7, 86400000)
categories = array(
    [
        "Rent or deposit",
        "Dates",
        "Names or details",
        "Rules · lock-in, notice",
        "Brokerage",
        "Other",
    ]
)


def _fn10(agreementId=UNDEFINED, revision=UNDEFINED, *_extra):
    return call(
        hash, call(get(JSON, "stringify", False), array([agreementId, revision]))
    )
    return UNDEFINED


approvalRoundId = _fn10


def _fn11(snapshot=UNDEFINED, *_extra):
    return call(hash, call(get(JSON, "stringify", False), snapshot))
    return UNDEFINED


approvalDigest = _fn11


def createAgreementApprovalService(_arg12=UNDEFINED, *_extra):
    _v13 = _arg12
    store = get(_v13, "store")
    auth = get(_v13, "auth")
    _v14 = get(_v13, "now")
    if _v14 is UNDEFINED:
        _v14 = get(Date, "now", False)
    now = _v14
    _v15 = get(_v13, "nonce")

    def _fn16(*_extra):
        return call(get(call(randomBytes, 32), "toString", False), "base64url")
        return UNDEFINED

    if _v15 is UNDEFINED:
        _v15 = _fn16
    nonce = _v15
    _v17 = get(_v13, "eventId")
    if _v17 is UNDEFINED:
        _v17 = randomUUID
    eventId = _v17

    @async_function
    async def current(
        transaction=UNDEFINED, agreementId=UNDEFINED, revision=UNDEFINED, *_extra
    ):
        agreement = await resolve(
            call(
                get(transaction, "get", False),
                ("agreements/" + string(agreementId) + ""),
            )
        )
        call(
            requireValue,
            (
                call(
                    get(
                        array(
                            [
                                "draft",
                                "review_requested",
                                "under_review",
                                "reviewed",
                                "signed_copy_received",
                            ]
                        ),
                        "includes",
                        False,
                    ),
                    get(agreement, "status", False),
                )
                if truth(
                    _v18 := binary(
                        "===", chain_end(get(agreement, "revision", True)), revision
                    )
                )
                else _v18
            ),
            "This agreement changed or is unavailable. Ask the property agent for a new link.",
        )
        broker = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(agreement, "brokerUid", False)) + ""),
            )
        )
        call(
            requireValue,
            (
                binary("!==", get(broker, "paused", False), True)
                if truth(
                    _v20 := (
                        await broker_approved(transaction, get(agreement, "brokerUid", False), broker, actor=auth)
                        if truth(
                            _v19 := chain_end(
                                call(
                                    get(get(broker, "roles", True), "includes", True),
                                    "broker",
                                )
                            )
                        )
                        else _v19
                    )
                )
                else _v20
            ),
            "The property agent cannot share this agreement right now.",
            "permission-denied",
        )
        return obj(
            {"agreement": agreement},
            {"broker": broker},
            {"snapshot": call(reviewSnapshot, agreement)},
        )
        return UNDEFINED

    def audit(
        transaction=UNDEFINED,
        agreementId=UNDEFINED,
        action=UNDEFINED,
        metadata=UNDEFINED,
        *_extra,
    ):
        if metadata is UNDEFINED:
            metadata = obj()
        call(
            get(transaction, "set", False),
            (
                "agreements/"
                + string(agreementId)
                + "/events/"
                + string(call(eventId))
                + ""
            ),
            obj(
                {"action": action},
                {"actorUid": get(auth, "uid", False)},
                {"createdAtMs": call(now)},
                metadata,
            ),
        )
        return UNDEFINED

    @async_function
    async def enabled(transaction=UNDEFINED, *_extra):
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Verify your phone first.",
            "unauthenticated",
        )
        profile = await resolve(
            call(
                get(transaction, "get", False),
                ("users/" + string(get(auth, "uid", False)) + ""),
            )
        )
        call(
            requireValue,
            binary("!==", chain_end(get(profile, "paused", True)), True),
            "This account is paused. Contact support.",
            "permission-denied",
        )
        return UNDEFINED

    @async_function
    async def active(transaction=UNDEFINED, token=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(Regex("^[a-f0-9]{64}\\.[\\w-]{43}$", ""), "test", False), token
                )
                if truth(_v21 := binary("===", unary("typeof", token), "string"))
                else _v21
            ),
            "This link is incomplete. Ask the property agent for a new link.",
        )
        id = call(get(token, "slice", False), 0, 64)
        invitation = await resolve(
            call(
                get(transaction, "get", False),
                ("agreementInvitations/" + string(id) + ""),
            )
        )
        call(
            requireValue,
            (
                binary(">", get(invitation, "expiresAtMs", False), call(now))
                if truth(
                    _v23 := (
                        call(
                            matches,
                            get(invitation, "tokenHash", False),
                            call(hash, token),
                        )
                        if truth(_v22 := invitation)
                        else _v22
                    )
                )
                else _v23
            ),
            "This link expired or was replaced. Ask the property agent for a new link.",
        )
        context = await resolve(
            call(
                current,
                transaction,
                get(invitation, "agreementId", False),
                get(invitation, "revision", False),
            )
        )
        call(
            requireValue,
            call(
                matches,
                get(invitation, "digest", False),
                call(approvalDigest, get(context, "snapshot", False)),
            ),
            "The agreement changed. Read and reply to the new version.",
        )
        round = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "agreementApprovalRounds/"
                    + string(get(invitation, "roundId", False))
                    + ""
                ),
            )
        )
        call(
            requireValue,
            (
                chain_end(
                    get(
                        get(round, "replies", False),
                        get(invitation, "partyId", False),
                        True,
                    )
                )
                if truth(
                    _v25 := (
                        call(
                            matches,
                            get(round, "digest", False),
                            get(invitation, "digest", False),
                        )
                        if truth(_v24 := round)
                        else _v24
                    )
                )
                else _v25
            ),
            "This approval version is unavailable. Ask the property agent for a new link.",
        )

        def _fn26(person=UNDEFINED, *_extra):
            return binary(
                "===", get(person, "id", False), get(invitation, "partyId", False)
            )
            return UNDEFINED

        party = call(
            get(
                array(
                    [
                        Spread(get(get(context, "snapshot", False), "owners", False)),
                        Spread(get(get(context, "snapshot", False), "tenants", False)),
                    ]
                ),
                "find",
                False,
            ),
            _fn26,
        )
        call(
            requireValue,
            binary(
                "===",
                chain_end(get(party, "phone", True)),
                get(invitation, "phone", False),
            ),
            "The contact changed. Ask the property agent for a new link.",
        )
        return obj(
            {"id": id},
            {"invitation": invitation},
            {"round": round},
            {"party": party},
            context,
        )
        return UNDEFINED

    def proof(invitation=UNDEFINED, *_extra):
        return call(
            Boolean,
            (
                binary(
                    "===", call(verifiedPhone, auth), get(invitation, "phone", False)
                )
                if truth(_v27 := chain_end(get(auth, "uid", True)))
                else _v27
            ),
        )
        return UNDEFINED

    def result(context=UNDEFINED, verified=UNDEFINED, *_extra):
        _v28 = context
        id = get(_v28, "id")
        invitation = get(_v28, "invitation")
        round = get(_v28, "round")
        snapshot = get(_v28, "snapshot")
        broker = get(_v28, "broker")
        party = get(_v28, "party")
        output = obj(
            {"invitationId": id},
            {"role": get(invitation, "role", False)},
            {
                "phoneMasked": (
                    "+91 ••••••"
                    + string(
                        call(
                            get(get(invitation, "phone", False), "slice", False),
                            unary("-", 4),
                        )
                    )
                    + ""
                )
            },
            {
                "brokerName": (
                    _v29
                    if truth(
                        _v29 := chain_end(
                            call(get(get(broker, "displayName", False), "trim", True))
                        )
                    )
                    else "Your agent"
                )
            },
            {"verified": verified},
            {"expiresAtMs": get(invitation, "expiresAtMs", False)},
        )
        if truth(unary("!", verified)):
            return output

        def _fn30(person=UNDEFINED, *_extra):
            return obj(person, {"role": "owner"})
            return UNDEFINED

        def _fn31(person=UNDEFINED, *_extra):
            return obj(person, {"role": "tenant"})
            return UNDEFINED

        def _fn32(person=UNDEFINED, *_extra):
            return obj(
                {"id": get(person, "id", False)},
                {"name": get(person, "name", False)},
                {"role": get(person, "role", False)},
                {
                    "status": get(
                        get(
                            get(round, "replies", False),
                            get(person, "id", False),
                            False,
                        ),
                        "status",
                        False,
                    )
                },
            )
            return UNDEFINED

        def _fn33(reply=UNDEFINED, *_extra):
            return binary("===", get(reply, "status", False), "agreed")
            return UNDEFINED

        return obj(
            output,
            {"agreementId": get(invitation, "agreementId", False)},
            {"revision": get(invitation, "revision", False)},
            {"digest": get(invitation, "digest", False)},
            {"partyId": get(invitation, "partyId", False)},
            {"partyName": get(party, "name", False)},
            {
                "status": get(
                    get(
                        get(round, "replies", False),
                        get(invitation, "partyId", False),
                        False,
                    ),
                    "status",
                    False,
                )
            },
            {"snapshot": snapshot},
            {"changedFields": get(round, "changedFields", False)},
            {"demoOnly": True},
            {"signable": False},
            (
                obj(
                    {"copyReady": True},
                    {
                        "copyMode": get(
                            get(
                                get(context, "agreement", False), "agreementCopy", False
                            ),
                            "mode",
                            False,
                        )
                    },
                )
                if truth(
                    binary(
                        "===",
                        chain_end(
                            get(
                                get(
                                    get(context, "agreement", False),
                                    "agreementCopy",
                                    False,
                                ),
                                "revision",
                                True,
                            )
                        ),
                        get(invitation, "revision", False),
                    )
                )
                else obj()
            ),
            {
                "reply": get(
                    get(round, "replies", False),
                    get(invitation, "partyId", False),
                    False,
                )
            },
            {
                "people": call(
                    get(
                        array(
                            [
                                Spread(
                                    call(
                                        get(
                                            get(snapshot, "owners", False), "map", False
                                        ),
                                        _fn30,
                                    )
                                ),
                                Spread(
                                    call(
                                        get(
                                            get(snapshot, "tenants", False),
                                            "map",
                                            False,
                                        ),
                                        _fn31,
                                    )
                                ),
                            ]
                        ),
                        "map",
                        False,
                    ),
                    _fn32,
                )
            },
            {
                "allAgreed": call(
                    get(
                        call(
                            get(Object, "values", False), get(round, "replies", False)
                        ),
                        "every",
                        False,
                    ),
                    _fn33,
                )
            },
        )
        return UNDEFINED

    @async_function
    async def _fn34(_arg35=UNDEFINED, *_extra):
        _v36 = _arg35
        agreementId = get(_v36, "agreementId")
        revision = get(_v36, "revision")
        operationId = get(_v36, "operationId")
        refreshPartyId = get(_v36, "refreshPartyId")
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
            "unauthenticated",
        )
        call(
            requireValue,
            (
                (
                    _v40
                    if truth(_v40 := binary("==", refreshPartyId, None))
                    else call(safe, refreshPartyId)
                )
                if truth(
                    _v41 := (
                        call(safe, operationId)
                        if truth(
                            _v39 := (
                                binary(">", revision, 0)
                                if truth(
                                    _v38 := (
                                        call(
                                            get(Number, "isSafeInteger", False),
                                            revision,
                                        )
                                        if truth(_v37 := call(safe, agreementId))
                                        else _v37
                                    )
                                )
                                else _v38
                            )
                        )
                        else _v39
                    )
                )
                else _v41
            ),
            "Open a saved agreement revision.",
            "invalid-argument",
        )

        @async_function
        async def _fn42(transaction=UNDEFINED, *_extra):
            context = await resolve(call(current, transaction, agreementId, revision))
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(get(context, "agreement", False), "status", False),
                        "draft",
                    )
                    if truth(
                        _v43 := binary(
                            "===",
                            get(get(context, "agreement", False), "brokerUid", False),
                            get(auth, "uid", False),
                        )
                    )
                    else _v43
                ),
                "Only the property agent can share a saved editable draft.",
                "permission-denied",
            )
            roundId = call(approvalRoundId, agreementId, revision)
            roundPath = "agreementApprovalRounds/" + string(roundId) + ""
            previous = await resolve(call(get(transaction, "get", False), roundPath))
            head = await resolve(
                call(
                    get(transaction, "get", False),
                    ("agreementApprovalHeads/" + string(agreementId) + ""),
                )
            )
            priorRound = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "agreementApprovalRounds/"
                                + string(get(head, "roundId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(
                    (
                        binary("<", get(head, "revision", False), revision)
                        if truth(_v44 := head)
                        else _v44
                    )
                )
                else None
            )
            digest = call(approvalDigest, get(context, "snapshot", False))
            call(
                requireValue,
                (
                    _v45
                    if truth(_v45 := unary("!", previous))
                    else call(matches, get(previous, "digest", False), digest)
                ),
                "Save a new revision for changed terms.",
            )

            def _fn46(person=UNDEFINED, *_extra):
                return obj(person, {"role": "owner"})
                return UNDEFINED

            def _fn47(person=UNDEFINED, *_extra):
                return obj(person, {"role": "tenant"})
                return UNDEFINED

            people = array(
                [
                    Spread(
                        call(
                            get(
                                get(get(context, "snapshot", False), "owners", False),
                                "map",
                                False,
                            ),
                            _fn46,
                        )
                    ),
                    Spread(
                        call(
                            get(
                                get(get(context, "snapshot", False), "tenants", False),
                                "map",
                                False,
                            ),
                            _fn47,
                        )
                    ),
                ]
            )

            def _fn48(person=UNDEFINED, *_extra):
                return binary("===", get(person, "id", False), refreshPartyId)
                return UNDEFINED

            call(
                requireValue,
                (
                    _v49
                    if truth(_v49 := binary("==", refreshPartyId, None))
                    else call(get(people, "some", False), _fn48)
                ),
                "Choose a person on this agreement.",
                "invalid-argument",
            )
            records = array([])
            for _item50 in iterable(people):
                person = _item50
                id = call(
                    hash,
                    call(
                        get(JSON, "stringify", False),
                        array([agreementId, revision, get(person, "id", False)]),
                    ),
                )
                invitation = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("agreementInvitations/" + string(id) + ""),
                    )
                )
                secret = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("agreementInvitationSecrets/" + string(id) + ""),
                    )
                )
                call(
                    get(records, "push", False),
                    obj(
                        {"id": id},
                        {"person": person},
                        {"invitation": invitation},
                        {"secret": secret},
                    ),
                )

            def _fn51(person=UNDEFINED, *_extra):
                return array([get(person, "id", False), obj({"status": "not_opened"})])
                return UNDEFINED

            round = (
                obj(
                    {"agreementId": agreementId},
                    {"revision": revision},
                    {"brokerUid": get(auth, "uid", False)},
                    {"digest": digest},
                    {"snapshot": get(context, "snapshot", False)},
                    {"createdAtMs": call(now)},
                    {
                        "changedFields": call(
                            changedFields,
                            chain_end(get(priorRound, "snapshot", True)),
                            get(context, "snapshot", False),
                        )
                    },
                    {
                        "replies": call(
                            get(Object, "fromEntries", False),
                            call(get(people, "map", False), _fn51),
                        )
                    },
                )
                if nullish(_v52 := previous)
                else _v52
            )
            links = array([])
            for _item53 in iterable(records):
                record = _item53
                _v54 = record
                id = get(_v54, "id")
                person = get(_v54, "person")
                invitation = get(_v54, "invitation")
                secret = get(_v54, "secret")
                refresh = (
                    binary(
                        "!==",
                        chain_end(get(invitation, "lastOperationId", True)),
                        operationId,
                    )
                    if truth(
                        _v55 := binary("===", refreshPartyId, get(person, "id", False))
                    )
                    else _v55
                )
                call(
                    requireValue,
                    (
                        _v58
                        if truth(
                            _v58 := (
                                _v56
                                if truth(_v56 := unary("!", refresh))
                                else unary("!", invitation)
                            )
                        )
                        else binary(
                            "<=",
                            binary(
                                "+",
                                (
                                    0
                                    if nullish(
                                        _v57 := get(invitation, "issuedAtMs", False)
                                    )
                                    else _v57
                                ),
                                60000,
                            ),
                            call(now),
                        )
                    ),
                    "Wait one minute before replacing this link.",
                    "resource-exhausted",
                )
                call(
                    requireValue,
                    (
                        _v59
                        if truth(_v59 := unary("!", refresh))
                        else unary(
                            "!",
                            call(
                                get(
                                    array(["agreed", "change_requested"]),
                                    "includes",
                                    False,
                                ),
                                get(
                                    get(
                                        get(round, "replies", False),
                                        get(person, "id", False),
                                        False,
                                    ),
                                    "status",
                                    False,
                                ),
                            ),
                        )
                    ),
                    "This person already replied. Save revised terms before asking again.",
                )
                reuse = (
                    unary("!", refresh)
                    if truth(_v61 := (secret if truth(_v60 := invitation) else _v60))
                    else _v61
                )
                call(
                    requireValue,
                    (
                        _v62
                        if truth(_v62 := unary("!", reuse))
                        else call(
                            matches,
                            get(invitation, "tokenHash", False),
                            call(hash, get(secret, "token", False)),
                        )
                    ),
                    "This link needs to be reissued.",
                )
                token = (
                    get(secret, "token", False)
                    if truth(reuse)
                    else ("" + string(id) + "." + string(call(nonce)) + "")
                )
                data = (
                    invitation
                    if truth(reuse)
                    else obj(
                        {"agreementId": agreementId},
                        {"revision": revision},
                        {"roundId": roundId},
                        {"digest": digest},
                        {"brokerUid": get(auth, "uid", False)},
                        {"partyId": get(person, "id", False)},
                        {"partyName": get(person, "name", False)},
                        {"role": get(person, "role", False)},
                        {"phone": get(person, "phone", False)},
                        {
                            "status": get(
                                get(
                                    get(round, "replies", False),
                                    get(person, "id", False),
                                    False,
                                ),
                                "status",
                                False,
                            )
                        },
                        {"tokenHash": call(hash, token)},
                        {"expiresAtMs": binary("+", call(now), lifetime)},
                        {"issuedAtMs": call(now)},
                        {"lastOperationId": operationId},
                        {
                            "linkVersion": binary(
                                "+",
                                (
                                    0
                                    if nullish(
                                        _v63 := chain_end(
                                            get(invitation, "linkVersion", True)
                                        )
                                    )
                                    else _v63
                                ),
                                1,
                            )
                        },
                    )
                )
                if truth(unary("!", reuse)):
                    call(
                        get(transaction, "set", False),
                        ("agreementInvitations/" + string(id) + ""),
                        data,
                    )
                    call(
                        get(transaction, "set", False),
                        ("agreementInvitationSecrets/" + string(id) + ""),
                        obj(
                            {"token": token},
                            {"expiresAtMs": get(data, "expiresAtMs", False)},
                        ),
                    )
                call(
                    get(links, "push", False),
                    obj(
                        {"invitationId": id},
                        {"partyId": get(person, "id", False)},
                        {"partyName": get(person, "name", False)},
                        {"phone": get(person, "phone", False)},
                        {"role": get(person, "role", False)},
                        {
                            "status": get(
                                get(
                                    get(round, "replies", False),
                                    get(person, "id", False),
                                    False,
                                ),
                                "status",
                                False,
                            )
                        },
                        {"token": token},
                        {"expiresAtMs": get(data, "expiresAtMs", False)},
                    ),
                )
            if truth(unary("!", previous)):
                call(get(transaction, "set", False), roundPath, round)
                call(
                    get(transaction, "set", False),
                    ("agreementApprovalHeads/" + string(agreementId) + ""),
                    obj(
                        {"roundId": roundId}, {"revision": revision}, {"digest": digest}
                    ),
                )
                call(
                    audit,
                    transaction,
                    agreementId,
                    "agreement.demo_approval_prepared",
                    obj({"revision": revision}, {"digest": digest}),
                )
            else:

                def _fn64(record=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(get(record, "person", False), "id", False),
                        refreshPartyId,
                    )
                    return UNDEFINED

                if truth(
                    (
                        binary(
                            "!==",
                            chain_end(
                                get(
                                    get(
                                        call(get(records, "find", False), _fn64),
                                        "invitation",
                                        True,
                                    ),
                                    "lastOperationId",
                                    True,
                                )
                            ),
                            operationId,
                        )
                        if truth(_v65 := refreshPartyId)
                        else _v65
                    )
                ):
                    call(
                        audit,
                        transaction,
                        agreementId,
                        "agreement.approval_link_reissued",
                        obj({"revision": revision}, {"partyId": refreshPartyId}),
                    )
            return obj(
                {"agreementId": agreementId},
                {"revision": revision},
                {"digest": digest},
                {"demoOnly": True},
                {"signable": False},
                {"links": links},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn42)
        return UNDEFINED

    @async_function
    async def _fn66(_arg67=UNDEFINED, *_extra):
        _v68 = _arg67
        token = get(_v68, "token")

        @async_function
        async def _fn69(transaction=UNDEFINED, *_extra):
            context = await resolve(call(active, transaction, token))
            verified = call(proof, get(context, "invitation", False))
            if truth(verified):
                (await resolve(call(enabled, transaction)))
                if truth(
                    binary(
                        "===",
                        get(
                            get(
                                get(get(context, "round", False), "replies", False),
                                get(
                                    get(context, "invitation", False), "partyId", False
                                ),
                                False,
                            ),
                            "status",
                            False,
                        ),
                        "not_opened",
                    )
                ):
                    reply = obj({"status": "seen"}, {"seenAtMs": call(now)})
                    assign(
                        get(get(context, "round", False), "replies", False),
                        get(get(context, "invitation", False), "partyId", False),
                        reply,
                        "=",
                    )
                    call(
                        get(transaction, "update", False),
                        (
                            "agreementApprovalRounds/"
                            + string(
                                get(get(context, "invitation", False), "roundId", False)
                            )
                            + ""
                        ),
                        obj(
                            {
                                "replies": get(
                                    get(context, "round", False), "replies", False
                                )
                            }
                        ),
                    )
                    call(
                        get(transaction, "update", False),
                        (
                            "agreementInvitations/"
                            + string(get(context, "id", False))
                            + ""
                        ),
                        obj({"status": "seen"}, {"seenAtMs": call(now)}),
                    )
                    call(
                        audit,
                        transaction,
                        get(get(context, "invitation", False), "agreementId", False),
                        "agreement.approval_seen",
                        obj(
                            {
                                "revision": get(
                                    get(context, "invitation", False), "revision", False
                                )
                            },
                            {
                                "partyId": get(
                                    get(context, "invitation", False), "partyId", False
                                )
                            },
                        ),
                    )
            return call(result, context, verified)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn69)
        return UNDEFINED

    @async_function
    async def _fn70(_arg71=UNDEFINED, *_extra):
        _v72 = _arg71
        token = get(_v72, "token")
        revision = get(_v72, "revision")
        digest = get(_v72, "digest")
        decision = get(_v72, "decision")
        readAll = get(_v72, "readAll")
        agreeTerms = get(_v72, "agreeTerms")
        category = get(_v72, "category")
        note = get(_v72, "note")
        operationId = get(_v72, "operationId")
        call(
            requireValue,
            (
                call(safe, operationId)
                if truth(
                    _v73 := call(
                        get(array(["agreed", "change_requested"]), "includes", False),
                        decision,
                    )
                )
                else _v73
            ),
            "Choose an agreement reply.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                _v75
                if truth(_v75 := binary("!==", decision, "agreed"))
                else (
                    binary("===", agreeTerms, True)
                    if truth(_v74 := binary("===", readAll, True))
                    else _v74
                )
            ),
            "Read the full demo and check both confirmations.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                _v79
                if truth(_v79 := binary("!==", decision, "change_requested"))
                else (
                    binary("<=", get(note, "length", False), 1000)
                    if truth(
                        _v78 := (
                            binary(
                                ">=",
                                get(call(get(note, "trim", False)), "length", False),
                                5,
                            )
                            if truth(
                                _v77 := (
                                    binary("===", unary("typeof", note), "string")
                                    if truth(
                                        _v76 := call(
                                            get(categories, "includes", False), category
                                        )
                                    )
                                    else _v76
                                )
                            )
                            else _v77
                        )
                    )
                    else _v78
                )
            ),
            "Choose what is wrong and add a note (5–1000 characters).",
            "invalid-argument",
        )

        @async_function
        async def _fn80(transaction=UNDEFINED, *_extra):
            context = await resolve(call(active, transaction, token))
            call(
                requireValue,
                call(proof, get(context, "invitation", False)),
                "Verify the phone on this agreement.",
                "permission-denied",
            )
            (await resolve(call(enabled, transaction)))
            call(
                requireValue,
                binary(
                    "!==",
                    get(get(context, "agreement", False), "status", False),
                    "signed_copy_received",
                ),
                "A signed copy is available. Contact the team about changes to the executed agreement.",
            )
            call(
                requireValue,
                (
                    call(
                        matches,
                        digest,
                        get(get(context, "invitation", False), "digest", False),
                    )
                    if truth(
                        _v81 := binary(
                            "===",
                            revision,
                            get(get(context, "invitation", False), "revision", False),
                        )
                    )
                    else _v81
                ),
                "This is not the version you read. Open the agreement again.",
                "aborted",
            )
            oldReply = get(
                get(get(context, "round", False), "replies", False),
                get(get(context, "invitation", False), "partyId", False),
                False,
            )
            payload = call(
                approvalDigest,
                obj(
                    {"decision": decision},
                    (
                        obj({"readAll": readAll}, {"agreeTerms": agreeTerms})
                        if truth(binary("===", decision, "agreed"))
                        else obj(
                            {"category": category},
                            {"note": call(get(note, "trim", False))},
                        )
                    ),
                ),
            )
            if truth(binary("===", get(oldReply, "operationId", False), operationId)):
                call(
                    requireValue,
                    binary("===", get(oldReply, "payload", False), payload),
                    "Retry the same reply, or reopen the agreement.",
                    "aborted",
                )
                return call(result, context, True)
            call(
                requireValue,
                (
                    _v83
                    if truth(
                        _v83 := unary(
                            "!",
                            call(
                                get(
                                    array(["agreed", "change_requested"]),
                                    "includes",
                                    False,
                                ),
                                get(oldReply, "status", False),
                            ),
                        )
                    )
                    else (
                        binary("===", decision, "change_requested")
                        if truth(
                            _v82 := binary(
                                "===", get(oldReply, "status", False), "agreed"
                            )
                        )
                        else _v82
                    )
                ),
                "Your reply is already recorded. Ask the property agent to send a revised agreement.",
            )
            reply = obj(
                {"status": decision},
                {"actorUid": get(auth, "uid", False)},
                {"atMs": call(now)},
                {"operationId": operationId},
                {"payload": payload},
                {"digest": digest},
                {"revision": revision},
                {"evidenceVersion": "demo-reply-v1"},
                {"demoOnly": True},
                {"signable": False},
                (
                    obj({"readAll": True}, {"agreeTerms": True})
                    if truth(binary("===", decision, "agreed"))
                    else obj(
                        {"category": category}, {"note": call(get(note, "trim", False))}
                    )
                ),
            )
            assign(
                get(get(context, "round", False), "replies", False),
                get(get(context, "invitation", False), "partyId", False),
                reply,
                "=",
            )
            call(
                get(transaction, "update", False),
                (
                    "agreementApprovalRounds/"
                    + string(get(get(context, "invitation", False), "roundId", False))
                    + ""
                ),
                obj({"replies": get(get(context, "round", False), "replies", False)}),
            )
            call(
                get(transaction, "update", False),
                ("agreementInvitations/" + string(get(context, "id", False)) + ""),
                obj({"status": decision}, {"reply": reply}),
            )
            if truth(
                (
                    binary(
                        "!==",
                        get(get(context, "agreement", False), "status", False),
                        "draft",
                    )
                    if truth(_v84 := binary("===", decision, "change_requested"))
                    else _v84
                )
            ):
                call(
                    get(transaction, "update", False),
                    (
                        "agreements/"
                        + string(
                            get(get(context, "invitation", False), "agreementId", False)
                        )
                        + ""
                    ),
                    obj(
                        {"status": "draft"},
                        {
                            "reviewReturnReason": "A participant requested a change. Save and send a new revision to everyone."
                        },
                        {"updatedAtMs": call(now)},
                    ),
                )
            call(
                audit,
                transaction,
                get(get(context, "invitation", False), "agreementId", False),
                ("agreement.demo_" + string(decision) + ""),
                obj(
                    {"revision": revision},
                    {"digest": digest},
                    {
                        "partyId": get(
                            get(context, "invitation", False), "partyId", False
                        )
                    },
                    (
                        obj(
                            {"category": category},
                            {"note": call(get(note, "trim", False))},
                        )
                        if truth(binary("===", decision, "change_requested"))
                        else obj()
                    ),
                ),
            )
            return call(result, context, True)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn80)
        return UNDEFINED

    return obj({"prepare": _fn34}, {"read": _fn66}, {"reply": _fn70})
    return UNDEFINED
