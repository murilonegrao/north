"""OpenTelemetry for North (record 0010): traces and metrics over OTLP/HTTP, logs as JSON lines.

Configured only by the standard variables (``OTEL_EXPORTER_OTLP_ENDPOINT``,
``OTEL_SERVICE_NAME``, ``OTEL_RESOURCE_ATTRIBUTES``, ``OTEL_TRACES_SAMPLER``/``_ARG``,
``OTEL_SDK_DISABLED``). With no endpoint the SDK is never installed: the API stays a no-op and
nothing is sent (local runs, tests, CI). Logs are never sent over OTLP; they go to stdout, one
JSON object per line, with ``trace_id`` and ``span_id`` inside a span (the cluster's Collector
reads the pod logs).

Privacy (LGPD): every attribute North writes is in ``ALLOWED_ATTRIBUTES``, a closed list. No
library instrumentation is used, so nothing outside the list can appear; the tests fail if a
key outside it or a personal value shows up in a span, metric or log line.
"""

from __future__ import annotations

import contextlib
import logging
import os
import socket
from collections.abc import Iterator, Mapping

from opentelemetry import context, metrics, propagate, trace
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from north import __version__

log = logging.getLogger("north.telemetry")

SCOPE = "north"

# The closed list: the only attribute keys North puts on spans, span events and metric points.
ALLOWED_ATTRIBUTES = frozenset({
    # HTTP server and client (semantic conventions)
    "http.request.method", "http.route", "http.response.status_code", "url.scheme",
    "network.protocol.version", "server.address", "server.port", "http.request.resend_count",
    "error.type",
    # Database (semantic conventions; the query text is the SQL of the code, with placeholders)
    "db.system.name", "db.namespace", "db.operation.name", "db.query.text",
    "db.response.status_code", "db.client.connection.state", "db.client.connection.pool.name",
    # Jobs and email (messaging conventions plus North's own)
    "messaging.system", "messaging.operation.type", "messaging.operation.name",
    "messaging.destination.name", "messaging.message.id",
    "north.job.kind", "north.job.status", "north.schedule.id",
    "north.email.kind", "north.email.result",
    "north.login.stage", "north.login.result",
    # Runtime (semantic conventions)
    "cpu.mode", "cpython.gc.generation",
})

# For FastAPI(telemetry=...): its built-in telemetry records url.path, url.query and exception
# messages, outside the closed list; North's own middleware replaces it (record 0010/O3).
FASTAPI_TELEMETRY_OFF = {"tracing": False, "metrics": False, "logs": False,
                         "operation_spans": False, "auto_configure": False}

_PROPAGATOR = TraceContextTextMapPropagator()  # W3C traceparent/tracestate only, no baggage
_state: dict[str, object] = {"installed": False, "logging": False}


def tracer() -> trace.Tracer:
    return trace.get_tracer(SCOPE, __version__)


def meter() -> metrics.Meter:
    return metrics.get_meter(SCOPE, __version__)


def enabled() -> bool:
    """True once the SDK is installed (an endpoint is set and the SDK is not disabled)."""
    return bool(_state["installed"])


