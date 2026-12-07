"""OpenTelemetry (record 0010): what is recorded, how traces connect, and that nothing personal
gets in. The SDK runs with in-memory exporters (tests/telemetry_capture.py)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, ClassVar

import pytest
from fastapi.testclient import TestClient
from opentelemetry.trace import SpanKind
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from north import telemetry
from north.api.app import app
from north.ingest.us import fetch
from north.jobs import queue, registry, worker
from north.jobs.registry import JobKind
from north.mail import sender
from north.repository.db import session_scope
from north.repository.models import EmailOutbox, User
from north.settings import Settings, get_settings
from north.telemetry import http_server
from tests.telemetry_capture import Capture, find_leaks

BACKEND = Path(__file__).resolve().parents[1]

# Made-up personal data used in the flow; none of it may reach a span, a metric or a log line.
USERNAME = "zelda-otel"
EMAIL = "zelda.otel@example.com"
PASSWORD = "first temporary password"
NEW_PASSWORD = "otel pass phrase that is long"
API_KEY = "SECRETKEY0123456789"


def spans_named(cap: Capture, prefix: str) -> list[Any]:
    return [s for s in cap.finished() if s.name.startswith(prefix)]


# ---------------------------------------------------------------------- off by default


def test_endpoint_decides_on_or_off() -> None:
    assert telemetry.endpoint_from_env({}) is None
    assert telemetry.endpoint_from_env({"OTEL_EXPORTER_OTLP_ENDPOINT": "  "}) is None
    url = "http://otel-collector-opentelemetry-collector.monitoring.svc:4318"
    assert telemetry.endpoint_from_env({"OTEL_EXPORTER_OTLP_ENDPOINT": url}) == url
    assert telemetry.endpoint_from_env({"OTEL_EXPORTER_OTLP_ENDPOINT": url,
                                        "OTEL_SDK_DISABLED": "true"}) is None


def test_without_endpoint_the_sdk_is_never_installed() -> None:
    """A fresh process (the test session already installed the SDK in this one)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("OTEL_")}
    code = ("from opentelemetry import trace, metrics\n"
            "from north import telemetry\n"
            "assert telemetry.setup('web') is False and not telemetry.enabled()\n"
            "assert type(trace.get_tracer_provider()).__name__ == 'ProxyTracerProvider'\n"
            "assert type(metrics.get_meter_provider()).__name__ == '_ProxyMeterProvider'\n"
            "import north.api.app\n"
            "assert type(trace.get_tracer_provider()).__name__ == 'ProxyTracerProvider'\n")
    subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, check=True, timeout=60)


def test_resource_from_standard_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_SERVICE_NAME", "north")
    monkeypatch.setenv("OTEL_RESOURCE_ATTRIBUTES", "deployment.environment=producao,"
                       "service.namespace=harpia,service.version=sha-abc1234")
    attrs = telemetry.resource("worker").attributes
    assert attrs["service.name"] == "north"
    assert attrs["service.version"] == "sha-abc1234"
    assert attrs["service.namespace"] == "harpia"
    assert attrs["deployment.environment"] == "producao"
    assert str(attrs["service.instance.id"]).endswith("/worker")


# ---------------------------------------------------------------------- HTTP server


