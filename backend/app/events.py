import json
from threading import Lock
from datetime import UTC, datetime


_write = Lock()


def event(service, name, job=None, correlation=None, attempt=None, level="INFO", **fields):
    line = json.dumps({
        "timestamp": datetime.now(UTC).isoformat(), "level": level, "service": service,
        "event": name, "request_id": correlation, "job_id": job, "attempt": attempt,
        **fields,
    }, default=str)
    with _write:
        print(line, flush=True)
