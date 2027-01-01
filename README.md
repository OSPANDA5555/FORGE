# FORGE · Secure asynchronous generation

**[Open the interactive Studio preview →](https://ospanda5555.github.io/FORGE/)**

Try a six-second job and watch the credit balance change. The preview runs entirely in your browser without sign-in. For the full API and worker pipeline, [run FORGE locally](#run-locally).

FORGE is a local EDXSO DevSecOps assessment. It demonstrates how to accept work without blocking HTTP, isolate users, account for credits, observe failures and recover a release. A successful job produces a mock reference after a 30–90 second simulation. No media or money changes hands.

**[Submission guide](SUBMISSION.md)** · [Requirements matrix](docs/submission/requirements-matrix.md) · [Evidence](evidence/README.md) · [Fictional postmortem](docs/incident-postmortem.pdf)

## Run locally

Use Docker Desktop or a local Engine with Compose v2+, Python 3.12, a POSIX shell and OpenSSL. Initial builds need package and image downloads. Leave IPv4 loopback ports 8000 and 3000 available. From this directory run the following commands.

```sh
sh scripts/setup.sh
sh scripts/status.sh
curl -fsS http://127.0.0.1:8000/health
```

Setup generates private random values in .env, builds versioned images, provisions the database, applies Alembic migrations and runs an authenticated smoke job. Do not copy empty placeholder values into .env. See [environment settings](docs/runbooks/setup.md). Use synthetic accounts only.

Open [Studio](http://127.0.0.1:8000/studio). Register a fictional example.com address with a unique 12–128 character password and sign in. A new account has 100 credits. Submit a fictional scene and follow the job through completion. Verify 90 available and zero reserved. Keep the page open because Studio stores the session in memory.

## Architecture

[![System architecture](docs/diagrams/system.png)](docs/diagrams/system.mmd)

The HTML, CSS and JavaScript client uses same-origin requests through Nginx. Python FastAPI authenticates requests. SQLAlchemy and PostgreSQL persist the job, reservation and publication intent in one transaction. A dispatcher sends the job identifier through Redis to Celery. A processing lease fences stale deliveries. Success settles ten credits once. Final failure or cancellation releases the hold. See [job states](docs/diagrams/lifecycle.png), [outbox](docs/architecture/transactional-outbox.md) and [reconciliation](docs/runbooks/job-reconciliation.md).

## HTTP contract

| Route | Contract |
|---|---|
| GET / and /health | Public application information and liveness |
| POST /api/auth/register and /api/auth/login | JSON email and password. Registration is neutral. Login returns a short-lived bearer token. |
| GET /api/auth/me | Authenticated profile |
| GET /api/credits/balance and /api/credits/history | Owner totals and paginated entries |
| GET /api/generation-cost | Current server price |
| POST /api/generate | JSON prompt and Idempotency-Key header. Returns 202 with job ID and status URL. Reuse the key only for an identical retry. |
| GET /api/jobs and /api/jobs/{id} | Caller-scoped history and status. Missing and foreign objects return 404. |

Use Authorization with the Bearer scheme on private routes. See [API details](docs/security/attack-surface.md). Interactive API docs and internal readiness are not public.

## Security and monitoring

[Trust boundaries](docs/diagrams/security.png) · [Agent and extraction risk](docs/security/ai-agent-risk-assessment.md) · [Findings and fixes](docs/security/findings-register.md)

Argon2 password hashing, signed expiring tokens, owner checks, PostgreSQL RLS and separated database roles protect user records. Nginx applies IP budgets, size limits and CSP. FastAPI checks selected request patterns and enforces account limits with a separate Redis instance. Read the [security runbook](docs/runbooks/security-incident-response.md).

Open [Grafana](http://127.0.0.1:3000/d/forge-ops/forge-operational-overview) as operator using GF_SECURITY_ADMIN_PASSWORD from the private .env. Prometheus scrapes every five seconds. Alertmanager delivers to a local receiver. A Playwright journey signs in, submits with a fixed key and tracks the job. Its initial job spends ten test credits. See [alert validation](docs/reports/alert-validation.md).

## Performance and verification

[Locust results](docs/reports/load-test-report.md) show 50 overlapping first requests and 50 successful jobs per batch. Four test slots reduced makespan from 1,515 to 790 seconds. Both batches had 29 recoverable 429s. The normal worker retains two slots.

```sh
sh scripts/security-check.sh regression
python3 scripts/infra-check.py
python3 scripts/monitoring-check.py
```

The regression command creates temporary test stacks. The [workflow](.github/workflows/devsecops.yml) checks repository policy, secrets, dependencies, static analysis, tests and images before the final gate. Follow [tool installation and local execution](docs/security/devsecops-pipeline.md#local-reproduction). [Hosted run #1](evidence/cicd/hosted.md) passed all seven jobs. Promotion is manual.

## Deploy and recover

Use [deployment](docs/runbooks/deployment.md) for backup and `sh scripts/deploy.sh`. A failed changed release triggers one recovery attempt after switching. Before deliberate rollback, check `python3 scripts/release.py rollback-check`, review security and schema compatibility, then follow [rollback](docs/runbooks/rollback.md) for `sh scripts/rollback.sh`. Stop with `docker compose down` to preserve volumes.

## Known limitations

Single-host HTTP, trusted local administrators, mock results, manual reconciliation and no external pager. RLS relies on trusted identity setup. Authorized users can copy visible data. One performance comparison cannot predict rendering capacity. Scanner results are point-in-time observations. Seven Bandit warnings remain. Read [AI assistance and independent review](docs/ai-usage.md).