def test_request_span_is_named_by_route_and_logs_carry_the_trace(
        telemetry_capture: Capture) -> None:
    client = TestClient(app)
    parent = "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"
    r = client.get(f"/api/docs?q={EMAIL}", headers={"traceparent": parent})
    code = r.status_code
    assert code == 200
    client.get("/api/health")
    [span] = spans_named(telemetry_capture, "GET")
    assert span.name == "GET /api/docs" and span.kind == SpanKind.SERVER
    assert dict(span.attributes or {}) == {
        "http.request.method": "GET", "http.route": "/api/docs",
        "http.response.status_code": code, "url.scheme": "http",
        "network.protocol.version": "1.1"}
    # The incoming W3C context is continued.
    assert format(span.context.trace_id, "032x") == "0af7651916cd43dd8448eb211c80319c"
    assert span.parent is not None and format(span.parent.span_id, "016x") == "b7ad6b7169203331"
    # One JSON line for the request, with trace_id and span_id; no path, query or address.
    [line] = [x for x in telemetry_capture.log_records() if x.get("event") == "request"]
    assert line["trace_id"] == "0af7651916cd43dd8448eb211c80319c"
    assert line["span_id"] == format(span.context.span_id, "016x")
    assert line["route"] == "/api/docs" and line["status"] == code
    points = [a for n, a in telemetry_capture.points() if n == "http.server.request.duration"]
    assert {"http.request.method": "GET", "http.route": "/api/docs",
            "http.response.status_code": code} in points
    # The health probe has no span and no point.
    assert not any(a.get("http.route") == "/api/health" for a in points)


def test_unhandled_error_has_only_the_type(telemetry_capture: Capture) -> None:
    from fastapi import FastAPI

    web = FastAPI(telemetry=telemetry.FASTAPI_TELEMETRY_OFF)

    @web.get("/boom/{item}")
    def boom(item: str) -> None:
        raise ValueError(f"duplicate key {EMAIL}")

    web.add_middleware(http_server.TelemetryMiddleware)
    r = TestClient(web, raise_server_exceptions=False).get("/boom/1")
    assert r.status_code == 500
    [span] = spans_named(telemetry_capture, "GET")
    assert span.name == "GET /boom/{item}"
    assert span.attributes["error.type"] == "ValueError"
    assert span.status.description == "ValueError" and not span.events
    telemetry_capture.logs.lines.clear()  # uvicorn-style traceback logs are not telemetry


# ---------------------------------------------------------------------- HTTP client


def test_fetch_sends_traceparent_and_records_no_url(tmp_path: Path,
                                                    telemetry_capture: Capture) -> None:
    seen: dict[str, str] = {}

    class Resp(io.BytesIO):
        status = 200
        headers: ClassVar[dict[str, str]] = {}

        def __enter__(self) -> Resp:
            return self

        def __exit__(self, *a: object) -> None:
            pass

    def opener(req: Any, timeout: float) -> Resp:
        seen.update({k.lower(): v for k, v in req.header_items()})
        return Resp(b"ok")

    f = fetch.Fetcher(tmp_path, opener=opener, sleep=lambda s: None, log=lambda s: None)
    with telemetry.span("job"):
        f.request(f"https://nces.ed.gov/ipeds/datacenter/data/x.zip?token={API_KEY}")
    [span] = spans_named(telemetry_capture, "GET")
    assert span.kind == SpanKind.CLIENT
    assert dict(span.attributes or {}) == {
        "http.request.method": "GET", "server.address": "nces.ed.gov", "server.port": 443,
        "url.scheme": "https", "http.response.status_code": 200}
    assert seen["traceparent"].split("-")[1] == format(span.context.trace_id, "032x")
    assert find_leaks(telemetry_capture.finished(), telemetry_capture.points(), [],
                      [API_KEY]) == []


# ---------------------------------------------------------------------- the whole flow


@pytest.fixture
def client(session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
           ) -> Iterator[TestClient]:
    monkeypatch.setenv("NORTH_RAW_DIR", str(tmp_path / "raw"))
    monkeypatch.setenv("NORTH_INCOMING_DIR", str(tmp_path / "incoming"))
    get_settings.cache_clear()

    def override() -> Iterator[Session]:
        yield session

    app.dependency_overrides[session_scope] = override
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()
    get_settings.cache_clear()


class FakeSmtp:
    def __init__(self) -> None:
        self.sent: list[Any] = []

    def send_message(self, msg: Any) -> dict:
        self.sent.append(msg)
        return {}

    def quit(self) -> None:
        pass


