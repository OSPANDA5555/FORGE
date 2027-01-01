# Local FORGE benchmark

Run from the repository root with a local Unix Docker context, the six tagged Phase 10 images (see [override](local.yaml)), upstream images already cached, Python 3.12 and Chrome. The lab uses independent random secrets under ignored .local/forge-perf11 and project-specific volumes. Keep 18111, 13111 and 19111 available on loopback. Do not point the script at another deployment. The original demo can remain running. Do not run overlapping scenarios.

Use a clean scratch checkout for a repeat. Preserve any existing evidence first. The runner refuses to overwrite a scenario. In a scratch copy only, move the evidence aside before creating an empty output directory.

```sh
set -eu
if [ -d evidence/phase-11 ]; then
  mv evidence/phase-11 "$(mktemp -d)/recorded"
fi
mkdir -p evidence/phase-11
python3 -m venv .venv
.venv/bin/python -m pip install -r load_tests/requirements.txt
npm install --prefix .local/perf-browser --no-save playwright-core@1.66.1
export NODE_PATH="$PWD/.local/perf-browser/node_modules"
COMPOSE_PARALLEL_LIMIT=1 sh scripts/security-check.sh regression
sh load_tests/lab.sh up
sh load_tests/lab.sh ps
```

Wait until the existing journey monitor's one startup job completes. It reuses the same idempotency key thereafter. A newly created project can take up to 90 seconds to settle that job. Use the following function in the same shell. Resource and browser observers run independently. On failure review the logs and wait for recovery before retrying. The fixture step can take several minutes before the measured clock starts.

```sh
measure_forge() {
  phase="$1"
  python3 load_tests/sample.py "$phase" &
  sampler=$!
  node load_tests/grafana.cjs "$phase" &
  browser=$!
  .venv/bin/python load_tests/locustfile.py "$phase"
  wait "$sampler"
  wait "$browser"
  .venv/bin/python load_tests/audit.py "$phase" >"evidence/phase-11/$phase/audit.txt"
  .venv/bin/python load_tests/holds.py "$phase"
  python3 load_tests/summarize.py "$phase"
}
.venv/bin/python load_tests/locustfile.py A
.venv/bin/python load_tests/audit.py A
.venv/bin/python load_tests/holds.py A
python3 load_tests/summarize.py A
measure_forge B
sh load_tests/lab.sh baseline
measure_forge C
```

Inspect the baseline and confirm the final queue, processing count, unpublished outbox and reservations are zero. Review the [analysis](../docs/performance/bottleneck-analysis.md) before proceeding. The same two-slot control can be recreated with the baseline command. The optimized command recreates only the worker with four processes. Both reset the shared sequence index. Fresh users receive new allocations and histories, while earlier synthetic rows stay in the database for comparison.

```sh
sh load_tests/lab.sh optimized
measure_forge D
python3 load_tests/report.py
python3 load_tests/charts.py
COMPOSE_PARALLEL_LIMIT=1 sh scripts/security-check.sh regression
sh scripts/security-check.sh repository
sh scripts/security-check.sh secrets
sh load_tests/lab.sh ps
```

After verifying the data, stop the lab with `sh load_tests/lab.sh down`. This preserves the private volumes. Never use a bare Compose command to tear down the demo. See [measurement definitions](../docs/performance/test-methodology.md) and [results](../evidence/phase-11/measurements.md). The entry point uses Locust as a headless library. Conventional Locust CLI overrides are deliberately rejected.

To capture offline tables, run `node load_tests/evidence.cjs` after both ledger audits. Run `sh load_tests/lab.sh monitor` before shutdown to check the live dashboard and rules. The historical run used a separate virtual environment at ../../work/venv11, a locally installed Playwright package, and temporary copies of the same browser scripts beside that package. B's browser observer started during processing. C and D include idle captures.
