# Investigating an alert

Record UTC onset, release, affected signal and actual response. Check the [catalog](../monitoring/alert-catalog.md) and the dashboard over a window that includes onset. Use a trusted local terminal. Never share tokens, environment dumps, customer records or raw log archives.

```sh
sh scripts/status.sh
docker compose logs --since 15m exporter | grep notification
docker compose exec -T alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 alert query
```

## Journey

Read `docker compose logs --tail 8 journey`. Compare the failure stage with proxy availability and SQL readiness. For submission failures inspect the served Studio asset, verify same-origin POST /api/generate and check for a 202, Location and authenticated job read. A healthy /health cannot establish that the browser used the correct URL. Restore a compatible verified release using the [rollback procedure](rollback.md) or deploy a reviewed fix. Confirm fresh tracked checks and a resolved notification.

## Generation

Compare HTTP 5xx, accepted attempts and terminal failures. Trace the server-issued request ID from the response or job event. For example, the [saved failed job](../../evidence/phase-5/trace.txt) links submission, reserve, publish, started, failed and release. The outbox row references the job. Both claim routines fetch its request ID from SQL. The message carries only a job identifier. Publication attempts and processing attempts have separate numbering.

```sh
docker compose logs --no-log-prefix app dispatcher worker | grep -F '8ad88291-0321-42d5-8b8f-8b96bba227a1'
```

That ID belongs to the disposable drill. Substitute a current synthetic request ID. Check for one release on failure. Retry an uncertain submission only with the original key and input. Confirm a new successful settlement with the smoke test after recovery.

## Worker

Compare Redis health, worker service state and expired leases. If an existing worker is stopped and the schema is verified, restart that container. A missing container requires the deployment process. Wait for a fresh pulse and inspect processing progress. Do not purge Redis.

```sh
docker compose ps -a worker
docker start "$(docker compose ps -a -q worker)"
docker compose exec -T worker python -m worker.reconcile
```

## Queue

Compare queue length with processing count, SQL queued jobs and worker age. A growing list with a fresh parent heartbeat can mean busy or blocked children. Review attempt durations and retry events. After recovery verify the backlog drains. Inspect stale work with the [reconciliation procedure](job-reconciliation.md).

## Outbox

Check dispatcher logs for publication_retry, SQL availability and broker reachability. Observe whether the oldest event advances past retry delay. Recover the failed dependency. Allow claims to expire and compare unpublished counts with the dry run before authorizing any recovery. Never manually publish a guessed job.

## Credits

Pause new work if drift is confirmed. Preserve a private backup and inspect candidate jobs against their ledger effects using an authorized local operator. A rejected reservation alone is expected. Never automatically credit a manual-review case. Verify zero mismatches and one correct outcome per job before resuming.

## Telemetry

Check individual target health, exporter source gauges, dispatcher pulse and Alertmanager receiver logs. Revalidate the rule files with the [monitoring checks](monitoring.md). Confirm fresh data and a delivered resolution. If Prometheus or the host itself fails there may be no local notification. Check Docker directly.
