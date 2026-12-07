"""The few domain metrics, chosen for running North (record 0010). Low cardinality only:
job kinds and email kinds are fixed lists in the code; no ids, names or addresses."""

from __future__ import annotations

from north.telemetry import meter

_m = meter()

job_duration = _m.create_histogram(
    "north.job.duration", unit="s", description="Run time of worker jobs, by kind and outcome.",
    explicit_bucket_boundaries_advisory=(1, 5, 15, 60, 300, 900, 1800, 3600, 7200))
job_queue_wait = _m.create_histogram(
    "north.job.queue.wait", unit="s", description="Time a job waited in the queue before it ran.",
    explicit_bucket_boundaries_advisory=(1, 5, 15, 60, 300, 900, 3600))
emails = _m.create_counter(
    "north.emails", unit="{email}", description="Emails by kind and result "
    "(sent, retry, failed, expired).")
logins = _m.create_counter(
    "north.logins", unit="{attempt}", description="Admin sign-in attempts by stage "
    "(password, totp) and result (ok, failed, throttled).")


def job_finished(kind: str, status: str, seconds: float) -> None:
    job_duration.record(seconds, {"north.job.kind": kind, "north.job.status": status})


def job_started(kind: str, waited_seconds: float) -> None:
    job_queue_wait.record(max(waited_seconds, 0.0), {"north.job.kind": kind})


def email(kind: str, result: str, n: int = 1) -> None:
    if n:
        emails.add(n, {"north.email.kind": kind, "north.email.result": result})


def login(stage: str, result: str) -> None:
    logins.add(1, {"north.login.stage": stage, "north.login.result": result})
