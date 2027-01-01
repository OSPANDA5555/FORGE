# Phase 10 Python image remediation

The starting point is the [previous retest](../after.csv) for src-c9702eeab63d051b. Four Python targets accounted for all 216 high and 92 unclassified observations. Per target there were 54 high and 23 unclassified observations. The earlier release remains blocked. The first follow-up was src-eaa0c46e552e47ee. The final candidate is src-b21a9d5bdb1ce948.

The [unpatched candidate](candidate.txt) is the official Python 3.12 Alpine image before any FORGE layers. The local scanner identified BusyBox, SQLite, Kerberos and pip advisories. The Dockerfile requires reviewed minimum Alpine package revisions and a hash-verified pip 26.3.1 wheel. Existing application requirements, proxy, journey, admission policy and severity thresholds are unchanged.

The [offline results](offline.txt) cover the two advisory audits, Bandit and the 13 unit tests that run independently of Docker. They do not establish application compatibility. The original dependency check in a memory-backed container completed all four pip checks and imported the binary PostgreSQL adapter. Docker then reported read-only metadata while finishing the container. A trial build also encountered read-only BuildKit metadata. Treat those attempts as incomplete.

The [intermediate pipeline](intermediate/pipeline.txt) passed the regression tests and blocked on the scanner results. The [intermediate package versions](versions.txt) come from the synthetic deployment before removing the installer. The [intermediate report](intermediate/checks.json) includes all 12 observations across four targets. Trivy identified setuptools via SBOM metadata. A disposable API trial without pip retained 38 OS packages and 30 Python distributions in Trivy's inventory and returned zero observations.

A concurrent deployment passed the application smoke test but failed the live forge_journey_success assertion. A second intermediate deployment reported missing journey and exporter tags after Compose reported their builds complete. The cause of the missing tags was not established. The [intermediate excerpts](intermediate/deployment.txt) record these failures separately.

## Final candidate

The runtime digest is src-b21a9d5bdb1ce948. [First blocked run](blocked/pipeline.txt) and [second blocked run](blocked/second.txt) both passed container checks but failed regression. The second trace reached the URL read while checking a job after worker restart. No root cause was confirmed. The scripts now emit sanitized diagnostic locations. The same mandatory tests passed on the final run.

* [Complete local pipeline](pipeline.txt) · [Screenshot](pipeline.png)
* [Before and after Trivy counts](comparison.txt) · [Screenshot](comparison.png)
* [Scanner versions, timestamps, IDs and gate decision](checks.json)

The old scan is historical. The new local gate returned ELIGIBLE. No policy change, advisory ignore, reassignment of severity, branch protection change, release or deployment to the existing demo was performed. Local screenshots display the corresponding sanitized text in Chrome. The source digest appears separately from target names. Exact image IDs are retained.

## Separate deployment retest

Earlier concurrent starts reported an unhealthy API or exporter in [two attempts](blocked/startup.txt). Starting the same revision in a fresh synthetic project with COMPOSE_PARALLEL_LIMIT=1 passed setup, smoke and monitoring. This result does not establish a cause or guarantee that unrestricted parallel startup is reliable. Default deployment configuration and health thresholds remain unchanged.

[Live retest excerpts](smoke.txt) · [Screenshot](smoke.png)
