"""HTTP server: one span and one duration point per request, named by the route template.

A pure ASGI middleware with a closed list of attributes: method, route template, status,
scheme, protocol version, error type. Never the path, the query string, headers, cookies, the
client address, the user agent or a body. The health probe is left out.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from opentelemetry import context, trace

from north.telemetry import _PROPAGATOR as PROPAGATOR
from north.telemetry import error_type, meter, tracer

log = logging.getLogger("north.http")

SKIP_PATHS = frozenset({"/api/health"})
KNOWN_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS",
                           "CONNECT", "TRACE"})
# Semantic-convention advisory buckets for HTTP durations, in seconds.
DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5,
                    10.0)
_ALLOWED_PROPAGATION_HEADERS = (b"traceparent", b"tracestate")

_duration = meter().create_histogram(
    "http.server.request.duration", unit="s", description="Duration of HTTP server requests.",
    explicit_bucket_boundaries_advisory=DURATION_BUCKETS)


def _carrier(scope: dict[str, Any]) -> dict[str, str]:
    """Only the W3C trace headers are read; nothing else from the request reaches telemetry."""
    out: dict[str, str] = {}
    for key, value in scope.get("headers") or ():
        if key in _ALLOWED_PROPAGATION_HEADERS:
            out[key.decode("latin-1")] = value.decode("latin-1")
    return out


def route_template(scope: dict[str, Any]) -> str | None:
    """The matched route as a template (``/api/admin/jobs/{job_id}``), never the real path.

    FastAPI 0.16x keeps included routers nested: ``scope["route"].path`` is then relative to
    the router (``/jobs/{job_id}``) and the full template is on the effective route context it
    stores in ``scope["fastapi"]``. Read defensively; fall back to the route's own path."""
    fastapi_scope = scope.get("fastapi")
    if isinstance(fastapi_scope, dict):
        path = getattr(fastapi_scope.get("effective_route_context"), "path_format", None)
        if isinstance(path, str) and path:
            return path
    path = getattr(scope.get("route"), "path", None)
    return path if isinstance(path, str) and path else None


class TelemetryMiddleware:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http" or scope.get("path") in SKIP_PATHS:
            await self.app(scope, receive, send)
            return
        method = scope.get("method", "GET").upper()
        method = method if method in KNOWN_METHODS else "_OTHER"
        status: dict[str, int] = {}

        async def send_wrapper(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                status["code"] = int(message["status"])
            await send(message)

        parent = PROPAGATOR.extract(_carrier(scope))
        started = time.perf_counter()
        span = tracer().start_span(method, context=parent, kind=trace.SpanKind.SERVER,
                                   attributes={"http.request.method": method,
                                               "url.scheme": scope.get("scheme", "http"),
                                               "network.protocol.version":
                                                   scope.get("http_version", "1.1")})
        token = context.attach(trace.set_span_in_context(span, parent))
        failure: str | None = None
        try:
            await self.app(scope, receive, send_wrapper)
        except BaseException as exc:
            failure = error_type(exc)
            status.setdefault("code", 500)
            raise
        finally:
            seconds = time.perf_counter() - started
            code = status.get("code", 500)
            route = route_template(scope)
            attrs: dict[str, str | int] = {"http.request.method": method,
                                           "http.response.status_code": code}
            if route:
                attrs["http.route"] = route
                span.update_name(f"{method} {route}")
            if code >= 500:
                attrs["error.type"] = failure or str(code)
                span.set_status(trace.StatusCode.ERROR, attrs["error.type"])  # type: ignore[arg-type]
            span.set_attributes(attrs)
            _duration.record(seconds, attrs)
            log.info("request", extra={"event": "request", "method": method,
                                       "route": route, "status": code,
                                       "duration_ms": round(seconds * 1000, 1)})
            span.end()
            context.detach(token)
