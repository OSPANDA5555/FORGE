# Phase 6 evidence

Open the [local assessment dashboard](index.html) or its [PNG capture](assessment.png). The dashboard is an authored summary of actual observations. The clocks in [captures.txt](captures.txt) give the UTC rendering time for each image. Test observations were made on 2026-12-31 using fictional accounts.

| Artifact | Source and meaning |
|---|---|
| [Interfaces](attack-surface.png) and [trust boundaries](boundaries.png) | Chrome renderings of the reviewed Mermaid source in the security inventory and architecture files. |
| [Baseline checks](baseline.txt) | Selected output lines from previous-phase regression, monitoring and deployment smoke commands. |
| [Before](before.txt) and [screenshot](before.png) | Original Studio inspected by Chrome at 08:25:18 UTC. The form state was read without submitting any no-script credentials. |
| [After](after.txt) and [screenshot](after.png) | Updated Studio at 08:30:47 UTC. Identical registration responses, browser policy, sign-in and logout. |
| [Tests](tests.txt) and [screenshot](tests.png) | Selected pytest case names, sanitized assertion summaries and measured final result. |
| [HTTP](http.txt) and [screenshot](http.png) | Actual proxy status and header checks at 08:32:10 UTC. |
| [Deployment](deployment.txt) and [distributed regression](distributed.txt) | Selected output from deployment smoke and isolated worker tests. Contains synthetic job references only. |
| [Infrastructure](isolation.txt) and [monitoring](monitoring.txt) | Container identities and bindings, network checks, rule validation and live dashboard query results. |

The before, after, HTTP and pytest screenshots show text files rendered by Chrome. The HTML dashboard and diagrams are reporting aids. No live credentials, HAR, raw tokens or customer records are part of this evidence. See the [test methodology](../../docs/security/security-test-methodology.md) for independent reproduction.
