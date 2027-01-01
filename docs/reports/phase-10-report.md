# Phase 10 assessment

**Latest local decision — ELIGIBLE for human review.** The 2026-12-31 20:03 UTC run of `sh scripts/security-check.sh all` returned exit code 0 on `src-b21a9d5bdb1ce948`. [Review the final output](../../evidence/phase-10/remediation/pipeline.txt) and [image comparison](../../evidence/phase-10/remediation/comparison.txt). No hosted run or promotion occurred.

| Local container observations | Debian retest | Alpine with installer | Alpine runtime |
|---|---:|---:|---:|
| Critical | 0 | 0 | 0 |
| High | 216 | 4 | 0 |
| Unknown | 92 | 0 | 0 |
| Medium | 448 | 4 | 0 |
| Low | 288 | 4 | 0 |

The new digest-pinned base and targeted APK updates replaced the affected Debian package set. Trivy still identified a bundled setuptools component in the build installer. Removing pip from each final Python target eliminated the remaining observations. The [runtime review](../security/container-security.md) details the trade-offs. No exception or suppression was used.

The final pipeline passed all 74 pytest tests, seven Phase 9 tests, six policy tests, the distributed worker script and the edge check. No tests failed or skipped. The browser launched offline. Gitleaks, pip-audit and npm reported no findings. Bandit retained five medium and two low warnings. Identical build and scan IDs are recorded in [check metadata](../../evidence/phase-10/remediation/checks.json). These results apply to the specific custom arm64 images and advisory snapshot only.

Two earlier attempts on the same runtime passed Trivy and blocked on regression. One recorded only a Python subprocess error. The next stopped during an HTTP read while polling a job after worker restart. The exact underlying exception was not retained. The runner now reports the script name, test lines and exception classes without dumping request data. The successful repeat used the same tests, timeouts and thresholds. Investigate intermittent integration failures if they recur.

## Historical results

**Initial decision — BLOCK.** The local pipeline found high and unclassified container advisories. No waiver was applied. No project commit, remote, hosted workflow execution, branch protection, publication or external deployment was involved. All times in the evidence are UTC from the execution host. The src labels are release content digests.

## Prior acceptance and changes

The baseline passed before edits. The existing scripts ran against disposable local services. The Phase 9 replay made 258 requests with synthetic users and confirmed own access, hidden foreign records, cooldown recovery and unchanged final credits. The previous seven monitoring rules and 39 live queries passed. The studio storage, exposure and infrastructure checks passed.

```sh
python3 -m unittest discover -s security/phase9 -v
sh scripts/test.sh
python3 -u scripts/integration.py
python3 -u scripts/edge-check.py
```

Baseline results were 7 unit tests and 74 pytest passes in 8.80 seconds for pytest. The distributed test recorded four settlements and three releases plus a deliberately inconsistent accounting fixture. The edge script confirmed rejection classifications and log hygiene.

[Initial audit and architecture](../security/devsecops-pipeline.md) explains the CI design. [Dependency review](../security/dependency-audit.md) covers both incomplete early scans and each Bandit warning. [Container review](../security/container-security.md) explains package changes. [Policy](../security/release-gates.md) and [incident response](../runbooks/security-incident-response.md) define ownership and escalation.

## Local reproduction

