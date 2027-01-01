# Phase 5 evidence index

All observations are local and synthetic on 2026-12-30 UTC. [Capture times](captures.txt) give the original screenshot times to milliseconds. The [report](../../docs/reports/phase-5-report.md) gives commands, release details, limitations and retest notes. Browser screenshots use real local Chrome and the separate forge-rehearsal5 project. The probe itself uses containerized Chromium.

| Image | UTC | What to inspect |
|---|---|---|
| [Target health](targets.png) | 17:10:04 | Prometheus Target health page with four responding targets. |
| [Initial dashboard](initial.png) | 17:10:10 | Authenticated Grafana before the drills. No data where terminal jobs are absent. |
| [First outage](first-firing.png) | 17:11:23 | First drill reached two firing alerts before the restart script failed. |
| [Worker and queue firing](firing.png) | 17:13:32 | Repeated controlled worker stop with four messages. Two alerts firing. |
| [Generation failure](failure.png) | 17:14:06 | Four controlled permanent failures triggered HighGenerationFailureRate. |
| [Browser incident](incident.png) | 17:16:01 | GenerationJourneyFailed while backend health still returned 200. |
| [Restored](resolved.png) | 17:16:46 | Seven inactive rules after the correct release was restored. |
| [Operational overview](overview.png) | 17:16:50 | Grafana over ten minutes including both queue drills and the incorrect URL test. |
| [Request and latency](api.png) | 17:16:51 | Browser capture of the dashboard row with request rate, 5xx percentage and latency distribution. |
| [Job outcomes](jobs.png) | 17:16:51 | HTTP acceptance versus actual completion and failure rates. |
| [Queue and worker](workers.png) | 17:16:51 | Both rises to four messages, queue drain and heartbeat recovery. |
| [Correlated events](trace.png) | 17:16:52 | Browser rendering of the saved [actual JSON events](trace.txt), sorted by event timestamp. |
| [Timing records](timings.png) | 17:18:00 | Browser rendering of [Prometheus firing samples, webhook times and journey logs](timings.txt). Adjacent JSON records were split at object boundaries. |

## Commands and observations

- [Baseline](pytest-base.txt) and [final pytest](pytest-final.txt) are selected test result lines from sh scripts/test.sh. [Distributed regression](distributed.txt) records the final integration.py output with intentional faults.
- [Deployment](deployment.txt) shows setup and deployment release lines and smoke outcomes. [Isolation](isolation.txt) verifies runtime users, host bindings, TCP boundaries and a targeted exposure check. [Operations](operations.txt) contains excerpts from restart-test, rollback-test, compare-images and backup restore.
- [Initial monitoring check](queries.txt), [post-drill check](retest-queries.txt) and [main deployment check](main-queries.txt) record live panel evaluations, target health, provisioning, redaction and rule validation.
- [Interrupted rehearsal](first-drill.txt) records observations before the Compose start error. [Successful rehearsal](scenarios.txt) records one-second polling observations and the trace. Polls are sequential and can report a state later than its first recorded Prometheus sample.
- [Final release repeat](repeat.txt) and [local receiver](notifications.txt) document the separate retest after log serialization changed. No screenshot is presented as a capture of that later repeat.
