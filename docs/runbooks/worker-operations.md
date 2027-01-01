# Worker operations

Use the [startup procedure](setup.md) first. The setup script applies roles.sql before migration. The SQL role script only creates missing logins. Do not regenerate existing database credentials.

```sh
docker compose ps
docker compose exec -T redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli ping'
docker compose exec -T worker celery -A worker.tasks:celery inspect ping
docker compose logs --tail 50 app dispatcher worker
docker compose exec -T worker python -m worker.reconcile
```

Expect PONG, a Celery response and five healthy services. HTTP health covers the app. Dispatcher health checks loop progress. Worker ping checks Celery control connectivity. None guarantees job success. Compare the job UUID and request_id across JSON events. Startup banners and framework diagnostics can use native formats. Review logs privately.

## Operation and timing

- Redis 7.4.12 Alpine has a named volume, AOF every second, no eviction, password authentication and no host mapping. REDIS_HOST and REDIS_PORT configure broker clients. The bundled server listens internally on 6379. Keep the generated hex password private. Avoid sharing expanded Compose configuration.
- WORKER_CONCURRENCY defaults to two prefork processes. Deploy with `WORKER_CONCURRENCY=2 sh scripts/deploy.sh`. The worker accepts JSON, registers forge.generate explicitly and prefetches one message per slot. It ignores Celery result storage. Runtime delay is randomly 30–90 seconds. Only the test override plus forge_test database and FORGE_MODE=test enable the shorter delay and private Redis fault markers. No HTTP input can turn them on.
- Celery soft and hard limits are 105 and 115 seconds. Compose gives a warm shutdown 130 seconds. Stop the dispatcher first if draining with `docker compose stop dispatcher`, then use `docker compose stop worker`. Resume with `docker compose start worker dispatcher`. Reconcile after forced exits.
- Late acknowledgement means an interrupted task can return to the broker. Worker loss is configured to reject and requeue. Redis visibility is 180 seconds. A lost acknowledgement, reconnection or publisher crash can cause duplicate delivery. An active or terminal job refuses a second claim. Use the internal reconciliation command for expired leases even if the broker redelivers. See [Celery Redis transport](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html).
- A transient simulation error preserves the hold and reschedules through SQL. Jitter is uniform from one second to the lesser of 60 seconds and two to the attempt number. There are three durable processing attempts total. Permanent and exhausted failures release credits. A malformed UUID is ignored. Database errors use up to three Celery retries with jitter. If failure settlement could not commit, the lease and recovery command remain the fallback.
- Redis outage leaves new submissions pending. Bring Redis back and inspect publication_retry followed by published. If SQL is unavailable, restore it before applying recovery. Do not edit the ledger, purge Redis or submit a new key to force progress.

## Testing

`sh scripts/test.sh` runs migrations and pytest on clean real services. `python3 -u scripts/integration.py` is a separate destructive fault rehearsal scoped to its random forge-it project. It uses fictional users, kills the test worker, moves test-only timestamps forward by aging them in SQL, stops the test broker and injects private faults. It also deliberately creates one inconsistent terminal fixture. Cleanup removes the isolated volumes. Never adapt its fault operations to the persistent demo.
