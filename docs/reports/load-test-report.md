# FORGE · Local load-test report

**Objective.** Measure a synchronized batch of 50 authenticated fictional users from admission through credit settlement. Determine whether extra Celery slots improve completed work under the same CPU, memory and security settings.

[Environment and image IDs](../performance/test-environment.md) · [Exact commands](../../load_tests/README.md) · [Methodology](../performance/test-methodology.md) · [Raw measurements](../../evidence/phase-11/measurements.md) · [Absolute and relative differences](../../evidence/phase-11/comparison.md)

## Results

Locust 2.49.0 and the isolated Compose services shared an eight-core arm64 Mac with 16 GiB installed. Smoke and ten-user runs passed before either primary batch. Fifty clients per batch obtained distinct sessions outside the clock. Their first POSTs overlapped within 11.14 ms in C and 9.74 ms in D. The same 30–90 second simulation draws, user quotas, IP throttles, five-second polling pause and single retry policy applied to both.

| Observation | Two slots | Four slots |
|---|---:|---:|
| Initial 202 / 429 | 21 / 29 | 21 / 29 |
| Successful logical jobs | 50 | 50 |
| Mean queue wait | 695.49 s | 330.10 s |
| Mean processing | 59.44 s | 59.43 s |
| Batch makespan | 1,514.62 s | 789.68 s |
| Completion rate | 1.981/min | 3.799/min |
| Debits / outstanding holds | 500 / 0 | 500 / 0 |

The first limit was IP admission. The longer delay came from busy worker slots, with 48 ready messages at the two-slot peak. Four slots reduced job waiting by 52.54%. The [baseline](../performance/baseline-results.md), [bottleneck analysis](../performance/bottleneck-analysis.md) and [optimization assessment](../performance/optimization-results.md) explain the evidence and trade-offs.

![Ready messages](../../evidence/phase-11/charts/queue.svg)
![Completed jobs](../../evidence/phase-11/charts/completion.svg)

[Throughput](../../evidence/phase-11/charts/throughput.svg) · [Response latency](../../evidence/phase-11/charts/latency.svg) · [Comparison](../../evidence/phase-11/charts/comparison.svg) · [HTTP outcomes](../../evidence/phase-11/charts/outcomes.svg) · [Grafana and CSV evidence](../../evidence/phase-11/README.md)

## Integrity, security and limits

All initial 429s succeeded on one paced retry. Each API job matched its database owner and unique ledger effect. Every account moved from 100 to 90 with zero held. The 111 benchmark jobs cost 1,110 credits. The monitor added one job outside the cohort. There were no failed, retried-by-worker, cancelled or unfinished benchmark jobs. Release-on-failure and direct cross-user denials were exercised separately by regression tests. Matching owners is a narrower test than probing every possible pair of users.

Both regression gates passed 74 pytest tests, 22 unit tests and the distributed and edge checks. No authentication, authorization, rate policy or monitoring rule was relaxed. All nine rules and 39 dashboard queries passed after recovery. The browser, monitoring and existing demo share host resources. Earlier synthetic rows remain in the isolated database. This is one paired observation with a sleep simulation, coarse resource sampling and a shared IP. It cannot establish production capacity or a reliable API latency improvement.

## Independent verification

Recompute the statistics from the saved CSVs using the commands below in a scratch copy. Review the synthetic job IDs and owner indexes against each ledger. Confirm one reservation, one settlement, no releases and no final holds for every success. Inspect the last queue and hold samples, then compare the before/after charts. Use the [lab instructions](../../load_tests/README.md) to reproduce with new identities.

```sh
python3 load_tests/summarize.py A B C D
python3 load_tests/report.py
python3 load_tests/charts.py
```

## Client timing and failure breakdown

The measured request rate increased from 5.023 to 5.134 responses/s. First-submission p95 changed from 1,181.24 to 586.89 ms and p99 from 1,184.24 to 588.12 ms. Including fast rejections affects these values. Among accepted attempts p95 changed from 2,502.62 to 586.89 ms. The HTTP error fractions were 29/7,633 (0.380%) and 29/4,078 (0.711%). All were 429 responses. Less polling reduced the denominator. The ready queue peaked at 48 and 46 respectively. These single-run observations cannot isolate a cause for HTTP latency changes.
