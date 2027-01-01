# FORGE metric dictionary

Names below include the full prefix. Timestamps and elapsed times are seconds unless stated. Missing data is unknown. Prometheus adds job and instance from four explicit targets. Customer identifiers, prompt text, URLs, query strings, exception bodies and credentials are excluded from metric labels. Logs remain a separate, restricted debugging channel.

## FastAPI process

| Series | Type | Meaning |
|---|---|---|
| forge_http_requests_total | Counter | One response per invocation by allowlisted method, route template or unmatched and numeric status. Includes readiness. |
| forge_http_request_duration_seconds | Histogram | Middleware entry through response headers by route. Buckets from 1 ms to 15 s plus infinity, count and sum. Excludes client network and streaming body time. |
| forge_http_requests_in_progress | Gauge | Current requests before headers. A short request can fall between scrapes. |
| forge_generation_submissions_total | Counter | POST /api/generate outcomes by result. Accepted means 202 including replays, rejected covers client errors and error covers 5xx. Requests blocked before FastAPI are invisible here. |
| forge_credit_reservation_failures_total | Counter | Insufficient available credit decisions. A valid rejection is not evidence of a ledger defect. An unconfirmed DB operation appears as a submission error. |

These counters, histogram and client-generated creation times reset with the instrumented process. Rate functions account for detectable counter resets. A restart can still lose events between scrapes. The collector runs on a dedicated private port, outside normal API middleware.

## Durable PostgreSQL snapshot

A single security-definer SELECT in migration 0003 reads a consistent snapshot. The monitor login has execute permission and no account or job table read grant. Full scans are appropriate for this small assessment. Reassess statement cost before increasing volume. The following totals survive worker, exporter and API restarts. They assume retained append-only history and immutable terminal states. A database reset, restore or data pruning can invalidate that assumption.

| Series | Type | Meaning |
|---|---|---|
| forge_jobs_pending, forge_jobs_queued, forge_jobs_processing | Gauges | Current job counts by SQL state. Redis delivery may precede recording QUEUED. |
| forge_jobs_completed_total, forge_jobs_failed_total | Counters | Rows in SUCCEEDED or FAILED respectively. An ignored redelivery contributes nothing. Cancelled jobs are excluded from failure ratios. |
| forge_job_retries_total | Counter | Sum of attempts started beyond each job's first. Scheduling without a subsequent claim does not increment it. |
| forge_job_duration_seconds_total, forge_job_durations_total | Counters | Sum and count for jobs with both first start and completion. Includes retry waits and recovery after the first claim. Excludes initial queue delay. |
| forge_expired_leases | Gauge | Processing jobs past their database lease deadline. |
| forge_outbox_pending, forge_outbox_oldest_event_age_seconds | Gauges | Unpublished READY or SENDING rows and age from original creation. Age is zero on a successfully observed empty outbox. Retries reuse the original event. |
| forge_reconciliation_candidates | Gauge | Current recovery_candidates results, including expired, overdue and manual-review cases. |
| forge_reconciliation_calls_total | Counter | Committed recover_job invocations since migration, including stale no-ops. Dry-run scans and manual reviews only appear in logs. |
| forge_credit_settlements_total, forge_credit_releases_total | Counters | Job ledger effects of kind SETTLE and RELEASE. Compare terminal counts and verify individual outcomes privately. |
| forge_credit_abandoned_reservations | Gauge | Recovery candidates with a positive net outstanding hold. Signals possible abandonment, including legitimate slow work. |
| forge_credit_invariant_violations | Gauge | Count of inconsistent account checks plus inconsistent job checks. Compares allocations, balances and holds to ledger sums, and job status to reserve, settle and release effects. One incident can affect multiple checks. |

## Source and journey health

| Series | Type | Meaning |
|---|---|---|
| up | Prometheus gauge | One for a successful scrape, zero for a failed scrape. Target availability does not guarantee customer success. |
| forge_postgres_up, forge_redis_up | Gauges | Whether the last exporter read succeeded. A failed read omits its source samples. |
| forge_queue_depth | Gauge | LLEN of the default Redis forge list. Excludes reserved, processing, unacknowledged and SQL-only work. Revisit before adding priority queues. |
| forge_worker_heartbeat_age_seconds, forge_dispatcher_heartbeat_age_seconds | Gauges | Seconds since latest Celery parent heartbeat or dispatcher loop pulse. Timestamp keys expire at 120 s. Shared clocks are assumed. Parent liveness cannot establish progress in every child. |
| forge_journey_checks_total | Counter | Browser checks by success or failure since probe startup. |
| forge_journey_success, forge_journey_last_check_seconds | Gauges | Last complete attempt result and Unix completion time. Absent before first completion. A hung process can retain a stale success. |
| alertmanager_notifications_total, alertmanager_notifications_failed_total | Counters | Local notification attempts and failures where exported by Alertmanager. Process restart resets these counters. |
