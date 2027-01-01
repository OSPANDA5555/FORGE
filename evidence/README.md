# Evidence by assignment task

Original phase paths preserve dates and provenance. PASS describes the documented observation, including negative tests. Captures of reports are distinguished from live screens in their phase indexes.

## [Application](application/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 1 | [studio.png](studio.png) | Studio browser page | PASS |
| 1 | [phase-3/processing.png](phase-3/processing.png) | Processing state | PASS |
| 1 | [phase-3/completed.png](phase-3/completed.png) | Completed job | PASS |
| 1 | [phase-3/lifecycle.txt](phase-3/lifecycle.txt) | Submission through one settlement | PASS |
| 1 | [phase-5/trace.txt](phase-5/trace.txt) | Failed job and reservation release | PASS |
| 1 | [phase-3/distributed.txt](phase-3/distributed.txt) | Retries, failures and duplicate delivery | PASS |

## [Infrastructure](infrastructure/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 2 | [phase-10/deployment/health.png](phase-10/deployment/health.png) | Compose release health | PASS |
| 2 | [phase-10/deployment/rollout.txt](phase-10/deployment/rollout.txt) | Deployment and authenticated smoke | PASS |
| 2 | [phase-10/rollback/automatic.txt](phase-10/rollback/automatic.txt) | Rejected release and automatic recovery | PASS |
| 2 | [phase-10/rollback/manual.txt](phase-10/rollback/manual.txt) | Manual recovery with missing tag | PASS |
| 2 | [phase-4/backup.txt](phase-4/backup.txt) | Local backup restore check | PASS |

## [Monitoring](monitoring/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 3 | [monitoring/rules.txt](monitoring/rules.txt) | Current rule syntax and security test results | PASS |
| 3 | [phase-8/metrics.txt](phase-8/metrics.txt) | Live security event counters | PASS |
| 3 | [phase-5/firing.png](phase-5/firing.png) | Prometheus firing | PASS |
| 3 | [phase-5/resolved.png](phase-5/resolved.png) | Recovery | PASS |
| 3 | [phase-5/notifications.txt](phase-5/notifications.txt) | Local webhook receipts | PASS |
| 3 | [phase-5/repeat.txt](phase-5/repeat.txt) | Repeated URL drill | PASS |
| 3 | [phase-11/C-active-summary.png](phase-11/C-active-summary.png) | Grafana during 50-user load | PASS |
| 3 | [phase-11/monitoring.txt](phase-11/monitoring.txt) | 39 queries and nine rules | PASS |
| 3 | [monitoring/interrupted.txt](monitoring/interrupted.txt) | Fired, then recovery observation interrupted | PARTIAL |
| 3 | [monitoring/journey.txt](monitoring/journey.txt) | Final local verification | PASS |
| 3 | [monitoring/live.txt](monitoring/live.txt) | Final local verification | PASS |

## [Security](security/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 6 | [phase-6/before.png](phase-6/before.png) | Studio exposure before remediation | PASS |
| 6 | [phase-6/after.png](phase-6/after.png) | Studio browser retest | PASS |
| 6 | [phase-7/before.txt](phase-7/before.txt) | Original runtime grants | PASS |
| 6 | [phase-7/after.txt](phase-7/after.txt) | Restricted role retest | PASS |
| 6 | [phase-7/tests.txt](phase-7/tests.txt) | Database isolation tests | PASS |
| 6 | [phase-7/policies.png](phase-7/policies.png) | RLS policy inventory | PASS |
| 6 | [phase-8/decisions.txt](phase-8/decisions.txt) | IP and account admission decisions | PASS |
| 6 | [phase-9/results.md](phase-9/results.md) | Access and extraction matrix | PASS |
| 6 | [phase-9/isolation.png](phase-9/isolation.png) | Owner isolation | PASS |

## [Load-Testing](load-testing/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 4 | [phase-11/C-locust.png](phase-11/C-locust.png) | 50-user baseline CSV rendering | PASS |
| 4 | [phase-11/D-locust.png](phase-11/D-locust.png) | Four-slot CSV rendering | PASS |
| 4 | [phase-11/comparison.md](phase-11/comparison.md) | Measured before and after | PASS |
| 4 | [phase-11/C/ledger.csv](phase-11/C/ledger.csv) | Per-account baseline check | PASS |
| 4 | [phase-11/D/ledger.csv](phase-11/D/ledger.csv) | Per-account comparison | PASS |
| 4 | [phase-11/README.md](phase-11/README.md) | Raw observations and charts | PASS |

## [Cicd](cicd/README.md)

| Task | File | Description | Status |
|---|---|---|---|
| 7 | [phase-10/remediation/pipeline.txt](phase-10/remediation/pipeline.txt) | Local gate including dependency checks | PASS |
| 7 | [phase-10/remediation/checks.json](phase-10/remediation/checks.json) | Machine-readable gate data | PASS |
| 7 | [phase-10/remediation/comparison.txt](phase-10/remediation/comparison.txt) | Container rescan comparison | PASS |
| 7 | [phase-10/remediation/comparison.png](phase-10/remediation/comparison.png) | Scanner comparison rendering | PASS |
| 7 | [phase-11/regression.txt](phase-11/regression.txt) | Previous regression suite | PASS |
| 7 | [cicd/regression.txt](cicd/regression.txt) | Final local check | PASS |
| 7 | [cicd/repository.json](cicd/repository.json) | Final local check | PASS |
| 7 | [cicd/static.json](cicd/static.json) | Final local check | PASS |
| 7 | [cicd/secrets.json](cicd/secrets.json) | Final local check | PASS |
| 7 | [Hosted run](cicd/hosted.md) · [Screenshot](cicd/github-actions.png) · [Job records](cicd/github-actions.json) | GitHub Actions execution | PASS |

## Fictional incident

| Task | File | Description | Status |
|---|---|---|---|
| 5 | [incident-postmortem.pdf](../docs/incident-postmortem.pdf) | Fictional analysis and proposed corrective actions | PASS |

[Supporting file inventory](inventory.md)
