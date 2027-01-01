# Baseline observations

A single job completed in 31.57 seconds from database creation and settled ten credits. The first preflight stopped before traffic because the monitor's own startup job was still running. The monitor was briefly paused, its fixed key verified and monitoring resumed before A. The runner now waits for drainage. Scenario A had no Docker resource samples or live dashboard screenshot.

All ten initial POST intervals overlapped in B. The clients launched within 3.29 ms. All 451 measured HTTP requests succeeded. Ready depth peaked at eight and two jobs ran concurrently. Ten jobs took 359.51 seconds with 142.31 seconds mean wait, 70.23 seconds mean processing and exactly 100 credits settled.

C had 50 initial requests in flight together at the client. Starts spanned 11.14 ms. Twenty-one returned 202 initially, 29 returned 429 and 29 same-key retries returned 202. The latest queue wait reached 1,413.63 seconds. Every account completed, leaving 90 total, zero reserved and 90 available. There were no 5xx responses, transport errors or failed jobs. The 7,423 poll responses dominate the 7,633 requests. The workload exercised 31 successful session renewals.

See [all measurements](../../evidence/phase-11/measurements.md), [initial responses and retries](../../evidence/phase-11/C/requests.csv), [PostgreSQL](../../evidence/phase-11/C/ledger.csv) and [Grafana](../../evidence/phase-11/C-active-summary.png).
