# Phase 5 verification report

**The incorrect frontend generation URL was detected within five minutes.** On 2026-12-30 the browser probe detected a failed submission while application health stayed HTTP 200. The alert was observed firing **68.33 seconds** after starting the bad proxy switch. The known-good asset was restored, verified byte for byte, and its job could be tracked again.

[Visual evidence and transcripts](../../evidence/phase-5/README.md) · [Architecture and failure audit](../architecture/observability.md) · [Dashboard](../../monitoring/dashboards/overview.json) · [Runbook](../runbooks/monitoring.md)

## Scope and measurements

The verified main release is `src-aa1d3c4e4cff9663`, schema 0003. Its compatible previous release is `src-476d9e120594371a`. The original Phase 4 topology and 0002 are incompatible with automatic rollback. The separate rehearsal used its own project, PostgreSQL forge_test, Redis, credentials, volumes, three-second worker and loopback ports 18085, 13005 and 19095. The screenshot rehearsal used `src-975050845ea92fe0` with the same alert rules as the main deployment. The final release bootstraps the probe account once per process and serializes concurrent JSON writes. It also uses a configuration digest to recreate monitoring services when mounted configuration changes.

The table uses the original [Prometheus samples and receiver events](../../evidence/phase-5/timings.txt) and [operator observations](../../evidence/phase-5/scenarios.txt). Times are UTC. Receiver delivery follows evaluation and grouping. The inactive column is when polling found the alert gone. It is not a reconstructed exact transition instant.

| Alert | First firing sample | Webhook firing | Observed inactive | Webhook resolved |
|---|---|---|---|---|
| WorkerUnavailable | 17:13:26.419 | 17:13:28.815 | 17:13:54.199 | 17:13:58.822 |
| QueueBacklogGrowing | 17:13:21.419 | 17:13:28.815 | 17:13:54.201 | 17:13:58.822 |
| HighGenerationFailureRate | 17:14:01.419 | 17:14:03.809 | 17:14:49.221 | 17:14:53.815 |
| GenerationJourneyFailed | 17:15:56.419 | 17:15:58.801 | 17:16:44.000 | 17:16:48.805 |

- **Normal job** increased the observed HTTP 202 counter from 42 to 43 and completed jobs from 3 to 4. The counter includes recurring checks. Use SQL totals for distinct jobs.
- **Stopped worker and backlog** increased depth to four. The worker pulse reached 28.87 seconds at observation. Restart drained the list to zero.
- **Controlled failures** used four private Redis markers on the disposable broker. Failed jobs rose from four to eight and eight cumulative releases were recorded. The previous interrupted run accounts for the first four. The [failed trace](../../evidence/phase-5/trace.txt) links API submission to the final release using one server-issued request ID.
- **Incorrect URL** affected only generation. The switch started at 17:14:50.517. Bad JS was confirmed at 17:14:56.341. The first observed failed sample arrived after 26.97 seconds. Prometheus recorded firing after 65.90 seconds. The independently timed poll observed firing at 17:15:58.841 after 68.33 seconds. Healthy HTTP responses at both observations explain why liveness alone was inadequate. Rollback completed at 17:16:20.794. The next successful browser check finished at 17:16:36.470.

## Executed verification

