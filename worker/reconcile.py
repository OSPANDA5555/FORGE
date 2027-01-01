"""Dry run by default. No terminal ledger discrepancy is repaired blindly."""
import argparse

from backend.app.events import event
from .runtime import query


def reconcile(apply=False):
    rows = query("worker", "SELECT * FROM recovery_candidates()")
    for row in rows:
        result = "DRY_RUN"
        if row.reason == "REVIEW_LEDGER":
            result = "MANUAL_REVIEW"
        elif apply:
            result = query("worker", "SELECT recover_job(:job)", job=row.job)[0][0]
        event("reconcile", "recovery", row.job, row.correlation, row.attempt,
              reason=row.reason, result=result)
        if result == "FAILED":
            event("reconcile", "credits_released", row.job, row.correlation, row.attempt)
    event("reconcile", "scan_complete", count=len(rows), dry_run=not apply)
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    reconcile(parser.parse_args().apply)
