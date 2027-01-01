# Phase 7 · PostgreSQL security and isolation

On 31 December 2026 UTC the local FORGE deployment upgraded to PostgreSQL schema 0004, release src-7044a55357668e59. The main finding was that the API could directly change credit totals despite row-level filtering. The new boundary requires operations that update all related records together. [Scope and evidence](../../evidence/phase-7/README.md) are limited to this local deployment and disposable synthetic projects. One historical email per backup remains unclassified.

## Recorded execution

The [runbook](../runbooks/database-security.md) contains the exact grant query, catalog command, browser dependency path and temporary project environment.

| Command | Observed outcome |
|---|---|
| sh scripts/test.sh | Pre-change 62 passed in 5.77 s. Migrated regression run 62 passed in 6.78 s. Full run 69 passed in 44.05 s including downgrade of an empty disposable database, two upgrades and revision check. |
| python3 -u scripts/integration.py | Before and after, four settlements and three releases with one additional intentional inconsistency. The extended checks confirmed three bounds, valid state, unique key, matching owner and single terminal outcome. The monitor detected the inconsistent fixture in all three expected counters. |
| python3 scripts/backup.py followed by python3 scripts/backup.py --test-restore "$archive" | Pre-upgrade scratch restore verified 26 accounts, 11 jobs, 48 ledger entries and zero violations. Removed the scratch database. |
| sh scripts/deploy.sh | Migrated and passed smoke. The synthetic request returned 202, another account received 404 and processing finished in 84.7 s with 90 total and zero held. |
| sh scripts/status.sh, python3 scripts/http-check.py, python3 scripts/infra-check.py, python3 scripts/monitoring-check.py | Baseline and post-deploy passed. Private database, separated running SQL credentials, 31 live queries and seven healthy rules. |
| NODE_PATH=../../work/node_modules node scripts/studio-check.cjs | Baseline and post-deploy passed same-origin, in-memory sign-in and logout checks. Standalone sh scripts/smoke-test.sh also passed at baseline. |
| python3 scripts/check-backups.py | Nonzero. The initial patterns omitted earlier phases. After matching the recorded earlier test generators, all prompts matched but one email per archive remained unidentified in five private dumps. One address per dump also fell outside example.com, example.net and example.org. This does not prove that an address belongs to a real person. No addresses were exported to evidence. |

## What the tests establish

- The two accounts each saw one profile, one account, one job and two history entries. Foreign reads returned zero rows. A foreign profile insert failed WITH CHECK. Direct account and job edits failed at the privilege check. A mock result was available to its owner and indistinguishable from missing to a second caller.
- The one-connection pool reused backend PID 292 six times. Both commit and rollback cleared the subject. Missing and invalid context exposed zero rows and could not reserve. Real service logins rejected 16 API, 18 worker, 20 dispatcher and 20 monitor operations with 42501. Administrator access supplied metadata and disposable integrity fixtures only for these database checks.
- Twelve simultaneous requests produced ten holds and two rejections. Two contenders for the last ten credits produced one hold. Six identical submissions produced one job. Six finish attempts produced one charge and five stale results. Failed or cancelled jobs released once. Explicit exceptions after reserve and finish rolled back the transaction. Repeated recovery left no new accounting effect.
- Phase 2 tests now exercise actual worker leases and dispatcher tickets. The former application-side ledger mutation hook was replaced with interruption after the SQL operation. The synthetic corruption test moved to the dedicated fixture harness because runtime DML is now denied. No runtime grants were widened to enable those fixtures.

## Assessment boundaries

[DB-07-01 and DB-07-02](../security/findings-register.md) were remediated and retested. See [inventory](../security/database-security.md), [matrix](../security/database-permission-matrix.md) and [RLS assumptions](../security/rls-policy-reference.md). No proof is claimed for a compromised API login, malicious database owner, arbitrary extension, physical backup confidentiality or a real media store. PostgreSQL protects against omitted filters under the supplied identity. Docker and schema operators remain trusted. Historical reports describe their own revisions. Independent student verification is pending. No Phase 8 work was performed.

## Drills and evidence review

The first isolated alert run stopped at “Expected HTTP metric increase” after the exporter showed a completion. The test sampled API and exporter targets as though they updated together. The individual scrape timing was not recorded, so the exact cause remains uncertain. The updated test waits for both increases separately and retains the original assertion. The rerun saw HTTP 202 counts increase from 3 to 4 and completed jobs from 2 to 3. WorkerUnavailable, QueueBacklogGrowing, HighGenerationFailureRate and GenerationJourneyFailed fired and cleared. The deliberately incorrect proxy asset triggered detection in 68.53 seconds while health returned 200. After recovery the rehearsal reported zero alerts and zero credit invariant violations.

The repository had zero commits according to `git rev-list --all --count`. There was no previous Git history to inspect. `git check-ignore .env backups/example.dump archive.sql.gz` matched all three paths. The candidate scan checks configured secrets, JWT-like strings, private key headers and backup paths. Its scope excludes arbitrary unknown passwords. Private dumps and .env remain outside Git. An intermediate archive classifier run stopped on an uninitialized field variable while adding domain counts. Initialization was restored before rerunning.

The isolated rollback test rejected the intentionally incorrect absolute URL and verified the prior image IDs and schema 0004 before restoring src-7044a55357668e59. Restarting the API, Redis and PostgreSQL preserved six accounts, 560 total credits, zero reserved, eight jobs, 22 ledger rows and eight outbox rows. During the database outage readiness was 503 and liveness remained 200. Readiness returned to 200 after restart. See [rehearsal output](../../evidence/phase-7/rehearsal.txt).

The final exposure check passed across 248 candidate files. Relative documentation links and Python syntax also passed local checks. No commit was created.
