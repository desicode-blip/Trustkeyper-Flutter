"""Python port of owner-lifecycle.js; callable/data contracts preserved."""

from backend.shared.compat import *
from backend.shared.crypto import createHash
from backend.domain.properties.owner_properties import OwnerPropertyError
from backend.domain.accounts.verified_phone import verifiedPhone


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


digest = _fn1


def _fn2(value=UNDEFINED, *_extra):
    return (
        call(get(Regex("^[a-f0-9]{64}$", ""), "test", False), value)
        if truth(_v3 := binary("===", unary("typeof", value), "string"))
        else _v3
    )
    return UNDEFINED


safe = _fn2


def _fn4(value=UNDEFINED, minimum=UNDEFINED, maximum=UNDEFINED, *_extra):
    return (
        binary("<=", get(call(get(value, "trim", False)), "length", False), maximum)
        if truth(
            _v6 := (
                binary(
                    ">=", get(call(get(value, "trim", False)), "length", False), minimum
                )
                if truth(_v5 := binary("===", unary("typeof", value), "string"))
                else _v5
            )
        )
        else _v6
    )
    return UNDEFINED


text = _fn4


def _fn7(value=UNDEFINED, minimum=UNDEFINED, maximum=UNDEFINED, *_extra):
    return (
        binary("<=", value, maximum)
        if truth(
            _v9 := (
                binary(">=", value, minimum)
                if truth(_v8 := call(get(Number, "isSafeInteger", False), value))
                else _v8
            )
        )
        else _v9
    )
    return UNDEFINED


integer = _fn7


def _fn10(value=UNDEFINED, *_extra):
    return (
        binary(
            "===",
            call(
                get(
                    call(
                        get(
                            construct(Date, ("" + string(value) + "T00:00:00Z")),
                            "toISOString",
                            False,
                        )
                    ),
                    "slice",
                    False,
                ),
                0,
                10,
            ),
            value,
        )
        if truth(
            _v13 := (
                call(
                    get(Number, "isFinite", False),
                    call(
                        get(Date, "parse", False), ("" + string(value) + "T00:00:00Z")
                    ),
                )
                if truth(
                    _v12 := (
                        call(
                            get(Regex("^\\d{4}-\\d{2}-\\d{2}$", ""), "test", False),
                            value,
                        )
                        if truth(
                            _v11 := binary("===", unary("typeof", value), "string")
                        )
                        else _v11
                    )
                )
                else _v12
            )
        )
        else _v13
    )
    return UNDEFINED


validDate = _fn10


def _fn14(condition=UNDEFINED, message=UNDEFINED, code=UNDEFINED, *_extra):
    if code is UNDEFINED:
        code = "failed-precondition"
    if truth(unary("!", condition)):
        raise as_exception(construct(OwnerPropertyError, code, message))
    return UNDEFINED


requireValue = _fn14


def ownerLifecycleView(id=UNDEFINED, value=UNDEFINED, *_extra):
    def _fn15(file=UNDEFINED, *_extra):
        return (
            obj(
                {"size": get(file, "size", False)},
                {"sha256": get(file, "sha256", False)},
                {"pageCount": get(file, "pageCount", False)},
            )
            if truth(file)
            else None
        )
        return UNDEFINED

    fileView = _fn15

    def _fn17(_arg18=UNDEFINED, *_extra):
        _v19 = _arg18
        path = get(_v19, "path")
        generation = get(_v19, "generation")
        photo = object_without(_v19, ["path", "generation"])
        return photo
        return UNDEFINED

    return obj(
        value,
        {"id": id},
        {
            "photos": call(
                get(
                    (
                        array([])
                        if nullish(_v16 := get(value, "photos", False))
                        else _v16
                    ),
                    "map",
                    False,
                ),
                _fn17,
            )
        },
        (
            obj(
                {
                    "contract": obj(
                        get(value, "contract", False),
                        {
                            "sourceFile": call(
                                fileView,
                                get(get(value, "contract", False), "sourceFile", False),
                            )
                        },
                        {
                            "signedFile": call(
                                fileView,
                                get(get(value, "contract", False), "signedFile", False),
                            )
                        },
                    )
                }
            )
            if truth(get(value, "contract", False))
            else obj()
        ),
    )
    return UNDEFINED


