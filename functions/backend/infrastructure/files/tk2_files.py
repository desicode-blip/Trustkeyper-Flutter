"""Private TK2 file finalization."""

from backend.shared.compat import *


from backend.domain.tk2.tk2 import Tk2Error


@async_function
async def readMetadata(file=UNDEFINED, *_extra):
    try:
        _v1 = await resolve(call(get(file, "getMetadata", False)))
        metadata = get(_v1, 0)
        return metadata
    except Exception as error:
        if truth(binary("!==", get(error, "code", False), 404)):
            raise as_exception(error)
        return None
    return UNDEFINED


def confirmPrivateFile(metadata=UNDEFINED, uid=UNDEFINED, *_extra):
    if truth(
        (
            _v2
            if truth(
                _v2 := binary(
                    "!==",
                    chain_end(get(get(metadata, "metadata", True), "sourceUid", True)),
                    uid,
                )
            )
            else get(
                get(metadata, "metadata", False), "firebaseStorageDownloadTokens", False
            )
        )
    ):
        raise as_exception(
            construct(
                Tk2Error,
                "failed-precondition",
                "The private file could not be confirmed.",
            )
        )
    return UNDEFINED


def createTk2FileFinalizer(_arg21=UNDEFINED, *_extra):
    _v22 = _arg21
    getRecord = get(_v22, "getRecord")
    bucket = get(_v22, "bucket")

    @async_function
    async def _fn23(auth=UNDEFINED, path=UNDEFINED, *_extra):
        uid = chain_end(get(auth, "uid", True))
        if truth(unary("!", uid)):
            raise as_exception(construct(Tk2Error, "unauthenticated", "Log in again."))
        js_match = (
            call(
                get(
                    Regex(
                        "^tk2\\/(visits|deals|owners)\\/([A-Za-z0-9_-]{1,128})\\/([A-Za-z0-9_-]{1,64}\\.[A-Za-z0-9]{1,16})$",
                        "",
                    ),
                    "exec",
                    False,
                ),
                path,
            )
            if truth(_v24 := binary("===", unary("typeof", path), "string"))
            else _v24
        )
        if truth(unary("!", js_match)):
            raise as_exception(construct(Tk2Error, "invalid-argument", "Unknown file."))
        _v25 = js_match
        kind = get(_v25, 1)
        id = get(_v25, 2)
        visit = binary("===", kind, "visits")
        # Papers a house owner sends from their sign-up link: only that owner adds them.
        owner = binary("===", kind, "owners")
        record = await resolve(
            call(
                getRecord,
                (
                    ("tk2Visits/" + string(id) + "")
                    if truth(visit)
                    else ("tk2Invites/" + string(id) + "")
                    if truth(owner)
                    else ("tk2Deals/" + string(id) + "")
                ),
            )
        )
        if truth(
            (
                _v26
                if truth(_v26 := unary("!", record))
                else unary(
                    "!",
                    (
                        binary("===", get(record, "brokerUid", False), uid)
                        if truth(visit)
                        else binary("===", get(record, "ownerUid", False), uid)
                        if truth(owner)
                        else call(
                            get(
                                array(
                                    [
                                        get(record, "brokerUid", False),
                                        get(record, "tenantUid", False),
                                        get(record, "verifiedOwnerUid", False),
                                    ]
                                ),
                                "includes",
                                False,
                            ),
                            uid,
                        )
                    ),
                )
            )
        ):
            raise as_exception(
                construct(Tk2Error, "permission-denied", "You cannot add a file here.")
            )
        source = call(
            get(bucket, "file", False),
            ("tk2Uploads/" + string(uid) + "/" + string(path) + ""),
        )
        destination = call(get(bucket, "file", False), path)
        existing = await resolve(call(readMetadata, destination))
        if truth(existing):
            call(confirmPrivateFile, existing, uid)
            (
                await resolve(
                    call(get(source, "delete", False), obj({"ignoreNotFound": True}))
                )
            )
            return obj({"path": path})
        original = await resolve(call(readMetadata, source))
        if truth(unary("!", original)):
            raise as_exception(
                construct(Tk2Error, "not-found", "The upload has not finished.")
            )
        size = call(Number, get(original, "size", False))
        type = get(original, "contentType", False)
        document = call(
            get(Regex("^image\\/(jpeg|png)$|^application\\/pdf$", ""), "test", False),
            type,
        )
        dealImage = (
            call(get(Regex("^image\\/(webp|heic)$", ""), "test", False), type)
            if truth(_v27 := unary("!", visit))
            else _v27
        )
        video = (
            call(get(Regex("^video\\/[A-Za-z0-9.+-]+$", ""), "test", False), type)
            if truth(_v28 := binary("===", kind, "deals"))
            else _v28
        )
        if truth(
            (
                _v33
                if truth(
                    _v33 := (
                        _v32
                        if truth(
                            _v32 := (
                                _v29
                                if truth(
                                    _v29 := unary(
                                        "!",
                                        call(get(Number, "isSafeInteger", False), size),
                                    )
                                )
                                else binary("<=", size, 0)
                            )
                        )
                        else unary(
                            "!",
                            (
                                _v31
                                if truth(
                                    _v31 := (
                                        _v30 if truth(_v30 := document) else dealImage
                                    )
                                )
                                else video
                            ),
                        )
                    )
                )
                else binary(
                    ">",
                    size,
                    binary("*", binary("*", (200 if truth(video) else 10), 1024), 1024),
                )
            )
        ):
            raise as_exception(
                construct(
                    Tk2Error,
                    "invalid-argument",
                    "The uploaded file type or size is not allowed.",
                )
            )
        try:
            (
                await resolve(
                    call(
                        get(
                            call(
                                get(bucket, "file", False),
                                get(source, "name", False),
                                obj({"generation": get(original, "generation", False)}),
                            ),
                            "copy",
                            False,
                        ),
                        destination,
                        obj(
                            {"preconditionOpts": obj({"ifGenerationMatch": 0})},
                            {"contentType": type},
                            {"cacheControl": "private, no-store"},
                            {
                                "metadata": obj(
                                    {"sourceUid": uid},
                                    {"firebaseStorageDownloadTokens": None},
                                )
                            },
                        ),
                    )
                )
            )
        except Exception as error:
            if truth(binary("!==", get(error, "code", False), 412)):
                raise as_exception(error)
        call(confirmPrivateFile, (await resolve(call(readMetadata, destination))), uid)
        (
            await resolve(
                call(get(source, "delete", False), obj({"ignoreNotFound": True}))
            )
        )
        return obj({"path": path})
        return UNDEFINED

    return _fn23
    return UNDEFINED
