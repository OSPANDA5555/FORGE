# Job reconciliation

Recovery is manual. Run it after downtime, forced termination or an unexplained long hold. Start with a read-only scan.

```sh
docker compose exec -T worker python -m worker.reconcile
docker compose exec -T worker python -m worker.reconcile --apply
docker compose exec -T worker python -m worker.reconcile
```

If the worker container is down set VERIFIED_TAG from status.sh first, then use `FORGE_VERSION="$VERIFIED_TAG" docker compose run --rm --no-deps worker python -m worker.reconcile` with PostgreSQL available. Use --apply only after reviewing output.

| Observation | Policy |
|---|---|
| READY due, old unpublished job | Report AWAITING_DISPATCH. Restore the dispatcher. Due READY rows already qualify for publication. |
| SENDING claim older than its 30-second deadline | The dispatcher can reclaim it directly. Recovery may reset a stale event. |
| PENDING or QUEUED older than 180 seconds with missing event or old publication | Recreate or reset the outbox, set PENDING and retain reserved credits. Active claims and future retry deadlines are respected. |
| PROCESSING with valid lease | Never release. A concurrent finish or new claim is rechecked under locks. |
| Expired 130-second lease | Below three attempts, reset to pending and retry. At the limit, atomically fail and release once. |
| Terminal job with nonzero sum of ledger reservation deltas | MANUAL_REVIEW. Preserve evidence, compare RESERVE and SETTLE/RELEASE with account totals and investigate. No automatic adjustment. |

An immediate repeated apply cannot create another charge or release. A second operator may see STALE when the checked state has changed. A legitimately backlogged queue may receive duplicate deliveries after stale republishing. Existing job and lease checks protect the financial outcome. The scan checks per-job ledger deltas, not arbitrary account corruption. No production scheduler or alerting is provided.
