# Phase 10 · Local recovery assessment

The existing demo stayed on `src-b21a9d5bdb1ce948` throughout this exercise. The older release has prior security findings. A compatibility check alone does not authorize its use.

## Existing demo

[Capture log](capture.txt) records the private snapshots of both releases. The historical source copy matched the prior release and configuration digests. [Preflight](demo-preflight.txt) checks the previous target `src-d07ffb30288d3cf3`, demo service health and readiness. No demo rollback or database restore was requested by the test.

## Isolated project

The [runbook](../../../docs/runbooks/rollback.md) gives reproduction steps. This run used project `forge-rehearsal10restore`, database `forge_test`, separate volumes, test-mode worker and loopback ports 18110 and 13110. The disposable observability override also exposed Prometheus on loopback 19110. That override is optional for the runbook. All release checks used the same ordered Compose files within this project.

An initial copy with restrictive source modes blocked non-root startup. The replacement copy preserved file modes in a private scratch directory. Docker Desktop later stopped after the rehearsal migration tag was removed. The baseline worker was restarted after checking the schema, and the test resumed with that tag absent. These interruptions are distinct from the deliberate smoke failure.

[Unit output](unit.txt) covers nine rollback checks and six existing policy tests. The failure-path unit tests use mocks. The release drill uses Docker Compose and PostgreSQL. Screenshots render sanitized command excerpts in local Chrome. Configuration values, local archives, credentials and raw build logs are excluded.

## Results

| Check | Observation | Evidence |
|---|---|---|
| Demo compatibility | Previous release passed preflight. All 12 services healthy. | [Screenshot](demo-preflight.png) · [Infrastructure](demo-infrastructure.txt) |
| Guard tests | 15 passed, including rejection of tampered archives, changed tags, incompatible schema and recursive recovery | [Screenshot](unit.png) |
| Automatic | Bad studio rejected. The baseline recovered despite changed checkout rules and an absent migration tag. The command signalled failure to the caller. | [Text](automatic.txt) · [Screenshot](automatic.png) |
| Manual | A corrected release passed. After removal of the unused baseline proxy tag, archive loading recovered it. The baseline job, database, schema, mounted rules, studio and runtime IDs matched after both recoveries. | [Text](manual.txt) · [Screenshot](manual.png) |
| Recovered project | 12 healthy services, 4 scrape targets up, 39 live dashboard queries and 9 healthy rules | [Health](health.txt) · [Screenshot](health.png) · [Queries](monitoring.txt) |

[Event history](history.jsonl) uses UTC operation start times. The original candidate error prints after the automatic attempt finishes. Synthetic job identifiers were removed from the excerpts. The data check confirms continuity of a pre-existing job. It does not exercise database disaster recovery.
