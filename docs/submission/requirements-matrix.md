# Assignment audit

PASS means supported locally. PARTIAL means a deliverable is incomplete. NOT VERIFIED means execution evidence is unavailable. FAIL requires an observed failed acceptance check. Older observations remain dated to the tested release.

| Requirement | Implementation | Verification evidence | Status | Limitation |
|---|---|---|---|---|
| 1 · Async admission, delivery, status and settlement | [API](../../backend/app/api.py), [worker](../../worker/tasks.py), [dispatcher](../../worker/dispatch.py) | [Distributed tests](../../evidence/phase-3/distributed.txt), [ledger](../../evidence/phase-11/C/ledger.csv) | PASS | Simulated output. Reconciliation is operator initiated. |
| 2 · Reproducible infrastructure, deploy and recover | [Compose](../../compose.yaml), [release controller](../../scripts/release.py) | [Recovery drill](../../evidence/phase-10/rollback/README.md) | PASS | Single host, compatible schema, local snapshots. |
| 3 · Monitoring, alerting and five-minute browser detection | [Rules](../../monitoring/alerts.yml), [journey](../../monitoring/journey.cjs) | [Current drill](../../evidence/monitoring/journey.txt), [live queries](../../evidence/phase-11/monitoring.txt) | PASS | Local webhook. No external paging. |
| 4 · 50 users, baseline, optimization and accounting | [Locust](../../load_tests/locustfile.py) | [Results](../../evidence/phase-11/measurements.md), [report](../reports/load-test-report.md) | PASS | One paired simulation on shared hardware. |
| 5 · Fictional Friday incident, response and credits | [Incident review](../incident-postmortem.md) | [Three-page PDF](../incident-postmortem.pdf) | PASS | Fictional facts. Billing cause unconfirmed. |
| 6 · Application security and IP protection | [Guard](../../backend/app/guard.py), [database](../security/database-security.md) | [Findings](../security/findings-register.md), [controlled assessment](../../evidence/phase-9/results.md) | PASS | [Agent assessment](../security/ai-agent-risk-assessment.md). Authorized extraction remains possible. |
| 7 · Automated gates and image checks | [Workflow](../../.github/workflows/devsecops.yml), [checks](../../security/ci/checks.py) | [Local gate](../../evidence/phase-10/remediation/pipeline.txt) | PARTIAL | Local execution passed. Hosted execution NOT VERIFIED. |

At intake the postmortem was missing, the agent-risk explanation was incomplete and hosted CI had no execution evidence. The first two are now documented. The workflow can be reviewed locally. External publication and execution require the candidate’s decision.
