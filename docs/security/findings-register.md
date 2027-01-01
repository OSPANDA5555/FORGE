# Local findings register

Only the team's local synthetic FORGE environment was exercised. The checks below are scoped observations. They cannot establish absence of vulnerabilities.

| ID | Severity and asset | Evidence and impact | Recommendation and owner | Retest |
|---|---|---|---|---|
| OPS-01 | Medium availability, PostgreSQL bootstrap | The initial mounted shell script failed with exit 126 and “bad interpreter: Permission denied”. Both first starts stopped before migrations. A partial volume could skip role creation on restart. | Replaced the shell entrypoint with SQL read directly by psql. FORGE maintainer owns the fix. | Closed. Fresh isolated starts succeeded, including downgrade and repeated upgrade. [Results](../../evidence/pytest.txt) |

The runtime trust assumption and authentication limitations are documented in [database security](database-security.md) and [authentication flow](../architecture/authentication-flow.md). The admin guard test uses a test-only application. No deployed administrative action was added.

## Phase 6 findings

We prioritize potential loss of credentials over direct disclosure of registration status. Ratings are qualitative for a loopback-only demonstration with fictional data. They describe the condition before remediation. The missing policy is classified separately from a proven exploit.

### SEC-02 · Sign-in form defaults to URL submission

| Field | Assessment |
|---|---|
| Severity and asset | Medium, Studio credentials. Exposure depends on a failed or disabled script and user submission. Credentials would have greater sensitivity than an account identifier. |
| Category | OWASP A02:2025 Security Misconfiguration, A07:2025 Authentication Failures |
| Preconditions | Studio HTML loads but its JavaScript handler is unavailable. |
| Description and cause | Enabled named fields on a form without an explicit method relied entirely on preventDefault. Chrome reported the native GET default. |
| Business impact | A submitted password could appear in browser history or URL records. No actual disclosure or account compromise was observed. |
| Local evidence | [Baseline DOM observation](../../evidence/phase-6/before.txt). Read form.method and disabled state with scripts disabled, without entering credentials. |
| Remediation and owner | Studio maintainer. Disable inputs and buttons in HTML, install the handler before enabling, use POST as fallback and prohibit native submissions at the proxy. |
| Status and retest | Fixed. [Chrome retest](../../evidence/phase-6/after.txt) observed POST, disabled password entry without scripts and a working normal sign-in. |

### SEC-01 · Distinguishable duplicate registration response

| Field | Assessment |
|---|---|
| Severity and asset | Low, membership privacy. A status difference reveals an identifier's presence without authorizing access. Limited to the local synthetic registration service. |
| Category | OWASP API2:2023 Broken Authentication, A07:2025 Authentication Failures |
| Preconditions | A normal registration for an address already present in the local demo. |
| Description and cause | The public handler exposed a unique constraint outcome as HTTP 409, while a new address received HTTP 201 and a profile. Previously recorded in Phase 2. |
| Business impact | Disclosure of membership can support unwanted targeting. No evidence of credential or account access. |
| Local evidence | [Initial observation](../../evidence/phase-6/before.txt) using one generated account and a repeated registration. |
| Remediation and owner | API maintainer. Use a neutral response, hash both inputs and allocate only on a committed new row. Consider verified email ownership and abuse controls before wider use. |
| Status and retest | Direct response difference fixed. [Chrome retest](../../evidence/phase-6/after.txt) returned identical HTTP 200 bodies. [Database regression](../../evidence/phase-6/tests.txt) verified one initial allocation and an unchanged password. Indirect inference through sign-in or timing remains possible. |

### SEC-03 · Missing browser content policy

| Field | Assessment |
|---|---|
| Severity and asset | Low hardening gap, Studio document. Same-origin assets, safe DOM rendering and existing frame controls reduce exposure. |
| Category | OWASP A02:2025 Security Misconfiguration |
| Preconditions | A browser requests the local Studio document. More serious impact would require a separate unsafe script or application change. |
| Description and cause | The proxy configured several browser headers without a Content Security Policy. |
| Business impact | Reduced browser containment for unexpected script, destination or form changes. No XSS or extraction demonstrated. |
| Local evidence | [Original response](../../evidence/phase-6/before.txt) and [updated policy](../../evidence/phase-6/after.txt). |
| Remediation and owner | Platform maintainer. Add an enforced same-origin allowlist with no native forms, framing, plug-ins or base changes. |
| Status and retest | Applied. Chrome sign-in, static assets and dashboard worked. Recheck legitimate browser use when resources change. |

## Other observations

- **Verified controls** include API ownership, server-set pricing, one-time settlement, denied public mutation methods and redacted tested error paths.
- **Public information** includes API paths, example scenes, cost and mock reference format. Their appearance alone is not a secret leak.
- **Accepted demo limitations** include local HTTP, no account verification, no rate limiting at Phase 6 and no active token revocation on browser logout.
- **Unverified** areas include timing equivalence, arbitrary browser extensions, compromised host administrators and, at Phase 6, the then-pending RLS assessment. No claims about those controls are implied.

## Phase 7 verified excessive grants

