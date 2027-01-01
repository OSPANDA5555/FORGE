# Controlled assessment results

2026-12-31T14:51:39.176+00:00 through 2026-12-31T14:52:10.854+00:00 by request start, isolated forge-audit9.

| Scenario | Policy | Calls | 2xx | 429 | Other 4xx | 5xx | Records | Body bytes | Mean ms | Expected | Observed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| public | Public assets | 6 | 6 | 0 | 0 | 0 | 0 | 15088 | 1.68 | 200 | 200 × 6 |
| anonymous | JWT required | 6 | 0 | 0 | 6 | 0 | 0 | 390 | 1.92 | 401 | 401 × 6 |
| accounts | Valid synthetic credentials | 4 | 4 | 0 | 0 | 0 | 0 | 602 | 154.41 | 200 | 200 × 4 |
| inspection | Active markup rule | 1 | 0 | 0 | 1 | 0 | 0 | 53 | 1.92 | 403 | 403 × 1 |
| submit | Valid jobs | 6 | 6 | 0 | 0 | 0 | 0 | 780 | 7.01 | 202 | 202 × 6 |
| balances | Owner totals | 5 | 5 | 0 | 0 | 0 | 5 | 214 | 6.13 | 200 | 200 × 5 |
| active quota | Five active | 1 | 0 | 1 | 0 | 0 | 0 | 54 | 5.46 | 429 | 429 × 1 |
| replay | Idempotent submission | 6 | 6 | 0 | 0 | 0 | 0 | 780 | 4.60 | 202 | 202 × 6 |
| user window | 12 attempts per 30 s | 1 | 0 | 1 | 0 | 0 | 0 | 54 | 2.24 | 429 | 429 × 1 |
| poll | Three-second polling | 10 | 10 | 0 | 0 | 0 | 30 | 8850 | 18.90 | 200 | 200 × 10 |
| own lists | Owner filter | 4 | 4 | 0 | 0 | 0 | 20 | 4116 | 3.37 | 200 | 200 × 4 |
| pagination | Limits 1 and 100 | 12 | 12 | 0 | 0 | 0 | 27 | 5770 | 3.14 | 200 | 200 × 12 |
| invalid page | Bounds check | 12 | 0 | 0 | 12 | 0 | 0 | 624 | 2.27 | 422 | 422 × 12 |
| owner selector | Extra field forbidden | 4 | 0 | 0 | 4 | 0 | 0 | 208 | 3.33 | 422 | 422 × 4 |
| own result | Owned job | 2 | 2 | 0 | 0 | 0 | 2 | 696 | 3.77 | 200 | 200 × 2 |
| foreign result | Concealed detail | 2 | 0 | 0 | 2 | 0 | 0 | 92 | 3.59 | 404 | 404 × 2 |
| internal | Private route | 4 | 0 | 0 | 4 | 0 | 0 | 184 | 0.90 | 404 | 404 × 4 |
| normal reads | 60/s, 250 ms pauses | 5 | 5 | 0 | 0 | 0 | 5 | 1750 | 7.49 | 200 | 200 × 5 |
| paced reads | 60/s, 20 ms pauses | 8 | 8 | 0 | 0 | 0 | 8 | 2800 | 6.98 | 200 | 200 × 8 |
| bounded burst | 60/s plus burst 100 | 155 | 125 | 30 | 0 | 0 | 125 | 45370 | 2.62 | 200 and 429 | 200 × 125, 429 × 30 |
| read recovery | After Retry-After | 3 | 3 | 0 | 0 | 0 | 3 | 1050 | 7.07 | 200 | 200 × 3 |
| window recovery | After 31 seconds | 1 | 1 | 0 | 0 | 0 | 0 | 132 | 34.21 | 202 | 202 × 1 |
| Total | All | 258 | 197 | 32 | 29 | 0 | 225 | 89657 | 6.21 | No 5xx | 200 × 184, 202 × 13, 401 × 6, 403 × 1, 404 × 6, 422 × 16, 429 × 32 |

Records count returned list rows, detail and balance objects including repeats. Submission acknowledgments, assets and error objects count as zero. Mean latency includes rejections.
