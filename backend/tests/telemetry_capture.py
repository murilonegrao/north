"""In-memory telemetry for the tests, and the leak detector (record 0010, LGPD).

The SDK is installed once per test session with in-memory exporters, so every test records
its spans, metric points and log lines; ``conftest.py`` checks them after each test. A leak is
an attribute key outside ``north.telemetry.ALLOWED_ATTRIBUTES``, or a value that looks like an
email address, phone number, CPF/CNPJ, query string, bearer token or the placeholder of a
contact column, or contains one of the secrets a test passes in (password, token, name).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from opentelemetry.sdk.metrics import (
    Counter,
    Histogram,
    ObservableCounter,
    ObservableGauge,
    ObservableUpDownCounter,
    UpDownCounter,
)
from opentelemetry.sdk.metrics.export import AggregationTemporality, InMemoryMetricReader
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from north import telemetry
from north.telemetry.logs import JsonFormatter

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+")
PHONE = re.compile(r"\+?\d[\d ().-]{8,}\d")
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
CNPJ = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")
QUERY = re.compile(r"\?[^\s]*=")
BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")
COOKIE = re.compile(r"__Host-|north_admin=")
PLACEHOLDER = "PLACEHOLDER-CONTACT"

# Every value in telemetry attributes is checked against all patterns; log lines skip PHONE
# (dates and file names in messages look like numbers) and QUERY (URLs of official files).
ATTRIBUTE_PATTERNS = {"email": EMAIL, "phone": PHONE, "cpf": CPF, "cnpj": CNPJ,
                      "query string": QUERY, "bearer token": BEARER, "cookie": COOKIE}
LOG_PATTERNS = {"email": EMAIL, "cpf": CPF, "cnpj": CNPJ, "bearer token": BEARER,
                "cookie": COOKIE}


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.setFormatter(JsonFormatter())
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


@dataclass
class Capture:
    spans: InMemorySpanExporter
    reader: InMemoryMetricReader
    logs: ListHandler = field(default_factory=ListHandler)
    _points: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def clear(self) -> None:
        self.spans.clear()
        self.reader.get_metrics_data()  # delta temporality: collecting drops what was there
        self._points.clear()
        self.logs.lines.clear()

    def finished(self) -> list[ReadableSpan]:
        return list(self.spans.get_finished_spans())

    def points(self) -> list[tuple[str, dict[str, Any]]]:
        """(metric name, attributes) of every point recorded since the last clear()."""
        data = self.reader.get_metrics_data()
        for rm in data.resource_metrics if data else ():
            for sm in rm.scope_metrics:
                for metric in sm.metrics:
                    for p in metric.data.data_points:
                        self._points.append((metric.name, dict(p.attributes or {})))
        return list(self._points)

    def log_records(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.logs.lines]


_capture: dict[str, Capture] = {}


def install() -> Capture:
    """Once per process: the global providers can be set only once."""
    if "c" not in _capture:
        exporter = InMemorySpanExporter()
        # Delta: each test sees only its own points (a deliberate leak does not linger).
        reader = InMemoryMetricReader(preferred_temporality={
            kind: AggregationTemporality.DELTA for kind in (
                Counter, UpDownCounter, Histogram, ObservableCounter,
                ObservableUpDownCounter, ObservableGauge)})
        telemetry.install(telemetry.resource("test"), span_processor=SimpleSpanProcessor(exporter),
                          metric_reader=reader)
        cap = Capture(exporter, reader)
        logging.getLogger().addHandler(cap.logs)
        _capture["c"] = cap
    return _capture["c"]


def _values(value: Any) -> Iterable[str]:
    if isinstance(value, (list, tuple)):
        for v in value:
            yield str(v)
    else:
        yield str(value)


def _check_attrs(where: str, attrs: dict[str, Any], secrets: Iterable[str],
                 leaks: list[str]) -> None:
    for key, value in attrs.items():
        if key not in telemetry.ALLOWED_ATTRIBUTES:
            leaks.append(f"{where}: attribute {key!r} is not in the closed list")
        for text in _values(value):
            _check_text(f"{where} {key}", text, ATTRIBUTE_PATTERNS, secrets, leaks)


def _check_text(where: str, text: str, patterns: dict[str, re.Pattern[str]],
                secrets: Iterable[str], leaks: list[str]) -> None:
    for label, pattern in patterns.items():
        if m := pattern.search(text):
            leaks.append(f"{where}: looks like {label}: {m.group(0)!r}")
    if PLACEHOLDER in text:
        leaks.append(f"{where}: contact placeholder")
    for secret in secrets:
        if secret and secret in text:
            leaks.append(f"{where}: contains a secret of the test ({secret[:3]}…)")


def find_leaks(spans: Iterable[ReadableSpan], points: Iterable[tuple[str, dict[str, Any]]],
               log_lines: Iterable[str], secrets: Iterable[str] = ()) -> list[str]:
    secrets = [s for s in secrets if s]
    leaks: list[str] = []
    for span in spans:
        where = f"span {span.name!r}"
        _check_text(where + " name", span.name, ATTRIBUTE_PATTERNS, secrets, leaks)
        if span.status.description:
            _check_text(where + " status", span.status.description, ATTRIBUTE_PATTERNS,
                        secrets, leaks)
        _check_attrs(where, dict(span.attributes or {}), secrets, leaks)
        for ev in span.events:
            leaks.append(f"{where}: has event {ev.name!r} (North writes none)")
        for link in span.links:
            _check_attrs(where + " link", dict(link.attributes or {}), secrets, leaks)
    for name, attrs in points:
        _check_attrs(f"metric {name}", attrs, secrets, leaks)
    for line in log_lines:
        record = json.loads(line)
        record.pop("time", None)
        _check_text("log", json.dumps(record, ensure_ascii=False), LOG_PATTERNS, secrets, leaks)
    return leaks
