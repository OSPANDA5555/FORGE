# Recorded scenario measurements

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Client duration (s) | 32.481 | 360.840 | 1519.662 | 794.241 |
| Requests | 9 | 451 | 7633 | 4078 |
| 2xx | 9 | 451 | 7604 | 4049 |
| Non-2xx | 0 | 0 | 29 | 29 |
| 4xx | 0 | 0 | 29 | 29 |
| 429 | 0 | 0 | 29 | 29 |
| 5xx | 0 | 0 | 0 | 0 |
| Transport errors | 0 | 0 | 0 | 0 |
| Responses/s | 0.277 | 1.250 | 5.023 | 5.134 |
| HTTP error (%) | 0.000 | 0.000 | 0.380 | 0.711 |
| Mean HTTP (ms) | 270.931 | 106.297 | 106.014 | 40.874 |
| HTTP p50 (ms) | 112.062 | 19.919 | 18.555 | 14.631 |
| HTTP p95 (ms) | 874.459 | 466.466 | 415.937 | 158.609 |
| HTTP p99 (ms) | 874.459 | 1058.874 | 2176.665 | 665.184 |
| First POST start spread (ms) | 0.000 | 3.294 | 11.136 | 9.742 |
| Client overlap | 1 | 10 | 50 | 50 |
| First POST p95 (ms) | 74.642 | 466.466 | 1181.237 | 586.892 |
| First POST p99 (ms) | 74.642 | 466.466 | 1184.238 | 588.117 |
| 202 p95 (ms) | 74.642 | 466.466 | 2502.617 | 586.892 |
| 202 p99 (ms) | 74.642 | 466.466 | 3015.524 | 588.117 |
| Logical jobs | 1 | 10 | 50 | 50 |
| Immediate 202 | 1 | 10 | 21 | 21 |
| All 202 | 1 | 10 | 50 | 50 |
| Successes | 1 | 10 | 50 | 50 |
| Job failures | 0 | 0 | 0 | 0 |
| Worker retries (jobs) | 0 | 0 | 0 | 0 |
| Cancelled | 0 | 0 | 0 | 0 |
| Unfinished | 0 | 0 | 0 | 0 |
| Peak ready | 0.000 | 8.000 | 48.000 | 46.000 |
| Peak processing | 1.000 | 2.000 | 2.000 | 4.000 |
| Peak unpublished | 0.000 | 0.000 | 8.000 | 2.000 |
| Mean queue wait (s) | 0.567 | 142.305 | 695.493 | 330.095 |
| Max queue wait (s) | 0.567 | 322.304 | 1413.635 | 687.202 |
| Mean processing (s) | 31.007 | 70.230 | 59.439 | 59.430 |
| Mean creation to completion (s) | 31.575 | 212.535 | 754.932 | 389.525 |
| Batch makespan (s) | 31.575 | 359.511 | 1514.622 | 789.684 |
| Jobs/min | 1.900 | 1.669 | 1.981 | 3.799 |
| Credits debited | 10 | 100 | 500 | 500 |
| Final reserved | 0 | 0 | 0 | 0 |
| Peak inconsistencies | 0.000 | 0.000 | 0.000 | 0.000 |
| Peak project CPU (% of one core) | Unavailable | 224.760 | 734.520 | 198.900 |
| Peak project memory (MiB) | Unavailable | 1053.899 | 1115.781 | 1045.578 |
| Peak database sessions | Unavailable | 8 | 9 | 10 |
| Resource samples | Unavailable | 15 | 67 | 35 |

## Timing and simulation audit

- A ran from 2027-01-01T00:59:11+00:00 to 2027-01-01T00:59:43+00:00.
- B ran from 2027-01-01T01:00:33+00:00 to 2027-01-01T01:06:34+00:00.
- C ran from 2027-01-01T01:09:22+00:00 to 2027-01-01T01:34:42+00:00.
  Processing totalled 2971.962 slot seconds against 2971 scheduled. Maximum absolute difference between sorted durations and draws was 0.168 s. Estimated slot occupancy was 98.11%.
- D ran from 2027-01-01T01:36:53+00:00 to 2027-01-01T01:50:07+00:00.
  Processing totalled 2971.494 slot seconds against 2971 scheduled. Maximum absolute difference between sorted durations and draws was 0.035 s. Estimated slot occupancy was 94.07%.