The prior repository, reports and running services were reviewed first. All application testing was local. Tests relied on real PostgreSQL, Redis, Celery, Docker networks and a real browser. Exact temporary project settings are in the [rehearsal runbook](../runbooks/monitoring.md#reproduce-controlled-incidents). Each test project used separate storage.

| Command | Observed result |
|---|---|
| sh scripts/test.sh | Baseline 47 passed in 3.16 s. First schema 0003 run 47 passed in 3.02 s. Expanded runs 53 in 5.58 s, 54 in 9.48 s and [55 passed in 5.37 s](../../evidence/phase-5/pytest-final.txt). No failed or skipped pytest cases. Upgrade, downgrade and repeated upgrade were included. |
| python3 -u scripts/integration.py | Baseline, intermediate and [final distributed regressions](../../evidence/phase-5/distributed.txt) passed. Four settlements, three releases and one deliberate review fixture. |
| sh scripts/status.sh, python3 scripts/infra-check.py, sh scripts/smoke-test.sh | Phase 4 passed before edits. Baseline smoke observed success in 82.63 s. Final [runtime inspection](../../evidence/phase-5/isolation.txt) verified eleven healthy non-root services and loopback-only publishing for proxy and Grafana. |
| python3 scripts/setup.py, docker compose config --quiet, sh scripts/setup.sh, sh scripts/deploy.sh | [Setup and deployment](../../evidence/phase-5/deployment.txt) on persistent main data reached 0003 and observed success in 34.34 and 85.05 seconds respectively. These are polling observations, not performance targets. |
| python3 scripts/monitoring-check.py | Grafana denied anonymous reads. The provisioned dashboard matched source. All 31 expressions on 19 panels evaluated over ten minutes on both [rehearsal](../../evidence/phase-5/retest-queries.txt) and [main](../../evidence/phase-5/main-queries.txt). No known credentials or tested private fields in measured output. |
| docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml and docker compose exec -T prometheus promtool check rules /etc/prometheus/alerts.yml | Valid scrape config, seven valid rules. The instant up query showed all four targets reporting 1. |
| docker compose exec -T alertmanager amtool check-config /etc/alertmanager/alertmanager.yml | Valid configuration with one receiver. Firing and resolved notifications reached the private webhook. |
| python3 -u scripts/alert-test.py | Scenarios A–E ran on the disposable project. Only this project intentionally stopped a worker or changed frontend delivery for the monitoring drills. |
| python3 -u scripts/restart-test.py and python3 -u scripts/rollback-test.py | [Rehearsal](../../evidence/phase-5/operations.txt) preserved records across app, Redis and DB restarts. Bad release rejected by smoke. Verified rollback passed including a new job. |
| python3 scripts/compare-images.py forge-rehearsal5 | All six built images matched layer lists and selected packaged contents and configuration. IDs differed. Same host and build cache, with no cross-platform reproducibility claim. |
| archive=$(python3 scripts/backup.py) followed by python3 scripts/backup.py --test-restore "$archive" | Restored a scratch database with 17 accounts, 8 jobs and 33 ledger entries. No inconsistent accounts found. Removed only the scratch DB. |
| Local Chrome with Playwright Core | Captured direct browser screens and rendered saved log excerpts. All nine Mermaid blocks in architecture documents rendered with the local Mermaid library. |

## Failures, fixes and limitations

- The first worker restart failed because Compose expected a removed one-shot migration container. Restarted the actual stopped container, updated the script to retain its ID, and verified recovery on the next drill.
- The first verifier tried to reach the isolated journey target directly from the exporter. Network separation prevented it. The verifier now reads that target from its own container and queries Prometheus for scrape health.
- Replacing the temporary source copy invalidated a file bind mount inside a running database. Deployment stopped before smoke. The role bootstrap now reads reviewed SQL over standard input during upgrade. The rehearsal deployment and rollback then passed.
- Two simultaneous webhook writes shared a line in an early Docker log. A JSON decoder separated the original objects for the timing transcript. A process-local lock now serializes writes. A new 16-call threaded regression checks valid lines and annotation redaction.
- One browser tooling approval timed out before execution. The retry succeeded. No screenshots or measurements were inferred from the timeout.
- Alerts for outbox delay, invariant defects and missing telemetry were syntax-checked and evaluated. No live firing claim is made for those three. The SQL test verified a real inconsistent synthetic state and its cleanup. The tests did not measure an availability SLA, retention expiry, individual replica loss or operator response. Metrics exclude client-side time and proxy-only errors. No external paging, full load test, production hardening or Phase 6 work occurred.
- All work was AI-assisted. Independent student reproduction and sign-off remain open. Follow the [verification steps](../runbooks/monitoring.md) and review the [disclosure](../ai-usage.md).

## Main deployment spot check

At 17:24 UTC, all eleven main services reported healthy. Alertmanager showed no active alert. The latest journey result was one. A local read-only SQL aggregate for the dedicated account returned one distinct job, one RESERVE and one SETTLE after multiple probes and a redeployment.

```sh
docker compose ps
docker compose exec -T prometheus promtool query instant http://localhost:9090 'up'
docker compose exec -T alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 alert query
docker compose exec -T db psql -U postgres -d forge -At -c "SELECT count(distinct jobs.id), count(*) FILTER (WHERE kind='RESERVE'), count(*) FILTER (WHERE kind='SETTLE') FROM users JOIN jobs ON jobs.user_id=users.id JOIN ledger ON ledger.job_id=jobs.id WHERE users.email='forge-journey@example.com'"
```

The last command is an operator-only verification of a fictional account. It is outside the monitoring path. The exporter uses the aggregate role.

## Dependency and reproduction notes

The Compose file pins Prometheus 3.13.7 LTS and Alertmanager 0.35.1 from the [Prometheus release list](https://prometheus.io/download/), Grafana 13.4.1 from the [Grafana release page](https://grafana.com/grafana/download) and all three manifest digests. Check the [LTS lifecycle](https://prometheus.io/docs/introduction/release-cycle/) when updating. The Python exporter and API use [prometheus-client](https://pypi.org/project/prometheus-client/) 0.27.0. Node and Playwright Core are versioned. Chromium is resolved from Alpine packages at build time, so separate fresh builds can select different browser patches. The local cache was shared between the two comparisons.

Additional preparation commands included Docker pulls for prom/prometheus:v3.13.7, prom/alertmanager:v0.35.1, grafana/grafana:13.4.1 and node:24-alpine, `docker build --target journey -t forge-journey:check .` and `python3 scripts/backup.py` before migration. The setup script automates the build and image checks. Temporary host tools were used for Chrome screenshots, Mermaid rendering and a targeted comparison of Git candidate files against both generated sets of environment values.

## Final repeat on src-aa1d3c4e4cff9663

The [second complete run](../../evidence/phase-5/repeat.txt) started with no active alerts after the separate rollback exercise. Depth rose to four again. Worker and backlog alerts fired, all four controlled failures released their holds and cumulative failures rose from eight to twelve. A bad generation URL was introduced at 17:23:33.198 UTC. The first observed failed journey came after 17.96 seconds. The alert was observed firing at 17:24:26.459 after **53.26 seconds** with /health still 200. Rollback restored the verified proxy by 17:24:50.335. The browser tracked the job and the alert was inactive at 17:25:11.470. The local webhook received its resolution at 17:25:17.441. Both measured detections were under 300 seconds. The difference reflects check and evaluation timing. These two runs do not establish a guaranteed bound.

The [receiver log](../../evidence/phase-5/notifications.txt) includes earlier transient alerts during the separate deployment rollback and the subsequent repeat. Each of the 13 lines parsed independently, including two WorkerUnavailable resolution records at nearly the same instant. The local receiver only keeps the name and state. It cannot distinguish two Alertmanager fingerprints from a repeated delivery. Grouping and repeat suppression do not guarantee exactly-once notifications. No accounting action is triggered by a webhook.

A targeted review of 186 candidate files found no matches for either project's generated credentials, JWT patterns or private key headers. All relative documentation links resolved and all 13 screenshot filenames had capture timestamps. The original Git working tree had no committed baseline. No commit, push or public deployment was performed.
