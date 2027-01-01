# Four slots compared with two

| Metric | Baseline | Four slots | D − C | Relative | Interpretation |
|---|---:|---:|---:|---:|---|
| Responses/s | 5.023 | 5.134 | +0.112 | +2.22% | Includes polling and renewals |
| HTTP error (%) | 0.380 | 0.711 | +0.331 | +87.18% | Delta in percentage points |
| First POST p95 (ms) | 1181.237 | 586.892 | -594.345 | -50.32% | Includes fast rejections |
| First POST p99 (ms) | 1184.238 | 588.117 | -596.121 | -50.34% | Tail of 50 first attempts |
| 202 p95 (ms) | 2502.617 | 586.892 | -1915.725 | -76.55% | Accepted attempts only |
| All 202 | 50 | 50 | +0.000 | +0.00% | After same-key retries |
| Successes | 50 | 50 | +0.000 | +0.00% | Confirmed in PostgreSQL |
| Peak ready | 48.000 | 46.000 | -2.000 | -4.17% | Sampled ready messages |
| Mean queue wait (s) | 695.493 | 330.095 | -365.398 | -52.54% | Includes publication |
| Batch makespan (s) | 1514.622 | 789.684 | -724.938 | -47.86% | First creation to last finish |
| Jobs/min | 1.981 | 3.799 | +1.818 | +91.80% | Completed work rate |
| Peak inconsistencies | 0.000 | 0.000 | +0.000 | Undefined | Also checked final ledgers |
