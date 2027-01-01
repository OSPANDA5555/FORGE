# Row isolation at 0004

| Table | Policy for forge_app | What the separate grants allow |
|---|---|---|
| users | id = app_owner() | Read profile columns and insert a new profile |
| accounts | user_id = app_owner() | Read totals |
| jobs | user_id = app_owner() | Read own jobs including mock result, excluding lease fields |
| ledger | user_id = app_owner() | Read own history |
| outbox | Enabled with no applicable policy | No direct access |
| recovery_activity, alembic_version | No customer rows or RLS | No runtime table access |

Each own policy applies to ALL commands. USING filters existing rows. WITH CHECK validates proposed rows. Grants are required first. The foreign profile insert test exercises WITH CHECK, whereas a forbidden account update fails at the grant boundary. Both produce SQLSTATE 42501.

1. Registration generates a new subject server-side. Login uses a separate exact-email function. For protected reads the API verifies signature, issuer, audience, expiry and subject UUID and checks the user exists.
2. Each session begins a transaction and binds that UUID with `set_config('forge.owner', :owner, true)`. Identity never comes from a request body or query filter. A separate transaction must set it again.
3. app_owner validates the setting as a UUID. Missing, empty or malformed values give NULL, so equality cannot pass. reserve_job rejects missing identity explicitly.
4. Commit and rollback end the local setting. The one-slot pool test compares pg_backend_pid across six checkouts, including both users, missing identity and malformed identity. Pre-ping checks liveness. Transaction scope provides isolation. Never set a session-wide identity, which could reappear after commit.

RLS protects a query that forgot a filter. The API login can set the context itself. A compromised login therefore defeats the identity assumption. FORCE RLS is off because owner routines perform cross-user login lookup, queue work and aggregation. Enabling it without redesigning those policies would also filter the owner. Runtime logins have neither ownership nor BYPASSRLS. See [PostgreSQL row security](https://www.postgresql.org/docs/16/ddl-rowsecurity.html).
