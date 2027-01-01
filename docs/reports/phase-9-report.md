# Phase 9 · Controlled scraping and security effectiveness

**The burst limit slowed authorized reads. Ownership checks kept the two users' private data separate.** No runtime changes were necessary for the observed cases. The protected release src-d07ffb30288d3cf3 used PostgreSQL revision 0004, Nginx, the original Redis counters, Prometheus and Grafana. The disposable test override used three-second worker simulations. It did not change rate, quota or authorization settings.

## Results

From 14:51:39.175 to 14:52:10.871 UTC on 31 December 2026, one client made 258 requests. There were 197 successful responses, 32 HTTP 429s, 29 other expected client rejections and no server errors. The client measured 89,657 response body bytes and 6.21 ms mean full-response time across all scenarios. It counted 225 returned records including repeats, not 225 distinct assets.

[Scenario table](../../evidence/phase-9/results.md) · [Measurement CSV](../../evidence/phase-9/measurements.csv) · [Evidence index](../../evidence/phase-9/README.md)

The one-row list comparison kept all controls enabled. Normal and paced reads yielded 13 successes in 13 attempts. During the 155-request burst, 125 succeeded and 30 were limited. Recovery yielded three successes in three attempts. This is a frequency comparison on one local host. It cannot quantify how much faster collection would be without protection. No control was disabled.

The two accounts observed pending, queued, processing and successful jobs. The client verified both complete histories against issued job IDs, both mock results, balances, page boundaries and response fields. Anonymous and cross-user requests never returned private records. No unexpected false positive occurred during registration, sign-in, six legitimate new submissions, ten polling requests or balance checks. The known burst, policy and negative fixtures were intentionally rejected. No control was relaxed. See the [exposure inventory](../security/data-exposure-inventory.md), [telemetry analysis](../security/control-effectiveness.md) and [finding disposition](../security/findings-register.md).

## Reproduction and regression record

1. Run `sh scripts/test.sh`, `python3 -u scripts/integration.py` and `python3 -u scripts/edge-check.py`. The previous suite passed 74 tests in 8.20 s. Distributed processing, real limiter failure and credit assertions also passed.
2. Follow the [scope and setup procedure](../security/scraping-assessment.md). On the temporary project the commands `sh scripts/setup.sh`, `sh scripts/status.sh`, `python3 scripts/http-check.py`, `python3 scripts/infra-check.py` and `python3 scripts/monitoring-check.py` passed. The existing local Chrome check was executed in the temporary copy with only its loopback port adjusted via `sed 's/127.0.0.1:8000/127.0.0.1:18089/g' scripts/studio-check.cjs | NODE_PATH=../node_modules node`. All 39 live dashboard queries and seven prior rules were checked.
3. Run `python3 -m unittest discover -s security/phase9 -v` from the repository root. Seven offline tests passed including scope, exhaustion, redirects, response size, fields, missing events and 5xx accounting. The online harness assertions ran separately. Execute the before, assessment, after and report commands exactly as documented in the procedure. The two counters specific to the generation quota and user limit each increased by one.
4. The [historical rehearsal](../runbooks/database-security.md#historical-regression-drills) ran in a separate project. The existing journey alert detected its intentionally incorrect frontend path in 54.18 seconds. The rollback drill rejected an invalid frontend release, restored the verified version and passed smoke. API, database and broker restarts preserved the accounting snapshot. The two disposable stacks were removed. No changes were deployed to the main demonstration.
5. `python3 scripts/exposure-check.py` checked candidate files against configured secrets and known sensitive patterns. Git contained zero commits. Private configuration and archive paths were ignored. No archive was used in this assessment. The Phase 7 historical archive review remains open.

No complete extraction prevention, external testing, production capacity or independent student sign-off is claimed. The assessment stops at Phase 9.
