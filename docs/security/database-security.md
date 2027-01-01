# FORGE PostgreSQL security inventory

The [catalog snapshot](../../evidence/phase-7/catalog.txt) records schema 0004 on local PostgreSQL 16.15. It includes column privileges, policies, routine ACLs, default privileges, validated constraints, index definitions and grouped connection counts. The database owner is postgres. The only application schema is public. System catalogs and information_schema contain metadata. See [roles](database-permission-matrix.md), [row policies](rls-policy-reference.md) and [the ER diagram](../architecture/database-design.md).

| Table | Classification and purpose | Key protections |
|---|---|---|
| users | Restricted identity and password verifier | UUID primary key, normalized unique email, limited roles, column grants, exact-email lookup |
| accounts | Private credit totals | Shared profile key, integer bounds and account lock |
| ledger | Private accounting history | Account FK and composite job owner FK, fixed effects, one allocation, reserve and outcome uniqueness |
| jobs | Private prompt, key, mock result, status and internal attempt details | Account FK, per-owner unique key, fixed cost, state and attempt bounds, restricted lease columns |
| outbox | Internal publication state and claim ticket | Job PK/FK, valid statuses, attempt and claim checks, no direct runtime grant |
| recovery_activity | Internal singleton count of committed recovery calls | Boolean singleton key, owner wrapper and aggregate read |
| alembic_version | Deployment metadata | Migration role manages revision |

There are no separate attempt, reconciliation history or media tables. Attempt count, processing lease and timestamps live on jobs. Recovery decisions use current state and ledger totals. Operational logs provide additional events. The singleton does not identify who initiated each call. History indexes use owner, descending creation time and UUID. Other indexes support stale-state scans, active leases, due events and integrity checks.

## Trust and transaction boundaries

The API uses a cached synchronous SQLAlchemy engine with pre-ping, hidden parameters and a session transaction per unit of work. Worker and dispatcher processes cache their own role-specific engines with pre-ping. QueuePool defaults allow five retained connections plus ten overflow per engine. Budget across processes and replicas. The exporter uses a short psycopg connection per snapshot. The catalog counts are one instant, including the inventory connection. Alembic opens a separate owner engine and transaction using the migration URL builder. No passwords are stored in alembic.ini.

Registration inserts a server-generated profile. Only an inserted row fires provision_account. Duplicate email does nothing. The trigger and original insert commit together. reserve_job validates identity, key, correlation and prompt, locks the account, compares any existing key and checks available credits. A replay returns the previous ID before checking funds. Distinct input conflicts. The job, hold, ledger and publication intent commit together.

The worker can claim a job once publication is underway. A lease guards the result. Finalization locks account then job, checks state, deadline and token, and commits the terminal effect with the state. Retry leaves the hold in place. Cancellation accepts only waiting states. Recovery rechecks eligibility, can requeue or release exhausted work and flags terminal mismatches for manual review. Repeat calls may increment telemetry even when accounting stays unchanged. See [credit rules](../architecture/credit-lifecycle.md).

Owner rights are limited to fixed statements inside reviewed functions. New elevated routines fix search_path to pg_catalog, public, pg_temp. Existing helpers use pg_catalog with qualified names or pg_catalog, public. Runtime roles have no TEMP or schema CREATE. Reassess older paths before granting either. PUBLIC execution is removed, including the owner's default for new functions. Never accept a dynamic SQL fragment, amount or destination owner. See [PostgreSQL function security](https://www.postgresql.org/docs/16/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY).

## Results, network and secrets

The result is a generated mock://forge/ reference plus job UUID. It is metadata retrieved through authorized job detail or scoped lists. A foreign detail and absent detail both return 404. No file upload, filename resolution, download or output directory exists. Studio serves static application assets only. The result test covers actual metadata access. Filesystem traversal and cloud object policies are inapplicable here.

PostgreSQL has a named local volume on the internal database network and no host binding. Compose supplies per-service environment variables. Bootstrap needs all SQL passwords and is privileged. Tests combine runtime secrets only in an isolated project. Docker administrators can read environment variables and archives. The API hides database parameters and returns generic failures. The infrastructure test samples logs and checks running service environments and image metadata. It cannot cover every historic log or future exception.

Backups are private unencrypted archives containing verifiers. Ignore rules cover backups/, *.dump and *.sql.gz. Keep even fictional accounts private. The fixture check reads archive COPY output in memory and reports aggregate counts only. An unmatched pattern needs operator review. If a secret is exposed, restrict access, rotate the corresponding SQL login and service configuration together, restart affected pools, check logs and history, and replace any affected archives under the retention policy. Changing .env alone leaves database passwords unchanged.

The candidate check also rejects recognized archive extensions even if they are explicitly staged. Store all database exports under the ignored backups directory. Plain SQL files elsewhere require review because the project also contains versioned SQL source.
