# Phase 11 evidence

[Scenario measurements](measurements.md) · [Comparison](comparison.md) · [Environment and image IDs](environment.txt) · [UTC screenshot times](captures.txt)

| Run | Locust | Client trace | Database | Prometheus | Holds | Resource samples |
|---|---|---|---|---|---|---|
| A | [CSV](A/locust.csv) | [CSV](A/requests.csv) | [CSV](A/ledger.csv) | [JSON](A/prometheus.json) | [JSON](A/holds.json) | Unavailable |
| B | [CSV](B/locust.csv) | [CSV](B/requests.csv) | [CSV](B/ledger.csv) | [JSON](B/prometheus.json) | [JSON](B/holds.json) | [CSV](B-resources.csv) |
| C | [CSV](C/locust.csv) | [CSV](C/requests.csv) | [CSV](C/ledger.csv) | [JSON](C/prometheus.json) | [JSON](C/holds.json) | [CSV](C-resources.csv) |
| D | [CSV](D/locust.csv) | [CSV](D/requests.csv) | [CSV](D/ledger.csv) | [JSON](D/prometheus.json) | [JSON](D/holds.json) | [CSV](D-resources.csv) |

[C results](C-locust.png) and [D results](D-locust.png) are offline renderings of headless Locust CSVs, measured overlap and audit output. Each folder includes run.json with start/end epochs and synthetic job IDs, audit.txt and summary.json. No active credentials are included.

## Live dashboard captures

Chrome captured the real Grafana instance. The 30-minute range can include preceding runs. Use the timestamped Prometheus data for exact sampled peaks, including the brief rise during submission. The panel captures cover the active period shortly after the burst.

| Scenario | Idle | Active | Recovery |
|---|---|---|---|
| B | Unavailable | [Summary](B-active-summary.png) · [Queue](B-active-queue.png) | [Summary](B-recovery-summary.png) · [Queue](B-recovery-queue.png) |
| C | [Summary](C-idle-summary.png) · [Queue](C-idle-queue.png) | [Summary](C-active-summary.png) · [Queue](C-active-queue.png) | [Summary](C-recovery-summary.png) · [Queue](C-recovery-queue.png) |
| D | [Summary](D-idle-summary.png) · [Queue](D-idle-queue.png) | [Summary](D-active-summary.png) · [Queue](D-active-queue.png) | [Summary](D-recovery-summary.png) · [Queue](D-recovery-queue.png) |

[Throughput](charts/throughput.svg) · [Latency](charts/latency.svg) · [Queue](charts/queue.svg) · [Completions](charts/completion.svg) · [Comparison](charts/comparison.svg) · [HTTP outcomes](charts/outcomes.svg)

[Before](preflight.txt) · [After](regression.txt) · [Four-slot lab health and SQL](health.txt) · [Live monitoring](monitoring.txt) · [Main deployment after lab shutdown](demo-after.txt). The standalone zero in the final file counts running benchmark containers.

[Repository checks](repository.json) and [Gitleaks](secrets.json) record the first post-report checks. There were no Git commits to scan. The candidate tree scan covered 482 files at that point.
