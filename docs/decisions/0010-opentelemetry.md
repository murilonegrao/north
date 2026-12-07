---
title: "Decision record 0010 — Observability with OpenTelemetry, no personal data in telemetry"
status: accepted
date: 2026-12-06
supersedes: none
---

# 0010 — Observability with OpenTelemetry, no personal data in telemetry

The author asked for OpenTelemetry in every app of the k3s stack, feeding the cluster's Grafana (Collector, Tempo, Prometheus, Loki). North sends **traces and metrics over OTLP/HTTP** to the cluster Collector and keeps **logs on stdout**, one JSON object per line, with `trace_id` and `span_id` inside a span; the Collector already reads the pod logs into Loki. The contract below is shared by every Harpia app (Prosa ADR 0008, the WhatsApp bridge ADR 0024) and changes only by agreement.

## Decisions

| # | Decision | Exact consequence |
|---|---|---|
| O1 | **Standard variables only** | `north.telemetry.setup(role)` reads `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_PROTOCOL` (only `http/protobuf`), `OTEL_SERVICE_NAME` (default `north`), `OTEL_RESOURCE_ATTRIBUTES` (`service.version` defaults to the package version), `OTEL_TRACES_SAMPLER`/`_ARG`, `OTEL_SDK_DISABLED`. No `NORTH_*` variable for telemetry. Endpoint empty or absent: the SDK is never installed, the API stays a no-op, nothing is sent and nothing fails (local runs, tests, CI) |
| O2 | **Both processes, one service** | The web (`uvicorn north.api.app:app`) and the worker (`python -m north.jobs.worker`, with its mail thread) both call `setup`; same `service.name`, `service.instance.id = <host name>/<role>` (`web` or `worker`). Shutdown flushes the last batch (FastAPI lifespan end; worker `finally`) |
| O3 | **Own instrumentation with a closed list, no library auto-instrumentation** | Spans and points carry only the keys in `north.telemetry.ALLOWED_ATTRIBUTES`. FastAPI 0.16x's built-in telemetry is turned off (`FASTAPI_TELEMETRY_OFF`) because it records `url.path`, `url.query` and exception messages; the contrib ASGI/SQLAlchemy/urllib instrumentations are not used for the same reason (client address, user agent, full URL with the query string, a span per idle polling query) |
| O4 | **Traces** | HTTP server span per request named `METHOD /route/{template}` (`/api/health` left out), incoming W3C `traceparent` continued; HTTP client span per attempt of the official downloads (`north.ingest.us.fetch`) with `traceparent` sent; database span per statement **inside a trace only**, SQL with placeholders; job queued = `PRODUCER` span `send <kind>` whose traceparent is stored in `jobs.traceparent`; the worker's `CONSUMER` span `process <kind>` continues it; a schedule that queues a job starts the trace; email queued in a request stores `email_outbox.traceparent`, and the send (`send <email kind>`) continues it; `housekeeping` and `smtp connect` spans; the job log lines (one insert per line) get no spans. No LLM calls exist yet |
| O5 | **Metrics** | Semantic conventions: `http.server.request.duration`, `http.client.request.duration`, `db.client.operation.duration`, `db.client.connection.count` (`idle`/`used`), `db.client.connection.max`, `process.cpu.time`, `process.memory.usage`, `process.thread.count`, `cpython.gc.collections`. Domain (low cardinality): `north.job.duration{north.job.kind, north.job.status}`, `north.job.queue.wait{north.job.kind}`, `north.emails{north.email.kind, north.email.result}` (`sent`, `retry`, `failed`, `expired`), `north.logins{north.login.stage, north.login.result}` (`password`/`totp`; `ok`/`failed`/`throttled`). Never an id, name, address or URL with an id |
| O6 | **Logs** | Root logger → stdout as JSON (`time`, `level`, `logger`, `msg`, extras, `trace_id`/`span_id` inside a span); one `request` event per request (method, route template, status, duration). uvicorn's access log stays off: it prints the client address and the query string |
| O7 | **Never in telemetry (LGPD)** | Request or email bodies, email addresses, phone numbers, CPF/CNPJ, names and usernames, passwords, tokens, cookies, headers, query strings, client address, user agent, SQL values, exception messages and stacks (only the class name and the SQLSTATE). Contacts of record 0009 never reach telemetry |
| O8 | **Tests enforce it** | The test session installs the SDK with in-memory exporters (`tests/telemetry_capture.py`); an autouse fixture fails any test whose spans, points or log lines carry a key outside the closed list, an email, a phone, a CPF/CNPJ, a query string, a bearer token or a contact placeholder. `tests/test_telemetry.py` runs a full flow (sign-in, email change, job, worker, email send) and checks it against that flow's own secrets, and proves the detector rejects a deliberate leak |
| O9 | **Schema** | Migration `0006`: nullable `jobs.traceparent` and `email_outbox.traceparent` (W3C trace and span ids plus the sampling flag; nothing about the user) |

## Considered options

- **FastAPI's native telemetry or the contrib instrumentations**: less code, but they record attributes outside the closed list (O3); filtering after the fact is fragile and silently breaks when a library adds a field.
- **Logs over OTLP**: the Collector already reads stdout; sending them twice would duplicate them in Loki.
- **A Prometheus `/metrics` endpoint**: a second contract for metrics only, and no traces.

## Consequences

- Dependencies: `opentelemetry-api`, `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http` (brings `protobuf` and `requests`).
- Every scheduled run is a root trace; idle loops (the job poll every 5 s, the mail poll) make none.
- In Grafana: Tempo `{resource.service.name="north"}`; Prometheus `http_server_request_duration_seconds_bucket{service_name="north"}`, `north_job_duration_seconds_count`, `north_emails_total`, `north_logins_total`, `db_client_connection_count`.

## Open after this record

- If volume grows, lower `OTEL_TRACES_SAMPLER_ARG` in the manifest (k3s-gitops), not in the code.