The [original grant query](../../evidence/phase-7/before.txt) and [same-role retest](../../evidence/phase-7/after.txt) measured effective privileges. Neither finding establishes exploitation through a browser. Both require SQL execution as forge_app. No customer data was changed to establish the findings.

| ID and severity | Asset and root cause | Business impact | Owner, remediation and retest |
|---|---|---|---|
| DB-07-01 Medium | Accounts, ledger, job lifecycle and outbox. Legacy grants survived the move to worker processing. Balance and reserved UPDATE, ledger INSERT, job status UPDATE and result INSERT, outbox job_id INSERT were all true. | A faulty or compromised backend could create an unsupported credit effect or inconsistent job even with an owner filter. | Database maintainer. Closed in 0004. Revoke direct DML, provision by trigger and reserve atomically. All six grant checks false. Runtime write denials and lifecycle tests passed. |
| DB-07-02 Low | Job processing metadata. Table-wide SELECT included lease_id and expiry after the queue migration. | Excess exposure of worker coordination data for visible jobs. The API role alone lacks the worker completion function. | Backend maintainer. Closed in 0004. Allow named job columns only. Lease ID SELECT changed from true to false. Catalog excludes both fields. Result and authorization tests passed. |

**Verified controls** include transaction-local isolation, grants and serialized credit changes. [Restricted-role results](../../evidence/phase-7/tests.txt) distinguish a row filter from a grant denial.

**Potential risk** remains for historical archive provenance. One email per archive did not match recognized generators. This alone gives no evidence of a real credential or breach. The local operator should confirm provenance privately before sharing or retaining any archive.

**Accepted local limitations** include owner bypass for reviewed functions, backend control over the identity setting, exact-email verifier lookup, worker recovery authority and privileged Docker access. These assumptions require review before any wider deployment.

## Phase 8 local control gaps

| ID and severity | Asset, privilege and root cause | Impact | Owner and recommendation | Status and actual retest |
|---|---|---|---|---|
| EDGE-08-01 Medium | Public authentication and generation edge. Previous Nginx configuration had no rate zones. Reaching the local proxy was sufficient to submit requests. | Repeated validation or hashing could consume resources and reduce availability. No outage was induced to measure this risk. | Platform maintainer. Use separate budgets for expensive routes and polling. | Closed for the local policy. [Image comparison](../../evidence/phase-8/compare.txt) shows zero to seven zones. [HTTP retest](../../evidence/phase-8/decisions.txt) recorded six login, three registration and four generation edge rejections in isolated batches. |
| EDGE-08-02 Medium | Authenticated submission. Prior accounting allowed up to ten simultaneous holds on an initial balance with no independent request budget. | One fictional user could occupy more worker capacity than the new five-job policy permits. Retries could also consume API resources. | API maintainer. Add verified-user counters and an account-locked quota. | Closed for the default policy. [Concurrency](../../evidence/phase-8/pytest.txt) admitted five of eight new jobs. A 16-attempt replay race admitted twelve and held ten credits once. |

These are verified gaps relative to the local admission policy. Neither establishes production exploitation or an accounting compromise. The prior ten-hold behavior was consistent with the credit rules. The firewall is additional hardening. No injection vulnerability was inferred from an inert tag.

**Residual risks** include a shared IP budget, adjacent fixed windows, distributed sources, multiple registrations, aggregate queue pressure, loss of ephemeral counters, narrow inspection coverage and best-effort telemetry. [Operational controls](bot-protection.md) explain what remains visible. The existing backup provenance review stays open.

## Phase 9 · Evidence review

No new security weakness was confirmed in the bounded two-account assessment. No new finding ID, severity, fix or remediation retest is claimed. EDGE-08-01 and EDGE-08-02 remain closed for the tested policies. The [independent rerun of the controls](../../evidence/phase-9/results.md) recorded 30 rate-limited reads, a quota rejection and a separate user-window rejection. Before any student sign-off, repeat the procedure independently.

**Verified controls** include anonymous denial, concealed job detail, owner-only histories, page bounds, cooldown recovery and unchanged held credits on rejection. **Residual risks** include shared network addresses, traffic spread over time, repeated authorized page access and incomplete attribution in aggregate telemetry. **Accepted limitations** include downloadable public assets, synthetic-only data, a small dataset and a single client. Public visibility and the six extra aggregate job-list observations alone are not evidence of a private-data leak. The earlier private archive provenance review remains unresolved.

## Phase 10 · initial local security automation

The [before](../../evidence/phase-10/before.csv) and [after](../../evidence/phase-10/after.csv) rows record exact image IDs, package versions, advisories, fix metadata and scanner classifications. Counts refer to package observations across images. Reachability and exploitation were not established.