Install the [prerequisites](../security/devsecops-pipeline.md#local-reproduction). Use a fresh local checkout with sufficient Docker storage. Check each result independently against [evidence](../../evidence/phase-10/).

```sh
actionlint .github/workflows/devsecops.yml
python3 -m unittest discover -s security/ci -v
sh scripts/security-check.sh all
```

A blocking result returns 1. Check the current .security-reports/gate.json and per-check timestamps. Review affected package versions and exact image IDs. To repeat the rule assertions with a local promtool binary, run these commands from the repository root.

```sh
rules=$(mktemp -d)
cp monitoring/alerts.yml security/ci/alerts-test.yml "$rules/"
(cd "$rules" && promtool check rules alerts.yml && promtool test rules alerts-test.yml)
```

## Validation and limitations

Actionlint 1.7.12 accepted the workflow. The hosted Linux installer URLs and hashes were compared with published release metadata. The hosted installer has not run. Promtool 3.13.7 accepted nine rules. Both the local binary and container fallback passed synthetic tests for pending, firing and resolution of two new warnings. These tests do not verify live notification delivery. See the [alert catalog](../monitoring/alert-catalog.md) for tuning and Phase 12 validation.

Six policy tests passed. Separate disposable tests passed failure, skipped, cancelled and clean result maps through the actual gate entry point. Gitleaks rejected a fictional history-only marker after its removal from a temporary repository. That repository was discarded. Its hash in policy evidence does not identify FORGE. The real project currently has zero commits. The Gitleaks result covers Git candidates only.

## Operational incident

Docker storage became read-only during a disposable rehearsal with roughly 1.1 GiB of host space free. Docker Desktop was restarted with permission. Two subsequent browser checks failed, including a delayed retry. Chromium segfaulted even on a version query. The same reported package version had a different binary checksum from the working demo and apk audit flagged changed libraries. Storage corruption is plausible but its cause is unconfirmed. The intermediate image was rejected despite a clean Trivy result. The Dockerfile now installs browser and targeted Alpine updates together in a fresh layer. The pipeline also launches Chromium with Playwright and no networking before accepting a build manifest.

## Scanner and release results

The first complete run on src-2de6372ad4a11044 blocked on 1,117 image observations, including 251 high. The intermediate src-2ca02aea3c8356c6 run also blocked and failed the separate browser rehearsal. On src-c9702eeab63d051b, the combined command passed repository, secrets, dependency, static policy and regression checks, then blocked when Docker failed to commit a snapshot with an I/O error. After starting Docker Desktop again, the following individual checks retried the failed stage on the same source.

```sh
sh scripts/security-check.sh build
sh scripts/security-check.sh containers
```

All six targets built. Chromium launched offline and its SHA-256 matched the original working binary. Trivy completed with a policy block. The original failed gate and retry output are preserved separately. The source and image comparisons are in [local evidence](../../evidence/phase-10/README.md).

| Local check | Result |
|---|---|
| Gitleaks 8.30.1 | No candidate matches. Project history unavailable |
| pip-audit 2.10.1 and npm 11.19.0 | 37 plus 15 Python pins and one Node dependency, zero reported advisories |
| Bandit 1.9.4 | 5 medium, 2 low, warning |
| Regression | 74 pytest, 7 Phase 9 and 6 policy tests passed. Zero failures or skips. Distributed and edge scripts passed |
| Trivy 0.77.0 | 0 critical, 216 high, 448 medium, 288 low, 92 unknown. Exit 1 from policy wrapper |
| Original decision | Blocked, no exception |

The original Debian retest’s 1,044 image observations represent 152 distinct IDs. All four Python targets had 54 high, 112 medium, 72 low and 23 unknown each. No high finding listed a fix. Proxy and journey returned zero observations after remediation. These are local arm64 results. Hosted amd64 results may differ. Review the [findings register](../security/findings-register.md) before any promotion. No later phase was started.

## Recovery and final evidence review

An isolated setup and monitoring retest passed on the rebuilt release. The job succeeded, settled once and left 90 available credits. The browser completed three tracked attempts. All nine rules were healthy and 39 live PromQL queries passed. See the [sanitized sample](../../evidence/phase-10/smoke.txt). Earlier attempts never reached the optional extended alert fault, rollback and restart drills. These drills were not reverified here. The original demo was not upgraded. Free host storage was low during testing. No images or shared volumes were pruned.

To reproduce the monitoring retest, use a new disposable source copy with the project name and ports below unused. The local scripts generate synthetic configuration. Remove only this scratch project's resources when finished.

```sh
export COMPOSE_PROJECT_NAME=forge-rehearsal10 FORGE_DB=forge_test FORGE_PORT=18085
export GRAFANA_PORT=13005 SIMULATION_MAX=30
export COMPOSE_FILE=compose.yaml:infrastructure/test.yaml:infrastructure/observability-test.yaml
sh scripts/setup.sh
sleep 25
python3 scripts/monitoring-check.py
docker compose down -v
```

After collecting evidence, Gitleaks flagged the API image tag five times, then the adjacent image IDs twice during formatting. The matched fields were checked against build metadata. Listing the full ID first and keeping the source digest separate cleared the false positives. No ignore rule was added. The policy reevaluation used results for the same source digest with the retried container stage. It was a local evaluation, not a hosted run.

## Post-remediation deployment verification

Two attempts at normal parallel startup returned unhealthy status, once for the API and once for the exporter. A fresh, isolated project with serial Compose operations passed. This suggests sensitivity to local conditions without establishing a root cause. Use the earlier disposable-copy procedure with a fresh project name, set COMPOSE_PARALLEL_LIMIT=1 for setup and allow 50 seconds before monitoring verification. This is a rehearsal setting only. No health check was disabled.

The final synthetic job succeeded in 4.07 seconds. Foreign access returned 404 and one settlement left 90 total, 0 reserved and 90 available. The monitor tracked three browser journeys. All nine rules were healthy and 39 live PromQL queries passed. [View the retest](../../evidence/phase-10/remediation/smoke.txt). The scratch project was torn down. Production release, remote execution and Phase 11 remain outside this work.

## Existing local deployment · subsequent update

On 31 December 2026 the existing FORGE demo was updated to src-b21a9d5bdb1ce948 using the six exact scanned images. The earlier statements about no deployment describe pipeline and rehearsal activity. [Local deployment evidence](../../evidence/phase-10/deployment/README.md) records the subsequent manual promotion, backup test, image IDs and verification commands.

At 20:10 UTC all 12 long-running services were healthy with zero recorded restarts. The migration exited 0 at schema 0004. The original PostgreSQL volume remained attached. A synthetic job completed in 44.6 seconds and settled once. Foreign access returned 404. All four monitoring targets were up, 39 dashboard queries passed, nine rules were healthy and there were zero active alerts, queued jobs or credit invariant violations. At promotion time the missing previous migration image and changed monitoring digest blocked rollback. See the subsequent recovery assessment below. No remote deployment or Phase 11 work occurred.

## Rollback assessment · 1 January 2027 UTC

The previous tooling treated a missing one-shot migration image and changed monitoring files as blockers even for schema-compatible releases. The updated release scripts retain five runtime images and release-specific monitoring mounts. Forward deployments still require migrations. Rollback checks successful smoke history, runtime identity, file integrity, ordered Compose inputs and live schema before switching. See the [operator procedure](../runbooks/rollback.md).

The existing demo passed preflight for `src-d07ffb30288d3cf3` after private capture from matching sources. The remediated demo remained on `src-b21a9d5bdb1ce948`. Its 12 services and infrastructure checks passed. The earlier release has historical package findings and was never activated in this exercise.

In the disposable project we removed the baseline migration tag and changed the studio generation call and monitoring rules. Candidate `src-3e497ac8655d1b27` failed the relative API path check. Automatic recovery restored `src-b21a9d5bdb1ce948`. A new synthetic job succeeded in 6.6 seconds with one settlement and 90 available credits. The rejected deploy returned nonzero. No database downgrade was performed.

Corrected candidate `src-aa8d7cf80f6fa0e3` passed. We removed the unused baseline proxy tag and ran manual rollback. Archive loading restored the tag and the recovered job test completed in 4.2 seconds with one settlement. Both recoveries verified the original job, database container, schema, served JavaScript, mounted rules and runtime image IDs. All 12 isolated services were healthy, four scrape targets were up, 39 live queries passed and nine rules were healthy.

The developer checks were `python3 -m unittest discover -s security/ci -v` (15 passed) and `python3 -m unittest discover -s security/phase9 -v` (7 passed). In the test copy we ran `sh scripts/setup.sh`, `python3 -u scripts/rollback-test.py`, `sh scripts/status.sh` and `python3 scripts/monitoring-check.py`. On the demo we ran `python3 scripts/release.py rollback-check`, `sh scripts/status.sh` and `python3 scripts/infra-check.py`. [Evidence and interruptions](../../evidence/phase-10/rollback/README.md) include the event sequence and sanitized logs.

The change covers compatible application releases on a trusted local host. It cannot reverse database mutations, handle a host outage or authorize use of vulnerable images. The earlier full pipeline results remain historical. This targeted exercise did not rerun the entire pipeline or initiate Phase 11.
