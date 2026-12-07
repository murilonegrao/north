"""Logs: one JSON object per line on stdout, with trace_id and span_id inside a span.

Never sent over OTLP: the cluster's Collector reads the pod logs and ships them to Loki, and
Grafana links a line to its trace in Tempo by ``trace_id``.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import sys

from opentelemetry import trace

# Attributes every LogRecord has; anything else passed with extra= becomes a JSON field.
_STANDARD = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {
    "message", "asctime", "taskName", "color_message"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        out: dict[str, object] = {
            "time": dt.datetime.fromtimestamp(record.created, dt.UTC)
            .isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        ctx = trace.get_current_span().get_span_context()
        if ctx.is_valid:
            out["trace_id"] = format(ctx.trace_id, "032x")
            out["span_id"] = format(ctx.span_id, "016x")
        for key, value in vars(record).items():
            if key not in _STANDARD and not key.startswith("_"):
                out[key] = value
        if record.exc_info:
            out["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
            out["stack"] = self.formatException(record.exc_info)
        return json.dumps(out, default=str, ensure_ascii=False)


def install_json_logging(level: int = logging.INFO) -> None:
    """Root logger to stdout as JSON; uvicorn's loggers go through it too."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    for old in list(root.handlers):
        if isinstance(old, logging.StreamHandler) and getattr(old, "_north", False):
            root.removeHandler(old)
    handler._north = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level)
    for name in ("uvicorn", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True
    # uvicorn's access line carries the client address and the query string; North logs its
    # own "request" event instead (route template, status, duration), so it stays off.
    access = logging.getLogger("uvicorn.access")
    access.handlers.clear()
    access.propagate = False
    access.disabled = True
