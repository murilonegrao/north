# Deploying North

How North goes to production on the k3s cluster, following the cluster's app pattern (repository `k3s-gitops`, its `docs/app-nova.md`). Nothing here is applied yet; this is the plan and the order.

## Prerequisites on the platform

| Step in `k3s-gitops` | Why North needs it |
|---|---|
| Sealed Secrets (step 4) | `north-env` (database URLs) lives in Git, encrypted |
| Crossplane + provider-sql (step 5) | creates the `north` database and its roles from Git (record 0001/D3) |
| Postgres server backup with a restore test | required before curated data (pilot, curation) reaches production (NFR-16). The first load is official data only and can be rebuilt, so it does not block the first deploy |

## Pieces

| Piece | Where | Notes |
|---|---|---|
| Image | `ghcr.io/murilonegrao/north:sha-<7>` | built and pushed by `.github/workflows/imagem.yml` on pushes to `main` only |
| App manifests | `k3s-gitops/manifests/north/` | Deployment, Service, Ingress (`north.harpia.info`), headers middleware **without** `noindex` (record 0001/D5), `app.yaml` with `imagens: north=ghcr.io/murilonegrao/north` |
| Database | Crossplane `Banco` claim in the same folder | two roles: `north_owner` (owns the schema, migrations only) and `north_app` (DML only), like `deploy/postgres/init/10-roles.sql` locally |
| Secrets | `north-env` (sealed) | `NORTH_DATABASE_URL` (as `north_app`) for the app and loader; the migration URL (as `north_owner`) only in the migration initContainer |
| Migrations | initContainer `alembic upgrade head` with the owner URL | the app container never sees the owner URL |
| Health | `/api/health` | readiness and liveness probes (the path is `/api/health`, not `/health`) |
| First data load | Job `north-load-official-data` | template in [`deploy/k8s/load-official-data-job.yaml`](../deploy/k8s/load-official-data-job.yaml); files go into a PVC first |

## Order

1. Platform steps 4 and 5 are done.
2. Add `manifests/north/` to `k3s-gitops` with the database claim, the sealed `north-env`, the Deployment (with the migration initContainer), Service, Ingress and middleware. Push: the ApplicationSet creates the app, the Image Updater sets the tag, ArgoCD deploys.
3. Check `https://north.harpia.info/api/health`, then the security headers (`curl -sI`): the app sets CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`; Traefik adds HSTS.
4. Create the PVC `north-source-files`, copy the official files into it (layout in the Job file), run the Job once, and check the counts against a local load (132 Texas programs on the 2026-11 files).
5. Later, the upload screen (FR-26) replaces the manual copy into the PVC.

## Admin area and worker (record 0006)

The admin (`/admin`) queues jobs; the worker Deployment runs them, downloads official files and
runs the weekly schedule. Manifests to add to `k3s-gitops/manifests/north/` are in
[`deploy/k8s/admin/`](../deploy/k8s/admin/): the `north-raw` PVC, the `north-worker` Deployment,
a patch for the web Deployment (upload inbox, client IP header), egress policies and the shape of
the `north-api-keys` Secret. The first admin account is created once with
`python -m north.auth.cli create-user` inside the web pod; everything after that is done in the
browser. With the worker in place, the one-off load Job below is no longer needed.

## Email (record 0007)

The web process queues messages in `email_outbox`; the worker sends them over SMTP (Hostinger,
`smtp.hostinger.com:465`). The worker manifest sets the host, port and sender; the login goes in
the sealed `north-smtp` Secret (shape in [`deploy/k8s/admin/smtp.secret.example.yaml`](../deploy/k8s/admin/smtp.secret.example.yaml)).
The worker egress policy allows port 465. `NORTH_PUBLIC_URL` (web and worker) is the base of
the links in emails. Deliverability needs SPF, DKIM and DMARC for the sending domain at the DNS
provider. Locally, `docker compose` sends everything to Mailpit (http://localhost:8025).

## Telemetry (record 0010)

Traces and metrics go over OTLP/HTTP to the cluster's OpenTelemetry Collector; logs stay on
stdout as JSON lines (the Collector reads the pod logs into Loki). The web and the worker
Deployments set only the standard variables (already in `k3s-gitops/manifests/north/`, none is a
secret):

| Variable | Value in the cluster | Why |
|---|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://otel-collector-opentelemetry-collector.monitoring.svc:4318` | empty or absent = telemetry off, no error, no cost |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf` | the only one supported |
| `OTEL_SERVICE_NAME` | `north` | default `north` |
| `OTEL_RESOURCE_ATTRIBUTES` | `deployment.environment=producao,service.namespace=harpia,service.version=sha-<7>` | without `service.version`, the package version is sent |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` | follows the caller's decision |
| `OTEL_TRACES_SAMPLER_ARG` | `1.0` | sampled fraction; lower it if volume grows |
| `OTEL_SDK_DISABLED` | unset | `true` turns it off even with an endpoint |

Egress: both pods need port 4318 to the Collector (NetworkPolicy in the manifest). On SIGTERM the
last batch leaves before the process ends. `service.instance.id` is `<pod name>/web` or
`<pod name>/worker`.

What to look at in Grafana:

- Tempo: `{resource.service.name="north"}`; a job is one trace from `POST /api/admin/jobs`
  (or a schedule) through `send <kind>` to `process <kind>` in the worker; an email from the
  request that queued it to `send <email kind>`.
- Prometheus: `http_server_request_duration_seconds_bucket{service_name="north"}` by
  `http_route`; `north_job_duration_seconds_count` by `north_job_kind`, `north_job_status`;
  `north_job_queue_wait_seconds_bucket`; `north_emails_total` by `north_email_result`;
  `north_logins_total` by `north_login_result`; `db_client_connection_count`;
  `process_memory_usage_bytes`.
- Loki: `{namespace="north"} | json | trace_id != ""` links each line to its trace.

Never in telemetry: bodies, emails, phones, names, usernames, tokens, cookies, headers, query
strings, client address, SQL values, exception messages.

## Alternative for the first load

Restoring a `pg_dump` of a local database also works, but it ships the state of one machine instead of rebuilding from the sources; prefer the Job.

## Before production

See "Security before production" in the [execution plan](execution-plan.md): rate limiting at the ingress, image scan in CI, branch protection on `main`, GHCR package visibility, uploads in a worker with time limits.
