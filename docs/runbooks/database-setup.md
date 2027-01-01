# Local database runbook

Run from forge/ on a trusted local machine with Compose, OpenSSL and Python 3. The first build needs package and image downloads. Keep ports 8000 and 3000 free. Use fictional data only.

## Start or resume

Use [local setup](setup.md) and [controlled deployments](deployment.md). The private PostgreSQL 16 data volume persists across normal restarts. The setup script preserves existing valid credentials. Editing a password in .env does not rotate the SQL role. Retain the matching configuration privately. Validate migration 0004 and the actual runtime SQL path through the deployment smoke test.

## Tests and rollback

```sh
sh scripts/test.sh
```

The script supplies independent secrets and FORGE_DB=forge_test, generates a new project, waits for db, builds targets, runs upgrade, downgrade to base, upgrade twice, current and pytest. Its exit trap removes that temporary project's volume. If interrupted, inspect the generated project name before any cleanup. Never use a volume removal command against the demo to fix a migration.

Stop dispatch and drain or account for all outstanding work before considering rollback. Revision 0004 downgrade removes controlled reservation and account provisioning and restores the former wider API grants. Coordinate any recovery with a matching application. Revision 0003 downgrade removes aggregate access and the recovery counter. Revision 0002 downgrade destroys the outbox and processing metadata. Do not downgrade a live queue. Revision 0001 downgrade drops all four tables and the login function. Exercise it only in the disposable test project. Before changing a valued volume, pause writes, take a protected backup and test restoration to a separate environment. Prefer a forward correction or restore a compatible backup with its matching application version. Do not roll a populated database back to base.

If startup fails inspect `docker compose ps -a` and local db/migrate logs privately. For a partially initialized volume check role and schema existence before applying any bootstrap SQL. The script creates roles once. For a new empty database confirmed to have neither role, the recovery command used during development was `docker compose exec -T db psql -v ON_ERROR_STOP=1 -U postgres -d forge -f /docker-entrypoint-initdb.d/init.sql`. This is unnecessary on a normal clean start.
