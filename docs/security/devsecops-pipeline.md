# FORGE security pipeline

## Initial audit

The local main branch had no commits, no configured remote and only a placeholder under workflows. Docker already pinned base images by digest and separated the build targets. Compose, infrastructure checks and the release scripts already supported isolated services, readiness, rollback and a content digest. Synthetic database, queue and edge tests were available. The Phase 9 assessment supplied offline unit tests and a separate bounded local rehearsal. None of this required a replacement deployment pipeline.

The gaps were mandatory scanner execution, Git history inspection, policy tests, binding image analysis to a build, security alert thresholds and a single eligibility decision. The studio uses plain JavaScript. The browser monitor installed Playwright during its build without a repository lock. It now uses npm ci with a private manifest and lock included in release hashing.

## Execution

```mermaid
flowchart TD
  E[Main push, PR to main or manual run] --> R[Python, actionlint, promtool]
  E --> S[Gitleaks tree and history]
  E --> D[pip-audit and npm audit]
  E --> B[Bandit production code]
  E --> T[Unit, PostgreSQL, Redis, worker and edge tests]
  E --> I[Build six Docker targets]
  I --> V[Verify IDs and scan with Trivy]
  R --> G{All required jobs successful?}
  S --> G
  D --> G
  B --> G
  T --> G
  V --> G
  G -->|Yes| P[Eligible for manual review]
  G -->|No| X[Blocked]
```

[Workflow](../../.github/workflows/devsecops.yml) runs six independent jobs on disposable Ubuntu 24.04 hosted runners. Build and scan share a job so no tarball or registry credentials cross job boundaries. Each runner gets read-only contents access. The sole action is [checkout v7.0.1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1), pinned to the commit resolved from the release tag. Credential persistence is disabled. No privileged PR trigger, self-hosted runner, secrets, write token, cache sharing, external deployment or raw report upload. Job results pass through an environment variable as JSON. See [GitHub hardening guidance](https://docs.github.com/en/actions/reference/security/secure-use).

The [installer](../../security/ci/install.sh) checks Linux x64 archive SHA-256 values against pinned release digests. Python scanner versions are pinned in disposable virtual environments. Their transitive tools and hosted runner software can change. Review version and digest changes together. A PR can modify its own checks. Require independent review of workflow, installer, test, ignore and policy changes.

## Local reproduction

Use a Git worktree, Python 3.12, Docker Compose v2 with a local Unix socket, OpenSSL, npm 11 and network access for package metadata, images and scanner databases. Keep adequate free disk space. Install [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12), [Gitleaks 8.30.1](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) and [Trivy 0.77.0](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0) for the host architecture on PATH. Verify each archive against release checksums. Use promtool 3.13.7 on PATH or the pinned Compose image fallback.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install bandit==1.9.4 pip-audit==2.10.1
sh scripts/security-check.sh all
```

Run each command below independently for diagnosis. Build before scanning. Each check returns 0 for pass or warnings, 1 for a policy block and 2 for execution errors. The combined run returns 1 for any failed requirement. Review timestamps in ignored .security-reports and use the current combined run for decisions. Prior reports can remain after interruptions.

```sh
sh scripts/security-check.sh repository
sh scripts/security-check.sh secrets
sh scripts/security-check.sh dependencies
sh scripts/security-check.sh static
sh scripts/security-check.sh regression
sh scripts/security-check.sh build
sh scripts/security-check.sh containers
python3 -m unittest discover -s security/ci -v
```

The regression runner executes Phase 9 and policy unit suites, sh scripts/test.sh, python3 scripts/integration.py and python3 scripts/edge-check.py. The Compose projects use random credentials and isolated databases. The test override enables short delays only in the test stack. Coverage includes identity, ownership, RLS, credits, concurrency, input validation, job transitions, broker recovery, worker retry, edge quotas and telemetry. Local monitoring and rollback exercises remain separate because they require reserved ports and a disposable release copy. No demonstration credentials are required in CI.
