# Run and verify local monitoring

Use a trusted machine with Docker Compose, Python 3.9+, a POSIX shell and OpenSSL. Start from the FORGE repository root. Leave 8000 and 3000 free on loopback. First builds fetch pinned public images and packages. No paid provider, external testing or notification account is needed.

```sh
sh scripts/setup.sh
sh scripts/status.sh
python3 scripts/infra-check.py
python3 scripts/monitoring-check.py
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose exec -T prometheus promtool check rules /etc/prometheus/alerts.yml
docker compose exec -T alertmanager amtool check-config /etc/alertmanager/alertmanager.yml
docker compose exec -T prometheus promtool query instant http://localhost:9090 'up'
docker compose exec -T alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 alert query
docker compose logs --tail 5 journey
```

1. Open [Grafana](http://127.0.0.1:3000/d/forge-ops/forge-operational-overview) and sign in as **operator**. Copy only GF_SECURITY_ADMIN_PASSWORD from the private .env in a trusted editor. Never paste it into chat or a screenshot. The value initializes the persistent Grafana volume once. Changing .env alone cannot rotate an existing login. The automated verifier assumes the provisioned local operator still uses that value.
2. Check **FORGE - Operational Overview**, UTC, last 10 minutes and five-second refresh. Provisioning loads the read-only dashboard and the FORGE Prometheus proxy data source. Edit JSON in version control and deploy. A mount or rule change can require restarting monitoring services. Deploy tooling hashes the mounted configuration for service recreation and rollback compatibility.
3. Confirm four targets, recent successful journey logs, worker heartbeat under 12 seconds and zero invariant violations. Run `sh scripts/smoke-test.sh` for a fresh fictional job. Look for queue activity, terminal success and settlement. Very short activity can occur entirely between samples. No terminal jobs in a window should leave percentage and duration panels empty.
4. Run `sh scripts/test.sh` and `python3 -u scripts/integration.py`. Both use isolated projects. Do not inject faults into the main application. See [response steps](alert-response.md) and [evidence](../../evidence/phase-5/README.md).
5. Record your date, release, observed values and differences independently. Use `docker compose down` without volume deletion to stop the main stack. Resume via the setup script.

## Reproduce controlled incidents

Use a new temporary source copy. The name forge-rehearsal5 and ports 18085, 13005 and 19095 must be unused. Verify with `docker compose ls -a` and `docker volume ls` first. The extra override temporarily binds Prometheus to IPv4 loopback only for local evidence collection. This rehearsal accepts three-second simulations and private fault markers only in forge_test. Use this subshell once from the original repository.

```sh
(
  set -eu
  copy=$(mktemp -d)
  git ls-files --cached --others --exclude-standard -z | tar --null -T - -cf - | tar -C "$copy" -xf -
  cd "$copy"
  export COMPOSE_PROJECT_NAME=forge-rehearsal5 FORGE_DB=forge_test FORGE_PORT=18085
  export GRAFANA_PORT=13005 SIMULATION_MAX=30
  export COMPOSE_FILE=compose.yaml:infrastructure/test.yaml:infrastructure/observability-test.yaml
  sh scripts/setup.sh
  python3 scripts/monitoring-check.py
  python3 -u scripts/alert-test.py
  python3 scripts/monitoring-check.py
  docker compose logs --no-log-prefix exporter | grep notification
  docker compose down -v
)
```

During the drill visit [targets](http://127.0.0.1:19095/targets), [alerts](http://127.0.0.1:19095/alerts) and [rehearsal Grafana](http://127.0.0.1:13005) with the temporary copy's credentials. Capture your own observations before the subshell cleans up. The test submits one normal job, stops one worker, prepares four failed attempts, restarts that same worker and switches only the copied proxy to a bad generation path. It saves and restores the frontend in finally blocks. The timer starts before the proxy switch. The script polls the live alert API once per second. Metrics and alert evaluations are sampled independently of that poll.

If interrupted, recover in the same copy with the same exported settings. Check that frontend/studio.js is original, rerun setup and inspect worker and proxy health. Never use down -v on the main project. The temporary copy contains private generated credentials. Keep it private and dispose of it according to local practice.

## Monitoring security review

Only Studio and Grafana publish main host ports. Neither /metrics nor /ready is allowed through Nginx. The separate API listener and exporter rely on Docker network access control. Prometheus and Alertmanager are unauthenticated internally. Other containers on shared networks may read aggregates or interact with internal control surfaces. Treat all such workloads and Docker operators as trusted. The Grafana operator has data-source query privileges. Anonymous access and signup are disabled. HTTP provides no protection on an untrusted network.

No service mounts the Docker socket. Monitoring processes are non-root, with dropped capabilities, no new privileges, read-only roots and narrow writable storage. The local receiver emits only known alert names and states and has no external notification path. It has no sender authentication, so corroborate notifications against Prometheus. Review sampled logs privately, including framework and database error logs. Redaction checks cover tested paths, not arbitrary future library output. The browser probe has one dedicated synthetic account. Protect its password and avoid submitting manually with that account.
