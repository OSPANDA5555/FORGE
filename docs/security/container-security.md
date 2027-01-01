# Runtime images

The shared Dockerfile produces six custom targets. API serves FastAPI. Queue supplies Celery, dispatcher and reconciliation. Proxy contains Nginx and studio assets. Migrate runs Alembic. Exporter and journey provide monitoring. The tests target and upstream service images such as PostgreSQL, Redis and Grafana are outside this custom runtime inventory.

The runner builds commit-tagged images on the local daemon. In an unborn local repository the existing release content digest labels the application payload. This digest excludes CI and documentation. A local Git SHA alone also cannot identify uncommitted edits. Use a clean checkout for release decisions. The build manifest records exact Docker IDs. The journey image must start and close Chromium offline. Trivy refreshes its database, uses the local Docker source only, compares each ID against the manifest and scan metadata, requires package inventory and deduplicates by ID. Scanner exit 10 means findings and must agree with parsed JSON. The policy evaluates every severity, including unfixed entries. Docker image IDs identify local configurations and are distinct from registry manifest digests.

## Initial remediation on the Debian base

* The initial scan identified BusyBox components and zlib on the proxy. Upgrade those packages from the base distribution's signed repositories. The browser image also updates the BusyBox family. Both builds can pick up newer Alpine packages. Base digests alone do not make these networked builds byte reproducible.
* The browser only needs Node and Playwright after npm ci. Remove npm in the installation layer to eliminate unnecessary bundled tools such as tar. This does not remove files from historical parent layers. Keep scanning the final filesystem and review upstream provenance.
* The former Python family shared Debian packages. The scan supplied no fix for its high findings. Track vendor advisories and evaluate a newer reviewed base with the migration, database and worker suites. Keep promotion blocked. Missing severity also needs review. Package presence alone does not establish exploitability.
* The former Python image included pip 25.0.1. The original image comparison procedure called pip freeze. The follow-up replaces this dependency. Track the fixed versions in the evidence. No blanket package upgrade or scanner suppression was used.

See the [image comparison](../../evidence/phase-10/images.txt) and [post-change package rows](../../evidence/phase-10/after.csv). Blank fixed versions mean Trivy supplied none. Each row records an observation at scan time. An open observation in the baseline is historical. Retest against the new ID before closing any finding.

## Follow-up on the shared Python runtime

The Debian observations included essential packages such as libc and dpkg, with no fixes reported for high findings. Removing those packages in place would risk breaking the runtime. The four Python targets now inherit the same digest-pinned official Python 3.12 Alpine image. This replaces the affected distribution packages. It does not patch Debian or alter the status of older deployments.

Alpine uses musl instead of glibc. Native packages must provide compatible wheels. PyPI metadata included musllinux wheels for arm64 and amd64 for the pinned native dependencies. Only the local arm64 deployment was exercised. The signed package repositories also supplied updates for advisories in the raw Alpine candidate. The Dockerfile enforces lower bounds for BusyBox, its shell and SSL client, SQLite and Kerberos. The build installs a verified SHA-256 pinned pip wheel. The release comparison uses Python’s importlib.metadata to enumerate installed distributions without pip.

Read the [follow-up evidence](../../evidence/phase-10/remediation/README.md) separately from the original Debian scan. Trivy uses distribution-specific advisories. A smaller count across distributions does not establish equivalent coverage or universal safety. Keep the severity gate, package inventory, browser launch and full integration checks on future rebuilds. No vulnerability was ignored or reclassified.

### Installer finding and fix

The intermediate scan reported setuptools 70.3.0 via pip's bundled software bill of materials at `pip/_vendor/bom.cdx.json`. It did not appear as a separately installed distribution. Installing a newer standalone setuptools would leave this bundled entry unchanged. The high finding CVE-2025-47273 and two lower-severity findings kept the intermediate images blocked under the existing policy.

The final API, queue, migration and exporter targets uninstall pip after installation and dependency checks. No scanner exclusion or metadata-only edit is used. This removes the installation toolchain from the merged runtime filesystem. Parent layers can retain files and the Python standard library can include ensurepip. Do not treat this change as a guarantee that package installation is impossible. The tests image retains build tooling and is outside the six custom runtime targets.
