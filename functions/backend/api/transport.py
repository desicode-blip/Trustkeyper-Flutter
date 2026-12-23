"""api / transport: one infrastructure responsibility."""

import json
from dataclasses import dataclass, field
from firebase_functions import firestore_fn, https_fn, scheduler_fn
from backend.shared.compat import Buffer, _clean_json, resolve
from backend.infrastructure.firebase.runtime import run
from backend.shared.diagnostics import request_scope


def HttpsError(code, message, *_):
    return https_fn.HttpsError(https_fn.FunctionsErrorCode(code), message)


@dataclass(frozen=True)
class Endpoint:
    kind: str
    settings: dict
    handler: object
    debug: dict = field(default_factory=dict)


def onCall(settings, handler, *_):
    return Endpoint(
        "callable",
        settings,
        handler,
        {"api_module": handler.__module__, "handler": handler.__name__},
    )


def onRequest(settings, handler, *_):
    return Endpoint(
        "http",
        settings,
        handler,
        {"api_module": handler.__module__, "handler": handler.__name__},
    )


def onDocumentCreated(settings, handler, *_):
    return Endpoint(
        "firestore",
        settings,
        handler,
        {"api_module": handler.__module__, "handler": handler.__name__},
    )


def _options(settings):
    mapping = {
        "maxInstances": "max_instances",
        "timeoutSeconds": "timeout_sec",
        "minInstances": "min_instances",
        "memory": "memory",
        "region": "region",
        "cpu": "cpu",
        "concurrency": "concurrency",
        "serviceAccount": "service_account",
        "secrets": "secrets",
        "invoker": "invoker",
        "document": "document",
        "retry": "retry",
    }
    result = {mapping[key]: value for key, value in settings.items() if key in mapping}
    if "memory" in result:
        result["memory"] = int(result["memory"].replace("MiB", ""))
    return result


class HttpResponse:
    def __init__(self):
        self.status_code = 200
        self.headers = {}
        self.body = ""

    def status(self, value, *_):
        self.status_code = value
        return self

    def set(self, key, value, *_):
        self.headers[key] = value
        return self

    def type(self, value, *_):
        self.headers["Content-Type"] = (
            "text/html; charset=utf-8" if value == "html" else value
        )
        return self

    def send(self, value, *_):
        self.body = value
        return self

    def json(self, value, *_):
        self.body = json.dumps(
            _clean_json(value), ensure_ascii=False, separators=(",", ":")
        )
        self.headers["Content-Type"] = "application/json"
        return self


def bind_export(name, endpoint):
    settings = _options(endpoint.settings)
    if endpoint.kind == "schedule":
        settings.pop("invoker", None)  # Scheduled work retains authenticated IAM invocation.
        def scheduled(event):
            return run(endpoint.handler(event))
        scheduled.__name__ = name
        return scheduler_fn.on_schedule(schedule=endpoint.settings["schedule"], **settings)(scheduled)
    if endpoint.kind == "callable":

        def execute(request):
            identity = (
                None
                if request.auth is None
                else {"uid": request.auth.uid, "token": request.auth.token}
            )
            raw = request.raw_request
            payload = {
                "data": request.data,
                "auth": identity,
                "rawRequest": {"ip": raw.remote_addr if raw is not None else "unknown"},
            }

            async def operation():
                with request_scope(name):
                    return _clean_json(await resolve(endpoint.handler(payload)))

            return run(operation())

        execute.__name__ = name
        return https_fn.on_call(**settings)(execute)
    if endpoint.kind == "http":

        def execute(request):
            response = HttpResponse()
            payload = {
                "method": request.method,
                "path": request.path,
                "rawBody": Buffer(request.get_data(cache=True)),
                "get": lambda key, *_: request.headers.get(key),
            }

            async def operation():
                with request_scope(name) as context:
                    response.set("X-Request-Id", context["request_id"])
                    await resolve(endpoint.handler(payload, response))

            run(operation())
            return https_fn.Response(
                response.body, status=response.status_code, headers=response.headers
            )

        execute.__name__ = name
        return https_fn.on_request(**settings)(execute)

    def execute(event):
        async def operation():
            with request_scope(name):
                await resolve(endpoint.handler({"params": event.params}))

        run(operation())

    execute.__name__ = name
    retry = settings.pop("retry", False)
    function = firestore_fn.on_document_created(**settings)(execute)
    # SDK 0.7.0 omits a retry option and defaults the manifest to False.
    # Preserve the existing retrying delivery contract; covered by manifest tests.
    function.__firebase_endpoint__.eventTrigger["retry"] = retry
    return function
