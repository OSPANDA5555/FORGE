# Phase 10 local evidence

These are local captures. No hosted workflow ran. Chrome screenshots render the adjacent sanitized output. The reports contain no raw scanner payloads or test credentials.

| Evidence | Interpretation |
|---|---|
| [Pipeline](pipeline.png) · [text](pipeline.txt) | Combined run and gate decision. The Docker snapshot failure blocked this run. |
| [Retry](retry.png) · [text](retry.txt) | Rebuilt targets, real browser launch, scanner result and local policy reevaluation using the same release digest |
| [Policy](policy.png) · [text](policy.txt) | Synthetic outcomes and a history-only marker in a separate disposable Git repository. The eligible line is a fixture. |
| [Rules](alerts.png) · [text](alerts.txt) | Workflow lint and Prometheus rule assertions |
| [Images](images.png) · [text](images.txt) | Before and after image IDs and severity counts |
| [Baseline](before.csv) · [Retest](after.csv) | Package observations at scan time. Repeated package IDs across targets count separately. |
| [Check metadata](checks.json) | Allowlisted local report fields and timestamps |

The test host used a local source digest because the project has no commits. GitHub Actions and required branch checks await independent remote verification. Keep this assessment evidence private.

In the pipeline, retry and metadata summaries, image names and the release digest are shown separately. Full IDs are preserved. Gitleaks initially matched five occurrences of the local API image tag as generic keys. All five were verified Docker tags. Two matches on adjacent SHA-256 values after separating the tags were verified image IDs. Output now lists IDs before target names. No scanner rule was suppressed.

[Monitoring retest](smoke.txt) contains selected successful lines from the isolated setup and live dashboard checks.

## Subsequent remediation

See the [Python runtime follow-up](remediation/README.md) for later results. The original before and after files here describe the earlier Debian-based images.

## Existing local deployment

[Live demo verification](deployment/README.md) covers promotion to the remediated images. [Rollback and recovery](rollback/README.md) separates checks on that demo from release switches in a disposable deployment.
