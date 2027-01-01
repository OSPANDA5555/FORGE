# Phase 2 verification report

**33 tests passed, 0 failed, 0 skipped in 1.96 seconds of pytest execution.** This includes all eight unchanged Phase 1 tests and 25 Phase 2 cases. Build and database startup time are separate. Codex performed these checks. Independent student review remains open.

## Scope and design

The local application supports registration, login, profile, own balance, credit history and job reads. Argon2id protects passwords. Short-lived signed tokens supply identity. PostgreSQL 16.15 provides relational constraints, row policies and transactional row locks. A transaction creates the account and initial 100 credits. Internal jobs reserve 10 credits and can settle or release. The studio shows the current account and histories. Generation is disabled.

No public job mutation, worker, queue, external API, administrative reconciliation, CI workflow, load testing or automated security scan was added. Phase 3 would need durable dispatch and recovery before exposing submission. Tests use synthetic accounts and prompts exclusively.

## Reproduction

From the repository root, with Docker Desktop running and the setup described in the [runbook](../runbooks/database-setup.md), use

```sh
docker compose config --quiet
docker compose up --build -d app
docker compose ps
docker compose run --rm migrate alembic current
docker compose exec -T db postgres -V
docker compose exec -T app id
docker compose exec -T app python -m pip check
sh scripts/test.sh
```

The test script runs the following pytest command in the tests target with Python 3.12.16 and pytest 9.2.0.

```sh
python -m pytest -v -rP -p no:cacheprovider --tb=short
```

Use the script to provision the isolated forge_test database and credentials. Running pytest alone on the host is insufficient. The test database uses a private Compose network and an independent volume. The runner does not publish an HTTP port. HTTPX exercises FastAPI in-process, while SQLAlchemy uses real PostgreSQL over the Compose network as forge_app. The database is removed on exit.

## Observed results

| Stage | Actual observation |
|---|---|
| Before edits | Reviewed Phase 1 documentation and code. `../../work/venv/bin/python -m pytest -q` returned 8 passed in 0.23s in the original workspace. Docker needed startup. Live HTTP, online/offline/recovery, desktop/mobile and two diagram checks then passed. |
| First bootstrap | PostgreSQL 16.15 started initialization but exited 126 at the mounted shell script on both demo and test starts. No pytest run occurred on that attempt. The SQL replacement and demo recovery are documented in [OPS-01](../security/findings-register.md). An unused download of PostgreSQL 17 was cancelled. |
| First full isolated run | 30 passed in 1.61s after the bootstrap correction. Added parallel duplicate, settlement rollback and foreign-insert tests. |
| Final isolated run | Fresh schema upgrade, downgrade to base, upgrade twice and current succeeded, showing 0001 (head). All 33 tests passed. The logged 500 for /studio is an intentional exception test. |
| Role and row isolation | Runtime was neither superuser nor BYPASSRLS. Direct cross-owner reads saw zero rows in four tables. A foreign update matched zero rows and a foreign insert failed with SQLSTATE 42501. The same connection lost its identity after commit and rollback. Seven forbidden SQL operations were rejected. |
| Authentication and access | Self-assigned admin returned 422. A regular user on a test-only admin route received 403. The owner saw a pending job. A second user received the same 404 as for a missing job. Supplying another user ID could not change the caller's balance. Invalid, wrongly signed, expired and missing-expiry tokens failed. |
| Credits | Two success calls left 90 total and 0 reserved. Six parallel retries created one job. Six parallel success calls charged once. Twelve competing 10-credit requests committed ten reservations and rejected two. Available ended at 0. Failure and cancellation released holds. Interrupted create and settlement transactions rolled back. |
| Demo containers | Only app publishes 127.0.0.1:8000. PostgreSQL was healthy, in UTC, without a published host port. Alembic reported 0001 (head). App UID/GID 10001 lacked owner and superuser passwords. Pip found no broken requirements and warned about an unwritable cache. |
| One-off browser checks | Chrome at 1280px registered a fictional user, showed initial balances and disabled generation, and had empty local/session storage. Logout and invalid login (401) worked. At 375px sign-in succeeded with no horizontal overflow. Reload returned to sign-in. |
| Restart and logs | After `docker compose restart db` and `docker compose up -d --wait db`, a new synthetic account created before restart signed in with 200 and retained 100/0/100. Its password and token were absent from captured app and database logs. No secrets are needed in evidence. |
| Documentation | All five architecture diagrams rendered with local Mermaid in Chrome. |

## Evidence and limits

- [Complete pytest session](../../evidence/pytest.txt) · [Filtered results](../../evidence/security-excerpt.txt) · [Chrome screenshot of the filtered output](../../evidence/security-checks.png) · [Live dashboard screenshot](../../evidence/studio.png)
- The filtered file selects unchanged session, platform, collection, PASSED, assertion-summary and final result lines. Assertion summaries are printed by the tests after checks. The browser checks used temporary Playwright tooling outside the repository. The screenshots show the dashboard and saved test output, not a production deployment.
- No requested test was skipped. Concurrency evidence covers the tested schedules only. The demo has two generated synthetic accounts from verification. Register a fresh one for independent testing. No administrator credentials were created.
- See [auth limitations](../architecture/authentication-flow.md), [database trust assumptions](../security/database-security.md) and [open registration disclosure](../security/findings-register.md). The API has no public submission endpoint. Empty job history is expected for a new user.
- Independent reviewer, date, observations and approval remain unrecorded. Phase 3 has not started.
- Repository review covered 55 Git candidate files. No generated environment value matched their bytes. Text checks found no JWT-shaped strings, credential URLs or private key headers. Local documentation links resolved. Git ignored .env. This targeted review is limited to the inspected files and patterns. No commit or push occurred.
