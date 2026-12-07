"""Database: SQLAlchemy events give a span per statement inside a trace, an operation duration
for every statement, and the connection pool as observable counters.

The query text is the SQL the code wrote, with placeholders (``%(username)s``); parameter
values are never read. A statement outside any span (the worker's polling loops) gets no span,
so idle loops do not create a trace every few seconds. Errors carry the class name and the
SQLSTATE, never the message (a duplicate-key message prints the value).
"""

from __future__ import annotations

import time
import weakref
from typing import Any

from opentelemetry import context, trace
from opentelemetry.metrics import CallbackOptions, Observation
from sqlalchemy import event
from sqlalchemy.engine import Engine

from north.telemetry import error_type, meter, tracer

SUPPRESS_KEY = context.create_key("north-no-db-spans")
MAX_QUERY_TEXT = 2000
_INFO_KEY = "north.telemetry"
_engines: weakref.WeakSet[Engine] = weakref.WeakSet()
_installed = {"done": False}

_duration = meter().create_histogram(
    "db.client.operation.duration", unit="s", description="Duration of database operations.",
    explicit_bucket_boundaries_advisory=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0))


def operation_name(statement: str) -> str:
    word = statement.lstrip(" (\n\t").split(None, 1)[0:1]
    op = word[0].upper() if word else ""
    return op if op.isalpha() and len(op) <= 16 else "OTHER"


def _base(conn: Any) -> dict[str, str | int]:
    url = conn.engine.url
    attrs: dict[str, str | int] = {"db.system.name": "postgresql"}
    if url.database:
        attrs["db.namespace"] = url.database
    return attrs


def _before(conn: Any, cursor: Any, statement: str, parameters: Any, ctx: Any,
            executemany: bool) -> None:
    op = operation_name(statement)
    span = None
    parent = trace.get_current_span()
    if parent.get_span_context().is_valid and not context.get_value(SUPPRESS_KEY):
        attrs = _base(conn) | {"db.operation.name": op,
                               "db.query.text": statement[:MAX_QUERY_TEXT]}
        url = conn.engine.url
        if url.host:
            attrs["server.address"] = url.host
            attrs["server.port"] = url.port or 5432
        span = tracer().start_span(op, kind=trace.SpanKind.CLIENT, attributes=attrs)
    conn.info.setdefault(_INFO_KEY, []).append((time.perf_counter(), op, span))


def _finish(conn: Any, exc: BaseException | None) -> None:
    stack = conn.info.get(_INFO_KEY)
    if not stack:
        return
    started, op, span = stack.pop()
    point = _base(conn) | {"db.operation.name": op}
    if exc is not None:
        point["error.type"] = error_type(exc)
    _duration.record(time.perf_counter() - started, point)
    if span is not None:
        if exc is not None:
            span.set_attribute("error.type", point["error.type"])
            sqlstate = getattr(exc, "sqlstate", None)
            if isinstance(sqlstate, str):
                span.set_attribute("db.response.status_code", sqlstate)
            span.set_status(trace.StatusCode.ERROR, str(point["error.type"]))
        span.end()


def _after(conn: Any, cursor: Any, statement: str, parameters: Any, ctx: Any,
           executemany: bool) -> None:
    _finish(conn, None)


def _error(exc_ctx: Any) -> None:
    if exc_ctx.connection is not None:
        _finish(exc_ctx.connection, exc_ctx.original_exception)


def _track(conn: Any) -> None:
    _engines.add(conn.engine)


def _pool_counts(options: CallbackOptions) -> list[Observation]:
    out = []
    for name, engine in _named_engines():
        pool = engine.pool
        if hasattr(pool, "checkedout") and hasattr(pool, "checkedin"):
            out.append(Observation(pool.checkedout(), {"db.client.connection.state": "used",
                                                       "db.client.connection.pool.name": name}))
            out.append(Observation(pool.checkedin(), {"db.client.connection.state": "idle",
                                                      "db.client.connection.pool.name": name}))
    return out


def _pool_max(options: CallbackOptions) -> list[Observation]:
    out = []
    for name, engine in _named_engines():
        pool = engine.pool
        size, overflow = getattr(pool, "size", None), getattr(pool, "_max_overflow", None)
        if callable(size) and isinstance(overflow, int) and overflow >= 0:
            out.append(Observation(size() + overflow, {"db.client.connection.pool.name": name}))
    return out


def _named_engines() -> list[tuple[str, Engine]]:
    """A stable, low-cardinality name per engine: the database name, numbered if repeated."""
    seen: dict[str, int] = {}
    out = []
    for engine in sorted(_engines, key=id):
        base = engine.url.database or "db"
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append((base if n == 0 else f"{base}-{n}", engine))
    return out


def instrument() -> None:
    """Listen on every Engine (class-level events). Called once, when the SDK is installed."""
    if _installed["done"]:
        return
    event.listen(Engine, "before_cursor_execute", _before)
    event.listen(Engine, "after_cursor_execute", _after)
    event.listen(Engine, "handle_error", _error)
    event.listen(Engine, "engine_connect", _track)
    m = meter()
    m.create_observable_up_down_counter(
        "db.client.connection.count", callbacks=[_pool_counts], unit="{connection}",
        description="Connections in the pool, by state.")
    m.create_observable_up_down_counter(
        "db.client.connection.max", callbacks=[_pool_max], unit="{connection}",
        description="Most connections the pool allows.")
    _installed["done"] = True
