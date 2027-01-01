# Phase 6 · Application and API security review

On 2026-12-31 UTC, the local FORGE deployment moved from src-aa1d3c4e4cff9663 to src-97f3ac0867d6d2e4. The database remained on 0003. The team has a working local simulation, with three remediated control gaps and explicit limitations. This is a defensive application review with synthetic test fixtures, not a production assurance statement.

[Evidence dashboard](../../evidence/phase-6/index.html) · [Evidence index](../../evidence/phase-6/README.md) · [Scope](../security/assessment-scope.md) · [Test methodology](../security/security-test-methodology.md)

## Baseline and tests

The previous architecture, security notes, deployment runbooks and Phase 1–5 reports informed the review. Docker Desktop was initially stopped. The status and regression commands could not connect to the daemon, so no application result was available. After starting Docker Desktop with `open -a Docker`, the existing deployment returned to health. The pre-change checks passed before application edits.

| Executed command | Result |
|---|---|
| sh scripts/status.sh, python3 scripts/infra-check.py, python3 scripts/monitoring-check.py | Pre-change status and isolation passed. All 31 monitoring queries evaluated. |
| sh scripts/smoke-test.sh | Original deployment completed one synthetic job in 70.67 seconds with one settlement. |
| sh scripts/test.sh | Original 55 passed in 5.14 seconds. After the contract update, 55 passed in 5.33 seconds. First expanded run 62 passed with one warning in 7.32 seconds. Final 62 passed in 6.16 seconds with no warning or skipped cases. |
| python3 -u scripts/integration.py | Before and after passed with real local PostgreSQL, Redis, dispatcher and Celery. Four settlements, three releases and one intentionally inconsistent review fixture in the existing disposable regression. |
| NODE_PATH=../../work/node_modules node scripts/studio-check.cjs --observe | Recorded the previous served assets, form defaults, ordinary sign-in and repeat registration results before code changes. |
| docker compose config --quiet and sh scripts/deploy.sh | Configuration validated. Deployment passed. Synthetic completion observed after 80.97 seconds, balance 90, no holds, one settlement. |
| NODE_PATH=../../work/node_modules node scripts/studio-check.cjs | Chrome 200 acknowledgments matched. The updated sign-in and logout journey worked, browser storage stayed empty, served files matched local source and policy was present. |
| python3 scripts/http-check.py | Eleven local HTTP checks passed, including 401, 405, 413, 415 and private-route 404 responses. No sampled cookie or cross-origin grant. |
| python3 scripts/infra-check.py and python3 scripts/monitoring-check.py | Eleven non-root services healthy, only Nginx and authenticated Grafana published on loopback. All 31 panel queries evaluated, all seven rules healthy, authenticated dashboard matched source and synthetic check passed. |
| python3 scripts/exposure-check.py | No matching configured secrets, JWT pattern or private key header in candidate files. .env ignored. This excludes Git history and host-wide searches. |

The regression runner exercised all prior test modules, adapting the duplicate-response assertion to the intentional registration contract change. The original registration, authentication and credit behavior is checked through sign-in, profile, ledger and privilege tests. The seven added cases cover the API operation allowlist, concurrent registration, bearer validation, completed job and history isolation, generation validation, media types and sanitized exceptions. A test-only HS384 token initially used a 32-byte key and produced a library length warning. The test now uses a separate 64-byte ephemeral key with the same verification context. The deployed decoder continues to accept HS256 only.

The existing Phase 5 live monitoring checks were repeated. No new outage drill, rollback rehearsal, load test, automated offensive scan or comprehensive database audit was performed in this phase. Network denial and private-interface observations are limited to the checks recorded. The browser-based evidence was rendered from actual logs and reviewed sources with temporary local Playwright and Mermaid tooling.

## Findings and decision

[SEC-02](../security/findings-register.md#sec-02--sign-in-form-defaults-to-url-submission) was the highest priority because a failed browser handler left enabled credentials subject to native GET submission. The new form requires working JavaScript, has a POST fallback and is constrained by CSP. No password was intentionally sent through a URL.

SEC-01 previously disclosed membership directly through different registration responses. The updated endpoint now returns a neutral HTTP 200 on valid first and repeated registration. It creates no duplicate allocation and never replaces credentials. Indirect inference through subsequent login or timing remains possible. SEC-03 concerned missing CSP. The browser policy is enforced without preventing the normal Studio workflow. No script injection was demonstrated.

The [findings register](../security/findings-register.md), [remediation comparison](../security/remediation-report.md), [inventory](../security/attack-surface.md), [frontend review](../security/frontend-exposure-review.md) and [API controls](../security/api-security.md) document owners, residual risk, business impact and evidence.

## Independent verification

Follow the [reproduction plan](../security/security-test-methodology.md). Compare the recorded release with your running version. Register a fresh fictional account and confirm sign-in, the initial 100 credits, a completed mock job and a single ten-credit charge. Confirm logout clears the page. Record your own date, commands and discrepancies. Do not reuse assessment credentials or copy secrets into evidence.

The project remains a local HTTP demonstration with trusted Docker administrators, a single API process, no active token revocation, no email verification and no rate limiting. The prior RLS checks were rerun without extending the schema or permissions assessment. No Phase 7 work has started. [AI assistance](../ai-usage.md) is disclosed. Independent student verification remains pending.
