# Application and API controls

## Authentication and session lifecycle

The server validates a JSON credential model. Email is normalized and passwords use Argon2id with a library-generated salt. Registration returns the same 200 acknowledgment on insert and duplicate. A parameterized insert ignores only an email conflict, and only a new row receives a 100-credit account. A duplicate never changes an existing password. The public role is always user. Login is still required, including the sign-in that Studio initiates after registration. The login code verifies the submitted password against the stored digest or a dummy hash and returns a generic 401 for rejected credentials. No elapsed-time equivalence is claimed.

An environment key signs 15-minute HS256 JWTs. The backend requires a single Bearer header and validates signature, issuer, audience, subject, expiration and issuance. It derives the owner from the subject, then reads current membership and role from PostgreSQL. Tokens are held in JavaScript memory. Sign-out clears the UI and token. An independently copied token remains usable until expiration. There is no remote logout, email verification, MFA, password recovery or throttling. Immediate self-registration and subsequent login can still indirectly reveal whether a chosen address was available. The registration response change does not eliminate that risk.

## Authorization and accounting

| Decision | Enforcement | Evidence |
|---|---|---|
| Whose record | Verified identity, owner-filtered queries and transaction-local database context | Foreign and missing job IDs return equivalent 404. Lists, histories, mock results and balances remain scoped. |
| Which action | Explicit router allowlist, no public role or financial mutations, admin dependency reads the stored role | Generated in-process contract has nine API operations. A test-only admin guard returns 403. Unsupported profile and job updates return 405. |
| What price | Server constant of ten integer credits and strict fields. The UI can display a quote. | Extra price, ownership and state fields rejected before a reservation. |
| How many effects | Lock account before job, unique per-owner request key and ledger constraints, fenced worker completion | Concurrent registration, repeated submissions, different-input conflict, duplicate settlement and rollback tests. |

A valid session does not authorize direct SQL or a job transition. Internal service functions accept trusted owner arguments. They must only be called with an identity established by the backend. The worker receives a job identifier and resolves its lease and work state through database routines. Mock results are references visible only within authorized job responses.

## Validation, error handling and logs

JSON POST routes require application/json, including an optional charset parameter. Unsupported types are rejected. Malformed input, unknown properties, unsupported field types, invalid UUIDs and out-of-range page values are rejected with a generic 422. The reverse proxy applies the 32 KiB limit. Authorization errors use 401 or 403. Hidden job details use 404. Business conflicts still use 409. A known database availability error maps to 503 and unexpected handler errors map to 500. Error responses use a nested status and message for tested application cases. Malformed transport-level traffic may be handled by Nginx separately.

No raw validator input, prompt, database trace or hash belongs in the response. Worker failures use fixed summaries. The distributed regression observes a permanent failure and exhausted retries. Operators correlate HTTP and lifecycle events by server-issued request ID, with attempt and duration where relevant. Framework and database logs remain private. A log sample is bounded evidence, not a complete audit of every error path.

## Preliminary database review

Runtime SQL uses SQLAlchemy expressions and bound parameters for credentials, UUIDs and input text. A normal prompt containing punctuation and Unicode was round-tripped through an isolated transaction. Administrative migration and backup utilities use fixed identifiers, reviewed role lists and generated scratch names. No HTTP parameter becomes a table name or executable SQL fragment in the reviewed paths. Context-managed sessions commit or roll back and return pooled connections. Existing tests cover transaction-local identity cleanup, rejected cross-owner writes, service role restrictions and SQL rollback. A simulated OperationalError exercises error mapping. It does not constitute a new database outage test.

The app can set its own database session context. Correct application identity binding and trusted service code remain necessary. No schema changes, new grant review, policy modifications or expanded PostgreSQL permission audit were performed. See [existing role documentation](database-security.md) for background.

[Regression evidence](../../evidence/phase-6/tests.txt) · [Interface inventory](attack-surface.md) · [Registration and access flow](../architecture/authentication-flow.md)
