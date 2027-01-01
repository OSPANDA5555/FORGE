# Phase 8 · FORGE request controls

On 31 December 2026 UTC the local deployment moved from src-7044a55357668e59 to src-d07ffb30288d3cf3 with schema 0004 unchanged. Only local synthetic services were exercised. The [evidence index](../../evidence/phase-8/README.md) separates isolated results from the running dashboard.

## Commands and observations

| Command | Actual result |
|---|---|
| sh scripts/test.sh | Original 69 passed in 5.62 s. First extended run had 72 passes and one failure. Final run 74 passed in 7.67 s with the added Redis ACL check. |
| python3 -u scripts/integration.py | Pre-change and extended distributed tests passed with four settlements, three releases and an intentional inconsistent disposable fixture. The final image also passed the deployed generation and recovery checks. |
| docker compose exec -T app python - < scripts/inspect-fixtures.py | All five inspection-only decisions repeated in the deployed image. The first offline worker invocation lacked API metrics. The independent classifier ran successfully without that import before enforcement. |
| python3 -u scripts/edge-check.py | Both the initial check and expanded expiry, registration and generation batches passed. Fixed-window recovery observed after 31 seconds. |
| python3 scripts/setup.py then sh scripts/deploy.sh | Appended the new private limiter credential. Deployment returned 202, foreign 404, success in 54.42 s, one settlement with 90 credits total and zero reserved. |
| sh scripts/status.sh and python3 scripts/http-check.py | Passed readiness, headers, JSON, 413 and private route checks. |
| python3 scripts/infra-check.py | Private services, runtime identity, credential checks and sampled log checks passed. App could reach limits and could not reach the broker. |
| python3 scripts/monitoring-check.py | Authenticated dashboard matches 22 panels, 39 queries reached Prometheus, seven existing rules healthy. |
| NODE_PATH=../../work/node_modules node scripts/studio-check.cjs | Same-origin assets, sign-in, logout and storage checks passed before and after. |
| python3 -u scripts/edge-check.py --demo | Bounded loopback forms yielded five 429 responses. A later invalid form returned 422. |
| python3 scripts/exposure-check.py | Candidate scan passed across 282 files. Git had no commits to audit. The historical archive provenance exception remains open and archives were excluded. |

The one regression was caused by adding null security and rule fields to routine health logs. The fix adds those fields only to security events. The original health-log assertion was retained. Two earlier credit exhaustion tests now explicitly select the maximum supported quota of ten. The default five-job cap has its own concurrent integration test.

## Decisions and limits

The [edge design](../security/edge-security.md) retains Nginx and adds a [focused application firewall](../security/waf-configuration.md). It omits ModSecurity and the OWASP CRS feed. The [limits](../security/rate-limiting.md) are illustrative. The API uses a separate ephemeral Redis service so it retains no broker access. An active quota rejection rolls back the SQL reservation and outbox before commit. No schema or worker charge logic changed.

The [findings](../security/findings-register.md) describe verified configuration gaps. The [bot and IP review](../security/bot-protection.md) explains the residual risks. No legitimate fixture was blocked in the inspection sample. No broad rules were disabled. No global backlog cap or interactive challenge was added. A distributed client, multiple accounts, shared addresses or a fresh limiter can change outcomes. Security counters use fixed reason labels. UDP delivery is best effort. No security alert or scraping assessment was performed. The 50-user capacity target remains unmeasured.

Use the [operations guide](../runbooks/edge-security-operations.md) to record independent results. No Phase 9 work was started.

## Historical recovery drills

The [isolated rehearsal](../runbooks/database-security.md#historical-regression-drills) ran scripts/alert-test.py, scripts/rollback-test.py and scripts/restart-test.py. A deliberately incorrect Studio URL triggered the previous generation journey alert in 63.32 seconds while /health stayed at 200. Recovery cleared the alerts and credit invariant count. The incompatible frontend test then failed smoke as expected and rolled back to the verified Phase 8 release. Restarting the API, broker and PostgreSQL preserved six accounts, 560 total credits, zero reserved, eight jobs, 22 ledger entries and eight outbox rows. SQL downtime returned readiness 503 and liveness 200. The temporary stack was removed. These results concern an isolated, compatible rollback. They do not demonstrate an automatic downgrade across the Phase 7 topology change.