def endpoint_from_env(environ: Mapping[str, str] | None = None) -> str | None:
    """The OTLP endpoint, or None when telemetry must stay off."""
    env = os.environ if environ is None else environ
    if env.get("OTEL_SDK_DISABLED", "").strip().lower() == "true":
        return None
    for name in ("OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        value = env.get(name, "").strip()
        if value:
            return value
    return None


def resource(role: str):  # -> opentelemetry.sdk.resources.Resource
    """Defaults first, then whatever OTEL_SERVICE_NAME / OTEL_RESOURCE_ATTRIBUTES say.

    service.instance.id is the host name (the pod name in the cluster: north-…, north-worker-…)
    plus the role, so the web and the worker of the same service stay apart in the panels."""
    from opentelemetry.sdk.resources import OTELResourceDetector, Resource

    base = Resource({
        "service.name": "north",
        "service.version": __version__,
        "service.instance.id": f"{socket.gethostname()}/{role}",
    })
    return base.merge(OTELResourceDetector().detect())


def setup(role: str) -> bool:
    """Logging always; the SDK only with an endpoint. Idempotent. Returns enabled()."""
    configure_logging()
    if _state["installed"]:
        return True
    url = endpoint_from_env()
    if url is None:
        return False
    protocol = os.environ.get("OTEL_EXPORTER_OTLP_PROTOCOL", "http/protobuf").strip()
    if protocol and protocol != "http/protobuf":
        log.warning("OTEL_EXPORTER_OTLP_PROTOCOL=%s is not supported; using http/protobuf",
                    protocol)
    from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    install(resource(role), span_processor=BatchSpanProcessor(OTLPSpanExporter()),
            metric_reader=PeriodicExportingMetricReader(OTLPMetricExporter()))
    log.info("telemetry on: OTLP/HTTP to %s", url)
    return True


def install(res, *, span_processor, metric_reader) -> None:
    """Install the SDK providers (tests pass in-memory exporters here)."""
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.trace import TracerProvider

    from north.telemetry import db, runtime

    # The sampler comes from OTEL_TRACES_SAMPLER / OTEL_TRACES_SAMPLER_ARG (SDK default:
    # parentbased_always_on).
    tp = TracerProvider(resource=res)
    tp.add_span_processor(span_processor)
    mp = MeterProvider(resource=res, metric_readers=[metric_reader])
    trace.set_tracer_provider(tp)
    metrics.set_meter_provider(mp)
    propagate.set_global_textmap(_PROPAGATOR)
    db.instrument()
    runtime.register(meter())
    _state["installed"] = True
    _state["providers"] = (tp, mp)


def shutdown(timeout_ms: int = 5000) -> None:
    """Flush the last batch of spans and metrics (SIGTERM, end of the process)."""
    providers = _state.get("providers")
    if not providers:
        return
    tp, mp = providers  # type: ignore[misc]
    with contextlib.suppress(Exception):
        tp.force_flush(timeout_ms)
        tp.shutdown()
    with contextlib.suppress(Exception):
        mp.shutdown(timeout_millis=timeout_ms)


def configure_logging(level: int = logging.INFO) -> None:
    if _state["logging"]:
        return
    from north.telemetry.logs import install_json_logging

    install_json_logging(level)
    _state["logging"] = True


# --------------------------------------------------------------------------- propagation


def current_traceparent() -> str | None:
    """The W3C traceparent of the current span, to store next to queued work."""
    carrier: dict[str, str] = {}
    _PROPAGATOR.inject(carrier)
    return carrier.get("traceparent")


def context_from(traceparent: str | None) -> context.Context | None:
    """A parent context from a stored traceparent; None when there is none."""
    if not traceparent:
        return None
    return _PROPAGATOR.extract({"traceparent": traceparent})


def inject_headers(headers: dict[str, str]) -> None:
    _PROPAGATOR.inject(headers)


def error_type(exc: BaseException) -> str:
    """Only the class name: exception messages can carry values (a duplicate key, an address)."""
    return type(exc).__qualname__


def fail(span: trace.Span, exc: BaseException) -> None:
    """Mark a span failed without the exception message or stack (they can carry values)."""
    name = error_type(exc)
    span.set_attribute("error.type", name)
    span.set_status(trace.StatusCode.ERROR, name)


@contextlib.contextmanager
def span(name: str, *, kind: trace.SpanKind = trace.SpanKind.INTERNAL,
         attributes: Mapping[str, str | int] | None = None,
         parent: context.Context | None = None) -> Iterator[trace.Span]:
    """A current span; an exception marks it failed with the class name only (no message, no
    stack: the SDK default would copy the message into the status)."""
    with tracer().start_as_current_span(name, context=parent, kind=kind,
                                        attributes=dict(attributes or {}),
                                        record_exception=False,
                                        set_status_on_exception=False) as sp:
        try:
            yield sp
        except BaseException as exc:
            fail(sp, exc)
            raise


@contextlib.contextmanager
def without_db_spans() -> Iterator[None]:
    """No database spans inside (the job log appends one row per line: thousands of spans)."""
    from north.telemetry.db import SUPPRESS_KEY

    token = context.attach(context.set_value(SUPPRESS_KEY, True))
    try:
        yield
    finally:
        context.detach(token)
