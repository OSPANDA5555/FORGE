#!/bin/sh
# Use a fresh project and credentials, never the demo volume.
set -eu
export FORGE_DB=forge_test
for name in LIMIT_PASSWORD MONITOR_PASSWORD OBSERVER_PASSWORD GF_SECURITY_ADMIN_PASSWORD JOURNEY_PASSWORD REDIS_PASSWORD WORKER_PASSWORD DISPATCH_PASSWORD JWT_SECRET APP_PASSWORD MIGRATION_PASSWORD POSTGRES_PASSWORD; do
    export "$name=$(openssl rand -hex 32)"
done
project="forge-test-$(openssl rand -hex 8)"
compose() { docker compose -p "$project" --profile test "$@"; }
trap 'compose down -v' EXIT
compose up -d --wait db redis limits
compose build migrate tests
compose run --rm migrate
# Only this empty, generated test database is downgraded.
compose run --rm migrate alembic downgrade base
compose run --rm migrate alembic upgrade head
compose run --rm migrate alembic upgrade head
compose run --rm migrate alembic current
compose run --rm tests
