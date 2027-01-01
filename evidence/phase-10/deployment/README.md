# Phase 10 · existing local FORGE deployment

On 31 December 2026 UTC, the existing Compose project `forge` moved from `src-d07ffb30288d3cf3` to `src-b21a9d5bdb1ce948`. This evidence comes from the local demo on port 8000. The [earlier rehearsal](../remediation/README.md) used a disposable project on a different port.

| Evidence | Scope |
|---|---|
| [Service health](health.png) · [text](health.txt) · [IDs](services.json) | Twelve healthy services and one successful one-shot migration. Local image IDs matched the [scan manifest](../remediation/checks.json). Worker and dispatcher share the queue image. Upstream references matched Compose digests. |
| [Rollout](rollout.png) · [text](rollout.txt) | Preflight counts, private backup restore check, migration and real-time synthetic job. The job UUID was omitted. |
| [Monitoring](monitoring.png) · [text](monitoring.txt) · [queries](queries.txt) | Fresh Prometheus readings, dashboard queries, alert rules and three tracked browser checks |
| [HTTP checks](http.txt) · [Infrastructure](infrastructure.txt) | Public routes, headers, scoped credentials, networks, process privileges, storage controls and sampled logs |

The local promotion used a temporary copy of scripts/release.py with only its build step replaced by checks of the gate, source digest, scan manifest and Docker IDs followed by local tagging. Compose startup used COMPOSE_PARALLEL_LIMIT=1. No rebuild or registry push occurred. The standard deployment ran Alembic and the smoke test. The old stopped migration container was also recreated with the same verified migration image, which completed again at schema 0004. The release state records the successful deployment. No application or release-script changes were required.

The original forge_data volume was retained. Before rollout, the private backup restored to an isolated database with zero accounting inconsistencies. The scratch database was removed. The backup is outside the evidence and ignored by Git. The smoke check added two fictional users, one completed job and four ledger rows, including both initial allocations. Earlier rows were retained by the deployment. Screenshots render the adjacent sanitized local output in Chrome.

**At deployment time** the previous migration image was absent and the monitoring digest had changed. The old tooling blocked rollback. The [subsequent recovery work](../rollback/README.md) restored preflight compatibility without reverting this demo.

## Repeat the read-only checks

Run from the FORGE repository root. These commands leave the synthetic user and job counts unchanged apart from any independent activity.

```sh
export FORGE_VERSION=src-b21a9d5bdb1ce948
sh scripts/status.sh
docker compose ps -a
python3 scripts/infra-check.py
python3 scripts/http-check.py
python3 scripts/monitoring-check.py
```

Compare the image IDs from `docker inspect --format '{{.Name}} {{.Image}}' $(docker compose ps -aq)` with services.json. A later release will have different IDs. The one-shot migrate service should show exit code 0. Health observations are point-in-time checks.
