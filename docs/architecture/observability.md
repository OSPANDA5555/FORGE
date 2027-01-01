# Observability design and requirements

Phase 4 could test a release, inspect container health and follow a job through JSON logs. A developer had to initiate smoke checks and notice failures. Phase 5 adds continuous measurements and local notifications. Synthetic activity is included in the measurements.

```mermaid
flowchart LR
  J[Chromium journey] -->|UI login and submit| N[Nginx]
  N --> A[FastAPI]
  A --> D[(PostgreSQL)]
  W[Workers and dispatcher] -->|jobs| D
  W -->|queue and pulses| R[(Redis)]
  E[State exporter] -->|aggregate function| D
  E -->|restricted reads| R
  P[Prometheus] -->|pull| A
  P -->|pull| E
  P -->|pull| J
  P -->|alerts and scrape| M[Alertmanager]
  M -->|local webhook| E
  G[Grafana] -->|PromQL| P
  O[Local operator] -->|login| G
```

## Audit and monitoring requirements

| Failure mode | Previous evidence | Phase 5 signal | Operational decision |
|---|---|---|---|
| Wrong Studio URL, unavailable asset, proxy or login | Smoke test and browser banner | Journey result, last completed check and failure stage | Compare delivered JS with known-good. Verify a 202 and follow its ID. |
| Dead process, HTTP errors or slow handler | /health and request log | Scrape up, inflight gauge, HTTP totals and latency histogram | Separate slow requests from failed requests. Inspect status and route. |
| SQL outage or wrong grants | /ready, pg_isready | postgres_up, 503 responses, journey and missing aggregates | Check readiness separately from exporter access. |
| Broker stopped or queue blocked | PING, publication_retry | redis_up, queue length and outbox age | Compare broker and SQL backlog before restarting services. |
| Dispatcher stalled | File pulse, claim logs | Dispatcher age and unpublished events | Check claim expiry and broker reachability. |
| Dead workers, expired leases, repeated attempts | Celery ping, recovery CLI | Worker heartbeat, processing, expired leases, retries and durations | Distinguish total pool loss from slow or orphaned work. |
| Simulator failures | Job history, worker logs | Terminal failure rate, releases, successful jobs | Trace a failed request and confirm a single release. |
| Accounting drift or orphaned holds | Transaction checks, manual recovery | Ledger mismatch count, stale holds, candidates and recovery calls | Stop guessing refunds. Compare the ledger privately. |
| Lost telemetry or receiver | Manual inspection | Target health, source gauges, notification counters and receiver logs | Verify the monitoring path before interpreting missing data. |

## Collection and trust

Prometheus initiates HTTP GETs every five seconds with a four-second timeout. Each target exposes its own current state. Recording locally allows rate calculations through brief service restarts. Five-second evaluations suit small controlled drills. The named TSDB volume retains up to seven days or a 512 MB block budget, whichever expires first. Leave extra disk for head data and WAL. Grafana queries that store. Alertmanager groups notifications by name and severity, deduplicates repeats and sends firing and resolved events to a local receiver in the exporter. A stopped exporter can also delay notification delivery. No independent host monitor, remote storage, managed paging or external recipient exists.

A single Uvicorn process owns the API registry. Before scaling, discover each replica separately and sum rates after correcting resets, or implement a supported multiprocess collector. SQL aggregates avoid double counting prefork completions. Heartbeats use last-writer timestamps for the entire service. Losing only one replica can be invisible. The dedicated SQL role executes only an aggregate routine with a fixed search path. The Redis observer can read length and pulse keys through an ACL. No host socket or service admin password is given to monitoring clients.

## Browser check

Each pass launches Chromium with a fresh session in an internal network. The process bootstraps a fictional account, signs in through Studio, submits through the real form and requires the correct origin, HTTP 202, a matching status URL and an authenticated read of that exact job. A browser-only UUID override supplies a fixed idempotency key. A request guard rejects unexpected generation keys and off-origin requests. One stable account and prompt limit the check to one reservation per database, including restarts. Replays exercise routing, authentication and retrieval. They cannot prove fresh work was dispatched or completed. Use the separate release smoke for that. The probe waits 20 seconds after each attempt. Timeouts, a stale timestamp and missing series cover different failure modes.

The browser trusts the internal proxy origin for secure-context APIs. Chromium runs without its own sandbox under Playwright's container defaults. Keep this non-root, capability-dropped, read-only probe on trusted demonstration code only. It does not exercise the host port, external DNS, real TLS, other browser engines or an external visitor's network. The private test release uses an incorrect localhost URL only for submission. The browser blocks it before credentials can leave the intended origin.

[Metric reference](../monitoring/metrics-reference.md) · [Queries](../monitoring/promql-reference.md) · [Alerts](../monitoring/alert-catalog.md) · [Verification](../runbooks/monitoring.md)
