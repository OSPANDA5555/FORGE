# Phase 1 assumptions

> Historical Phase 1 record. For the current PostgreSQL setup, implemented controls and remaining risks see the [Phase 2 report](reports/phase-2-report.md) and [database security notes](security/database-security.md).

- One developer runs a local demonstration with Python 3.12, port 8000 and a modern JavaScript browser. The shell examples target macOS or Linux. Package installation may require internet access. The running app needs no external services.
- A JSON index keeps the API contract easy to test. The separate studio path lets browsers use the same host and port without cross-origin configuration or a build tool.
- Health means that this process can answer a request. A green status makes no promise about other components or future requests. JavaScript is required for live status.
- The only setting is a nonsecret log level. An invalid logging level fails startup. Version pins reduce dependency drift. The Docker base tag can change and no byte-for-byte build guarantee is made.
- All planned credits, jobs and media are hypothetical. Identity provider, retention policy, quotas, failure refunds and storage remain open decisions. The architecture sketches illustrate a possible future design.
