# Phase 4 verification · Infrastructure, deployment and rollback

**Local deployment verified.** The main project serves [FORGE Studio](http://127.0.0.1:8000/studio) through Nginx. Current verified release is `src-b517b3751fccc402`. Previous verified release is `src-2fc602e5c7bae1df`. Both use Alembic 0002. No schema or financial business rules changed.

[Infrastructure audit](../security/infrastructure-audit.md) · [Dependency matrix and ports](../architecture/network-design.md) · [Setup](../runbooks/setup.md) · [Deployment](../runbooks/deployment.md) · [Rollback](../runbooks/rollback.md) · [Restore](../runbooks/backup-and-restore.md)

## Reproduction and measured outcomes

The existing runtime, repository, migration history and earlier reports were checked before edits. The host ran Docker Compose v5.8.1. Work used synthetic local users. The main project retained its volumes. A separate project named forge-rehearsal4 used a clean source copy made from Git candidate files, fresh .env and named volumes, loopback port 18084 and SIMULATION_MAX=30. It shared the local Docker build cache. See the [rehearsal procedure](../runbooks/rollback.md) for a new isolated reproduction.

| Check or command | Observation |
|---|---|
| Baseline sh scripts/test.sh | [45 passed in 2.78s](../../evidence/phase-4/baseline.txt) before changes. The original distributed script also reported PASS. A surrounding zsh command tried to assign its reserved status variable after test execution and returned nonzero. Subsequent runs used a different name. |
| docker compose config --quiet | Validated the service configuration without displaying secrets. |
| sh scripts/setup.sh | Bootstrapped the rehearsal copy and upgraded the local demo. The original demo smoke job was observed successful after 80.64s. Clean setup finished its job after 32.25s. |
| sh scripts/deploy.sh | [Final main smoke](../../evidence/phase-4/deployments.txt) observed success after 82.67s. The [independent copy](../../evidence/phase-4/clean-deployments.txt) observed success after 32.25s. Times measure submission to observed completion including polling. |
| sh scripts/status.sh | [Six healthy services](../../evidence/phase-4/services.txt). Only proxy publishes host TCP 127.0.0.1:8000. |
| sh scripts/smoke-test.sh | [Standalone rehearsal](../../evidence/phase-4/standalone-smoke.txt) passed. Two fictional accounts, starting balance 100, HTTP 202, foreign GET 404, mock result and one settlement. End balance 90 and no reservation. |
| python3 scripts/infra-check.py | [Runtime checks](../../evidence/phase-4/isolation.txt) passed for non-root PID 1, network membership, host bindings, positive and negative TCP connectivity, private readiness, static assets and targeted secret checks. |
| python3 scripts/compare-images.py forge-rehearsal4 | [Four matching root filesystem layer lists](../../evidence/phase-4/image-comparison.txt), packaged file hashes, installed Python versions and runtime configuration excluding project-name label. Different image IDs between projects were observed. |
| sh scripts/test.sh | First post-change run 45 passed in 3.04s. [Final run 47 passed in 3.04s](../../evidence/phase-4/pytest.txt), with readiness/SQL failure and same-origin asset regressions. No failed or skipped pytest cases. |
| python3 -u scripts/integration.py | [Distributed rehearsal](../../evidence/phase-4/fault-tests.txt) passed through Nginx using real isolated PostgreSQL, Redis and Celery. A stopped broker left a 202 job pending and the dispatcher retried after restart. A killed worker left a recoverable lease. The test advanced timestamps on its own database, recovered the job and rejected the stale token. |
| python3 -u scripts/restart-test.py | [Rehearsal restart trace](../../evidence/phase-4/restarts.txt) preserved six accounts, total balance 570, no holds, three jobs, 12 ledger entries and three outbox rows. Redis stopped yielded readiness 200, liveness 200. PostgreSQL stopped yielded readiness 503, liveness 200. Both returned to 200 after restart. |
| python3 -u scripts/rollback-test.py | [Rejected release and rollback](../../evidence/phase-4/rollback.txt). The disposable image called an absolute localhost API URL. Smoke rejected its served JS before authentication. The deployment failed as expected. The rollback script verified image IDs, Compose compatibility and 0002, restored the good images, and observed success at 32.34s. No DB downgrade was performed. |
| python3 scripts/backup.py and python3 scripts/backup.py --test-restore "$archive" | [Two isolated restore checks](../../evidence/phase-4/backup.txt). Before upgrade 5 users, 2 jobs, 9 ledger rows. Final snapshot 10 users, 10 accounts, 4 jobs, 18 ledger rows, 4 outbox rows, zero credit violations. Only scratch databases were dropped. |
| Local headless Chrome | [Browser requests](../../evidence/phase-4/browser.txt) verified Nginx, relative assets, same-origin fictional registration, login, dashboard and logout. All eight Mermaid blocks rendered in a separate browser check. |

## Corrections and limitations

- PyPI timed out during the first image preparation. Retrying succeeded. The first setup invoked a Compose run flag unsupported here. Changed migration execution to a prebuilt image with --pull never. Setup then passed. The earlier failure remains in [rehearsal history](../../evidence/phase-4/forge-rehearsal4-history.jsonl).
- An initial image comparison flagged the per-project Compose label. Inspection confirmed the label difference. Only that field is excluded from runtime comparison. The local manifest retains exact IDs for rollback. Shared cache and platform mean this does not prove cross-platform, byte-identical builds.
- The original dispatcher could take its shutdown grace period to stop. The second release handles termination at loop boundaries. It also requires stale browser assets to revalidate. A transient connection refusal immediately after API restart was retried until ready.
- Smoke detection used an intentionally broken disposable frontend only. No bad configuration was deployed to the main project. Application rollback was exercised on the rehearsal project. No destructive migration rollback, off-host recovery or production traffic switch was attempted.
- The release scripts protect supported local operations. A Docker administrator can bypass them. Validation and secret reviews are targeted checks, not guarantees. Backups are private, unencrypted files on the host. No load test, production security certification or monitoring deployment was performed.
- Deployment smoke runs leave fictional accounts and job history in the demo. No real media or external targets were used. Independent verification and Phase 5 approval are pending.

## Visual evidence

[Studio](../../evidence/phase-4/studio.png) · [Dashboard](../../evidence/phase-4/dashboard.png) · [Browser trace](../../evidence/phase-4/browser.png) · [Services](../../evidence/phase-4/services.png) · [Isolation](../../evidence/phase-4/isolation.png) · [Smoke](../../evidence/phase-4/deployments.png) · [Persistence](../../evidence/phase-4/restarts.png) · [Backup](../../evidence/phase-4/backup.png) · [Failure and rollback](../../evidence/phase-4/rollback.png)

Studio and dashboard are direct Chrome captures. The text screenshots show saved command outputs rendered in Chrome. Deployment and pytest excerpts omit build chatter and repeated logs. Version records are copied from the local [main release history](../../evidence/phase-4/forge-history.jsonl). Temporary browser tooling is outside the project.
