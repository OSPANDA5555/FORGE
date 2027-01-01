# Final verification · 1 January 2027 UTC

Release src-b21a9d5bdb1ce948 remained in place. Docker Desktop was started. The isolated browser fault was restored, and its disposable project and volumes removed. [Status and infrastructure checks](../../evidence/monitoring/live.txt) recorded 12 healthy services, application SQL readiness, previous-release compatibility, network and credential boundaries, monitoring queries and nine healthy rules. [Browser drill](../../evidence/monitoring/journey.txt) reached firing within one minute. [Security rules](../../evidence/monitoring/rules.txt) were tested with synthetic series.

## Verification record

| Command from project root | Observation |
|---|---|
| `COMPOSE_PARALLEL_LIMIT=1 sh scripts/security-check.sh regression` | [74 pytest, 22 unit, distributed worker and edge suites passed](../../evidence/cicd/regression.txt). Zero skipped. |
| `sh scripts/status.sh` and `python3 scripts/release.py rollback-check` | Live readiness passed. No switch of the ordinary demo. |
| `python3 scripts/infra-check.py` and `python3 scripts/monitoring-check.py` | Required isolated services, labelled monitoring signals, dashboard and metric redaction checks passed. |
| `sh scripts/security-check.sh static` | [Five medium and two low Bandit warnings](../../evidence/cicd/static.json). Review remains visible. |
| `sh scripts/security-check.sh repository` and `sh scripts/security-check.sh secrets` | See [configuration](../../evidence/cicd/repository.json) and [candidate scan](../../evidence/cicd/secrets.json). No prior Git commits. |

The [previous image and dependency results](../../evidence/phase-10/remediation/pipeline.txt) apply to the recorded runtime and scanner database. No new external advisory lookup or hosted test was performed. The dependency inventory covers root manifests and monitoring, excluding the separate load generator. The [load test](../reports/load-test-report.md) and [rollback](../../evidence/phase-10/rollback/README.md) records were reused. The hosted gate has no execution evidence.

## Publication review

Candidate paths were inspected for private files, archives, local dependencies, workstation paths and broken Markdown links. Private credentials, backups, ignored reports, rehearsal snapshots and virtual environments stay outside the submission. A thumbnail review of the 96 evidence PNGs showed no obvious real secrets. macOS Vision OCR failed, so small text requires a full-size review by the candidate. Private backup provenance was not re-certified. Do not publish any backup.

- **P0** No confirmed blocking regression in local checks. If a hosted repository URL is required, publication must occur before handoff.
- **P1** Verify the hosted workflow, review screenshots and perform independent candidate verification. Follow the [manual checklist](../../MANUAL_EVIDENCE.md).
- **P2** Repeat paired benchmarks and assess warning dispositions before relying on a production profile.

The release is a local simulation. There is no public deployment, external pager, hosted CI proof or claim of production certification.
