"""Python port of tk2-callables.js; callable/data contracts preserved."""

from backend.compat import *


def tk2Store(*_extra):
    database = call(getFirestore)

    def _fn1(handler=UNDEFINED, *_extra):
        def _fn2(transaction=UNDEFINED, *_extra):
            @async_function
            async def _fn3(path=UNDEFINED, *_extra):
                return call(
                    get(
                        (
                            await resolve(
                                call(
                                    get(transaction, "get", False),
                                    call(get(database, "doc", False), path),
                                )
                            )
                        ),
                        "data",
                        False,
                    )
                )
                return UNDEFINED

            def _fn4(path=UNDEFINED, data=UNDEFINED, *_extra):
                return call(
                    get(transaction, "update", False),
                    call(get(database, "doc", False), path),
                    obj(
                        data,
                        {"updatedAt": call(get(FieldValue, "serverTimestamp", False))},
                    ),
                )
                return UNDEFINED

            return call(handler, obj({"get": _fn3}, {"update": _fn4}))
            return UNDEFINED

        return call(get(database, "runTransaction", False), _fn2)
        return UNDEFINED

    return obj({"transaction": _fn1})
    return UNDEFINED


@async_function
async def tk2IndexHtml(*_extra):
    global indexCache
    if truth(
        (
            binary(
                "<",
                binary(
                    "-", call(get(Date, "now", False)), get(indexCache, "at", False)
                ),
                binary("*", binary("*", 5, 60), 1000),
            )
            if truth(_v5 := get(indexCache, "html", False))
            else _v5
        )
    ):
        return get(indexCache, "html", False)
    response = await resolve(call(fetch, ("" + string(TK2_SITE) + "/index.html")))
    if truth(unary("!", get(response, "ok", False))):
        raise as_exception(
            construct(
                Error, ("index.html " + string(get(response, "status", False)) + "")
            )
        )
    (
        indexCache := obj(
            {"html": (await resolve(call(get(response, "text", False))))},
            {"at": call(get(Date, "now", False))},
        )
    )
    return get(indexCache, "html", False)
    return UNDEFINED


from backend.firebase_bridge import getApps, initializeApp
from backend.firebase_bridge import FieldValue, getFirestore
from backend.firebase_bridge import getStorage
from backend.firebase_bridge import HttpsError, onCall, onRequest
from backend.tk2 import (
    createTk2FileFinalizer,
    createTk2Service,
    Tk2Error,
    tk2PreviewId,
    tk2PreviewPage,
    tk2PreviewTags,
)

if truth(binary("===", get(call(getApps), "length", False), 0)):
    call(initializeApp)


@async_function
async def _fn6(request=UNDEFINED, *_extra):
    try:
        return await resolve(
            call(
                get(
                    call(createTk2Service, obj({"store": call(tk2Store)})),
                    "confirmVisit",
                    False,
                ),
                get(request, "auth", False),
                get(request, "data", False),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, Tk2Error)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(
                HttpsError, "internal", "The visit could not be confirmed. Try again."
            )
        )
    return UNDEFINED


tk2ConfirmVisit = call(
    onCall,
    obj(
        {"region": "asia-south1"},
        {"invoker": "public"},
        {"maxInstances": 5},
        {"timeoutSeconds": 20},
    ),
    _fn6,
)


@async_function
async def _fn7(request=UNDEFINED, *_extra):
    try:
        database = call(getFirestore)

        @async_function
        async def _fn8(path=UNDEFINED, *_extra):
            return call(
                get(
                    (
                        await resolve(
                            call(
                                get(
                                    call(get(database, "doc", False), path),
                                    "get",
                                    False,
                                )
                            )
                        )
                    ),
                    "data",
                    False,
                )
            )
            return UNDEFINED

        finalize = call(
            createTk2FileFinalizer,
            obj(
                {"getRecord": _fn8},
                {"bucket": call(get(call(getStorage), "bucket", False))},
            ),
        )
        return await resolve(
            call(
                finalize,
                get(request, "auth", False),
                chain_end(get(get(request, "data", False), "path", True)),
            )
        )
    except Exception as error:
        if truth(binary("instanceof", error, Tk2Error)):
            raise as_exception(
                construct(
                    HttpsError, get(error, "code", False), get(error, "message", False)
                )
            )
        raise as_exception(
            construct(HttpsError, "internal", "The file could not be saved. Try again.")
        )
    return UNDEFINED


tk2FinalizeFile = call(
    onCall,
    obj(
        {"region": "asia-south1"},
        {"invoker": "public"},
        {"maxInstances": 5},
        {"timeoutSeconds": 60},
    ),
    _fn7,
)
TK2_SITE = "https://trustkeyper-tk2-staging.web.app"
indexCache = obj({"html": ""}, {"at": 0})


@async_function
async def _fn9(request=UNDEFINED, response=UNDEFINED, *_extra):
    id = call(tk2PreviewId, get(request, "path", False))
    listing = None
    try:
        if truth(id):
            (
                listing := (
                    None
                    if nullish(
                        _v10 := call(
                            get(
                                (
                                    await resolve(
                                        call(
                                            get(
                                                call(
                                                    get(
                                                        call(getFirestore), "doc", False
                                                    ),
                                                    ("tk2Listings/" + string(id) + ""),
                                                ),
                                                "get",
                                                False,
                                            )
                                        )
                                    )
                                ),
                                "data",
                                False,
                            )
                        )
                    )
                    else _v10
                )
            )
    except Exception as _error11:
        (listing := None)
    tags = call(
        tk2PreviewTags,
        listing,
        ("" + string(TK2_SITE) + "" + string(get(request, "path", False)) + ""),
    )
    try:
        page = call(tk2PreviewPage, (await resolve(call(tk2IndexHtml))), tags)
        call(
            get(
                call(
                    get(
                        call(
                            get(response, "set", False),
                            "Cache-Control",
                            "public, max-age=60, s-maxage=300",
                        ),
                        "type",
                        False,
                    ),
                    "html",
                ),
                "send",
                False,
            ),
            page,
        )
    except Exception as _error12:
        target = ("/#l-" + string(id) + "") if truth(id) else "/"
        call(
            get(
                call(
                    get(
                        call(get(response, "set", False), "Cache-Control", "no-cache"),
                        "type",
                        False,
                    ),
                    "html",
                ),
                "send",
                False,
            ),
            (
                "<!DOCTYPE html><html><head>\n    "
                + string(tags)
                + '\n    <meta http-equiv="refresh" content="0; url='
                + string(target)
                + '"></head><body><a href="'
                + string(target)
                + '">Open</a></body></html>'
            ),
        )
    return UNDEFINED


tk2Preview = call(
    onRequest,
    obj(
        {"region": "asia-south1"},
        {"invoker": "public"},
        {"maxInstances": 5},
        {"timeoutSeconds": 15},
        {"memory": "256MiB"},
    ),
    _fn9,
)
