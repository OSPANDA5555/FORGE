"""Commit the short claim transaction before connecting to Redis."""
import signal
import time
from threading import Event
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from backend.app.events import event
from .pulse import pulse
from .broker import celery
from .runtime import backoff, query


def claim():
    rows = query("dispatch", "SELECT * FROM take_event()")
    return rows[0] if rows else None


def publish(row):
    celery.send_task("forge.generate", args=[str(row.job)], retry=False)


def record(row, delay=None):
    return query("dispatch", "SELECT published(:job,:ticket,:delay)",
                 job=row.job, ticket=row.ticket, delay=delay)[0][0]


def dispatch_one():
    row = claim()
    if not row:
        return False
    try:
        publish(row)
    except Exception:
        delay = backoff(row.attempt)
        record(row, delay)
        event("dispatcher", "publication_retry", row.job, row.correlation, row.attempt,
              level="WARNING", delay_seconds=round(delay, 2))
    else:
        recorded = record(row)
        event("dispatcher", "published" if recorded else "claim_superseded",
              row.job, row.correlation, row.attempt)
    return True


if __name__ == "__main__":
    stopping = Event()
    signal.signal(signal.SIGTERM, lambda *_: stopping.set())
    signal.signal(signal.SIGINT, lambda *_: stopping.set())
    last_pulse = 0
    while not stopping.is_set():
        try:
            if time.monotonic() - last_pulse > 3:
                pulse("dispatcher")
                last_pulse = time.monotonic()
            if not dispatch_one():
                stopping.wait(0.5)
            Path("/tmp/pulse").touch()
        except SQLAlchemyError:
            event("dispatcher", "database_unavailable", level="ERROR")
            stopping.wait(3)
