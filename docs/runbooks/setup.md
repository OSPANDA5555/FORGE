# Setup and local configuration

Run in the repository root on a trusted machine using Docker Desktop or Engine with Compose v2+, Python 3.9+, POSIX shell and OpenSSL for the regression runner. The tested host used macOS, Python 3.9.6 and Compose v5.8.1. Initial builds require Docker Hub, Alpine packages, npm and PyPI access. No cloud account is required.

```sh
sh scripts/setup.sh
sh scripts/status.sh
```

Setup checks Docker, prepares .env, validates resolved Compose settings, builds tagged images, starts persistent services, provisions missing restricted SQL roles, runs Alembic, waits for health and runs a full simulation. The first successful setup establishes the first known-good release. Open http://127.0.0.1:8000/studio. Use fictional data only. The test harness creates accounts using example.com addresses.

## Environment reference

| Setting | Contract |
|---|---|
| POSTGRES_PASSWORD | Local database bootstrap administrator, never sent to API or queue services |
| MIGRATION_PASSWORD | Schema owner credential for the one-shot migration |
| APP_PASSWORD | Runtime SQL credential for the API with RLS |
| WORKER_PASSWORD and DISPATCH_PASSWORD | Separate SQL routine grants |
| MONITOR_PASSWORD and OBSERVER_PASSWORD | Separate aggregate SQL and restricted Redis credentials |
| JOURNEY_PASSWORD | Dedicated synthetic Studio account |
| GF_SECURITY_ADMIN_PASSWORD | First-start Grafana operator credential |
| GRAFANA_PORT | Loopback Grafana port, default 3000 |
| JWT_SECRET | API signing key, 15-minute tokens |
| REDIS_PASSWORD | Broker authentication shared by worker and dispatcher |
| FORGE_DB | forge by default. forge_test is reserved for isolated tests |
| FORGE_PORT | Loopback host port, default 8000. Keep distinct per project |
| REDIS_HOST and REDIS_PORT | Internal broker clients use redis and 6379 |
| WORKER_CONCURRENCY | Default 2, deployment validation permits 1–4 |
| SIMULATION_MIN and SIMULATION_MAX | Seconds, default 30 and 90. Require 30 ≤ min ≤ max ≤ 90 |
| FORGE_LOG_LEVEL | API request events use INFO, WARNING or ERROR. Lifecycle events are separate |
| COMPOSE_PROJECT_NAME | Defaults to directory name. Scopes networks, volumes, release history and images |
| FORGE_VERSION | Supplied by the release script. Raw Compose commands default to dev builds |
| FORGE_MODE and TEST_DELAY | Only the isolated integration override enables test mode and three-second generation with forge_test |

The project is local-only. SQL host db and application upstream app:8000 are stable service names inside Compose. Do not change the project name of a populated installation unless you intend to select different storage. Exported environment variables take precedence over .env.

## Secret handling

Use the generator directly on first setup. Do not copy empty placeholders. scripts/setup.py generates twelve distinct random 32-byte hexadecimal values, appends missing keys, preserves existing ones, refuses symbolic links and enforces file mode 0600. Deployment validates the resolved settings again. Never print expanded Compose config or upload .env, .local or backups. Shell users with Docker privileges can inspect environment values. A managed secret service would provide stronger access control, rotation and auditing. Changing a file cannot update a role password already stored in PostgreSQL. Recover matching configuration or rotate through an authorized procedure.

Use scripts instead of invoking unvalidated Compose commands directly. Keep real identities, tokens and production data outside this assessment. Stop with docker compose down without -v to preserve storage.
