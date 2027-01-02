# FORGE · EDXSO submission guide

[Public repository](https://github.com/OSPANDA5555/FORGE) · [Interactive Studio preview](https://ospanda5555.github.io/FORGE/) · [Verified GitHub Actions run #4](https://github.com/OSPANDA5555/FORGE/actions/runs/53166664649)

Try a simulated job in the browser without signing in. To exercise the API, database and workers, follow the [local quick start](README.md#run-locally).

Use the [seven-task matrix](docs/submission/requirements-matrix.md) and [evidence index](evidence/README.md) to review local tests and hosted GitHub Actions results.

| Task | Implementation | Result to inspect |
|---|---|---|
| 1 · Asynchronous jobs | [FastAPI](backend/app/api.py), [Studio](frontend/index.html), [Celery](worker/tasks.py), [broker](worker/broker.py), [dispatcher](worker/dispatch.py) | [Lifecycle](docs/diagrams/lifecycle.png) · [Settlement and failure](evidence/application/README.md) |
| 2 · Infrastructure | [Compose](compose.yaml), [Dockerfile](Dockerfile), [deployment](scripts/release.py) | [System map](docs/diagrams/system.png) · [Rollback and recovery](evidence/phase-10/rollback/README.md) |
| 3 · Visibility | [Rules](monitoring/alerts.yml), [dashboard](monitoring/dashboards/overview.json) | [Alert validation](docs/reports/alert-validation.md) · [Monitoring evidence](evidence/monitoring/README.md) |
| 4 · Performance | [Headless Locust](load_tests/locustfile.py) | [Report](docs/reports/load-test-report.md) · [50-user comparison](evidence/phase-11/comparison.md) |
| 5 · Incident | [Fictional postmortem](docs/incident-postmortem.md) | [Three-page PDF](docs/incident-postmortem.pdf) |
| 6 · Product security | [Agent risk answer](docs/security/ai-agent-risk-assessment.md), [trust boundaries](docs/diagrams/security.png), [assessment](docs/diagrams/assessment.png) | [Findings register](docs/security/findings-register.md) · [Before and after](evidence/security/README.md) |
| 7 · DevSecOps | [GitHub Actions](.github/workflows/devsecops.yml), [policy](security/ci/policy.py) | [Local scan and test records](evidence/cicd/README.md) · [Hosted run and screenshot](evidence/cicd/hosted.md) |

**Operations** · [Setup](docs/runbooks/setup.md) · [Deploy](docs/runbooks/deployment.md) · [Rollback](docs/runbooks/rollback.md) · [Incident response](docs/runbooks/security-incident-response.md)

[Editable diagrams](docs/diagrams/README.md) · [Known limitations](README.md#known-limitations) · [AI assistance and candidate verification](docs/ai-usage.md)

[Final verification and submission risks](docs/submission/final-review.md)