def createOwnerLifecycleService(_arg20=UNDEFINED, *_extra):
    _v21 = _arg20
    auth = get(_v21, "auth")
    store = get(_v21, "store")
    files = get(_v21, "files")
    photos = get(_v21, "photos")
    _v22 = get(_v21, "now")
    if _v22 is UNDEFINED:
        _v22 = get(Date, "now", False)
    now = _v22

    @async_function
    async def identity(transaction=UNDEFINED, admin=UNDEFINED, *_extra):
        if admin is UNDEFINED:
            admin = False
        call(
            requireValue,
            chain_end(get(auth, "uid", True)),
            "Log in again.",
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
            (
                (
                    chain_end(
                        call(
                            get(get(profile, "roles", True), "includes", True), "admin"
                        )
                    )
                    if truth(admin)
                    else (
                        binary(
                            "===",
                            call(verifiedPhone, auth),
                            get(profile, "phone", False),
                        )
                        if truth(
                            _v23 := chain_end(
                                call(
                                    get(get(profile, "roles", True), "includes", True),
                                    "owner",
                                )
                            )
                        )
                        else _v23
                    )
                )
                if truth(
                    _v24 := binary("!==", chain_end(get(profile, "paused", True)), True)
                )
                else _v24
            ),
            "This account cannot change this property.",
            "permission-denied",
        )
        return profile
        return UNDEFINED

    @async_function
    async def home(transaction=UNDEFINED, id=UNDEFINED, admin=UNDEFINED, *_extra):
        if admin is UNDEFINED:
            admin = False
        call(requireValue, call(safe, id), "Open a saved property.", "invalid-argument")
        (await resolve(call(identity, transaction, admin)))
        property = await resolve(
            call(get(transaction, "get", False), ("ownerProperties/" + string(id) + ""))
        )
        call(
            requireValue,
            (
                (
                    _v25
                    if truth(_v25 := admin)
                    else binary(
                        "===", get(property, "ownerUid", False), get(auth, "uid", False)
                    )
                )
                if truth(_v26 := property)
                else _v26
            ),
            "This property is private to its owner.",
            "permission-denied",
        )
        return property
        return UNDEFINED

    def write(
        transaction=UNDEFINED,
        id=UNDEFINED,
        current=UNDEFINED,
        next=UNDEFINED,
        action=UNDEFINED,
        detail=UNDEFINED,
        *_extra,
    ):
        if detail is UNDEFINED:
            detail = obj()
        assign(next, "revision", binary("+", get(current, "revision", False), 1), "=")
        assign(next, "updatedAtMs", call(now), "=")
        call(
            get(transaction, "set", False), ("ownerProperties/" + string(id) + ""), next
        )
        call(
            get(transaction, "set", False),
            (
                "adminAuditLogs/owner-property-"
                + string(id)
                + "-"
                + string(get(next, "revision", False))
                + ""
            ),
            obj(
                {"action": action},
                {"actorUid": get(auth, "uid", False)},
                {"propertyId": id},
                {"revision": get(next, "revision", False)},
                detail,
                {"createdAtMs": call(now)},
            ),
        )
        return call(ownerLifecycleView, id, next)
        return UNDEFINED

    def currentRevision(property=UNDEFINED, revision=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary("===", get(property, "revision", False), revision)
                if truth(
                    _v27 := call(
                        integer, revision, 1, get(Number, "MAX_SAFE_INTEGER", False)
                    )
                )
                else _v27
            ),
            "This property changed on another device. Refresh before continuing.",
            "aborted",
        )
        return UNDEFINED

    def listing(property=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                binary(
                    "===",
                    chain_end(get(get(property, "contract", False), "status", True)),
                    "signed",
                )
                if truth(
                    _v29 := (
                        binary("===", get(property, "status", False), "listing_live")
                        if truth(
                            _v28 := binary(
                                "===",
                                chain_end(
                                    get(get(property, "listing", True), "status", True)
                                ),
                                "live",
                            )
                        )
                        else _v28
                    )
                )
                else _v29
            ),
            "This listing is no longer available.",
            "not-found",
        )
        return obj(
            {"title": get(get(property, "listing", False), "title", False)},
            {"locality": get(get(property, "listing", False), "locality", False)},
            {"rooms": get(get(property, "details", False), "rooms", False)},
            {"furnishing": get(get(property, "details", False), "furnishing", False)},
            {"features": get(get(property, "details", False), "features", False)},
            {"pets": get(get(property, "details", False), "pets", False)},
            {"whoCanStay": get(get(property, "details", False), "whoCanStay", False)},
            {
                "availableFrom": get(
                    get(property, "details", False), "availableFrom", False
                )
            },
            {"rentPaise": get(get(property, "details", False), "rentPaise", False)},
            {
                "depositPaise": get(
                    get(property, "details", False), "depositPaise", False
                )
            },
            {
                "maintenancePaise": get(
                    get(property, "details", False), "maintenancePaise", False
                )
            },
            {
                "photoCount": (
                    0
                    if nullish(
                        _v30 := chain_end(
                            get(get(property, "photos", False), "length", True)
                        )
                    )
                    else _v30
                )
            },
        )
        return UNDEFINED

    @async_function
    async def prospect(transaction=UNDEFINED, *_extra):
        call(
            requireValue,
            (
                call(verifiedPhone, auth)
                if truth(_v31 := chain_end(get(auth, "uid", True)))
                else _v31
            ),
            "Verify your phone to contact TrustKeyper about this home.",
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
            "This account is paused.",
            "permission-denied",
        )
        return call(verifiedPhone, auth)
        return UNDEFINED

    @async_function
    async def _fn32(_arg33=UNDEFINED, *_extra):
        _v34 = _arg33
        id = get(_v34, "id")
        revision = get(_v34, "revision")
        operationId = get(_v34, "operationId")
        kind = get(_v34, "kind")
        spec = get(_v34, "spec")
        reference = get(_v34, "reference")
        originalChecked = get(_v34, "originalChecked")
        signaturesChecked = get(_v34, "signaturesChecked")
        call(
            requireValue,
            (
                (
                    _v42
                    if truth(_v42 := binary("!==", kind, "signed"))
                    else binary("===", signaturesChecked, True)
                )
                if truth(
                    _v43 := (
                        binary("===", originalChecked, True)
                        if truth(
                            _v41 := (
                                call(safe, get(spec, "sha256", False))
                                if truth(
                                    _v40 := (
                                        call(
                                            integer,
                                            get(spec, "size", False),
                                            1,
                                            20971520,
                                        )
                                        if truth(
                                            _v39 := (
                                                binary(
                                                    "===",
                                                    chain_end(
                                                        get(spec, "contentType", True)
                                                    ),
                                                    "application/pdf",
                                                )
                                                if truth(
                                                    _v38 := (
                                                        call(
                                                            get(
                                                                Regex(
                                                                    "^[a-f0-9]{32}$", ""
                                                                ),
                                                                "test",
                                                                False,
                                                            ),
                                                            operationId,
                                                        )
                                                        if truth(
                                                            _v37 := (
                                                                binary(
                                                                    "===",
                                                                    unary(
                                                                        "typeof",
                                                                        operationId,
                                                                    ),
                                                                    "string",
                                                                )
                                                                if truth(
                                                                    _v36 := (
                                                                        call(
                                                                            text,
                                                                            reference,
                                                                            3,
                                                                            200,
                                                                        )
                                                                        if truth(
                                                                            _v35
                                                                            := call(
                                                                                get(
                                                                                    array(
                                                                                        [
                                                                                            "source",
                                                                                            "signed",
                                                                                        ]
                                                                                    ),
                                                                                    "includes",
                                                                                    False,
                                                                                ),
                                                                                kind,
                                                                            )
                                                                        )
                                                                        else _v35
                                                                    )
                                                                )
                                                                else _v36
                                                            )
                                                        )
                                                        else _v37
                                                    )
                                                )
                                                else _v38
                                            )
                                        )
                                        else _v39
                                    )
                                )
                                else _v40
                            )
                        )
                        else _v41
                    )
                )
                else _v43
            ),
            "Review the actual owner contract PDF, reference, terms and signatures before uploading.",
            "invalid-argument",
        )
        uploadId = call(
            digest, array([chain_end(get(auth, "uid", True)), id, operationId, kind])
        )
        payload = call(
            digest,
            array([id, revision, kind, spec, call(get(reference, "trim", False))]),
        )

        @async_function
        async def _fn44(transaction=UNDEFINED, *_extra):
            property = await resolve(call(home, transaction, id, True))
            existing = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerContractUploads/" + string(uploadId) + ""),
                )
            )
            if truth(existing):
                call(
                    requireValue,
                    (
                        binary(
                            "===", get(existing, "uid", False), get(auth, "uid", False)
                        )
                        if truth(
                            _v45 := binary(
                                "===", get(existing, "payload", False), payload
                            )
                        )
                        else _v45
                    ),
                    "Keep the same PDF and reference for this retry.",
                    "already-exists",
                )
                call(
                    requireValue,
                    (
                        _v46
                        if truth(
                            _v46 := binary(
                                "===", get(existing, "status", False), "completed"
                            )
                        )
                        else binary(">", get(existing, "expiresAtMs", False), call(now))
                    ),
                    "This upload expired.",
                )
                return obj(
                    {"uploadId": uploadId},
                    {
                        "path": (
                            "ownerContractUploads/"
                            + string(get(auth, "uid", False))
                            + "/"
                            + string(uploadId)
                            + "/contract.pdf"
                        )
                    },
                    {
                        "completed": binary(
                            "===", get(existing, "status", False), "completed"
                        )
                    },
                )
            call(currentRevision, property, revision)
            call(
                requireValue,
                (
                    (
                        unary(
                            "!",
                            chain_end(
                                get(get(property, "contract", False), "consent", True)
                            ),
                        )
                        if truth(
                            _v47 := binary(
                                "===", get(property, "status", False), "fee_offered"
                            )
                        )
                        else _v47
                    )
                    if truth(binary("===", kind, "source"))
                    else (
                        binary(
                            "===",
                            chain_end(
                                get(get(property, "contract", False), "status", True)
                            ),
                            "accepted",
                        )
                        if truth(
                            _v48 := binary(
                                "===",
                                get(property, "status", False),
                                "contract_accepted",
                            )
                        )
                        else _v48
                    )
                ),
                "Publish terms after the fee offer; publish a signed original only after owner consent.",
            )
            call(
                requireValue,
                (
                    _v49
                    if truth(_v49 := binary("!==", kind, "signed"))
                    else binary(
                        "!==",
                        get(spec, "sha256", False),
                        get(
                            get(get(property, "contract", False), "sourceFile", False),
                            "sha256",
                            False,
                        ),
                    )
                ),
                "The unsigned contract is not a signed original.",
                "invalid-argument",
            )
            call(
                get(transaction, "set", False),
                ("ownerContractUploads/" + string(uploadId) + ""),
                obj(
                    {"uid": get(auth, "uid", False)},
                    {"propertyId": id},
                    {"revision": revision},
                    {"kind": kind},
                    {"spec": spec},
                    {"reference": call(get(reference, "trim", False))},
                    {"payload": payload},
                    {"status": "uploading"},
                    {"expiresAtMs": binary("+", call(now), 3600000)},
                    {
                        "offerVersion": get(
                            get(property, "feeOffer", False), "version", False
                        )
                    },
                    {"originalChecked": True},
                    {"signaturesChecked": binary("===", kind, "signed")},
                ),
            )
            return obj(
                {"uploadId": uploadId},
                {
                    "path": (
                        "ownerContractUploads/"
                        + string(get(auth, "uid", False))
                        + "/"
                        + string(uploadId)
                        + "/contract.pdf"
                    )
                },
                {"completed": False},
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn44)
        return UNDEFINED

    @async_function
    async def _fn50(_arg51=UNDEFINED, *_extra):
        _v52 = _arg51
        uploadId = get(_v52, "uploadId")
        call(
            requireValue,
            call(safe, uploadId),
            "Reopen the contract upload.",
            "invalid-argument",
        )

        @async_function
        async def _fn53(transaction=UNDEFINED, *_extra):
            (await resolve(call(identity, transaction, True)))
            grant = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerContractUploads/" + string(uploadId) + ""),
                )
            )
            call(
                requireValue,
                binary(
                    "===", chain_end(get(grant, "uid", True)), get(auth, "uid", False)
                ),
                "This upload belongs to another administrator.",
                "permission-denied",
            )
            property = await resolve(
                call(home, transaction, get(grant, "propertyId", False), True)
            )
            if truth(binary("!==", get(grant, "status", False), "completed")):
                call(currentRevision, property, get(grant, "revision", False))
                call(
                    requireValue,
                    binary(">", get(grant, "expiresAtMs", False), call(now)),
                    "This upload expired.",
                )
            return obj({"grant": grant}, {"property": property})
            return UNDEFINED

        context = await resolve(call(get(store, "transaction", False), _fn53))
        if truth(
            binary(
                "===", get(get(context, "grant", False), "status", False), "completed"
            )
        ):
            return call(
                ownerLifecycleView,
                get(get(context, "grant", False), "propertyId", False),
                get(context, "property", False),
            )
        file = await resolve(
            call(get(files, "snapshot", False), get(context, "grant", False), uploadId)
        )

        @async_function
        async def _fn54(transaction=UNDEFINED, *_extra):
            property = await resolve(
                call(
                    home,
                    transaction,
                    get(get(context, "grant", False), "propertyId", False),
                    True,
                )
            )
            grant = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerContractUploads/" + string(uploadId) + ""),
                )
            )
            if truth(binary("===", get(grant, "status", False), "completed")):
                return call(
                    ownerLifecycleView, get(grant, "propertyId", False), property
                )
            call(currentRevision, property, get(grant, "revision", False))
            call(
                requireValue,
                (
                    binary(
                        "===",
                        get(grant, "offerVersion", False),
                        get(get(property, "feeOffer", False), "version", False),
                    )
                    if truth(
                        _v56 := (
                            binary(">", get(grant, "expiresAtMs", False), call(now))
                            if truth(
                                _v55 := binary(
                                    "===",
                                    get(grant, "payload", False),
                                    get(get(context, "grant", False), "payload", False),
                                )
                            )
                            else _v55
                        )
                    )
                    else _v56
                ),
                "The contract terms changed. Refresh before uploading.",
                "aborted",
            )
            call(
                requireValue,
                (
                    binary("===", get(property, "status", False), "fee_offered")
                    if truth(binary("===", get(grant, "kind", False), "source"))
                    else binary(
                        "===", get(property, "status", False), "contract_accepted"
                    )
                ),
                "The contract stage changed. Refresh.",
                "aborted",
            )
            call(
                requireValue,
                (
                    _v57
                    if truth(_v57 := binary("!==", get(grant, "kind", False), "signed"))
                    else binary(
                        "!==",
                        get(file, "sha256", False),
                        get(
                            get(get(property, "contract", False), "sourceFile", False),
                            "sha256",
                            False,
                        ),
                    )
                ),
                "An actual signed original is required.",
                "invalid-argument",
            )
            contract = (
                obj(
                    {"status": "ready"},
                    {"sourceFile": file},
                    {"offerVersion": get(grant, "offerVersion", False)},
                    {"publishedAtMs": call(now)},
                    {"publishedByUid": get(auth, "uid", False)},
                    {"reference": get(grant, "reference", False)},
                )
                if truth(binary("===", get(grant, "kind", False), "source"))
                else obj(
                    get(property, "contract", False),
                    {"status": "signed"},
                    {"signedFile": file},
                    {"signedAtMs": call(now)},
                    {"signedReference": get(grant, "reference", False)},
                    {"signaturesCheckedByUid": get(auth, "uid", False)},
                )
            )
            call(
                get(transaction, "update", False),
                ("ownerContractUploads/" + string(uploadId) + ""),
                obj({"status": "completed"}),
            )
            return call(
                write,
                transaction,
                get(grant, "propertyId", False),
                property,
                obj(
                    property,
                    {"contract": contract},
                    {
                        "status": (
                            "fee_offered"
                            if truth(binary("===", get(grant, "kind", False), "source"))
                            else "plan_active"
                        )
                    },
                    {
                        "feeOffer": obj(
                            get(property, "feeOffer", False),
                            {
                                "status": (
                                    "offered"
                                    if truth(
                                        binary(
                                            "===", get(grant, "kind", False), "source"
                                        )
                                    )
                                    else "accepted"
                                )
                            },
                        )
                    },
                ),
                (
                    "owner_contract_terms_published"
                    if truth(binary("===", get(grant, "kind", False), "source"))
                    else "owner_signed_contract_received"
                ),
                obj(
                    {"sha256": get(file, "sha256", False)},
                    {"reference": get(grant, "reference", False)},
                    {"originalChecked": True},
                    {"signaturesChecked": get(grant, "signaturesChecked", False)},
                ),
            )
            return UNDEFINED

        result = await resolve(call(get(store, "transaction", False), _fn54))

        def _fn58(*_extra):
            pass
            return UNDEFINED

        (
            await resolve(
                call(
                    get(
                        call(
                            get(files, "cleanup", False),
                            get(context, "grant", False),
                            uploadId,
                        ),
                        "catch",
                        False,
                    ),
                    _fn58,
                )
            )
        )
        return result
        return UNDEFINED

    @async_function
    async def _fn59(_arg60=UNDEFINED, *_extra):
        _v61 = _arg60
        id = get(_v61, "id")
        _v62 = get(_v61, "signed")
        if _v62 is UNDEFINED:
            _v62 = False
        signed = _v62
        _v63 = get(_v61, "admin")
        if _v63 is UNDEFINED:
            _v63 = False
        admin = _v63

        def _fn64(transaction=UNDEFINED, *_extra):
            return call(home, transaction, id, admin)
            return UNDEFINED

        property = await resolve(call(get(store, "transaction", False), _fn64))
        file = (
            chain_end(get(get(property, "contract", False), "signedFile", True))
            if truth(signed)
            else chain_end(get(get(property, "contract", False), "sourceFile", True))
        )
        call(requireValue, file, "Your contract copy is not ready yet.", "not-found")
        return obj(
            {"id": id},
            {"signed": signed},
            {"size": get(file, "size", False)},
            {"sha256": get(file, "sha256", False)},
            {"pageCount": get(file, "pageCount", False)},
            {"base64": (await resolve(call(get(files, "read", False), file)))},
        )
        return UNDEFINED

    @async_function
    async def _fn65(_arg66=UNDEFINED, *_extra):
        _v67 = _arg66
        id = get(_v67, "id")
        revision = get(_v67, "revision")
        action = get(_v67, "action")
        input = object_without(_v67, ["id", "revision", "action"])
        adminActions = array(["check_tenant", "link_agreement"])
        call(
            requireValue,
            call(
                get(
                    array(
                        [
                            "begin_consent",
                            "confirm_consent",
                            "publish_listing",
                            "pause_listing",
                            "check_tenant",
                            "visit",
                            "decline_tenant",
                            "choose_tenant",
                            "link_agreement",
                        ]
                    ),
                    "includes",
                    False,
                ),
                action,
            ),
            "Choose a supported property action.",
            "invalid-argument",
        )

        @async_function
        async def _fn68(transaction=UNDEFINED, *_extra):
            property = await resolve(
                call(
                    home,
                    transaction,
                    id,
                    call(get(adminActions, "includes", False), action),
                )
            )
            tenancyProperty = await resolve(
                call(get(transaction, "get", False), ("properties/" + string(id) + ""))
            )
            challenge = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "ownerContractChallenges/"
                                + string(get(input, "challengeId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(
                    (
                        call(safe, get(input, "challengeId", False))
                        if truth(_v69 := binary("===", action, "confirm_consent"))
                        else _v69
                    )
                )
                else None
            )
            agreement = (
                (
                    await resolve(
                        call(
                            get(transaction, "get", False),
                            (
                                "agreements/"
                                + string(get(input, "agreementId", False))
                                + ""
                            ),
                        )
                    )
                )
                if truth(
                    (
                        unary(
                            "!",
                            call(
                                get(
                                    get(input, "agreementId", False), "includes", False
                                ),
                                "/",
                            ),
                        )
                        if truth(
                            _v71 := (
                                call(text, get(input, "agreementId", False), 1, 150)
                                if truth(
                                    _v70 := binary("===", action, "link_agreement")
                                )
                                else _v70
                            )
                        )
                        else _v71
                    )
                )
                else None
            )
            if truth(
                (
                    binary(
                        "===",
                        chain_end(
                            get(
                                get(get(property, "contract", False), "consent", True),
                                "challengeId",
                                True,
                            )
                        ),
                        get(input, "challengeId", False),
                    )
                    if truth(_v72 := binary("===", action, "confirm_consent"))
                    else _v72
                )
            ):
                call(
                    requireValue,
                    (
                        binary("===", get(input, "acceptTerms", False), True)
                        if truth(
                            _v74 := (
                                binary("===", get(input, "readTerms", False), True)
                                if truth(
                                    _v73 := binary(
                                        "===",
                                        chain_end(get(challenge, "uid", True)),
                                        get(auth, "uid", False),
                                    )
                                )
                                else _v73
                            )
                        )
                        else _v74
                    ),
                    "Confirm the terms.",
                    "permission-denied",
                )
                return call(ownerLifecycleView, id, property)
            call(currentRevision, property, revision)
            if truth(binary("===", action, "begin_consent")):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            get(
                                get(property, "contract", False), "offerVersion", False
                            ),
                            get(get(property, "feeOffer", False), "version", False),
                        )
                        if truth(
                            _v76 := (
                                binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(property, "contract", False),
                                            "status",
                                            True,
                                        )
                                    ),
                                    "ready",
                                )
                                if truth(
                                    _v75 := binary(
                                        "===",
                                        get(property, "status", False),
                                        "fee_offered",
                                    )
                                )
                                else _v75
                            )
                        )
                        else _v76
                    ),
                    "Read the current full contract before agreeing.",
                )
                call(
                    requireValue,
                    (
                        call(
                            get(Regex("^[a-f0-9]{32}$", ""), "test", False),
                            get(input, "operationId", False),
                        )
                        if truth(
                            _v77 := binary(
                                "===",
                                unary("typeof", get(input, "operationId", False)),
                                "string",
                            )
                        )
                        else _v77
                    ),
                    "Start a new verification.",
                    "invalid-argument",
                )
                challengeId = call(
                    digest,
                    array(
                        [get(auth, "uid", False), id, get(input, "operationId", False)]
                    ),
                )
                existing = await resolve(
                    call(
                        get(transaction, "get", False),
                        ("ownerContractChallenges/" + string(challengeId) + ""),
                    )
                )
                call(
                    requireValue,
                    (
                        _v79
                        if truth(_v79 := unary("!", existing))
                        else (
                            binary(
                                "===",
                                get(existing, "sha256", False),
                                get(
                                    get(
                                        get(property, "contract", False),
                                        "sourceFile",
                                        False,
                                    ),
                                    "sha256",
                                    False,
                                ),
                            )
                            if truth(
                                _v78 := binary(
                                    ">", get(existing, "expiresAtMs", False), call(now)
                                )
                            )
                            else _v78
                        )
                    ),
                    "This verification expired. Request a new code.",
                )
                if truth(unary("!", existing)):
                    call(
                        get(transaction, "set", False),
                        ("ownerContractChallenges/" + string(challengeId) + ""),
                        obj(
                            {"uid": get(auth, "uid", False)},
                            {"propertyId": id},
                            {"issuedAtMs": call(now)},
                            {"expiresAtMs": binary("+", call(now), 300000)},
                            {
                                "sha256": get(
                                    get(
                                        get(property, "contract", False),
                                        "sourceFile",
                                        False,
                                    ),
                                    "sha256",
                                    False,
                                )
                            },
                            {
                                "offerVersion": get(
                                    get(property, "feeOffer", False), "version", False
                                )
                            },
                        ),
                    )
                return obj(
                    {"challengeId": challengeId},
                    {
                        "expiresAtMs": (
                            binary("+", call(now), 300000)
                            if nullish(
                                _v80 := chain_end(get(existing, "expiresAtMs", True))
                            )
                            else _v80
                        )
                    },
                )
            if truth(binary("===", action, "confirm_consent")):
                call(
                    requireValue,
                    (
                        binary(
                            "===",
                            chain_end(
                                get(get(property, "contract", False), "status", True)
                            ),
                            "ready",
                        )
                        if truth(
                            _v85 := (
                                binary(
                                    "===",
                                    get(challenge, "offerVersion", False),
                                    get(
                                        get(property, "feeOffer", False),
                                        "version",
                                        False,
                                    ),
                                )
                                if truth(
                                    _v84 := (
                                        binary(
                                            "===",
                                            get(challenge, "sha256", False),
                                            chain_end(
                                                get(
                                                    get(
                                                        get(
                                                            property, "contract", False
                                                        ),
                                                        "sourceFile",
                                                        True,
                                                    ),
                                                    "sha256",
                                                    True,
                                                )
                                            ),
                                        )
                                        if truth(
                                            _v83 := (
                                                binary(
                                                    ">",
                                                    get(
                                                        challenge, "expiresAtMs", False
                                                    ),
                                                    call(now),
                                                )
                                                if truth(
                                                    _v82 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                challenge,
                                                                "propertyId",
                                                                False,
                                                            ),
                                                            id,
                                                        )
                                                        if truth(
                                                            _v81 := binary(
                                                                "===",
                                                                chain_end(
                                                                    get(
                                                                        challenge,
                                                                        "uid",
                                                                        True,
                                                                    )
                                                                ),
                                                                get(auth, "uid", False),
                                                            )
                                                        )
                                                        else _v81
                                                    )
                                                )
                                                else _v82
                                            )
                                        )
                                        else _v83
                                    )
                                )
                                else _v84
                            )
                        )
                        else _v85
                    ),
                    "The terms changed or verification expired. Read the contract and request a new code.",
                )
                call(
                    requireValue,
                    (
                        binary(
                            "<=",
                            binary(
                                "*",
                                get(get(auth, "token", False), "auth_time", False),
                                1000,
                            ),
                            binary("+", call(now), 5000),
                        )
                        if truth(
                            _v90 := (
                                binary(
                                    ">=",
                                    get(get(auth, "token", False), "auth_time", False),
                                    call(
                                        get(Math, "ceil", False),
                                        binary(
                                            "/",
                                            get(challenge, "issuedAtMs", False),
                                            1000,
                                        ),
                                    ),
                                )
                                if truth(
                                    _v89 := (
                                        call(
                                            get(Number, "isSafeInteger", False),
                                            get(
                                                get(auth, "token", False),
                                                "auth_time",
                                                False,
                                            ),
                                        )
                                        if truth(
                                            _v88 := (
                                                binary(
                                                    "===",
                                                    chain_end(
                                                        get(
                                                            get(
                                                                get(
                                                                    auth, "token", False
                                                                ),
                                                                "firebase",
                                                                True,
                                                            ),
                                                            "sign_in_provider",
                                                            True,
                                                        )
                                                    ),
                                                    "phone",
                                                )
                                                if truth(
                                                    _v87 := (
                                                        binary(
                                                            "===",
                                                            get(
                                                                input,
                                                                "acceptTerms",
                                                                False,
                                                            ),
                                                            True,
                                                        )
                                                        if truth(
                                                            _v86 := binary(
                                                                "===",
                                                                get(
                                                                    input,
                                                                    "readTerms",
                                                                    False,
                                                                ),
                                                                True,
                                                            )
                                                        )
                                                        else _v86
                                                    )
                                                )
                                                else _v87
                                            )
                                        )
                                        else _v88
                                    )
                                )
                                else _v89
                            )
                        )
                        else _v90
                    ),
                    "Verify the new phone OTP for these contract terms.",
                    "unauthenticated",
                )
                return call(
                    write,
                    transaction,
                    id,
                    property,
                    obj(
                        property,
                        {"status": "contract_accepted"},
                        {
                            "contract": obj(
                                get(property, "contract", False),
                                {"status": "accepted"},
                                {
                                    "consent": obj(
                                        {
                                            "challengeId": get(
                                                input, "challengeId", False
                                            )
                                        },
                                        {"uid": get(auth, "uid", False)},
                                        {"phone": call(verifiedPhone, auth)},
                                        {"sha256": get(challenge, "sha256", False)},
                                        {
                                            "offerVersion": get(
                                                challenge, "offerVersion", False
                                            )
                                        },
                                        {"acceptedAtMs": call(now)},
                                        {
                                            "authTime": get(
                                                get(auth, "token", False),
                                                "auth_time",
                                                False,
                                            )
                                        },
                                        {"readTerms": True},
                                        {"acceptTerms": True},
                                    )
                                },
                            )
                        },
                    ),
                    "owner_contract_consent_recorded",
                )
            if truth(binary("===", action, "publish_listing")):
                call(
                    requireValue,
                    (
                        unary(
                            "!",
                            chain_end(get(tenancyProperty, "activeAgreementId", True)),
                        )
                        if truth(
                            _v92 := (
                                binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(property, "contract", False),
                                            "status",
                                            True,
                                        )
                                    ),
                                    "signed",
                                )
                                if truth(
                                    _v91 := call(
                                        get(
                                            array(["plan_active", "listing_paused"]),
                                            "includes",
                                            False,
                                        ),
                                        get(property, "status", False),
                                    )
                                )
                                else _v91
                            )
                        )
                        else _v92
                    ),
                    "Complete your owner contract before listing an unoccupied property.",
                )
                call(
                    requireValue,
                    (
                        binary("===", get(input, "publicPhotosApproved", False), True)
                        if truth(
                            _v96 := (
                                binary(
                                    ">",
                                    chain_end(
                                        get(
                                            get(property, "photos", False),
                                            "length",
                                            True,
                                        )
                                    ),
                                    0,
                                )
                                if truth(
                                    _v95 := (
                                        binary(
                                            "===",
                                            get(input, "publicDetailsApproved", False),
                                            True,
                                        )
                                        if truth(
                                            _v94 := (
                                                call(
                                                    text,
                                                    get(input, "locality", False),
                                                    3,
                                                    150,
                                                )
                                                if truth(
                                                    _v93 := call(
                                                        text,
                                                        get(input, "title", False),
                                                        3,
                                                        100,
                                                    )
                                                )
                                                else _v93
                                            )
                                        )
                                        else _v94
                                    )
                                )
                                else _v95
                            )
                        )
                        else _v96
                    ),
                    "Review the public title, locality and actual property photos.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    unary("!", get(property, "chosenTenantId", False)),
                    "Finish or cancel the selected tenant’s agreement before relisting.",
                )
                return call(
                    write,
                    transaction,
                    id,
                    property,
                    obj(
                        property,
                        {"status": "listing_live"},
                        {
                            "listing": obj(
                                get(property, "listing", False),
                                {
                                    "title": call(
                                        get(get(input, "title", False), "trim", False)
                                    )
                                },
                                {
                                    "locality": call(
                                        get(
                                            get(input, "locality", False), "trim", False
                                        )
                                    )
                                },
                                {"status": "live"},
                                {"publishedAtMs": call(now)},
                                {"publicDetailsApproved": True},
                                {"publicPhotosApproved": True},
                                {
                                    "views": (
                                        0
                                        if nullish(
                                            _v97 := chain_end(
                                                get(
                                                    get(property, "listing", False),
                                                    "views",
                                                    True,
                                                )
                                            )
                                        )
                                        else _v97
                                    )
                                },
                            )
                        },
                        {
                            "candidates": (
                                obj()
                                if nullish(_v98 := get(property, "candidates", False))
                                else _v98
                            )
                        },
                    ),
                    "owner_listing_published",
                )
            if truth(binary("===", action, "pause_listing")):
                call(
                    requireValue,
                    binary(
                        "===",
                        chain_end(get(get(property, "listing", False), "status", True)),
                        "live",
                    ),
                    "This listing is already paused.",
                )
                return call(
                    write,
                    transaction,
                    id,
                    property,
                    obj(
                        property,
                        {"status": "listing_paused"},
                        {
                            "listing": obj(
                                get(property, "listing", False), {"status": "paused"}
                            )
                        },
                    ),
                    "owner_listing_paused",
                )
            candidate = chain_end(
                get(
                    get(property, "candidates", False),
                    get(input, "candidateId", False),
                    True,
                )
            )
            call(
                requireValue,
                (
                    candidate
                    if truth(_v99 := call(safe, get(input, "candidateId", False)))
                    else _v99
                ),
                "Open a tenant who actually enquired about this home.",
                "not-found",
            )
            candidates = obj(get(property, "candidates", False))
            if truth(binary("===", action, "check_tenant")):
                call(
                    requireValue,
                    (
                        call(text, get(input, "reference", False), 3, 200)
                        if truth(
                            _v102 := (
                                binary(
                                    "===", get(input, "identityChecked", False), True
                                )
                                if truth(
                                    _v101 := (
                                        call(
                                            get(
                                                array(
                                                    ["interested", "visit_confirmed"]
                                                ),
                                                "includes",
                                                False,
                                            ),
                                            get(candidate, "status", False),
                                        )
                                        if truth(
                                            _v100 := binary(
                                                "===",
                                                chain_end(
                                                    get(
                                                        get(property, "listing", False),
                                                        "status",
                                                        True,
                                                    )
                                                ),
                                                "live",
                                            )
                                        )
                                        else _v100
                                    )
                                )
                                else _v101
                            )
                        )
                        else _v102
                    ),
                    "Review the tenant’s actual identity evidence and record its reference.",
                    "invalid-argument",
                )
                assign(
                    candidates,
                    get(input, "candidateId", False),
                    obj(
                        candidate,
                        {
                            "identityCheck": obj(
                                {"checked": True},
                                {
                                    "reference": call(
                                        get(
                                            get(input, "reference", False),
                                            "trim",
                                            False,
                                        )
                                    )
                                },
                                {"checkedByUid": get(auth, "uid", False)},
                                {"checkedAtMs": call(now)},
                            )
                        },
                    ),
                    "=",
                )
            if truth(binary("===", action, "visit")):
                call(
                    requireValue,
                    (
                        binary(
                            "<",
                            call(
                                get(Date, "parse", False),
                                (
                                    ""
                                    + string(get(input, "day", False))
                                    + "T00:00:00+05:30"
                                ),
                            ),
                            binary("+", call(now), binary("*", 60, 86400000)),
                        )
                        if truth(
                            _v107 := (
                                binary(
                                    ">",
                                    call(
                                        get(Date, "parse", False),
                                        (
                                            ""
                                            + string(get(input, "day", False))
                                            + "T"
                                            + string(
                                                call(
                                                    get(
                                                        get(input, "slot", False),
                                                        "slice",
                                                        False,
                                                    ),
                                                    0,
                                                    5,
                                                )
                                            )
                                            + ":00+05:30"
                                        ),
                                    ),
                                    call(now),
                                )
                                if truth(
                                    _v106 := (
                                        call(
                                            get(
                                                array(
                                                    [
                                                        "10:00–12:00",
                                                        "12:00–14:00",
                                                        "16:00–18:00",
                                                    ]
                                                ),
                                                "includes",
                                                False,
                                            ),
                                            get(input, "slot", False),
                                        )
                                        if truth(
                                            _v105 := (
                                                call(
                                                    validDate, get(input, "day", False)
                                                )
                                                if truth(
                                                    _v104 := (
                                                        call(
                                                            get(
                                                                array(
                                                                    [
                                                                        "interested",
                                                                        "visit_confirmed",
                                                                    ]
                                                                ),
                                                                "includes",
                                                                False,
                                                            ),
                                                            get(
                                                                candidate,
                                                                "status",
                                                                False,
                                                            ),
                                                        )
                                                        if truth(
                                                            _v103 := binary(
                                                                "===",
                                                                chain_end(
                                                                    get(
                                                                        get(
                                                                            property,
                                                                            "listing",
                                                                            False,
                                                                        ),
                                                                        "status",
                                                                        True,
                                                                    )
                                                                ),
                                                                "live",
                                                            )
                                                        )
                                                        else _v103
                                                    )
                                                )
                                                else _v104
                                            )
                                        )
                                        else _v105
                                    )
                                )
                                else _v106
                            )
                        )
                        else _v107
                    ),
                    "Confirm a future visit time for an interested tenant.",
                    "invalid-argument",
                )
                assign(
                    candidates,
                    get(input, "candidateId", False),
                    obj(
                        candidate,
                        {"status": "visit_confirmed"},
                        {
                            "visit": obj(
                                {"day": get(input, "day", False)},
                                {"slot": get(input, "slot", False)},
                                {"confirmedAtMs": call(now)},
                            )
                        },
                    ),
                    "=",
                )
            if truth(
                call(
                    get(array(["decline_tenant", "choose_tenant"]), "includes", False),
                    action,
                )
            ):
                call(
                    requireValue,
                    (
                        unary("!", get(property, "chosenTenantId", False))
                        if truth(
                            _v109 := (
                                call(
                                    get(
                                        array(["interested", "visit_confirmed"]),
                                        "includes",
                                        False,
                                    ),
                                    get(candidate, "status", False),
                                )
                                if truth(
                                    _v108 := binary(
                                        "===",
                                        chain_end(
                                            get(
                                                get(property, "listing", False),
                                                "status",
                                                True,
                                            )
                                        ),
                                        "live",
                                    )
                                )
                                else _v108
                            )
                        )
                        else _v109
                    ),
                    "This tenant or listing changed. Refresh before deciding.",
                    "aborted",
                )
                call(
                    requireValue,
                    (
                        _v111
                        if truth(_v111 := binary("!==", action, "choose_tenant"))
                        else (
                            unary(
                                "!",
                                chain_end(
                                    get(tenancyProperty, "activeAgreementId", True)
                                ),
                            )
                            if truth(
                                _v110 := binary(
                                    "===",
                                    chain_end(
                                        get(
                                            get(candidate, "identityCheck", False),
                                            "checked",
                                            True,
                                        )
                                    ),
                                    True,
                                )
                            )
                            else _v110
                        )
                    ),
                    "TrustKeyper must check the tenant’s identity before selection.",
                )
                assign(
                    candidates,
                    get(input, "candidateId", False),
                    obj(
                        candidate,
                        {
                            "status": (
                                "chosen"
                                if truth(binary("===", action, "choose_tenant"))
                                else "declined"
                            )
                        },
                        {"decidedAtMs": call(now)},
                    ),
                    "=",
                )
            if truth(binary("===", action, "link_agreement")):

                def _fn114(person=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(person, "phone", False),
                        get(
                            get(get(property, "contract", False), "consent", False),
                            "phone",
                            False,
                        ),
                    )
                    return UNDEFINED

                def _fn116(person=UNDEFINED, *_extra):
                    return binary(
                        "===",
                        get(person, "phone", False),
                        get(candidate, "phone", False),
                    )
                    return UNDEFINED

                call(
                    requireValue,
                    (
                        chain_end(
                            call(
                                get(get(agreement, "tenants", False), "some", True),
                                _fn116,
                            )
                        )
                        if truth(
                            _v117 := (
                                chain_end(
                                    call(
                                        get(
                                            get(agreement, "owners", False),
                                            "some",
                                            True,
                                        ),
                                        _fn114,
                                    )
                                )
                                if truth(
                                    _v115 := (
                                        binary(
                                            "===",
                                            chain_end(
                                                get(agreement, "propertyId", True)
                                            ),
                                            id,
                                        )
                                        if truth(
                                            _v113 := (
                                                binary(
                                                    "===",
                                                    get(candidate, "status", False),
                                                    "chosen",
                                                )
                                                if truth(
                                                    _v112 := binary(
                                                        "===",
                                                        get(
                                                            property,
                                                            "chosenTenantId",
                                                            False,
                                                        ),
                                                        get(
                                                            input, "candidateId", False
                                                        ),
                                                    )
                                                )
                                                else _v112
                                            )
                                        )
                                        else _v113
                                    )
                                )
                                else _v115
                            )
                        )
                        else _v117
                    ),
                    "Link the actual agreement for this property, owner and chosen tenant.",
                    "invalid-argument",
                )
                call(
                    requireValue,
                    (
                        binary("!==", get(agreement, "status", False), "cancelled")
                        if truth(
                            _v120 := (
                                call(
                                    get(
                                        get(agreement, "participantUids", False),
                                        "includes",
                                        False,
                                    ),
                                    get(candidate, "uid", False),
                                )
                                if truth(
                                    _v119 := (
                                        call(
                                            get(
                                                get(
                                                    agreement, "participantUids", False
                                                ),
                                                "includes",
                                                False,
                                            ),
                                            get(property, "ownerUid", False),
                                        )
                                        if truth(
                                            _v118 := call(
                                                get(Array, "isArray", False),
                                                get(
                                                    agreement, "participantUids", False
                                                ),
                                            )
                                        )
                                        else _v118
                                    )
                                )
                                else _v119
                            )
                        )
                        else _v120
                    ),
                    "Finish the verified participant account linkage before publishing this agreement entry. Keep using the private review links until then.",
                )
                call(
                    requireValue,
                    (
                        _v121
                        if truth(
                            _v121 := unary("!", get(property, "agreementId", False))
                        )
                        else binary(
                            "===",
                            get(property, "agreementId", False),
                            get(input, "agreementId", False),
                        )
                    ),
                    "Another agreement is already linked.",
                    "already-exists",
                )
            return call(
                write,
                transaction,
                id,
                property,
                obj(
                    property,
                    {"candidates": candidates},
                    (
                        obj(
                            {"chosenTenantId": get(input, "candidateId", False)},
                            {"status": "tenant_chosen"},
                            {
                                "listing": obj(
                                    get(property, "listing", False),
                                    {"status": "paused"},
                                )
                            },
                        )
                        if truth(binary("===", action, "choose_tenant"))
                        else obj()
                    ),
                    (
                        obj({"agreementId": get(input, "agreementId", False)})
                        if truth(binary("===", action, "link_agreement"))
                        else obj()
                    ),
                ),
                ("owner_" + string(action) + ""),
                obj({"candidateId": get(input, "candidateId", False)}),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn68)
        return UNDEFINED

    @async_function
    async def _fn122(_arg123=UNDEFINED, *_extra):
        _v124 = _arg123
        id = get(_v124, "id")
        photoIndex = get(_v124, "photoIndex")
        call(requireValue, call(safe, id), "This listing is unavailable.", "not-found")

        def _fn125(transaction=UNDEFINED, *_extra):
            return call(
                get(transaction, "get", False), ("ownerProperties/" + string(id) + "")
            )
            return UNDEFINED

        property = await resolve(call(get(store, "transaction", False), _fn125))
        data = call(listing, property)
        if truth(binary("!=", photoIndex, None)):
            call(
                requireValue,
                call(
                    integer,
                    photoIndex,
                    0,
                    binary("-", get(data, "photoCount", False), 1),
                ),
                "This listing photo is unavailable.",
                "not-found",
            )
            photo = get(get(property, "photos", False), photoIndex, False)
            return obj(
                {"id": id},
                {"index": photoIndex},
                {"contentType": get(photo, "contentType", False)},
                {"size": get(photo, "size", False)},
                {"sha256": get(photo, "sha256", False)},
                {"base64": (await resolve(call(get(photos, "read", False), photo)))},
            )
        return obj({"id": id}, data)
        return UNDEFINED

    @async_function
    async def _fn126(_arg127=UNDEFINED, *_extra):
        _v128 = _arg127
        id = get(_v128, "id")
        action = get(_v128, "action")
        name = get(_v128, "name")
        household = get(_v128, "household")
        work = get(_v128, "work")
        moveIn = get(_v128, "moveIn")
        visitDay = get(_v128, "visitDay")
        visitSlot = get(_v128, "visitSlot")
        call(
            requireValue,
            (
                call(
                    get(array(["view", "interest", "status"]), "includes", False),
                    action,
                )
                if truth(_v129 := call(safe, id))
                else _v129
            ),
            "Open an available listing.",
            "invalid-argument",
        )
        if truth(binary("===", action, "interest")):
            call(
                requireValue,
                (
                    (
                        _v137
                        if truth(_v137 := binary("==", visitDay, None))
                        else (
                            binary(
                                "<",
                                call(
                                    get(Date, "parse", False),
                                    ("" + string(visitDay) + "T00:00:00+05:30"),
                                ),
                                binary("+", call(now), binary("*", 60, 86400000)),
                            )
                            if truth(
                                _v136 := (
                                    binary(
                                        ">",
                                        call(
                                            get(Date, "parse", False),
                                            (
                                                ""
                                                + string(visitDay)
                                                + "T"
                                                + string(
                                                    call(
                                                        get(visitSlot, "slice", False),
                                                        0,
                                                        5,
                                                    )
                                                )
                                                + ":00+05:30"
                                            ),
                                        ),
                                        call(now),
                                    )
                                    if truth(
                                        _v135 := (
                                            call(
                                                get(
                                                    array(
                                                        [
                                                            "10:00–12:00",
                                                            "12:00–14:00",
                                                            "16:00–18:00",
                                                        ]
                                                    ),
                                                    "includes",
                                                    False,
                                                ),
                                                visitSlot,
                                            )
                                            if truth(_v134 := call(validDate, visitDay))
                                            else _v134
                                        )
                                    )
                                    else _v135
                                )
                            )
                            else _v136
                        )
                    )
                    if truth(
                        _v138 := (
                            binary(
                                ">=",
                                moveIn,
                                call(
                                    get(
                                        call(
                                            get(
                                                construct(
                                                    Date,
                                                    binary("+", call(now), 19800000),
                                                ),
                                                "toISOString",
                                                False,
                                            )
                                        ),
                                        "slice",
                                        False,
                                    ),
                                    0,
                                    10,
                                ),
                            )
                            if truth(
                                _v133 := (
                                    call(validDate, moveIn)
                                    if truth(
                                        _v132 := (
                                            call(text, work, 2, 200)
                                            if truth(
                                                _v131 := (
                                                    call(integer, household, 1, 20)
                                                    if truth(
                                                        _v130 := call(
                                                            text, name, 2, 100
                                                        )
                                                    )
                                                    else _v130
                                                )
                                            )
                                            else _v131
                                        )
                                    )
                                    else _v132
                                )
                            )
                            else _v133
                        )
                    )
                    else _v138
                ),
                "Enter your household, work, move-in date and an optional future visit.",
                "invalid-argument",
            )

        @async_function
        async def _fn139(transaction=UNDEFINED, *_extra):
            phone = await resolve(call(prospect, transaction))
            property = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerProperties/" + string(id) + ""),
                )
            )
            if truth(binary("===", action, "status")):
                candidate = chain_end(
                    get(
                        get(property, "candidates", True),
                        call(digest, array([id, phone])),
                        True,
                    )
                )
                if truth(unary("!", candidate)):
                    return obj({"received": False})
                return obj(
                    {"received": True},
                    {"status": get(candidate, "status", False)},
                    {"name": get(candidate, "name", False)},
                    {"moveIn": get(candidate, "moveIn", False)},
                    {
                        "identityChecked": binary(
                            "===",
                            chain_end(
                                get(
                                    get(candidate, "identityCheck", False),
                                    "checked",
                                    True,
                                )
                            ),
                            True,
                        )
                    },
                    {
                        "visit": (
                            None
                            if nullish(_v140 := get(candidate, "visit", False))
                            else _v140
                        )
                    },
                    {
                        "managerName": (
                            None
                            if nullish(
                                _v141 := chain_end(
                                    get(
                                        get(property, "check", False),
                                        "managerName",
                                        True,
                                    )
                                )
                            )
                            else _v141
                        )
                    },
                    {
                        "managerPhone": (
                            None
                            if nullish(
                                _v142 := chain_end(
                                    get(
                                        get(property, "check", False),
                                        "managerPhone",
                                        True,
                                    )
                                )
                            )
                            else _v142
                        )
                    },
                    {
                        "agreementReady": (
                            unary("!", unary("!", get(property, "agreementId", False)))
                            if truth(
                                _v143 := binary(
                                    "===",
                                    get(property, "chosenTenantId", False),
                                    call(digest, array([id, phone])),
                                )
                            )
                            else _v143
                        )
                    },
                )
            call(listing, property)
            call(
                requireValue,
                binary(
                    "!==", get(property, "ownerUid", False), get(auth, "uid", False)
                ),
                "Owner activity is not counted as tenant interest.",
                "permission-denied",
            )
            candidateId = call(digest, array([id, phone]))
            seen = await resolve(
                call(
                    get(transaction, "get", False),
                    ("ownerListingViews/" + string(candidateId) + ""),
                )
            )
            existing = chain_end(
                get(get(property, "candidates", False), candidateId, True)
            )
            call(
                requireValue,
                (
                    _v145
                    if truth(
                        _v145 := (
                            _v144
                            if truth(_v144 := binary("!==", action, "interest"))
                            else unary("!", existing)
                        )
                    )
                    else call(
                        get(
                            array(["interested", "visit_confirmed"]), "includes", False
                        ),
                        get(existing, "status", False),
                    )
                ),
                "Your enquiry is already being handled. Contact the manager.",
            )
            call(
                requireValue,
                (
                    _v148
                    if truth(
                        _v148 := (
                            _v146
                            if truth(_v146 := binary("!==", action, "interest"))
                            else existing
                        )
                    )
                    else binary(
                        "<",
                        get(
                            call(
                                get(Object, "keys", False),
                                (
                                    obj()
                                    if nullish(
                                        _v147 := get(property, "candidates", False)
                                    )
                                    else _v147
                                ),
                            ),
                            "length",
                            False,
                        ),
                        100,
                    )
                ),
                "Contact TrustKeyper directly about this listing.",
                "resource-exhausted",
            )
            if truth(unary("!", seen)):
                call(
                    get(transaction, "set", False),
                    ("ownerListingViews/" + string(candidateId) + ""),
                    obj({"propertyId": id}, {"createdAtMs": call(now)}),
                )
            candidates = obj(get(property, "candidates", False))
            changedIdentity = (
                (
                    _v151
                    if truth(
                        _v151 := (
                            _v150
                            if truth(
                                _v150 := binary(
                                    "!==",
                                    get(existing, "name", False),
                                    call(get(name, "trim", False)),
                                )
                            )
                            else binary(
                                "!==", get(existing, "household", False), household
                            )
                        )
                    )
                    else binary(
                        "!==",
                        get(existing, "work", False),
                        call(get(work, "trim", False)),
                    )
                )
                if truth(
                    _v152 := (
                        existing
                        if truth(_v149 := binary("===", action, "interest"))
                        else _v149
                    )
                )
                else _v152
            )
            if truth(binary("===", action, "interest")):
                assign(
                    candidates,
                    candidateId,
                    obj(
                        existing,
                        (
                            obj({"identityCheck": None})
                            if truth(changedIdentity)
                            else obj()
                        ),
                        {"name": call(get(name, "trim", False))},
                        {"phone": phone},
                        {"uid": get(auth, "uid", False)},
                        {"household": household},
                        {"work": call(get(work, "trim", False))},
                        {"moveIn": moveIn},
                        {
                            "status": (
                                "interested"
                                if nullish(
                                    _v153 := chain_end(get(existing, "status", True))
                                )
                                else _v153
                            )
                        },
                        {
                            "createdAtMs": (
                                call(now)
                                if nullish(
                                    _v154 := chain_end(
                                        get(existing, "createdAtMs", True)
                                    )
                                )
                                else _v154
                            )
                        },
                        {"updatedAtMs": call(now)},
                        (
                            obj(
                                {
                                    "requestedVisit": obj(
                                        {"day": visitDay}, {"slot": visitSlot}
                                    )
                                }
                            )
                            if truth(visitDay)
                            else obj()
                        ),
                    ),
                    "=",
                )
            if truth(
                (
                    _v155
                    if truth(_v155 := unary("!", seen))
                    else binary("===", action, "interest")
                )
            ):
                call(
                    get(transaction, "set", False),
                    ("ownerProperties/" + string(id) + ""),
                    obj(
                        property,
                        {"candidates": candidates},
                        {"revision": binary("+", get(property, "revision", False), 1)},
                        {"updatedAtMs": call(now)},
                        {
                            "listing": obj(
                                get(property, "listing", False),
                                {
                                    "views": binary(
                                        "+",
                                        (
                                            0
                                            if nullish(
                                                _v156 := get(
                                                    get(property, "listing", False),
                                                    "views",
                                                    False,
                                                )
                                            )
                                            else _v156
                                        ),
                                        (0 if truth(seen) else 1),
                                    )
                                },
                            )
                        },
                    ),
                )
            return obj(
                {"received": True},
                (
                    obj(
                        {"candidateId": candidateId},
                        {
                            "status": get(
                                get(candidates, candidateId, False), "status", False
                            )
                        },
                    )
                    if truth(binary("===", action, "interest"))
                    else obj()
                ),
            )
            return UNDEFINED

        return call(get(store, "transaction", False), _fn139)
        return UNDEFINED

    return obj(
        {"beginContract": _fn32},
        {"completeContract": _fn50},
        {"readContract": _fn59},
        {"change": _fn65},
        {"readPublic": _fn122},
        {"enquire": _fn126},
    )
    return UNDEFINED
