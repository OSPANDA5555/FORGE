# Database permissions at 0004

Read [the catalog capture](../../evidence/phase-7/catalog.txt) alongside [the denial tests](../../evidence/phase-7/tests.txt). The matrix describes FORGE objects in public. Standard system catalogs remain visible.

| Login | Direct application table privileges | Callable application routines |
|---|---|---|
| postgres | Cluster administrator, database owner | All, for bootstrap and operator tasks |
| forge_owner | All seven tables as owner, schema USAGE and CREATE | All, including trigger and internal implementations |
| forge_app | Own rows only. See columns below | app_owner, login_record, reserve_job |
| forge_worker | None | start_attempt, finish_attempt, cancel_waiting, recovery_candidates, recover_job |
| forge_dispatch | None | take_event, published |
| forge_monitor | None | operational_snapshot |

Every forge login has CONNECT and schema USAGE, no memberships and no superuser, role creation, database creation, replication or BYPASSRLS flag. The database ACL gives them no TEMP or database CREATE. PUBLIC has no grant on forge or its public schema. Only forge_owner has default execute on its future functions. Review new signatures individually. The public schema belongs to pg_database_owner. PostgreSQL system schemas retain their normal access.

| Table | forge_app SELECT | forge_app INSERT |
|---|---|---|
| users | id, email, role, created_at | id, email, password_hash |
| accounts | All columns | None |
| jobs | id, user_id, request_id, request_key, prompt, cost, status, attempt_count, failure, result_ref, created_at, started_at, updated_at, completed_at | None |
| ledger | All columns | None |
| outbox, recovery_activity, alembic_version | None | None |

No runtime login has direct UPDATE, DELETE or TRUNCATE. Reading a password hash by exact email via login_record is an explicit exception to profile isolation. The API must compare it privately. Only the owner has direct execution on provision_account, close_attempt and recover_job_impl. The trigger runs automatically. The worker shares recovery because both operations use the same guarded retry and release rules. It can cancel waiting jobs by ID, which is an availability risk if compromised. A separate operator principal would be appropriate if recovery is delegated outside that trust boundary.