def test_flow_connects_traces_and_leaks_nothing(client: TestClient, session: Session,
                                                telemetry_capture: Capture,
                                                monkeypatch: pytest.MonkeyPatch) -> None:
    """Sign in, set an email, queue a job, run it in the worker, send the email: the job and
    the email continue the traces of the requests that queued them; DB spans hold the SQL with
    placeholders only; and no personal value or secret appears anywhere."""
    from tests.test_admin_api import Admin, code_for

    def noop(ctx: Any, params: dict) -> dict:
        ctx.log(f"working for {EMAIL}")  # a job log line goes to the database, not telemetry
        return {"rows": 1}

    fake = {"t.otel": JobKind("t.otel", "otel", "", noop)}
    monkeypatch.setattr(registry, "kinds", lambda: fake)

    from north.auth import service
    service.create_user(session, USERNAME, "admin", PASSWORD, actor="test")
    r = client.post("/api/admin/auth/login", json={"username": USERNAME, "password": PASSWORD})
    a = Admin(client, r.json()["csrf"])
    a.post("/api/admin/auth/password", json={"current": PASSWORD, "new": NEW_PASSWORD})
    a.post("/api/admin/auth/totp/setup")
    r = a.post("/api/admin/auth/totp/confirm", json={"code": code_for(session, USERNAME)})
    assert r.json()["stage"] == "ok", r.text
    cookie = client.cookies.get("__Host-north_admin")
    totp_secret = session.scalar(select(User.totp_secret).where(User.username == USERNAME))
    r = a.post("/api/admin/auth/email", json={"email": EMAIL, "password": NEW_PASSWORD})
    assert r.status_code == 200, r.text
    r = a.post("/api/admin/jobs", json={"kind": "t.otel", "params": {}})
    assert r.status_code == 201, r.text
    a.get(f"/api/admin/users?search={USERNAME}&email={EMAIL}")

    w = worker.Worker(sessionmaker(bind=session.get_bind(), expire_on_commit=False))
    assert w.tick()
    settings = Settings(smtp_host="smtp.test", mail_from="North <north@harpia.test>",
                        public_url="https://north.test")
    smtp = FakeSmtp()
    assert sender.send_due(session, settings, connector=lambda s: smtp) >= 1

    spans = telemetry_capture.finished()
    by_id = {s.context.span_id: s for s in spans}

    def root(s: Any) -> Any:
        while s.parent is not None and s.parent.span_id in by_id:
            s = by_id[s.parent.span_id]
        return s

    # Server spans are named by the route template.
    names = {s.name for s in spans if s.kind == SpanKind.SERVER}
    assert {"POST /api/admin/auth/login", "POST /api/admin/jobs",
            "POST /api/admin/auth/email"} <= names
    # The job: queued in the POST, run in the worker, one trace.
    [send] = spans_named(telemetry_capture, "send t.otel")
    [process] = spans_named(telemetry_capture, "process t.otel")
    assert send.kind == SpanKind.PRODUCER and process.kind == SpanKind.CONSUMER
    assert root(send).name == "POST /api/admin/jobs"
    assert process.context.trace_id == send.context.trace_id
    assert process.attributes["north.job.status"] == "succeeded"
    # The verification email: queued in the email request, sent by the worker, one trace.
    [mail] = spans_named(telemetry_capture, "send verify_email")
    assert mail.attributes["north.email.result"] == "sent"
    assert root(mail).name == "POST /api/admin/auth/email"
    # Database spans: SQL with placeholders, inside a trace only, none for the job log lines.
    db = [s for s in spans if s.attributes.get("db.system.name") == "postgresql"]
    assert db and any("%(" in s.attributes["db.query.text"] for s in db)
    assert not any("job_logs" in s.attributes["db.query.text"] for s in db)
    assert any(s.parent and by_id.get(s.parent.span_id) is process for s in db)
    # Metrics: semantic conventions plus the domain ones, low cardinality.
    points = telemetry_capture.points()
    names_seen = {n for n, _ in points}
    assert {"http.server.request.duration", "db.client.operation.duration",
            "db.client.connection.count", "north.job.duration", "north.job.queue.wait",
            "north.emails", "north.logins", "process.memory.usage"} <= names_seen
    assert ("north.logins", {"north.login.stage": "password", "north.login.result": "ok"}
            ) in points
    assert ("north.job.duration", {"north.job.kind": "t.otel",
                                   "north.job.status": "succeeded"}) in points
    # The LGPD check, with the secrets of this flow.
    secrets = [USERNAME, EMAIL, PASSWORD, NEW_PASSWORD, cookie or "", totp_secret or "",
               a.csrf]
    assert find_leaks(spans, points, telemetry_capture.logs.lines, secrets) == []
    assert session.scalar(select(EmailOutbox.traceparent).limit(1))