| ID | Asset and evidence | Impact and action | Owner and retest |
|---|---|---|---|
| F10-01 | Four Debian-based images, 216 high observations covering 17 high advisory IDs, including CVE-2026-76642 in bsdutils | Shared base risk. Assess runtime exposure and test vendor updates. No high fix versions reported. | Platform, open and blocking on rescan |
| F10-02 | Same images, 92 unknown observations including liblzma5 TEMP-0000000-071C74 | Severity needs review. Track vendor classification without assuming low risk. | Security, open and blocking |
| F10-03 | Proxy BusyBox family and zlib, journey BusyBox and bundled npm dependencies | Reduce vulnerable packages with targeted Alpine updates and remove npm from the probe runtime. | Platform, proxy 19 to 0 and journey 54 to 0 observations. Rescan passed for these images |
| F10-04 | Four Python targets, 448 medium and 288 low observations including pip 25.0.1 | Review fixed versions and compare replacement toolchain compatibility. | Platform, warnings remain open |
| F10-05 | Scanner coverage during implementation, empty queue inventory and wrong npm scope | A green process could omit dependencies. Validate expected pins, use local npm lock and require inventory. | CI maintainer, fixed and retested with 37 plus 15 Python pins and one Node dependency |
| F10-06 | Intermediate monitoring probe failed to start Chromium | Browser diagnostics unavailable. Rebuild layer, verify checksum and require an offline launch. | Monitoring maintainer, launch succeeded on rebuilt target |

[Bandit review](dependency-audit.md#bandit-review) documents seven warnings individually. No confirmed injection or leaked credential was established. No exception granted.

### Phase 10 follow-up · Python runtime replacement

Only the replacement images are covered. Earlier Debian images remain affected and should not be promoted. The original assessment above is retained for comparison.

| ID | Follow-up evidence and status |
|---|---|
| F10-01 | The 216 Debian high observations were absent after replacing the shared Python base. Local retest on src-b21a9d5bdb1ce948 returned zero high findings across all six runtime images. Closed for that candidate. |
| F10-02 | All 92 Debian unclassified observations disappeared from the replacement. The Alpine candidate's unclassified Kerberos advisory had an available fix. krb5-libs was updated to 1.22.5-r0 and the exact runtime rescan reported zero unclassified entries. Closed for that candidate. |
| F10-04 | Original medium and low package observations absent in the replacement. The production Python images no longer need the pip installer. Closed for that candidate. |
| F10-07 | Intermediate pip 26.3.1 SBOM listed setuptools 70.3.0. Trivy reported CVE-2025-47273 (high), CVE-2026-59890 (medium) and GHSA-xmj3-9gf7-h52w (low) per Python target. The platform maintainer removed the unused installer from final filesystems. All three advisories were absent on rescan. Reachability was never demonstrated. |

[Intermediate package and image evidence](../../evidence/phase-10/remediation/intermediate/checks.json) · [First clean image scan with a blocked regression gate](../../evidence/phase-10/remediation/blocked/checks.json). The seven Bandit warnings remain under the existing review. No scanner exclusion, exception or severity change was used.

### Phase 10 operational follow-up · rollback availability

The local release tooling depended on a historical migration image and the current monitoring checkout. Missing artifacts blocked recovery after promotion. The platform maintainer separated forward-only migrations from runtime recovery and retained checksummed image and monitoring snapshots. [Local retest](../../evidence/phase-10/rollback/README.md) passed automatic and manual recovery on schema 0004. The older demo release passed compatibility checks only. Its prior vulnerability findings still apply. This is an availability limitation with no demonstrated exploit.

## Submission reconciliation

The current status below supersedes intermediate scanner results. Earlier rows retain the original observations and their owners. Severity reflects the asset and potential impact. Counts across images include repeated packages.

| ID | Severity and asset | Impact and remediation | Owner | Evidence, actual retest and status |
|---|---|---|---|---|
| SEC-02 | Medium · login form | Script failure could put credentials into a URL. Disable password entry until initialization and prevent native submission. | Frontend | [Before](../../evidence/phase-6/before.txt) / [after](../../evidence/phase-6/after.txt) · disabled input without JS, POST fallback. Closed locally. |
| SEC-01 / SEC-03 | Low · registration and document | Membership disclosure and missing browser containment. Return uniform responses and restrict resource destinations. | API and platform | Same browser evidence. Identical 200 responses and CSP present. Closed for direct observations. Timing equivalence unverified. |
| DB-07-01 / DB-07-02 | Medium / Low · SQL permissions | Direct financial writes and lease metadata exceeded service needs. Revoke and mediate through routines. | Database maintainer | [Before](../../evidence/phase-7/before.txt) / [after](../../evidence/phase-7/after.txt) · tested excessive grants now false. Closed locally. |
| F10-01 through F10-04 and F10-07 | High, unclassified, medium and low package observations · six images | Shared components can propagate vulnerable versions. Use the reviewed base and minimal runtime. | Platform and security | [Before and after](../../evidence/phase-10/remediation/comparison.txt), [intermediate](../../evidence/phase-10/remediation/intermediate/checks.json). Zero observations on the recorded replacement scan. Closed only for that snapshot. |
| F10-05 / F10-06 | Medium operational assessment · inventory and browser startup | Incomplete coverage or an unusable probe undermines verification. Check manifest counts and launch the built browser. | CI and monitoring | [Pipeline](../../evidence/phase-10/remediation/pipeline.txt) completed inventory and offline launch. Closed at that revision. |

Seven Bandit warnings remain review items. The assignment exercise did not confirm an exploit for these warnings. No severity exemption or blanket suppression was added.
