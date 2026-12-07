"""The worker: `python -m north.jobs.worker`.

One process, one job at a time (the parsers are CPU and memory bound). Each loop: enqueue due
schedules, claim the oldest queued job, run it with a heartbeat thread, record the outcome.
SIGTERM (a deploy) cancels the running job at its next checkpoint, so it ends as "cancelled"
instead of being killed half way; a job left "running" by a crash is reaped as "failed".
"""

from __future__ import annotations

import contextlib
import logging
import os
import signal
import socket
import threading
import time
import traceback

from opentelemetry import trace
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from north import telemetry
from north.auth.service import purge_old_attempts
from north.jobs import queue, registry
from north.jobs.context import JobCancelled, JobContext, JobLogHandler, result_status
from north.mail import outbox
from north.mail.sender import MailSender
from north.repository.models import Job
from north.settings import get_settings
from north.telemetry import domain as metrics

log = logging.getLogger("north.worker")

IDLE_SLEEP = 5.0
HEARTBEAT_EVERY = 15.0
HOUSEKEEPING_EVERY = 3600.0
WORKER_APP = "north-worker"  # also read by north.api.admin.overview


def worker_sessionmaker() -> sessionmaker[Session]:
    """Connections named north-worker, so the admin can see that the worker is up."""
    url = get_settings().database_url
    if not url:
        raise SystemExit("NORTH_DATABASE_URL is not set")
    engine = create_engine(url, pool_pre_ping=True,
                           connect_args={"application_name": WORKER_APP})
    return sessionmaker(bind=engine, expire_on_commit=False)


class Worker:
    def __init__(self, sessions: sessionmaker[Session] | None = None) -> None:
        self.sessions = sessions or worker_sessionmaker()
        self.name = f"{socket.gethostname()}:{os.getpid()}"
        self.stop = threading.Event()
        self.current: JobContext | None = None
        self._last_housekeeping = 0.0

    # ------------------------------------------------------------------ lifecycle

    def request_stop(self, *_: object) -> None:
        log.info("stop requested; the running job is cancelled at its next checkpoint")
        self.stop.set()
        if self.current is not None:
            self.current.cancel.set()

    def run_forever(self) -> None:
        with self.sessions() as db:
            queue.sync_schedules(db)
            queue.reap_stale(db)
        MailSender(self.sessions, self.stop).start()
        log.info("worker %s ready; job kinds: %s", self.name, ", ".join(registry.kinds()))
        while not self.stop.is_set():
            if not self.tick():
                self.stop.wait(IDLE_SLEEP)

    def tick(self) -> bool:
        """One loop iteration; True when a job ran."""
        with self.sessions() as db:
            queue.run_due_schedules(db)
            if time.monotonic() - self._last_housekeeping > HOUSEKEEPING_EVERY:
                with telemetry.span("housekeeping"):
                    queue.reap_stale(db)
                    purge_old_attempts(db)
                self._last_housekeeping = time.monotonic()
            job = queue.claim(db, self.name)
            if job is None:
                return False
            job_id, kind, params = job.id, job.kind, dict(job.params)
            requested_by, traceparent = job.requested_by, job.traceparent
            waited = ((job.started_at - job.created_at).total_seconds()
                      if job.started_at and job.created_at else 0.0)
        metrics.job_started(kind, waited)
        self.run_job(job_id, kind, params, requested_by, traceparent=traceparent)
        return True

    # ------------------------------------------------------------------ one job

    def run_job(self, job_id: int, kind: str, params: dict, requested_by: int | None, *,
                traceparent: str | None = None) -> str:
        """One job inside a consumer span that continues the trace that queued it."""
        attrs = {"messaging.system": "postgresql", "messaging.operation.type": "process",
                 "messaging.destination.name": "jobs", "messaging.message.id": str(job_id),
                 "north.job.kind": kind}
        with telemetry.span(f"process {kind}", kind=trace.SpanKind.CONSUMER, attributes=attrs,
                            parent=telemetry.context_from(traceparent)) as span:
            started = time.monotonic()
            status = self._run_job(job_id, kind, params, requested_by)
            span.set_attribute("north.job.status", status)
            if status == "failed":
                span.set_attribute("error.type", "job_failed")
                span.set_status(trace.StatusCode.ERROR, "job_failed")
        metrics.job_finished(kind, status, time.monotonic() - started)
        return status

    def _run_job(self, job_id: int, kind: str, params: dict, requested_by: int | None) -> str:
        settings = get_settings()
        ctx = JobContext(job_id=job_id, sessions=self.sessions, raw_dir=settings.raw_dir,
                         incoming_dir=settings.incoming_dir, requested_by=requested_by)
        self.current = ctx
        if self.stop.is_set():
            ctx.cancel.set()
        beat_stop = threading.Event()
        beat = threading.Thread(target=self._beat, args=(ctx, beat_stop), daemon=True)
        beat.start()
        handler = JobLogHandler(ctx)
        north_log = logging.getLogger("north")
        north_log.addHandler(handler)
        status, result, error = "failed", {}, None
        started = time.monotonic()
        try:
            spec = registry.kinds().get(kind)
            if spec is None:
                raise ValueError(f"unknown job kind {kind!r} (removed from the code?)")
            ctx.log(f"start {kind} {params or ''}".rstrip())
            result = spec.run(ctx, params) or {}
            status = result_status(result)
        except JobCancelled:
            status, error = "cancelled", "cancelled while running"
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            tb = traceback.format_exc(limit=8)
            with contextlib.suppress(BaseException):  # the outcome below is what matters
                ctx.log(tb)
        finally:
            north_log.removeHandler(handler)
            beat_stop.set()
            beat.join(timeout=5)
            self.current = None
        secs = round(time.monotonic() - started, 1)
        try:
            ctx.cancel.clear()
            ctx.log(f"end {status} in {secs}s" + (f": {error}" if error else ""))
        finally:
            ctx.close()
        with self.sessions() as db:
            queue.finish(db, job_id, status, result=result, error=error)
            if status in ("failed", "attention"):
                self._notify(db, job_id, kind)
        log.info("job %s %s %s in %ss", job_id, kind, status, secs)
        return status

    def _notify(self, db: Session, job_id: int, kind: str) -> None:
        try:
            job = db.get(Job, job_id)
            spec = registry.kinds().get(kind)
            if job is not None:
                outbox.job_outcome(db, job, spec.title if spec else kind)
                db.commit()
        except Exception:  # a notice must never change the job's outcome
            db.rollback()
            log.exception("could not queue the email for job %s", job_id)

    def _beat(self, ctx: JobContext, stop: threading.Event) -> None:
        with self.sessions() as db:
            while not stop.wait(HEARTBEAT_EVERY):
                try:
                    if queue.heartbeat(db, ctx.job_id):
                        ctx.cancel.set()
                except Exception:  # a database blip must not kill the job
                    db.rollback()
                    log.exception("heartbeat failed for job %s", ctx.job_id)


def main() -> None:
    # JSON log lines always; traces and metrics when OTEL_EXPORTER_OTLP_ENDPOINT is set.
    telemetry.setup("worker")
    w = Worker()
    signal.signal(signal.SIGTERM, w.request_stop)
    signal.signal(signal.SIGINT, w.request_stop)
    try:
        w.run_forever()
    finally:
        telemetry.shutdown()


if __name__ == "__main__":
    main()

