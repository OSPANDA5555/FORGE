"""The broker supplies only an identifier. SQL owns the processing fence."""
import os
import random
import time
from uuid import UUID

from celery.signals import heartbeat_sent
from sqlalchemy.exc import SQLAlchemyError

from backend.app.events import event
from .broker import celery
from .pulse import pulse
from .runtime import TEST, backoff, query


def start(job):
    rows = query("worker", "SELECT * FROM start_attempt(:job)", job=job)
    return rows[0] if rows else None


def finish(job, token, outcome, delay=1):
    return query("worker", "SELECT finish_attempt(:job,:token,:outcome,:delay)",
                 job=job, token=token, outcome=outcome, delay=float(delay))[0][0]


def simulate(job, attempt):
    if TEST:
        from redis import Redis
        store = Redis.from_url(celery.conf.broker_url, socket_timeout=2)
        fault = store.get(f"test:fault:{job}")
        if fault == b"permanent":
            return "PERMANENT"
        if fault == b"exhaust" or (fault == b"once" and attempt == 1):
            return "RETRY"
        seconds = float(os.getenv("TEST_DELAY", "1"))
    else:
        low = int(os.getenv("SIMULATION_MIN", "30"))
        high = int(os.getenv("SIMULATION_MAX", "90"))
        if not 30 <= low <= high <= 90:
            raise ValueError("Invalid simulation range")
        seconds = random.randint(low, high)
    time.sleep(seconds)
    return "SUCCESS"


@celery.task(name="forge.generate", bind=True, max_retries=3)
def generate(self, job_id):
    try:
        job = UUID(str(job_id))
    except ValueError:
        event("worker", "invalid_task", level="WARNING")
        return
    try:
        lease = start(job)
        if not lease:
            event("worker", "ignored_delivery", job)
            return
        fields = dict(job=job, correlation=lease.correlation, attempt=lease.attempt)
        event("worker", "started", **fields)
        before = time.monotonic()
        try:
            outcome = simulate(job, lease.attempt)
        except Exception:
            outcome = "RETRY"
        delay = backoff(lease.attempt)
        result = finish(job, lease.token, outcome, delay)
        elapsed = round((time.monotonic() - before) * 1000)
        if result == "RETRY":
            event("worker", "retry_scheduled", **fields, delay_seconds=round(delay, 2))
        elif result in ("SUCCEEDED", "FAILED"):
            event("worker", result.lower(), **fields, duration_ms=elapsed)
            event("worker", "credits_settled" if result == "SUCCEEDED" else "credits_released",
                  **fields)
        else:
            event("worker", "stale_completion", **fields, level="WARNING")
    except SQLAlchemyError:
        event("worker", "database_unavailable", job, level="ERROR")
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=backoff(self.request.retries + 1)) from None
        event("worker", "reconciliation_required", job, level="WARNING")


@heartbeat_sent.connect
def worker_heartbeat(**kwargs):
    pulse("worker")
