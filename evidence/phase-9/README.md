# FORGE · Phase 9 evidence

31 December 2026 UTC, disposable forge-audit9 project. HTTP interval 14:51:39.175–14:52:10.871. [Exact screenshot times](captures.txt) distinguish the measurement time from the later rendering of source data.

| Evidence | Context | Observed result |
|---|---|---|
| [Outcome chart](outcomes.png) · [HTML](outcomes.html) | Same owner and one-row page, protections on | Normal 5/5, paced 8/8, burst 125/155, recovery 3/3 successful |
| [Control matrix](matrix.png) · [HTML](matrix.html) | Link each asset to its threat, control and limitation | Six scoped decisions based on measured rows |
| [Exposure diagram](exposure.png) · [HTML](exposure.html) | Code review plus measured routes | Four access categories |
| [Grafana](grafana.png) | Direct Chrome capture at 14:52:17 on port 13009 | Edge count 30, WAF 1, two overlapping one-count limit series and access counters |
| [Decisions](decisions.png) · [Original output](outcomes.txt) | Two synthetic accounts | Both owner reads worked and both foreign results were hidden |
| [PostgreSQL regression](isolation.png) · [Text](isolation.txt) | Separate disposable test database, 14:48:43 log completion | No foreign rows and no pooled identity leakage |
| [Counter reconciliation](after.png) · [Before](before.txt) · [After](after.txt) | 14:51:38.898 and 14:52:19.600 | Expected and observed security deltas matched |
| [Security log extract](logs.txt) | 14:51:38–14:52:20 | First event per class and totals, no raw payloads |
| [Measurement CSV](measurements.csv) · [Full results](results.md) | UTC request starts, normalized path, timing, response size and records | 258 responses, zero server failures |
| [Scope tests](scope-tests.txt) · [Earlier suites](regression.txt) | Offline harness tests and separate local projects | Seven new and 74 existing tests passed, previous drills recovered |

The chart, classification and matrix are rendered interpretations. The text screenshots show saved output with wrapping. Grafana was captured directly. Raw credentials, service logs and private result bodies are excluded. An expected discrepancy in the offline negative test is simulated entirely in memory.
