# Phase 11 · Load testing and performance optimization

On 1 January 2027 UTC the isolated local deployment completed one smoke, ten small-workload and two 50-user cohorts. All 111 measured jobs succeeded. Both 50-user batches reached 50 overlapping client submissions. After the initial shared-IP limit, all rejected attempts succeeded using the same logical keys. Doubling test worker concurrency from two to four reduced makespan by 47.86%. Normal demo settings were left unchanged.

- [Load-test report](load-test-report.md) includes methods, results, security effects, charts, limitations and verification steps.
- [Evidence index](../../evidence/phase-11/README.md) links timestamped outputs, ledger comparisons, resource data and Grafana screenshots.
- [Reproduction](../../load_tests/README.md) provides the headless runner and exact local commands.
- [Preflight](../../evidence/phase-11/preflight.txt) and [post-change regressions](../../evidence/phase-11/regression.txt) passed 7 Phase 9 tests, 15 CI tests, 74 pytest tests and distributed worker and edge checks each. The latter cover worker retry, isolation and rate-limit behavior. No skips were reported.
- [Final monitoring](../../evidence/phase-11/monitoring.txt) and [database snapshot](../../evidence/phase-11/health.txt) show recovery. Twelve healthy services remained in the [ordinary demo](../../evidence/phase-11/demo-after.txt) after the test stack stopped.

The initial preflight drain guard fired before the first load scenario. We verified the background probe's idempotency and waited for completion. No unsuccessful benchmark runs were discarded. Manual student reproduction remains pending. No Phase 12 work was undertaken.
