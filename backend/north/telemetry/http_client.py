"""HTTP client (official downloads): a span and a duration point per attempt, with traceparent.

Attributes: method, host, port, scheme, status, resend count, error type. Never the full URL:
some official APIs take the key in the query string.
"""

from __future__ import annotations

import contextlib
import time
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass, field

from opentelemetry import trace

from north.telemetry import error_type, inject_headers, meter, tracer
from north.telemetry.http_server import DURATION_BUCKETS, KNOWN_METHODS

_duration = meter().create_histogram(
    "http.client.request.duration", unit="s", description="Duration of HTTP client requests.",
    explicit_bucket_boundaries_advisory=DURATION_BUCKETS)


@dataclass
class ClientCall:
    """Filled in by the caller: the status once known."""

    status: int | None = None
    headers: dict[str, str] = field(default_factory=dict)


@contextlib.contextmanager
def client_call(method: str, url: str, headers: dict[str, str], *,
                attempt: int = 1) -> Iterator[ClientCall]:
    """Wrap one HTTP attempt; ``headers`` gets traceparent added for the request."""
    method = method.upper() if method.upper() in KNOWN_METHODS else "_OTHER"
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    port = parts.port or (443 if parts.scheme == "https" else 80)
    attrs: dict[str, str | int] = {"http.request.method": method, "server.address": host,
                                   "server.port": port, "url.scheme": parts.scheme}
    if attempt > 1:
        attrs["http.request.resend_count"] = attempt - 1
    call = ClientCall()
    started = time.perf_counter()
    with tracer().start_as_current_span(method, kind=trace.SpanKind.CLIENT, attributes=attrs,
                                        record_exception=False,
                                        set_status_on_exception=False) as span:
        inject_headers(headers)
        failure: str | None = None
        try:
            yield call
        except BaseException as exc:
            failure = error_type(exc)
            raise
        finally:
            point = {k: v for k, v in attrs.items() if k != "http.request.resend_count"}
            if call.status is not None:
                point["http.response.status_code"] = call.status
                span.set_attribute("http.response.status_code", call.status)
            if failure is not None or (call.status or 0) >= 400:
                point["error.type"] = failure or str(call.status)
                span.set_attribute("error.type", point["error.type"])
                span.set_status(trace.StatusCode.ERROR, str(point["error.type"]))
            _duration.record(time.perf_counter() - started, point)
