#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export COMPOSE_PROJECT_NAME=forge-perf11 FORGE_DB=forge_test FORGE_PORT=18111 GRAFANA_PORT=13111
export SIMULATION_MIN=30 SIMULATION_MAX=90 COMPOSE_PARALLEL_LIMIT=1
export COMPOSE_FILE=compose.yaml:load_tests/local.yaml
unset DOCKER_HOST DOCKER_CONTEXT
case "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" in unix://*) ;; *) exit 1;; esac
private=.local/forge-perf11
mkdir -p -m 700 "$private"
if [ ! -f "$private/.env" ]; then (cd "$private"; python3 ../../scripts/setup.py); fi
dc() { docker compose --env-file "$private/.env" "$@"; }
case "$1" in
  up) export WORKER_CONCURRENCY=2
      dc up -d --wait --wait-timeout 240 --no-build --pull never
      ;;
  baseline|optimized)
      active=$(dc exec -T db psql -X -U postgres -d forge_test -Atc "select count(*) from jobs where status in ('PENDING','QUEUED','PROCESSING')")
      [ "$active" = 0 ] || { echo 'Drain active jobs first'; exit 1; }
      WORKER_CONCURRENCY=2
      if [ "$1" = optimized ]; then WORKER_CONCURRENCY=4; fi
      export WORKER_CONCURRENCY COMPOSE_FILE="$COMPOSE_FILE:load_tests/replay.yaml"
      dc up -d --no-build --pull never --wait --no-deps --force-recreate worker ;;
  monitor) COMPOSE_ENV_FILES="$private/.env" python3 scripts/monitoring-check.py ;;
  down) dc down ;;
  target) dc port proxy 8080 ;;
  ps) dc ps --format '{{.Service}} {{.Health}}' ;;
  sql) dc exec -T db psql -X -v ON_ERROR_STOP=1 -U postgres -d forge_test -At -c "BEGIN READ ONLY; $2; COMMIT" -q ;;
  *) exit 2 ;;
esac
