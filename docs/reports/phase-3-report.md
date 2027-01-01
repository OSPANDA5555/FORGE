# Phase 3 · Asynchronous simulation

**45 pytest cases passed in 4.07 seconds.** A separate distributed fault rehearsal also passed. A normal-mode browser submission returned HTTP 202 and completed on a separate Celery worker. All observations are local and synthetic. Independent student verification remains open.

## Measured demonstration

| Observation | Value |
|---|---|
| Browser submission | HTTP 202 PENDING, 25.345 ms from browser request timing origin to responseStart |
| Job | c654305f-5f93-45b6-b385-42f83fde455d |
| Correlation | 103366ee-08f6-4674-ab5a-8c12f7d68789 |
| Worker elapsed | 47,017 ms by monotonic timer, including simulation and finish transaction |
| Credits while processing | 100 total, 10 reserved, 90 available |
| After first-attempt success | 90 total, 0 reserved, 90 available, one SETTLE |
| Output | A simulated mock:// reference with no video file |

These are individual observations, not latency guarantees. The normal worker selects 30–90 seconds. The separate integration project uses three seconds for successful test attempts. No external video generation or benchmark was run.

[Dashboard during processing](../../evidence/phase-3/processing.png) · [Completed dashboard](../../evidence/phase-3/completed.png) · [Startup, HTTP and lifecycle screenshot](../../evidence/phase-3/demo.png) · [Source transcript](../../evidence/phase-3/demo.txt)

## Commands and observations

Run from the repository root with [setup complete](../../README.md).

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose run --rm migrate alembic current
docker compose exec -T redis redis-cli ping
docker compose exec -T worker python -m pip check
docker compose exec -T worker python -m worker.reconcile
sh scripts/test.sh
python3 -u scripts/integration.py
```

- Before edits, sh scripts/test.sh passed 33 tests in 3.18 seconds. The first expanded run passed 44 in 2.42 seconds. The final run added an interrupted-outbox test and passed 45, including 33 regressions. No skips or unexpected failures. A deliberate 500 tests generic error handling.
- Docker reported healthy app, db, redis, dispatcher and worker. Only 127.0.0.1:8000 was published. Alembic current showed 0002 (head). The test script also exercised migration downgrade and repeated upgrade. Unauthenticated Redis PING returned NOAUTH as intended. Pip reported no broken worker requirements and warned about a non-writable cache.
- The suite exercised validation, simultaneous replay, credit exhaustion, conflicting input, HTTP 404 for a different user, RLS, restricted service functions and SQL rollback after flushing job and reservation. A failed outbox write produced 503 with no committed job or credit effect. Six competing claims yielded one lease.
- Browser checks were performed with temporary Playwright tooling and local Chrome, including a 375px layout check. The first demo showed Celery adding text prefixes to otherwise JSON worker events. Disabling stdout redirection preserved the JSON lines in the distributed retest. Framework logs retain their own formatting.

[Complete pytest output](../../evidence/phase-3/pytest.txt) · [Distributed output screenshot](../../evidence/phase-3/distributed.png) · [Distributed transcript](../../evidence/phase-3/distributed.txt)

## Failure rehearsal

Both distributed runs used real Redis, PostgreSQL, API, dispatcher and separate prefork workers. The harness created a new project with fresh credentials. It removed its own volumes after testing. It changed timestamps and injected SQL fixtures only inside that disposable database. It did not wait for full lease or visibility timeouts.

| Scenario | Observed behavior |
|---|---|
| Publisher process exits after sending and before recording | Test advanced expiry. Two publications, one successful attempt, one charge and an ignored delivery. |
| Transient simulator fault | Retry scheduled, reservation retained, success on attempt two. |
| Permanent fault | FAILED on attempt one with a sanitized reason. |
| Repeated transient fault | FAILED on attempt three. Both failed jobs released their holds. |
| Worker SIGKILL during processing | Advanced the lease deadline into the past. Dry-run preserved the hold. Apply rescheduled. Old token returned STALE and attempt two succeeded. Repeated apply found no duplicate work. |
| Redis stopped | HTTP 202 PENDING, 10 reserved, publication_retry. Restart restored delivery and one settlement. |
| Stale records | The second run detected overdue unpublished work, reconstructed a missing event and requeued a stale publication. An artificially exhausted lease failed and released once. |
| Inconsistent terminal fixture | Reported MANUAL_REVIEW without changing a deliberately inconsistent 10-credit hold in the disposable database. |
| Log checks | No fixture JWTs, configured service secrets or prompt text in captured API, dispatcher and worker logs. |

Four successful jobs and three release effects were verified in the expanded rehearsal. The final inconsistent fixture was intentionally left untouched until disposal. Screenshots of text are Chrome captures of actual saved output. Browser screenshots show the running studio. The earlier transcript predates the added stale-state fixtures.

## Limitations and review

- The distributed design targets at-least-once delivery with manual recovery. A database restore, sustained outage or missing operator intervention can delay processing indefinitely. No production SLA or exactly-once execution is claimed.
- Privileged host access, a trusted shared broker password and local HTTP remain assumptions. See [database security](../security/database-security.md) and [trust boundaries](../architecture/trust-boundaries.md). No full security audit, performance test or automated monitoring was performed.
- A real database shutdown during settlement, waiting through the natural 180-second broker visibility interval and forced soft/hard timeout paths were not separately exercised. The SQL error test, killed worker and timestamp-based lease recovery are narrower evidence.
- Review [worker operations](../runbooks/worker-operations.md) and [reconciliation](../runbooks/job-reconciliation.md). Reproduce with new fictional accounts and record your own date, results and discrepancies. No Phase 4 work was started.

## Browser retry follow-up

A second normal-mode [browser trace](../../evidence/phase-3/browser-retry.txt) deliberately intercepted a successful response and discarded it before the page received it. Repeating the unchanged prompt reused the original Idempotency-Key, returned the same job ID, held 10 credits and finished at 90 total. No further job requests occurred during a 6.5-second post-completion observation. These interception timings include reading the response body and are distinct from the first demo's responseStart.
