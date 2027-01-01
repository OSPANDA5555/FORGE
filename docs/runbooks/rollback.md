# Local FORGE rollback and recovery

## Operator checks

Run from the project root using the same Compose project, Compose files, credentials and database as the verified release.

```sh
sh scripts/status.sh
python3 scripts/release.py rollback-check
```

The check verifies the previous release's successful smoke history, live schema 0004, ordered Compose file names and hashes, archived monitoring files, runtime archive and five exact Docker image IDs. It may load missing runtime tags from the local archive. It never switches services. Check release security status separately. An earlier release may have known advisories. Prefer the remediated release for normal operation.

To switch deliberately, stop new submissions and inspect queued work first. Confirm both releases support the same task payload, SQL routines and lease protocol. Preserve a tested backup. Then run the following commands.

```sh
COMPOSE_PARALLEL_LIMIT=1 sh scripts/rollback.sh
sh scripts/status.sh
python3 scripts/infra-check.py
python3 scripts/http-check.py
```

A successful switch runs readiness and an end-to-end synthetic generation through the proxy. This adds two synthetic users and a job. It checks authorization, settlement and ledger entries. Confirm monitoring data and rule health. If the checkout's Grafana dashboard differs from the restored one, compare the live dashboard against the target snapshot before running checkout-specific dashboard checks.

## Automatic recovery

Before switching a new release, the deploy command checks that the current verified release can be restored. A failed service rollout or failed smoke test after switching triggers one automatic attempt to restore that verified release under the deployment lock. It records the candidate failure, restores runtime images and monitoring mounts, then repeats health and smoke checks. The original deploy exits nonzero even when recovery succeeds. Read both events in .local/PROJECT/history.jsonl. State records current and verified separately. A failed candidate never becomes a verified rollback target.

There is no automatic switch before the service rollout, on first setup without a baseline, on a same-version restart, after a process or host crash, or recursively during recovery. If recovery fails, pause promotion, inspect live service IDs and health, and reconcile the local history and state before retrying. Never edit a manifest to bypass a mismatch. Application rollback does not undo data changes, execute Alembic, downgrade schema, purge Redis or restore a database. A database restore requires an independent decision. A matching schema number alone cannot guarantee semantic compatibility.

## Retained material

Each project keeps private files in .local/PROJECT/rollback/RELEASE. Protect this directory and keep it out of Git and the Docker build context. The Docker archive contains API, queue, proxy, exporter and journey images. Worker and dispatcher use the same queue image. A missing migration image does not block rollback because migrations are forward-only. Deployments still require the migration image. The archive excludes data volumes, rendered Compose configuration and the local environment file. Images and monitoring files may still be sensitive.

Deployment mounts versioned copies of Prometheus settings, rules, Alertmanager configuration, Grafana provisioning and dashboard files using a generated Compose override. The checkout is left unchanged. A changed Compose definition or override file blocks switching. The archive and monitoring hashes detect corruption within a trusted local host. They do not authenticate a maliciously rewritten manifest. Preserve the current and previous snapshots and their history. Each snapshot can require hundreds of megabytes. Keep sufficient disk space and avoid pruning during rollout.

For legacy releases without snapshots, use a trusted historical source directory. The version, old configuration digest, Compose file, successful history and runtime image IDs must match before capture. No migration image is needed for this operation.

```sh
python3 scripts/release.py capture "$VERIFIED_RELEASE" "$MATCHING_SOURCE_DIRECTORY"
```

## Isolated rehearsal

Use a fresh project name, unused ports and Docker Desktop. Provide a private scratch directory and preserve source file modes so non-root services can read the build inputs. Never reuse the main project's .env, volumes or .local directory. The following cleanup targets only the newly created rehearsal.

```sh
(
  set -eu
  export COMPOSE_PROJECT_NAME="forge-rehearsal-$(openssl rand -hex 6)"
  export FORGE_PORT=18110 GRAFANA_PORT=13110 FORGE_DB=forge_test
  export SIMULATION_MAX=30 COMPOSE_PARALLEL_LIMIT=1
  export COMPOSE_FILE=compose.yaml:infrastructure/test.yaml
  copy=$(mktemp -d)
  git ls-files --cached --others --exclude-standard -z | tar --null -T - -cf - | tar -C "$copy" -xpf -
  cd "$copy"
  sh scripts/setup.sh
  python3 -u scripts/rollback-test.py
  python3 scripts/monitoring-check.py
  python3 scripts/infra-check.py
  docker compose down -v
)
```

The test removes only dedicated rehearsal tags. It changes the copied studio and a rule comment, expects an automatic recovery after a rejected candidate, promotes a corrected candidate and tests manual rollback after removing the unused baseline proxy tag. It compares runtime IDs, the served studio, actual mounted rules, database container, schema and an existing job. Keep failed rehearsal logs private. After review discard the disposable copy including its local secrets and snapshots.
