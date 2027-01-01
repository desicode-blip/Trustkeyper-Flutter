"""Python port of document-requests.js; callable/data contracts preserved."""

from backend.domain.accounts.broker_access import broker_approved
from backend.shared.compat import *


def requireValue(value=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if message is UNDEFINED:
        message = "This link is old or unavailable. Ask the property agent for a new link."
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", value)):
        raise as_exception(construct(DocumentRequestError, code, message))
    return UNDEFINED


def sameDigest(first=UNDEFINED, second=UNDEFINED, *_extra):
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


def identity(party=UNDEFINED, *_extra):
    return call(
        digest,
        call(
            get(JSON, "stringify", False),
            array(
                [
                    get(party, "id", False),
                    call(get(get(party, "name", False), "trim", False)),
                    get(party, "phone", False),
                    ("" if nullish(_v5 := get(party, "email", False)) else _v5),
                ]
            ),
        ),
    )
    return UNDEFINED


def bankInformation(value=UNDEFINED, *_extra):
    call(
        requireValue,
        (
            unary("!", call(get(Array, "isArray", False), value))
            if truth(
                _v7 := (
                    binary("===", unary("typeof", value), "object")
                    if truth(_v6 := value)
                    else _v6
                )
            )
            else _v7
        ),
        "Enter bank or UPI details.",
        "invalid-argument",
    )
    if truth(binary("===", get(value, "method", False), "upi")):
        upiId = (
            call(
                get(
                    call(get(get(value, "upiId", False), "trim", False)),
                    "toLowerCase",
                    False,
                )
            )
            if truth(
                binary("===", unary("typeof", get(value, "upiId", False)), "string")
            )
            else ""
        )
        call(
            requireValue,
            call(
                get(Regex("^[a-z0-9._-]{2,128}@[a-z0-9.-]{2,64}$", ""), "test", False),
                upiId,
            ),
            "Enter a valid UPI ID.",
            "invalid-argument",
        )
        return obj({"method": "upi"}, {"upiId": upiId}, {"verified": False})
    name = (
        call(get(get(value, "name", False), "trim", False))
        if truth(binary("===", unary("typeof", get(value, "name", False)), "string"))
        else ""
    )
    bank = (
        call(get(get(value, "bank", False), "trim", False))
        if truth(binary("===", unary("typeof", get(value, "bank", False)), "string"))
        else ""
    )
    accountNumber = (
        call(get(get(value, "accountNumber", False), "trim", False))
        if truth(
            binary("===", unary("typeof", get(value, "accountNumber", False)), "string")
        )
        else ""
    )
    ifsc = (
        call(
            get(
                call(get(get(value, "ifsc", False), "trim", False)),
                "toUpperCase",
                False,
            )
        )
        if truth(binary("===", unary("typeof", get(value, "ifsc", False)), "string"))
        else ""
    )
    call(
        requireValue,
        (
            call(get(Regex("^[A-Z]{4}0[A-Z0-9]{6}$", ""), "test", False), ifsc)
            if truth(
                _v14 := (
                    call(get(Regex("^\\d{9,18}$", ""), "test", False), accountNumber)
                    if truth(
                        _v13 := (
                            binary("<=", get(bank, "length", False), 80)
                            if truth(
                                _v12 := (
                                    binary(">=", get(bank, "length", False), 2)
                                    if truth(
                                        _v11 := (
                                            binary(
                                                "<=", get(name, "length", False), 120
                                            )
                                            if truth(
                                                _v10 := (
                                                    binary(
                                                        ">=",
                                                        get(name, "length", False),
                                                        2,
                                                    )
                                                    if truth(
                                                        _v9 := (
                                                            call(
                                                                get(
                                                                    array(
                                                                        [
                                                                            "savings",
                                                                            "current",
                                                                        ]
                                                                    ),
                                                                    "includes",
                                                                    False,
                                                                ),
                                                                get(
                                                                    value,
                                                                    "accountType",
                                                                    False,
                                                                ),
                                                            )
                                                            if truth(
                                                                _v8 := binary(
                                                                    "===",
                                                                    get(
                                                                        value,
                                                                        "method",
                                                                        False,
                                                                    ),
                                                                    "bank",
                                                                )
                                                            )
                                                            else _v8
                                                        )
                                                    )
                                                    else _v9
                                                )
                                            )
                                            else _v10
                                        )
                                    )
                                    else _v11
                                )
                            )
                            else _v12
                        )
                    )
                    else _v13
                )
            )
            else _v14
        ),
        "Check the account name, bank, account number and IFSC.",
        "invalid-argument",
    )
    return obj(
        {"method": "bank"},
        {"name": name},
        {"bank": bank},
        {"accountNumber": accountNumber},
        {"ifsc": ifsc},
        {"accountType": get(value, "accountType", False)},
        {"verified": False},
    )
    return UNDEFINED


from backend.shared.crypto import createHash, randomBytes, randomUUID, timingSafeEqual
from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.notifications.broker_updates import documentSubmittedUpdate
from backend.domain.documents.linkedin_profile import linkedInProfile


class DocumentRequestError(DomainError):
    pass


kinds = obj(
    {"aadhaar": array(["aadhaarFront", "aadhaarBack"])},
    {"pan": array(["pan"])},
    {"bank": array(["bankProof"])},
    {"linkedin": array([])},
    {"all": array(["aadhaarFront", "aadhaarBack", "pan", "bankProof"])},
)
days = binary("*", binary("*", binary("*", binary("*", 7, 24), 60), 60), 1000)


def _fn15(value=UNDEFINED, *_extra):
    return call(
        get(
            call(get(call(createHash, "sha256"), "update", False), value),
            "digest",
            False,
        ),
        "hex",
    )
    return UNDEFINED


digest = _fn15


def _fn16(record=UNDEFINED, *_extra):
    def _fn17(kind=UNDEFINED, *_extra):
        def _fn19(_arg20=UNDEFINED, *_extra):
            _v21 = _arg20
            paper = get(_v21, 0)
            return chain_end(
                call(get(get(kinds, paper, False), "includes", True), kind)
            )
            return UNDEFINED

        return unary(
            "!",
            call(
                get(
                    call(
                        get(Object, "entries", False),
                        (
                            obj()
                            if nullish(_v18 := get(record, "closedPapers", False))
                            else _v18
                        ),
                    ),
                    "some",
                    False,
                ),
                _fn19,
            ),
        )
        return UNDEFINED

    return call(
        get(get(kinds, get(record, "type", False), False), "filter", False), _fn17
    )
    return UNDEFINED


openSlots = _fn16


def _fn22(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[\\w-]{1,128}$", ""), "test", False), value)
        if truth(_v23 := binary("===", unary("typeof", value), "string"))
        else _v23
    )
    return UNDEFINED


safe = _fn22


def createDocumentRequestService(_arg24=UNDEFINED, *_extra):
    _v25 = _arg24
    store = get(_v25, "store")
    files = get(_v25, "files")
    auth = get(_v25, "auth")
    _v26 = get(_v25, "now")
    if _v26 is UNDEFINED:
        _v26 = get(Date, "now", False)
    now = _v26
    _v27 = get(_v25, "nonce")

    def _fn28(*_extra):
        return call(get(call(randomBytes, 32), "toString", False), "base64url")
        return UNDEFINED

    if _v27 is UNDEFINED:
        _v27 = _fn28
    nonce = _v27
    _v29 = get(_v25, "eventId")
    if _v29 is UNDEFINED:
        _v29 = randomUUID
    eventId = _v29

    @async_function
    async def context(
        transaction=UNDEFINED,
        brokerUid=UNDEFINED,
        draftId=UNDEFINED,
        revision=UNDEFINED,
        partyId=UNDEFINED,
        *_extra,
    ):
        profile = await resolve(
            call(get(transaction, "get", False), ("users/" + string(brokerUid) + ""))
        )
        agreement = await resolve(
            call(get(transaction, "get", False), ("agreements/" + string(draftId) + ""))
        )
        progress = await resolve(
            call(
                get(transaction, "get", False),
                (
                    "users/"
                    + string(brokerUid)
                    + "/draftProgress/"
                    + string(draftId)
                    + ""
                ),
            )
        )
        call(
            requireValue,
            (
                binary("!==", get(profile, "paused", False), True)
                if truth(
                    _v31 := (
                        await broker_approved(transaction, brokerUid, profile, actor=auth)
                        if truth(
                            _v30 := chain_end(
                                call(
                                    get(get(profile, "roles", True), "includes", True),
                                    "broker",
                                )
                            )
                        )
                        else _v30
                    )
                )
                else _v31
            ),
            "The property agent cannot request documents right now.",
            "permission-denied",
        )
        call(
            requireValue,
            (
                _v32
                if truth(_v32 := unary("!", agreement))
                else binary("===", get(agreement, "brokerUid", False), brokerUid)
            ),
        )
        agreementAvailable = (
            call(
                get(
                    array(
                        ["draft", "review_requested", "request_received", "reviewed"]
                    ),
                    "includes",
                    False,
                ),
                get(agreement, "status", False),
            )
            if truth(_v33 := agreement)
            else _v33
        )
        draft = UNDEFINED
        if truth(
            (
                binary("===", get(agreement, "revision", False), revision)
                if truth(_v34 := agreementAvailable)
                else _v34
            )
        ):
            (draft := agreement)
        else:
            if truth(
                (
                    binary(
                        "===",
                        chain_end(get(get(progress, "draft", False), "revision", True)),
                        binary("-", revision, 1),
                    )
                    if truth(
                        _v38 := (
                            binary(
                                "===",
                                chain_end(get(progress, "brokerUid", True)),
                                brokerUid,
                            )
                            if truth(
                                _v37 := (
                                    _v36
                                    if truth(_v36 := unary("!", agreement))
                                    else (
                                        binary(
                                            "===",
                                            get(agreement, "revision", False),
                                            binary("-", revision, 1),
                                        )
                                        if truth(
                                            _v35 := binary(
                                                "===",
                                                get(agreement, "status", False),
                                                "draft",
                                            )
                                        )
                                        else _v35
                                    )
                                )
                            )
                            else _v37
                        )
                    )
                    else _v38
                )
            ):
                (draft := get(progress, "draft", False))
        call(
            requireValue,
            (
                binary(
                    "===",
                    unary("typeof", get(draft, "propertyAddress", False)),
                    "string",
                )
                if truth(_v39 := draft)
                else _v39
            ),
        )

        def _fn40(party=UNDEFINED, *_extra):
            return binary("===", get(party, "id", False), partyId)
            return UNDEFINED

        owner = chain_end(call(get(get(draft, "owners", False), "find", True), _fn40))

        def _fn41(person=UNDEFINED, *_extra):
            return binary("===", get(person, "id", False), partyId)
            return UNDEFINED

        party = (
            chain_end(call(get(get(draft, "tenants", False), "find", True), _fn41))
            if nullish(_v42 := owner)
            else _v42
        )
        call(
            requireValue,
            (
                call(
                    get(Regex("^\\+91\\d{10}$", ""), "test", False),
                    get(party, "phone", False),
                )
                if truth(
                    _v46 := (
                        binary(
                            "===", unary("typeof", get(party, "phone", False)), "string"
                        )
                        if truth(
                            _v45 := (
                                binary(
                                    ">=",
                                    get(
                                        call(
                                            get(
                                                get(party, "name", False), "trim", False
                                            )
                                        ),
                                        "length",
                                        False,
                                    ),
                                    2,
                                )
                                if truth(
                                    _v44 := (
                                        binary(
                                            "===",
                                            unary("typeof", get(party, "name", False)),
                                            "string",
                                        )
                                        if truth(_v43 := party)
                                        else _v43
                                    )
                                )
                                else _v44
                            )
                        )
                        else _v45
                    )
                )
                else _v46
            ),
        )
        if truth(
            (
                binary(
                    "===",
                    chain_end(get(get(progress, "draft", False), "revision", True)),
                    get(agreement, "revision", False),
                )
                if truth(_v48 := (agreement if truth(_v47 := progress) else _v47))
                else _v48
            )
        ):

            def _fn51(person=UNDEFINED, *_extra):
                return binary("===", get(person, "id", False), partyId)
                return UNDEFINED

            pending = call(
                get(
                    array(
                        [
                            Spread(
                                (
                                    array([])
                                    if nullish(
                                        _v49 := get(
                                            get(progress, "draft", False),
                                            "owners",
                                            False,
                                        )
                                    )
                                    else _v49
                                )
                            ),
                            Spread(
                                (
                                    array([])
                                    if nullish(
                                        _v50 := get(
                                            get(progress, "draft", False),
                                            "tenants",
                                            False,
                                        )
                                    )
                                    else _v50
                                )
                            ),
                        ]
                    ),
                    "find",
                    False,
                ),
                _fn51,
            )
            call(
                requireValue,
                (
                    binary("===", call(identity, pending), call(identity, party))
                    if truth(_v52 := pending)
                    else _v52
                ),
            )
        return obj(
            {
                "brokerName": (
                    _v53
                    if truth(
                        _v53 := chain_end(
                            call(get(get(profile, "displayName", False), "trim", True))
                        )
                    )
                    else "Your agent"
                )
            },
            {"address": call(get(get(draft, "propertyAddress", False), "trim", False))},
            {"partyName": call(get(get(party, "name", False), "trim", False))},
            {"phone": get(party, "phone", False)},
            {"email": ("" if nullish(_v54 := get(party, "email", False)) else _v54)},
            {"role": ("owner" if truth(owner) else "tenant")},
            {"identity": call(identity, party)},
        )
        return UNDEFINED

    def requestId(input=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(get(Object, "hasOwn", False), kinds, get(input, "type", False))
                if truth(
                    _v59 := (
                        binary(">=", get(input, "revision", False), 1)
                        if truth(
                            _v58 := (
                                call(
                                    get(Number, "isSafeInteger", False),
                                    get(input, "revision", False),
                                )
                                if truth(
                                    _v57 := (
                                        call(safe, get(input, "partyId", False))
                                        if truth(
                                            _v56 := (
                                                call(safe, get(input, "draftId", False))
                                                if truth(
                                                    _v55 := chain_end(
                                                        get(auth, "uid", True)
                                                    )
                                                )
                                                else _v55
                                            )
                                        )
                                        else _v56
                                    )
                                )
                                else _v57
                            )
                        )
                        else _v58
                    )
                )
                else _v59
            ),
            "Choose the person and document again.",
            "invalid-argument",
        )
        return call(
            digest,
            call(
                get(JSON, "stringify", False),
                array(
                    [
                        get(auth, "uid", False),
                        get(input, "draftId", False),
                        get(input, "revision", False),
                        get(input, "partyId", False),
                        get(input, "type", False),
                    ]
                ),
            ),
        )
        return UNDEFINED

    def tokenId(token=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(
                    get(Regex("^[a-f0-9]{64}\\.[\\w-]{43}$", ""), "test", False), token
                )
                if truth(_v60 := binary("===", unary("typeof", token), "string"))
                else _v60
            ),
        )
        return call(get(token, "slice", False), 0, 64)
        return UNDEFINED

    @async_function
    async def active(transaction=UNDEFINED, token=UNDEFINED, *_extra):
        id = call(tokenId, token)
        record = await resolve(
            call(
                get(transaction, "get", False),
                ("brokerDocumentRequests/" + string(id) + ""),
            )
        )
        call(
            requireValue,
            (
                (
                    _v65
                    if truth(
                        _v65 := binary(
                            ">", get(call(openSlots, record), "length", False), 0
                        )
                    )
                    else (
                        unary(
                            "!",
                            chain_end(
                                get(
                                    get(record, "closedPapers", False), "linkedin", True
                                )
                            ),
                        )
                        if truth(
                            _v64 := binary(
                                "===", get(record, "type", False), "linkedin"
                            )
                        )
                        else _v64
                    )
                )
                if truth(
                    _v66 := (
                        binary("!==", get(record, "status", False), "revoked")
                        if truth(
                            _v63 := (
                                binary(
                                    ">", get(record, "expiresAtMs", False), call(now)
                                )
                                if truth(
                                    _v62 := (
                                        call(
                                            sameDigest,
                                            get(record, "tokenHash", False),
                                            call(digest, token),
                                        )
                                        if truth(_v61 := record)
                                        else _v61
                                    )
                                )
                                else _v62
                            )
                        )
                        else _v63
                    )
                )
                else _v66
            ),
        )
        current = await resolve(
            call(
                context,
                transaction,
                get(record, "brokerUid", False),
                get(record, "draftId", False),
                get(record, "revision", False),
                get(record, "partyId", False),
            )
        )
        call(
            requireValue,
            binary(
                "===", get(current, "identity", False), get(record, "identity", False)
            ),
        )
        return obj({"id": id}, {"record": record}, {"current": current})
        return UNDEFINED

    def proof(record=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("===", call(verifiedPhone, auth), get(record, "phone", False))
                if truth(_v67 := chain_end(get(auth, "uid", True)))
                else _v67
            ),
            "Verify the phone number on this request. No app installation is needed.",
            "permission-denied",
        )
        return UNDEFINED

    def publicResult(
        id=UNDEFINED, record=UNDEFINED, current=UNDEFINED, verified=UNDEFINED, *_extra
    ):
        return obj(
            {"requestId": id},
            {"type": get(record, "type", False)},
            {"slots": call(openSlots, record)},
            {"status": get(record, "status", False)},
            {"expiresAtMs": get(record, "expiresAtMs", False)},
            {
                "phoneMasked": (
                    "+91 ••••••"
                    + string(
                        call(
                            get(get(record, "phone", False), "slice", False),
                            unary("-", 4),
                        )
                    )
                    + ""
                )
            },
            {"verified": verified},
            {"brokerName": get(current, "brokerName", False)},
            {"partyName": get(current, "partyName", False)},
            {"role": get(current, "role", False)},
            {"address": get(current, "address", False)},
            {"phone": get(current, "phone", False)},
            {"version": get(record, "version", False)},
            {"issuedAtMs": get(record, "issuedAtMs", False)},
            {
                "sharedAtMs": (
                    None if nullish(_v68 := get(record, "sharedAtMs", False)) else _v68
                )
            },
            {
                "channel": (
                    None if nullish(_v69 := get(record, "channel", False)) else _v69
                )
            },
            {
                "closedPapers": (
                    obj()
                    if nullish(_v70 := get(record, "closedPapers", False))
                    else _v70
                )
            },
            (
                obj(
                    {
                        "reason": (
                            ""
                            if nullish(_v71 := get(record, "reason", False))
                            else _v71
                        )
                    },
                    {
                        "submission": (
                            None
                            if nullish(_v72 := get(record, "submission", False))
                            else _v72
                        )
                    },
                )
                if truth(verified)
                else obj()
            ),
        )
        return UNDEFINED

    def audit(
        transaction=UNDEFINED,
        id=UNDEFINED,
        action=UNDEFINED,
        actorUid=UNDEFINED,
        *_extra,
    ):
        call(
            get(transaction, "set", False),
            (
                "brokerDocumentRequests/"
                + string(id)
                + "/events/"
                + string(call(eventId))
                + ""
            ),
            obj({"action": action}, {"actorUid": actorUid}, {"atMs": call(now)}),
        )
        return UNDEFINED

    @async_function
    async def _fn73(input=UNDEFINED, *_extra):
        id = call(requestId, input)
        call(
            requireValue,
            call(safe, get(input, "operationId", False)),
            "Retry this link request.",
            "invalid-argument",
        )
        token = "" + string(id) + "." + string(call(nonce)) + ""

        @async_function
        async def _fn74(transaction=UNDEFINED, *_extra):
            current = await resolve(
                call(
                    context,
                    transaction,
                    get(auth, "uid", False),
                    get(input, "draftId", False),
                    get(input, "revision", False),
                    get(input, "partyId", False),
                )
            )
            call(
                requireValue,
                (
                    _v75
                    if truth(
                        _v75 := binary("!==", get(input, "type", False), "linkedin")
                    )
                    else binary("===", get(current, "role", False), "tenant")
                ),
                "LinkedIn is optional for tenants only.",
                "invalid-argument",
            )
            previous = await resolve(
                call(
                    get(transaction, "get", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                )
            )
            secret = await resolve(
                call(
                    get(transaction, "get", False),
                    ("documentRequestSecrets/" + string(id) + ""),
                )
            )
            if truth(
                binary(
                    "===",
                    chain_end(get(previous, "lastOperationId", True)),
                    get(input, "operationId", False),
                )
            ):
                call(
                    requireValue,
                    (
                        call(
                            sameDigest,
                            get(previous, "tokenHash", False),
                            call(digest, get(secret, "token", False)),
                        )
                        if truth(_v76 := secret)
                        else _v76
                    ),
                )
                return obj(
                    call(publicResult, id, previous, current, True),
                    {"token": get(secret, "token", False)},
                )
            if truth(binary("===", get(input, "remind", False), True)):
                call(
                    requireValue,
                    (
                        call(
                            sameDigest,
                            get(previous, "tokenHash", False),
                            call(digest, get(secret, "token", False)),
                        )
                        if truth(
                            _v81 := (
                                secret
                                if truth(
                                    _v80 := (
                                        unary(
                                            "!",
                                            call(
                                                get(
                                                    array(
                                                        [
                                                            "revoked",
                                                            "added",
                                                            "finalizing",
                                                        ]
                                                    ),
                                                    "includes",
                                                    False,
                                                ),
                                                get(previous, "status", False),
                                            ),
                                        )
                                        if truth(
                                            _v79 := (
                                                binary(
                                                    ">",
                                                    get(previous, "expiresAtMs", False),
                                                    call(now),
                                                )
                                                if truth(
                                                    _v78 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                previous,
                                                                "identity",
                                                                False,
                                                            ),
                                                            get(
                                                                current,
                                                                "identity",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(_v77 := previous)
                                                        else _v77
                                                    )
                                                )
                                                else _v78
                                            )
                                        )
                                        else _v79
                                    )
                                )
                                else _v80
                            )
                        )
                        else _v81
                    ),
                )
                call(
                    get(transaction, "update", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                    obj(
                        {"lastOperationId": get(input, "operationId", False)},
                        {"reminderAtMs": call(now)},
                    ),
                )
                call(
                    audit, transaction, id, "reminder_prepared", get(auth, "uid", False)
                )
                return obj(
                    call(publicResult, id, previous, current, True),
                    {"token": get(secret, "token", False)},
                )
            record = obj(
                {"brokerUid": get(auth, "uid", False)},
                {"draftId": get(input, "draftId", False)},
                {"revision": get(input, "revision", False)},
                {"partyId": get(input, "partyId", False)},
                {"type": get(input, "type", False)},
                current,
                {"status": "created"},
                {"tokenHash": call(digest, token)},
                {"expiresAtMs": binary("+", call(now), days)},
                {"issuedAtMs": call(now)},
                {
                    "createdAtMs": (
                        call(now)
                        if nullish(
                            _v82 := chain_end(get(previous, "createdAtMs", True))
                        )
                        else _v82
                    )
                },
                {"lastOperationId": get(input, "operationId", False)},
                {
                    "version": binary(
                        "+",
                        (
                            0
                            if nullish(
                                _v83 := chain_end(get(previous, "version", True))
                            )
                            else _v83
                        ),
                        1,
                    )
                },
                {"currentUploadId": None},
                {"currentUploadUid": None},
                (
                    obj({"submission": get(previous, "submission", False)})
                    if truth(chain_end(get(previous, "submission", True)))
                    else obj()
                ),
            )
            call(
                get(transaction, "set", False),
                ("brokerDocumentRequests/" + string(id) + ""),
                record,
            )
            call(
                get(transaction, "set", False),
                ("documentRequestSecrets/" + string(id) + ""),
                obj(
                    {"token": token}, {"expiresAtMs": get(record, "expiresAtMs", False)}
                ),
            )
            call(
                audit,
                transaction,
                id,
                ("link_reissued" if truth(previous) else "link_created"),
                get(auth, "uid", False),
            )
            return obj(call(publicResult, id, record, current, True), {"token": token})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn74)
        return UNDEFINED

    @async_function
    async def _fn84(_arg85=UNDEFINED, *_extra):
        _v86 = _arg85
        token = get(_v86, "token")

        @async_function
        async def _fn87(transaction=UNDEFINED, *_extra):
            _v88 = await resolve(call(active, transaction, token))
            id = get(_v88, "id")
            record = get(_v88, "record")
            current = get(_v88, "current")
            verified = call(
                Boolean,
                (
                    binary(
                        "===", call(verifiedPhone, auth), get(record, "phone", False)
                    )
                    if truth(_v89 := chain_end(get(auth, "uid", True)))
                    else _v89
                ),
            )
            if truth(
                (
                    call(
                        get(array(["created", "shared"]), "includes", False),
                        get(record, "status", False),
                    )
                    if truth(_v90 := verified)
                    else _v90
                )
            ):
                assign(record, "status", "seen", "=")
                call(
                    get(transaction, "update", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                    obj(
                        {"status": "seen"},
                        {"seenAtMs": call(now)},
                        {"recipientUid": get(auth, "uid", False)},
                    ),
                )
                call(
                    audit,
                    transaction,
                    id,
                    "verified_link_seen",
                    get(auth, "uid", False),
                )
            return call(publicResult, id, record, current, verified)
            return UNDEFINED

        return call(get(store, "transaction", False), _fn87)
        return UNDEFINED

    @async_function
    async def _fn91(_arg92=UNDEFINED, *_extra):
        _v93 = _arg92
        token = get(_v93, "token")
        idInput = get(_v93, "requestId")
        action = get(_v93, "action")
        reason = get(_v93, "reason")
        version = get(_v93, "version")
        channel = get(_v93, "channel")
        paper = get(_v93, "paper")
        linkedInDetails = get(_v93, "linkedInDetails")
        call(
            requireValue,
            call(
                get(
                    array(
                        [
                            "shared",
                            "unclear",
                            "revoked",
                            "paper_deleted",
                            "paper_taken_over",
                            "linkedin_added",
                        ]
                    ),
                    "includes",
                    False,
                ),
                action,
            ),
            "Choose a valid document action.",
            "invalid-argument",
        )
        call(
            requireValue,
            (
                _v94
                if truth(_v94 := binary("==", channel, None))
                else call(
                    get(array(["WhatsApp", "SMS", "Email"]), "includes", False), channel
                )
            ),
            "Choose a valid sharing channel.",
            "invalid-argument",
        )
        closing = call(
            get(array(["paper_deleted", "paper_taken_over"]), "includes", False), action
        )
        call(
            requireValue,
            (
                _v95
                if truth(_v95 := unary("!", closing))
                else call(
                    get(
                        array(["aadhaar", "pan", "bank", "linkedin"]), "includes", False
                    ),
                    paper,
                )
            ),
            "Choose the document to remove.",
            "invalid-argument",
        )

        @async_function
        async def _fn96(transaction=UNDEFINED, *_extra):
            id = UNDEFINED
            record = UNDEFINED
            if truth(token):
                _v97 = await resolve(call(active, transaction, token))
                _v98 = _v97
                id = get(_v98, "id")
                record = get(_v98, "record")
                _v97
            else:
                call(
                    requireValue,
                    (
                        call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), idInput)
                        if truth(
                            _v99 := binary("===", unary("typeof", idInput), "string")
                        )
                        else _v99
                    ),
                )
                (id := idInput)
                (
                    record := (
                        await resolve(
                            call(
                                get(transaction, "get", False),
                                ("brokerDocumentRequests/" + string(id) + ""),
                            )
                        )
                    )
                )
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            chain_end(get(auth, "uid", True)),
                            get(record, "brokerUid", False),
                        )
                        if truth(_v100 := record)
                        else _v100
                    ),
                    "Only the requesting property agent can do this.",
                    "permission-denied",
                )
                current = await resolve(
                    call(
                        context,
                        transaction,
                        get(record, "brokerUid", False),
                        get(record, "draftId", False),
                        get(record, "revision", False),
                        get(record, "partyId", False),
                    )
                )
                call(
                    requireValue,
                    (
                        (
                            _v101
                            if truth(_v101 := closing)
                            else binary(
                                ">", get(record, "expiresAtMs", False), call(now)
                            )
                        )
                        if truth(
                            _v102 := binary(
                                "===",
                                get(current, "identity", False),
                                get(record, "identity", False),
                            )
                        )
                        else _v102
                    ),
                )
            call(
                requireValue,
                binary(
                    "===",
                    chain_end(get(auth, "uid", True)),
                    get(record, "brokerUid", False),
                ),
                "Only the requesting property agent can do this.",
                "permission-denied",
            )
            call(
                requireValue,
                binary("===", version, get(record, "version", False)),
                "The link changed. Reload before continuing.",
                "aborted",
            )
            if truth(binary("===", action, "linkedin_added")):
                call(
                    requireValue,
                    (
                        binary("===", get(record, "role", False), "tenant")
                        if truth(
                            _v103 := binary(
                                "===", get(record, "type", False), "linkedin"
                            )
                        )
                        else _v103
                    ),
                    "Choose the tenant LinkedIn profile.",
                    "invalid-argument",
                )
                profile = UNDEFINED
                try:
                    (profile := call(linkedInProfile, linkedInDetails))
                except Exception as _error104:
                    raise as_exception(
                        construct(
                            DocumentRequestError,
                            "invalid-argument",
                            "This is not a LinkedIn link. It should start with linkedin.com/in/",
                        )
                    )
                call(
                    get(transaction, "update", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                    obj(
                        {"status": "added"},
                        {"currentUploadId": None},
                        {"currentUploadUid": None},
                        {
                            "submission": obj(
                                {"uploadId": call(eventId)},
                                {"files": obj()},
                                {"linkedInDetails": profile},
                                {"addedByUid": get(auth, "uid", False)},
                                {"addedByName": "you"},
                                {"atMs": call(now)},
                                {"verified": False},
                            )
                        },
                    ),
                )
                call(
                    audit,
                    transaction,
                    id,
                    (
                        "linkedin_skipped_by_broker"
                        if truth(get(profile, "skipped", False))
                        else "linkedin_added_by_broker"
                    ),
                    get(auth, "uid", False),
                )
                return obj({"status": "added"})
            if truth(closing):
                call(
                    requireValue,
                    (
                        _v105
                        if truth(
                            _v105 := binary("===", get(record, "type", False), "all")
                        )
                        else binary("===", get(record, "type", False), paper)
                    ),
                    "This link does not request that paper.",
                    "invalid-argument",
                )
                closedPapers = obj(
                    get(record, "closedPapers", False),
                    {paper: obj({"action": action}, {"atMs": call(now)})},
                )
                status = (
                    "revoked"
                    if truth(
                        binary(
                            "===",
                            get(
                                call(
                                    openSlots,
                                    obj(record, {"closedPapers": closedPapers}),
                                ),
                                "length",
                                False,
                            ),
                            0,
                        )
                    )
                    else (
                        "seen"
                        if truth(
                            binary("===", get(record, "status", False), "finalizing")
                        )
                        else get(record, "status", False)
                    )
                )
                call(
                    get(transaction, "update", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                    obj(
                        {"closedPapers": closedPapers},
                        {"status": status},
                        {"currentUploadId": None},
                        {"currentUploadUid": None},
                        {"pendingBankDetails": None},
                    ),
                )
                call(
                    audit,
                    transaction,
                    id,
                    ("" + string(action) + ":" + string(paper) + ""),
                    get(auth, "uid", False),
                )
                return obj({"status": status})
            call(
                requireValue,
                (
                    _v108
                    if truth(_v108 := binary("!==", action, "unclear"))
                    else (
                        binary("<=", get(reason, "length", False), 500)
                        if truth(
                            _v107 := (
                                binary(
                                    ">=",
                                    get(
                                        call(get(reason, "trim", False)),
                                        "length",
                                        False,
                                    ),
                                    5,
                                )
                                if truth(
                                    _v106 := binary(
                                        "===", unary("typeof", reason), "string"
                                    )
                                )
                                else _v106
                            )
                        )
                        else _v107
                    )
                ),
                "Explain which page needs replacing.",
                "invalid-argument",
            )
            call(
                requireValue,
                (
                    _v109
                    if truth(_v109 := binary("!==", action, "unclear"))
                    else binary("===", get(record, "status", False), "added")
                ),
            )
            status = (
                get(record, "status", False)
                if truth(
                    (
                        unary(
                            "!",
                            call(
                                get(array(["created", "shared"]), "includes", False),
                                get(record, "status", False),
                            ),
                        )
                        if truth(_v110 := binary("===", action, "shared"))
                        else _v110
                    )
                )
                else action
            )
            call(
                get(transaction, "update", False),
                ("brokerDocumentRequests/" + string(id) + ""),
                obj(
                    {"status": status},
                    (
                        obj(
                            {"sharedAtMs": call(now)},
                            {
                                "shareCount": binary(
                                    "+",
                                    (
                                        0
                                        if nullish(
                                            _v111 := get(record, "shareCount", False)
                                        )
                                        else _v111
                                    ),
                                    1,
                                )
                            },
                            (obj({"channel": channel}) if truth(channel) else obj()),
                            {"delivery": "broker_reported_not_provider_confirmed"},
                        )
                        if truth(binary("===", action, "shared"))
                        else obj()
                    ),
                    (
                        obj(
                            {"reason": call(get(reason, "trim", False))},
                            {"currentUploadId": None},
                        )
                        if truth(binary("===", action, "unclear"))
                        else obj()
                    ),
                ),
            )
            call(
                audit,
                transaction,
                id,
                (
                    "broker_reported_shared"
                    if truth(binary("===", action, "shared"))
                    else action
                ),
                get(auth, "uid", False),
            )
            return obj({"status": status})
            return UNDEFINED

        return call(get(store, "transaction", False), _fn96)
        return UNDEFINED

    @async_function
    async def _fn112(_arg113=UNDEFINED, *_extra):
        _v114 = _arg113
        token = get(_v114, "token")
        bankDetails = get(_v114, "bankDetails")
        linkedInDetails = get(_v114, "linkedInDetails")
        uploadId = call(eventId)

        @async_function
        async def _fn115(transaction=UNDEFINED, *_extra):
            _v116 = await resolve(call(active, transaction, token))
            id = get(_v116, "id")
            record = get(_v116, "record")
            call(proof, record)
            call(
                requireValue,
                (
                    _v118
                    if truth(_v118 := binary("==", linkedInDetails, None))
                    else (
                        call(
                            get(array(["linkedin", "all"]), "includes", False),
                            get(record, "type", False),
                        )
                        if truth(
                            _v117 := binary("===", get(record, "role", False), "tenant")
                        )
                        else _v117
                    )
                ),
                "This link does not request LinkedIn.",
                "invalid-argument",
            )
            profile = None
            if truth(
                (
                    _v119
                    if truth(
                        _v119 := binary("===", get(record, "type", False), "linkedin")
                    )
                    else binary("!=", linkedInDetails, None)
                )
            ):
                try:
                    (profile := call(linkedInProfile, linkedInDetails))
                except Exception as _error120:
                    raise as_exception(
                        construct(
                            DocumentRequestError,
                            "invalid-argument",
                            "This is not a LinkedIn link. It should start with linkedin.com/in/",
                        )
                    )
            call(
                requireValue,
                (
                    _v121
                    if truth(_v121 := binary("==", bankDetails, None))
                    else call(
                        get(call(openSlots, record), "includes", False), "bankProof"
                    )
                ),
                "This link does not request bank details.",
                "invalid-argument",
            )
            bank = (
                None
                if truth(binary("==", bankDetails, None))
                else call(bankInformation, bankDetails)
            )

            def _fn122(kind=UNDEFINED, *_extra):
                return (
                    _v123
                    if truth(_v123 := unary("!", bank))
                    else binary("!==", kind, "bankProof")
                )
                return UNDEFINED

            uploadSlots = call(get(call(openSlots, record), "filter", False), _fn122)
            call(
                requireValue,
                binary("!==", get(record, "status", False), "added"),
                "This paper is already sent. The property agent must request a replacement.",
            )
            call(
                requireValue,
                (
                    _v124
                    if truth(
                        _v124 := binary(
                            "!==", get(record, "status", False), "finalizing"
                        )
                    )
                    else binary(
                        "<",
                        binary("+", get(record, "finalizingAtMs", False), 120000),
                        call(now),
                    )
                ),
                "Your upload is being checked. Try again shortly.",
            )
            call(
                get(transaction, "update", False),
                ("brokerDocumentRequests/" + string(id) + ""),
                obj(
                    {"status": "seen"},
                    {"currentUploadId": uploadId},
                    {"currentUploadUid": get(auth, "uid", False)},
                    {"uploadExpiresAtMs": binary("+", call(now), 600000)},
                    {"recipientUid": get(auth, "uid", False)},
                    {"uploadSlots": uploadSlots},
                    {"pendingBankDetails": bank},
                    {"pendingLinkedInDetails": profile},
                ),
            )
            call(audit, transaction, id, "upload_started", get(auth, "uid", False))

            def _fn125(kind=UNDEFINED, *_extra):
                return array(
                    [
                        kind,
                        (
                            "brokerDocumentRequests/"
                            + string(id)
                            + "/uploads/"
                            + string(uploadId)
                            + "/"
                            + string(kind)
                            + ""
                        ),
                    ]
                )
                return UNDEFINED

            return obj(
                {"requestId": id},
                {"uploadId": uploadId},
                {"slots": uploadSlots},
                {
                    "paths": call(
                        get(Object, "fromEntries", False),
                        call(get(uploadSlots, "map", False), _fn125),
                    )
                },
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn115)
        return UNDEFINED

    @async_function
    async def _fn126(_arg127=UNDEFINED, *_extra):
        _v128 = _arg127
        token = get(_v128, "token")
        uploadId = get(_v128, "uploadId")
        call(
            requireValue,
            call(safe, uploadId),
            "Restart the document upload.",
            "invalid-argument",
        )
        ready = UNDEFINED

        @async_function
        async def _fn129(transaction=UNDEFINED, *_extra):
            nonlocal ready
            _v130 = await resolve(call(active, transaction, token))
            id = get(_v130, "id")
            record = get(_v130, "record")
            current = get(_v130, "current")
            call(proof, record)
            if truth(
                (
                    binary(
                        "===",
                        chain_end(
                            get(get(record, "submission", False), "uploadId", True)
                        ),
                        uploadId,
                    )
                    if truth(
                        _v131 := binary("===", get(record, "status", False), "added")
                    )
                    else _v131
                )
            ):
                (ready := call(publicResult, id, record, current, True))
                return UNDEFINED
            call(
                requireValue,
                (
                    binary(">", get(record, "uploadExpiresAtMs", False), call(now))
                    if truth(
                        _v133 := (
                            binary(
                                "===",
                                get(record, "currentUploadUid", False),
                                get(auth, "uid", False),
                            )
                            if truth(
                                _v132 := binary(
                                    "===",
                                    get(record, "currentUploadId", False),
                                    uploadId,
                                )
                            )
                            else _v132
                        )
                    )
                    else _v133
                ),
            )
            call(
                get(transaction, "update", False),
                ("brokerDocumentRequests/" + string(id) + ""),
                obj({"status": "finalizing"}, {"finalizingAtMs": call(now)}),
            )
            return UNDEFINED

        (await resolve(call(get(store, "transaction", False), _fn129)))
        id = call(tokenId, token)
        if truth(ready):

            def _fn134(*_extra):
                pass
                return UNDEFINED

            (
                await resolve(
                    chain_end(
                        call(
                            get(
                                optional_call(
                                    get(files, "cleanup", False), id, uploadId
                                ),
                                "catch",
                                False,
                            ),
                            _fn134,
                        )
                    )
                )
            )
            return ready
        try:
            snapshot = await resolve(call(get(files, "snapshot", False), id, uploadId))

            @async_function
            async def _fn135(transaction=UNDEFINED, *_extra):
                _v136 = await resolve(call(active, transaction, token))
                record = get(_v136, "record")
                current = get(_v136, "current")
                call(proof, record)
                if truth(
                    (
                        binary(
                            "===",
                            chain_end(
                                get(get(record, "submission", False), "uploadId", True)
                            ),
                            uploadId,
                        )
                        if truth(
                            _v137 := binary(
                                "===", get(record, "status", False), "added"
                            )
                        )
                        else _v137
                    )
                ):
                    return call(publicResult, id, record, current, True)
                call(
                    requireValue,
                    (
                        binary("===", get(record, "status", False), "finalizing")
                        if truth(
                            _v139 := (
                                binary(
                                    "===",
                                    get(record, "currentUploadUid", False),
                                    get(auth, "uid", False),
                                )
                                if truth(
                                    _v138 := binary(
                                        "===",
                                        get(record, "currentUploadId", False),
                                        uploadId,
                                    )
                                )
                                else _v138
                            )
                        )
                        else _v139
                    ),
                )
                requiredSlots = (
                    get(kinds, get(record, "type", False), False)
                    if nullish(_v140 := get(record, "uploadSlots", False))
                    else _v140
                )

                def _fn141(kind=UNDEFINED, *_extra):
                    return get(snapshot, kind, False)
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(
                                call(get(Object, "keys", False), snapshot),
                                "length",
                                False,
                            ),
                            get(requiredSlots, "length", False),
                        )
                        if truth(
                            _v142 := call(get(requiredSlots, "every", False), _fn141)
                        )
                        else _v142
                    ),
                    "Add every required page before sending.",
                    "invalid-argument",
                )
                assign(record, "status", "added", "=")
                assign(
                    record,
                    "submission",
                    obj(
                        {"uploadId": uploadId},
                        {"files": snapshot},
                        (
                            obj(
                                {
                                    "bankDetails": get(
                                        record, "pendingBankDetails", False
                                    )
                                }
                            )
                            if truth(get(record, "pendingBankDetails", False))
                            else obj()
                        ),
                        (
                            obj(
                                {
                                    "linkedInDetails": get(
                                        record, "pendingLinkedInDetails", False
                                    )
                                }
                            )
                            if truth(get(record, "pendingLinkedInDetails", False))
                            else obj()
                        ),
                        {"addedByUid": get(auth, "uid", False)},
                        {"addedByName": get(current, "partyName", False)},
                        {"atMs": call(now)},
                        {"verified": False},
                    ),
                    "=",
                )
                call(
                    get(transaction, "update", False),
                    ("brokerDocumentRequests/" + string(id) + ""),
                    obj(
                        {"status": get(record, "status", False)},
                        {"submission": get(record, "submission", False)},
                        {"currentUploadId": None},
                        {"currentUploadUid": None},
                        {"pendingBankDetails": None},
                        {"pendingLinkedInDetails": None},
                        {"reason": ""},
                    ),
                )
                update = call(documentSubmittedUpdate, id, record)
                call(
                    get(transaction, "set", False),
                    (
                        "users/"
                        + string(get(record, "brokerUid", False))
                        + "/updates/"
                        + string(get(update, "id", False))
                        + ""
                    ),
                    get(update, "data", False),
                )
                call(
                    audit,
                    transaction,
                    id,
                    "paper_submitted_not_identity_verified",
                    get(auth, "uid", False),
                )
                return call(publicResult, id, record, current, True)
                return UNDEFINED

            result = await resolve(call(get(store, "transaction", False), _fn135))

            def _fn143(*_extra):
                pass
                return UNDEFINED

            (
                await resolve(
                    chain_end(
                        call(
                            get(
                                optional_call(
                                    get(files, "cleanup", False), id, uploadId
                                ),
                                "catch",
                                False,
                            ),
                            _fn143,
                        )
                    )
                )
            )
            return result
        except Exception as error:

            @async_function
            async def _fn144(transaction=UNDEFINED, *_extra):
                record = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("brokerDocumentRequests/" + string(id) + ""),
                    )
                )
                if truth(
                    (
                        binary("===", get(record, "status", False), "finalizing")
                        if truth(
                            _v145 := binary(
                                "===",
                                chain_end(get(record, "currentUploadId", True)),
                                uploadId,
                            )
                        )
                        else _v145
                    )
                ):
                    call(
                        get(transaction, "update", False),
                        ("brokerDocumentRequests/" + string(id) + ""),
                        obj({"status": "seen"}),
                    )
                return UNDEFINED

            (await resolve(call(get(store, "transaction", False), _fn144)))
            raise as_exception(error)
        return UNDEFINED

    return obj(
        {"create": _fn73},
        {"read": _fn84},
        {"record": _fn91},
        {"begin": _fn112},
        {"complete": _fn126},
    )
    return UNDEFINED