def test_scheduled_run_starts_a_trace_and_idle_loops_make_none(
        session: Session, telemetry_capture: Capture) -> None:
    from north.repository.models import Job, Schedule

    queue.sync_schedules(session)
    assert queue.run_due_schedules(session) == []  # nothing due: no span at all
    assert telemetry_capture.finished() == []
    row = session.get(Schedule, "us-sync-weekly")
    row.next_run_at = queue.now().replace(year=2020)
    session.commit()
    [job_id] = queue.run_due_schedules(session)
    [send] = spans_named(telemetry_capture, "send us.sync")
    assert send.parent is None and send.kind == SpanKind.PRODUCER
    assert send.attributes["north.schedule.id"] == "us-sync-weekly"
    stored = session.get(Job, job_id).traceparent
    assert stored and stored.split("-")[1] == format(send.context.trace_id, "032x")


# ---------------------------------------------------------------------- the detector itself


def test_detector_catches_a_deliberate_leak(telemetry_capture: Capture,
                                            monkeypatch: pytest.MonkeyPatch) -> None:
    """Break the middleware on purpose (route = raw path with the query string) and add values
    a careless change could add: the detector must reject each one."""
    monkeypatch.setattr(http_server, "route_template",
                        lambda scope: scope["path"] + "?" + scope["query_string"].decode())
    TestClient(app).get(f"/api/programs?email={EMAIL}")
    spans = telemetry_capture.finished()
    leaks = find_leaks(spans, telemetry_capture.points(), [])
    assert any("email" in x for x in leaks) and any("query string" in x for x in leaks)

    with telemetry.span("careless") as sp:
        sp.set_attribute("enduser.id", "x")
        sp.set_attribute("error.type", "+55 (11) 98765-4321")
        sp.set_attribute("db.query.text", "select 1 where cpf = '123.456.789-09'")
        sp.set_attribute("db.namespace", "12.345.678/0001-90")
        sp.set_attribute("server.address", "Bearer abcdefghijklmnop")
    log_line = json.dumps({"msg": f"sent to {EMAIL}"})
    leaks = find_leaks(spans_named(telemetry_capture, "careless"), [], [log_line],
                       ["s3cret-token"])
    for label in ("not in the closed list", "phone", "cpf", "cnpj", "bearer token"):
        assert any(label in x for x in leaks), label
    assert any(x.startswith("log") for x in leaks)
    assert find_leaks([], [("m", {"north.job.kind": "s3cret-token"})], [], ["s3cret-token"])
    telemetry_capture.clear()  # the leaks above were on purpose


def test_log_lines_are_json_and_uvicorn_access_log_stays_off() -> None:
    import logging

    from north.telemetry.logs import JsonFormatter

    assert logging.getLogger("uvicorn.access").disabled  # it prints client IP and query string
    record = logging.LogRecord("north.x", logging.INFO, __file__, 1, "hello %s", ("w",), None)
    record.color_message = "\x1b[1mhello\x1b[0m"
    with telemetry.span("unit") as sp:
        out = json.loads(JsonFormatter().format(record))
    assert out["msg"] == "hello w" and out["level"] == "info" and "color_message" not in out
    assert out["trace_id"] == format(sp.get_span_context().trace_id, "032x")
    assert "trace_id" not in json.loads(JsonFormatter().format(record))  # outside a span
