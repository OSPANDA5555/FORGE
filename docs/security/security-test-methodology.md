# Reproducible application security checks

Use the [authorized scope](assessment-scope.md). These targeted checks use the [OWASP API Security Top 10, 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) and [OWASP Top 10, 2025](https://owasp.org/Top10/2025/) as review categories. No OWASP certification or exhaustive coverage is claimed.

| Topic | Method and pass condition |
|---|---|
| API1 object access, A01 access control | Create two synthetic owners in forge_test. Complete one job through service functions. Compare owner and foreign views, including mock results and ledger. Missing and foreign job responses must agree. |
| API2 authentication, A07 authentication failures | Check Argon2id hash format, invalid credentials, missing and expired claims, invalid signatures, disallowed algorithm and repeated Authorization fields. No protected data or token should be returned on rejection. |
| API3 object properties, API5 functions | Review generated route definitions in process, exercise a test-only role guard and assert that client owner, role, state and price properties cannot change server decisions. |
| API4 resource consumption, API6 sensitive flows | Check body size, bounded page sizes, repeated keys, concurrent registration and credit invariants. No load or abuse campaign. |
| A05 injection | Inspect bound SQL and ORM operations. Persist a synthetic punctuation-bearing prompt in the isolated test database and compare the exact value. |
| API8 and A02 configuration | Verify CSP, framing, cache, MIME, referrer and origin policy through Nginx. Check actual service bindings and approved routes. |
| API9 inventory, A09 logging and alerting | Compare the reviewed inventory with FastAPI declarations. Match correlation IDs, check tested logs and candidate files for secret disclosure and verify monitoring. |
| A10 exceptional conditions | Verify generic error objects for validation, simulated database exceptions and handler failures. Review worker retry and release outcomes. |

## Local execution

Use Docker Desktop, Docker Compose, Python 3.9+, OpenSSL and a POSIX shell. From the repository root, start a new environment with `sh scripts/setup.sh`. For an existing environment verify the current release first. Use `sh scripts/deploy.sh` only for an intended local update. Both setup and deploy run a synthetic job. Never copy secrets into evidence.

```sh
docker compose config --quiet
sh scripts/status.sh
python3 scripts/infra-check.py
python3 scripts/monitoring-check.py
sh scripts/smoke-test.sh
sh scripts/test.sh
python3 -u scripts/integration.py
python3 scripts/http-check.py
python3 scripts/exposure-check.py
```

The smoke test creates two local fictional users and spends ten demonstration credits on one new job. pytest and distributed tests create fresh Compose projects, generated secrets, PostgreSQL and Redis volumes. The latter uses a short simulator and its existing controlled failure fixtures. Their cleanup is limited to those temporary projects. The first five live checks require the correct release and working Docker. The exposure check requires a Git working tree and a locally generated .env. It checks working-tree candidates, not every historical revision.

## Browser and evidence

Use installed Chrome and Node with Playwright Core 1.66.1. In this workspace the existing tool directory allowed the following command.

```sh
NODE_PATH=../../work/node_modules node scripts/studio-check.cjs
```

For another checkout, install Playwright Core in a temporary tools directory outside the repository and set NODE_PATH to its node_modules directory. The script targets only the local default proxy. It creates a new synthetic account, repeats the same registration, verifies normal sign-in and logout, reads the disabled-script form state without submitting, compares deployed assets to source and prints sanitized results. The optional --observe mode recorded the original deployment without enforcing the new controls. Do not restore the old source just to reproduce that baseline.

Record UTC time, release tag, result and differences. Inspect the [evidence index](../../evidence/phase-6/README.md) and review any unusual result before publication. Test report screenshots show the saved console output. They are distinct from direct screenshots of an application page.
