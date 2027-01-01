# Phase 7 evidence · 31 December 2026 UTC

Screenshots were taken in local Chrome by opening the corresponding saved output with text wrapping. They show selected real lines from the commands in the [runbook](../../docs/runbooks/database-security.md). The ER and trust diagrams are separate Mermaid renders, not test results. UUIDs in the smoke log refer to a synthetic job.

| Question | Captured evidence |
|---|---|
| What worked before edits? | [Baseline excerpts](baseline.txt) |
| Who owns each object and what can each role access? | [Full SQL catalog](catalog.txt), [roles](roles.png), [source lines](roles.txt) |
| What filters apply? | [RLS and routine ACLs](policies.png), [source lines](policies.txt) |
| What changed? | [Before](before.png) and [after](after.png) with [original](before.txt) and [retest](after.txt) values |
| Are foreign reads and writes denied? Does the pool forget its identity? | [PostgreSQL tests](tests.png), [selected output](tests.txt), [all 69 test names](pytest.txt) |
| Do simultaneous reservations, duplicate completions and outages reconcile? | [Concurrency](tests.png), [distributed checks](integration.png), [source lines](integration.txt) |
| Did deployment and network checks work? | [Deployment](deploy.txt), [live checks](live.png), [source lines](live.txt), [disposable drills](rehearsal.txt) |
| Can the backups be classified as entirely synthetic? | [Aggregate pattern review](archives.txt). One email per archive remains unclassified. |
| What did the diagrams show? | [Database entities](database-design.png), [trust boundaries](boundaries.png) |

The deliberate inconsistent terminal row exists only in the disposable integration harness. Its final hold demonstrates manual review. A separate scratch restore of the local demo had zero balance violations.
