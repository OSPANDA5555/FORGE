# Dependency and static review

The audit reads every requirements*.txt in the repository root. Backend and migrations use requirements.txt. The test image adds requirements-dev.txt. API and exporter instrumentation use requirements-monitoring.txt. Worker, dispatcher and reconciliation share requirements-queue.txt and its queue lock. Redis in the API Dockerfile also appears in the queue lock. The dependency check validates the declared pins. Trivy independently checks installed image packages.

During setup a direct no-deps audit of the queue include returned an empty inventory. The runner now flattens exact pins, expands psycopg[binary] into both distributions, normalizes distribution names and compares the returned inventory to each expected set. Separate sets preserve different packaging versions. A missing or conflicting record fails. Strict pip-audit uses the supplied versions without resolving a different environment. Its unclassified findings block pending review. Reassess this parser before adding markers, new extras or different lock formats.

An initial npm lookup could select a parent project. The monitoring directory now has a private manifest and lock with playwright-core 1.66.1. npm audit runs there with package-lock-only and lifecycle scripts disabled. npm ci uses the same lock. Package names and versions go to advisory services. Review provider access before introducing private packages.

The local retest covered 37 backend, test and monitoring pins plus 15 queue pins and one Node package. No advisories were returned for these declared dependencies. No application dependency upgrade was indicated. For future hits record package, installed version, ID, reported severity, available fix and owner. Review release notes and compatibility, change the pin and lock together, rebuild and rerun all checks. System and package-manager advisories remain tracked [separately](container-security.md).

## Bandit review

Bandit scans backend/app, backend/migrations, worker and monitoring. Tests, operational scripts and environments are outside this production Python scope. All seven findings remain visible.

| Location | Rule and level | Review |
|---|---|---|
| backend/app/main.py line 31 | B104 medium | The edge decision listener needs container network access. No published UDP port. Keep peers restricted because a peer can affect metrics. |
| monitoring/exporter.py line 81 | B104 medium | Internal scraper and alert traffic requires a reachable listener. Restrict attached networks and keep the port unpublished. |
| 0004_authority.py lines 28 and 107 | B608 medium twice | Upgrade GRANT and downgrade REVOKE interpolate only the module constant JOB_COLUMNS. No request data reaches either statement. Both are injection false positives for this revision. |
| worker/dispatch.py line 59 | B108 medium | Fixed /tmp/pulse in the dispatcher's private tmpfs. Keep one trusted process identity and avoid sharing the mount. Revisit before adding co-tenants. |
| worker/runtime.py line 25 | B311 low | Non-security retry jitter. No key or identity depends on this value. |
| worker/tasks.py line 41 | B311 low | Randomized simulation delay only. No authentication or credit decision depends on unpredictability. |

No rule was disabled. Review these conclusions again if the trust boundaries or inputs change.
