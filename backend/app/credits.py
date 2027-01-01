"""PostgreSQL owns allocation, reservation, publication intent and settlement."""
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from .db import transaction
from .metrics import insufficient
from .models import Job
from .schemas import Submission

COST = 10


class CreditConflict(Exception):
    """A rejected operation that must roll back its transaction."""


class ActiveQuota(Exception):
    """Abort this transaction before any job or hold becomes visible."""


def create_pending(owner: UUID, data: Submission, correlation: UUID | None = None,
                   *, active_limit: int = 5) -> Job:
    correlation = correlation or uuid4()
    try:
        with transaction(owner) as session:
            job_id = session.scalar(text("SELECT reserve_job(:key,:scene,:request_id)"),
                                    {"key": data.request_key, "scene": data.prompt,
                                     "request_id": correlation})
            job = session.get_one(Job, job_id)
            # reserve_job still holds the account lock. A replay has its original correlation.
            if job.request_id == correlation:
                active = session.scalar(text("""
                    SELECT count(*) FROM jobs
                    WHERE user_id=:owner AND status IN ('PENDING','QUEUED','PROCESSING')
                """), {"owner": owner})
                if active > active_limit:
                    raise ActiveQuota
            return job
    except DBAPIError as exc:
        code = getattr(exc.orig, "sqlstate", None)
        if code == "F7001":
            raise CreditConflict("Idempotency key reused for different input") from None
        if code == "F7002":
            insufficient.inc()
            raise CreditConflict("Insufficient available credits") from None
        raise
