# Initial threat model

> Historical Phase 1 record. For the current PostgreSQL setup, implemented controls and remaining risks see the [Phase 2 report](reports/phase-2-report.md) and [database security notes](security/database-security.md).

**Permitted scope** is the owner's own FORGE demonstration on loopback, using synthetic data only. Exclude external systems, shared environments, third-party APIs, real accounts and real payment data. No load testing or automated security scanning in Phase 1.

Today the public local routes expose service links, liveness and static assets. The application logs method, route template, status and level. Unmatched paths are labeled unmatched. Headers, query strings and bodies are omitted from these events. Server diagnostics can still contain tracebacks. Treat logs as private. Git ignores local environment files and the image build uses an allowlist. None of this establishes user identity.

The following controls and verification cases are proposals only. Assets at risk include availability, future prompts and outputs, credit balances, credentials and job integrity.

| Threat and impact | Planned mitigation | Future local verification |
|---|---|---|
| Broken access control allows privileged operations | Authenticate centrally, deny by default and authorize each action server-side | Anonymous and ordinary accounts cannot perform admin actions |
| Cross-user job access exposes another owner's output | Scope reads, updates and downloads by authenticated owner and job ID. Return uniform missing responses | A second synthetic user cannot read or cancel the first user's job |
| Duplicate deductions from parallel retries | Unique owner and request key, payload comparison, atomic balance update and unique ledger entry per job | Concurrent identical submissions produce one charge. Reject changed payloads for the same key |
| Exposed credentials allow impersonation | Inject scoped secrets at runtime, redact diagnostics, rotate on exposure and scan changes before release | Synthetic markers absent from responses, logs and artifacts |
| Excessive requests exhaust resources | Edge rate limits plus per-account quotas, queue capacity checks and 429 with retry guidance | A bounded local fixture reaches the limit while health remains responsive |
| Automated extraction copies private content | Authorize each download, cap pagination and export volume, expire links and review unusual activity | Expired links fail and oversized exports are refused |
| Queue or worker failure loses or duplicates jobs | Durable dispatch records, expiring claims, idempotent completion, bounded retries and reconciliation | Interrupt a synthetic job and verify one terminal outcome |
| Overbroad database access exposes balances | Private network, parameterized queries, separate least-privilege roles and restricted migrations | Worker cannot modify balances and browser cannot reach SQL |

Remaining risk includes authorized copying of downloaded content and disruption by other local processes. Revisit the model before accepting user data or exposing services beyond loopback.
