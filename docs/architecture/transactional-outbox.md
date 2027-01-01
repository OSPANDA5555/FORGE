# Transactional outbox

One event type and one payload are needed. The job UUID is both primary key and payload, so the outbox holds no prompt, token or duplicate account data. Job insertion, RESERVE and outbox insertion use the same account-locked transaction. An API replay with matching normalized input returns the prior job. A database failure rolls back all writes or leaves an uncertain commit that can be retried with the same key.

1. take_event selects one due READY or expired SENDING row with FOR UPDATE SKIP LOCKED. It assigns a random claim, increments attempts and commits a 30-second deadline. Multiple dispatchers can compete safely.
2. The dispatcher publishes outside SQL. Success records PUBLISHED, publication time and conditional QUEUED using the matching claim token. If the worker has already advanced the job, confirmation cannot overwrite that state.
3. Broker failure records a sanitized error and sets another due time with exponential jitter capped at 60 seconds. Publication keeps retrying while work is pending. It does not consume the three processing attempts. Inspect prolonged outages and held credits.
4. A crash before confirmation leaves a claim that can expire. If Redis already accepted the message, the job may arrive twice. A worker that already started can finish even if confirmation was lost. The outbox can retain a historical SENDING marker in that race. Only pending or queued jobs are dispatched. Recovery checks committed job state.
5. Processing retries reset the existing outbox record in the same transaction as returning to PENDING. Reconciliation can also restore missing events or republish stale queued work.

This is an at-least-once design with idempotent financial effects. Recovery depends on PostgreSQL durability, returning services and operator reconciliation. Redis AOF with every-second fsync can lose recent writes on a crash. Neither a publish acknowledgement nor Redis persistence proves task completion. No claim of exactly-once execution is made.
