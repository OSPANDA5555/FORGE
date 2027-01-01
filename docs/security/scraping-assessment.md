# Controlled local assessment

## Authorization and stop conditions

Measure how much synthetic content a single ordinary browser-equivalent client can read and whether private access, costs, pagination and monitoring behave as intended. Only the temporary forge-audit9 project on IPv4 loopback port 18089 is authorized for this harness. Grafana is read separately at 127.0.0.1 port 13009. One private Prometheus query before and one after the run use the existing exporter container. No third-party target, live demo database, discovery, guessing, evasion, identity rotation or external extraction is authorized.

[assessment.py](../../security/phase9/assessment.py) accepts no options, URLs or credentials. It requires the specific Compose project, test database, local Unix Docker context, fixed proxy binding and runtime test database setting. HTTPConnection uses a literal address, ignores environment HTTP proxies and never follows redirects. Only enumerated paths and job IDs issued during this run are allowed. The two identities have separate fixed roles in the scenario. All rapid reads use A.

- At most 300 application requests in 100 seconds including setup verification, one outstanding request, four-second socket timeout and 128 KiB response ceiling. These limits apply to the measured harness. Historical suites, monitoring, screenshot capture and operator setup are separate.
- Stop on an unexpected status including any redirect or 5xx, timeout, connection error, over-budget request, unexpected fields, foreign records, inconsistent accounting, failure to complete within ten polling cycles or missing expected protection. No automatic retry loop. Preserve sanitized partial rows and investigate before a new run.
- Two random example.com accounts and one fictional scene produce five jobs for A and one for B. Credentials and returned records remain in memory. Only the count, normalized route, timestamps, status, elapsed time, payload bytes and retry interval are saved. No customer data, tokens or raw bodies enter the CSV.

## Method

The baseline uses the same protected release as the burst. Compare GET /api/jobs?limit=1 using the same owner, dataset and route. Five ordinary reads pause 250 ms each, eight paced reads pause 20 ms, then a single finite sequence of 155 requests runs serially without added pauses. The pace includes response time. Wait for the indicated cooldown plus 200 ms before three recovery reads. Separate tests cover activity near the 12-attempt authenticated boundary and a replay after 31 seconds.

HTTP timing measures monotonic time from request send through complete body read. Bytes exclude headers. The histogram in Prometheus measures API processing until response headers, with other traffic included. Jobs and credit entries are counted on each appearance. The burst repeatedly requested one already authorized record. No bulk dataset was retained.

## Independent verification

Use a trusted local Docker Desktop with no Docker host/context overrides or exported service credentials. From the repository root use a fresh private temporary directory. Ensure the two ports and the project name are unused. This sequence keeps real configuration out of the copy. It never tears down the main deployment.

```sh
set -eu
root=$PWD
python3 -m unittest discover -s security/phase9 -v
copy=$(mktemp -d)
git ls-files --cached --others --exclude-standard -z | tar --null -T - -cf - | tar -C "$copy" -xf -
cd "$copy"
export COMPOSE_PROJECT_NAME=forge-audit9 FORGE_DB=forge_test FORGE_PORT=18089 GRAFANA_PORT=13009 COMPOSE_FILE=compose.yaml:infrastructure/test.yaml
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
test -z "$(docker ps -aq --filter label=com.docker.compose.project=forge-audit9)"
test -z "$(docker volume ls -q --filter name=forge-audit9)"
sh scripts/setup.sh
python3 scripts/monitoring-check.py
python3 "$root/security/phase9/observe.py" before > before.txt
python3 -u "$root/security/phase9/assessment.py" > outcomes.txt
sleep 8
python3 -u "$root/security/phase9/observe.py" after > after.txt
python3 "$root/security/phase9/report.py" > results.md
cat outcomes.txt after.txt
```

Review the security panels immediately in the [isolated dashboard](http://127.0.0.1:13009/d/forge-ops/forge-operational-overview) with the private operator credential generated in the copy. Record your own UTC interval and compare counter increases rather than absolute totals. Local timing affects burst counts. If the fixed sequence cannot reach the threshold, report the inconclusive result. Do not raise the cap to force a result.

In the same shell and copy, verify the proxy binding again and remove only the disposable project.

```sh
test "$COMPOSE_PROJECT_NAME" = forge-audit9
test "$(docker compose port proxy 8080)" = 127.0.0.1:18089
docker compose down -v
```

Keep the temporary configuration private and dispose of the copy after reviewing your evidence. The harness writes new files exclusively and will not replace a previous measurements.csv.
