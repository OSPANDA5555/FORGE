# Local deployment

```sh
sh scripts/status.sh
python3 scripts/backup.py
sh scripts/deploy.sh
sh scripts/status.sh
python3 scripts/infra-check.py
```

The deploy command includes a complete smoke test. Run `sh scripts/smoke-test.sh` to repeat it. Each smoke creates two synthetic accounts and spends 10 demonstration credits on one mock job. The polling deadline is 180 seconds. A long backlog can fail this check even when a job later succeeds. Inspect history before retrying.

## Images

The Dockerfile defines a pinned Python Alpine base, separate queue dependencies, a test-only target, a migration target, API, shared worker/dispatcher, Nginx Alpine slim, state exporter and Node/Chromium journey. Docker builds install pinned wheels before copying changing source. The queue target copies worker code and the logging helper. Migration and test files stay outside the app runtime. Existing direct API asset routes remain for regression compatibility, but Nginx serves the browser assets. Code is root-owned and read-only to runtime users. The build allowlist excludes .env, Git, archives and evidence.

The repository had no commit at handoff. The tag is src- plus 16 hexadecimal characters from a SHA-256 digest over relative names and contents of the Dockerfile, ignore file, Compose spec, Alembic files, dependency lists, runtime Python files, frontend, monitoring code and provisioning, bootstrap SQL and proxy config. Documentation, test results, secrets and local state do not affect it. This identifies build inputs, not a cryptographic provenance guarantee. Compare independent builds with `python3 scripts/compare-images.py forge-rehearsal4` when both projects have built the same tag. The check compares image layers, selected file hashes, Python importlib.metadata distribution inventory and runtime configuration excluding the Compose project label. A shared build cache and platform limit what the comparison establishes.

## Release mechanics

1. The script checks effective settings, serializes changes with a POSIX lock and selects the tagged images. A known release is reused only if its recorded IDs still match.
2. Start db and redis with health gates. Existing named volumes remain. The bootstrap roles script is idempotent. Apply reviewed Alembic upgrades and require the expected schema head. The current supported schema is 0004. Review future migrations before updating that constant.
3. Record the candidate and retain the verified release as fallback. Start the API, worker and dispatcher, then the proxy and monitoring services. Dependencies are explicitly gated by the script. Requests can briefly fail during replacement. This is a single-host deployment.
4. Probe internal readiness, public liveness, private route rejection, 32 KiB request limit, relative API paths in deployed assets, registration, authentication, credit reads, 202 submission, foreign 404, success and exactly one settlement. Promote only on success.
5. Check .local/PROJECT/state.json, history.jsonl and per-version image manifests. A current field can identify a candidate during a failed rollout. The verified field and live docker compose ps output are authoritative for validation and actual containers respectively. Do not delete local manifests or prune rollback images. When a different candidate fails during startup or smoke testing, the script attempts one [automatic rollback](rollback.md) to the current verified release. The failed deployment still exits nonzero. Inspect both history events before retrying.

Nginx and API code use same-origin paths. The smoke suite reads the served JS and rejects the fictional incident's absolute localhost API URL before sending credentials. See [monitoring](monitoring.md) for continuous verification. Runtime snapshots are private to this Compose project. Keep them with the manifests. Changes to monitoring files take effect through a new deployment.
