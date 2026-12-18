"""HTTP parsing, CORS and response handling only."""

import logging
import json
import traceback
from uuid import uuid4
from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from web_api.domain.contacts import RequestContext

logger = logging.getLogger("trustkeyper.website.http")


def build_http_app(service, config):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 20000
    if config.proxy_hops:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=config.proxy_hops)

    @app.after_request
    def headers(response):
        response.headers["X-Request-Id"] = g.request_id
        response.headers["Cache-Control"] = "no-store"
        origin = request.headers.get("Origin")
        if origin in config.allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "content-type"
        return response

    @app.before_request
    def preflight():
        g.request_id = uuid4().hex
        if request.method == "OPTIONS":
            return "", 204

    @app.errorhandler(Exception)
    def failure(error):
        if isinstance(error, HTTPException):
            return jsonify({"error": error.name.lower().replace(" ", "_")}), error.code
        # Never log exception messages, request bodies, OTPs or contact details.
        logger.error(
            json.dumps(
                {
                    "request_id": g.request_id,
                    "operation": request.endpoint,
                    "error_type": type(error).__name__,
                    "locations": [
                        f"{frame.name}:{frame.lineno}"
                        for frame in traceback.extract_tb(error.__traceback__)[-5:]
                    ],
                }
            )
        )
        return jsonify({"error": "server_error"}), 500

    # Cloud Run reserves some paths ending in z at its frontend.
    @app.get("/health")
    @app.get("/healthz")
    def health():
        return "ok"

    def dispatch(action):
        try:
            value = request.get_json(silent=True)
            payload = value if isinstance(value, dict) else None
        except HTTPException:
            payload = None
        context = RequestContext(
            request.remote_addr or "unknown", request.headers.get("User-Agent", "")
        )
        body, status = getattr(service, action)(payload, context)
        return jsonify(body), status

    @app.post("/api/otp/send")
    def send():
        return dispatch("send")

    @app.post("/api/otp/verify")
    def verify():
        return dispatch("verify")

    @app.post("/api/contact")
    def contact():
        return dispatch("contact")

    return app
