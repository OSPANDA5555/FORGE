# Edge security operations

Use this procedure only on your own loopback FORGE environment. Run from the directory containing compose.yaml with Docker Desktop, Python 3 and OpenSSL. Use synthetic accounts only. No raw configuration, credentials, database dumps or authorization headers belong in evidence.

## Start and verify

```sh
sh scripts/setup.sh
sh scripts/status.sh
docker compose exec -T proxy nginx -t
docker compose exec -T app python - < scripts/inspect-fixtures.py
python3 scripts/http-check.py
python3 scripts/infra-check.py
python3 scripts/monitoring-check.py
python3 scripts/exposure-check.py
```

Setup appends a generated LIMIT_PASSWORD if missing, preserving prior private values. Do not copy .env.example over a working .env. The setup smoke creates two fictional accounts and completes one simulation. For an existing installation with prepared configuration use sh scripts/deploy.sh. The edge image, API code and provisioned dashboard contribute to the deployment version. SQL remains at 0004. A previous release with different Compose topology or provisioning cannot be restored by simple image rollback. Follow the [rollback runbook](rollback.md) for matching versions.

Only Studio and Grafana should publish loopback bindings. An internal 6379/tcp in Compose output is a container port. The infrastructure check verifies the actual bindings, admission connectivity and broker isolation.

## Repeat the controlled tests

```sh
sh scripts/test.sh
python3 -u scripts/integration.py
python3 -u scripts/edge-check.py
NODE_PATH=../../work/node_modules node scripts/studio-check.cjs
```

The first three commands allocate separate temporary projects with generated credentials and remove their own volumes on exit. The final command uses local Chrome and playwright-core. Adjust NODE_PATH if installed elsewhere. The edge check does not start a worker so pending jobs remain stable during quota assertions. It stops only its disposable limits service. Wait for the 31-second expiry check. A 422 on the intentionally incomplete form after the cooldown means validation is reachable again. Use the [earlier rehearsal procedure](database-security.md#historical-regression-drills) separately for rollback, dependency restarts and existing alert drills.

## Inspect live metrics

Open [Grafana](http://127.0.0.1:3000/d/forge-ops/forge-operational-overview) with the private local operator account. Scroll to the final three Security panels. For an optional bounded check on the default local demo, ensure nobody else is trying to sign in, then run the following once.

```sh
python3 -u scripts/edge-check.py --demo
```

This sends one missing-auth request, one inert markup fixture, fourteen incomplete login forms and one recovery check. It creates no account or job. It briefly consumes the shared address budget. The three panels should reflect the edge, inspection and authentication decisions after scraping. Compare the counter changes with the returned codes. If the marker count is missing, check that the proxy was recreated with the current app, examine sanitized proxy events privately and verify the UDP listener. Never publish metrics or UDP ports to debug them.

## Troubleshooting

- For a 429 inspect the reason in local logs. Wait at least Retry-After seconds. An active-job rejection also needs an outstanding job to finish. Retain the same key and prompt when retrying an uncertain submission.
- For 503 on generation with successful reads, check limits health, memory pressure and configuration agreement with the app. Use `docker compose ps limits app`. Restore the service before retrying. Do not bypass the check. A restart clears these counters and must not be used to reset a user's limit.
- For unexpected 403 compare the rule name to a minimal synthetic reproduction. Follow the [false-positive process](../security/waf-configuration.md). Avoid submitting real content.
- Change ACTIVE_JOB_LIMIT only within 1–10. Recreate the application through deployment and verify that the running configuration matches your intent. Changing an environment value can leave an identical source tag. The automated default quota tests assume 5.
- For queue pressure inspect the backlog, worker heartbeat, processing age and reconciliation candidates. Preserve existing credit reservations. Do not delete queue state or clear the ledger.
