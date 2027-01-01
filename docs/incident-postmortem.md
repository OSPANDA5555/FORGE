# Generate Video outage

**Fictional incident · Friday · All times IST · Blameless review**

## Executive summary

A manually deployed frontend sent generation requests to the customer's own computer. Sign-ups continued while the core generation journey failed. Customers also lost credits. Restoring the previous version ended the reported outage, but the credit impact remained unresolved. The immediate priorities are to establish the correct balance for each affected account and prevent another release from passing checks when a browser cannot generate.

## Classification and customer impact

Proposed severity is SEV-1 for complete loss of a core journey combined with a credit integrity concern. This classification is an assessment. The supplied incident confirms 312 failed generations. Retries may belong to the same person. The number of distinct customers, amount wrongly deducted and any monetary loss are unknown. The timeline provides no evidence of data theft.

## Complete timeline

| Time | Supplied facts |
|---|---|
| 10:05 IST | A new frontend version is deployed manually on Friday morning. |
| 10:20 IST | Sign-ups continue, but every Generate Video click fails. Credits are still deducted. |
| 12:40 IST | The first customer complaint arrives through WhatsApp. |
| 13:30 IST | A developer finds that the production frontend is calling http://localhost:8000/api. |
| 14:10 IST | The old version is restored manually. 312 generations failed. Credits have not yet been refunded. |

## Elapsed time

| Interval | Calculation | Duration |
|---|---|---|
| Deployment to restoration | 14:10 − 10:05 | 4 h 05 min |
| Known failure to first complaint | 12:40 − 10:20 | 2 h 20 min |
| First complaint to diagnosis | 13:30 − 12:40 | 50 min |
| Diagnosis to restoration | 14:10 − 13:30 | 40 min |

The recorded failure-to-restoration interval is 3 h 50 min. The first failing click and first internal awareness may have occurred at different times. Treat the complaint as the first supplied external signal. The deployment window includes 15 minutes before the first stated failure.

<!-- page -->

## Root cause and contributing factors

In a deployed browser, localhost identifies the device running the browser. The frontend therefore targeted a local port instead of the intended production service. The broken route explains the failure to reach the intended generation API. It does not establish how credits were deducted.

The billing path requires a separate investigation. Possible explanations include a separate debit call before generation acceptance, a reservation displayed as a charge or a failed compensation step. None is confirmed. Compare the deployed bundle, client traces, API correlation IDs, payment or ledger events, job states and worker outcomes before assigning a billing root cause.

The manual release and manual restoration are known facts. Missing build validation, an incomplete browser smoke test, ineffective alert routing or limited rollback preparation are hypotheses to check against release records. The deployment process should make safe configuration easy to verify regardless of who releases it.

## Detection gap

The known failure preceded the first complaint by 140 minutes. Successful sign-ups can conceal a broken Generate path. An API health endpoint can return 200 even when no affected browser reaches it. Server-side failure ratios alone may also remain quiet. Run a browser from the customer's perspective and independently alert on missing probes, rejected submissions and terminal failures. Route those signals to a named responder and test acknowledgment.

## Recovery actions

The only confirmed recovery action was manual restoration at 14:10. There is no confirmed refund at that point. Recommended follow-up is to freeze new releases, preserve both bundles and sanitized logs, record the restored version, and verify sign-in, generation, tracking and one correct settlement with a synthetic account. Compare queue depth, failure counts and outstanding holds. Escalate unresolved billing separately and issue a service update without promising an unverified refund total.

## What went well

The WhatsApp report provided a concrete customer signal. The investigation identified a specific client destination. A previous version was available for manual restoration.

## What went wrong

The bad destination reached customers. A working sign-up flow coexisted with widespread generation failure. Detection and restoration took hours. Account correction remained open after technical restoration.

## Lessons learned

Validate the served bundle in a real browser. Keep a verified rollback candidate. Make the ledger independently reconcilable from authoritative job outcomes. Give service recovery and financial correction separate owners and closure criteria.

<!-- page -->

## Corrective actions and prevention

All actions below are proposals for the fictional service. Deadlines run from restoration. P0 protects customers immediately, P1 reduces recurrence risk. Local demonstration evidence does not prove these changes were deployed to that service.

| Action | Responsible role | Priority | Deadline | Verification |
|---|---|---|---|---|
| Inventory impact and suspend unsafe debits | Billing lead | P0 | 4 hours | Review affected ledger and exception counts |
| Block local API destinations in production builds | Frontend lead | P0 | 1 day | Reject a bad fixture and inspect the served bundle |
| Automate deployment of checked artifacts | Release engineer | P1 | 5 days | A failed gate blocks promotion |
| Require browser smoke tests before promotion | QA lead | P0 | 2 days | Broken Generate path fails the release |
| Monitor synthetic generation and page on failure | SRE lead | P0 | 2 days | Timed drill detects failure within five minutes |
| Alert on submission and generation failures | SRE lead | P1 | 3 days | Controlled failures fire and resolve alerts |
| Reserve before processing and settle once on success | Backend lead | P0 | 3 days | Retry, failure and duplicate delivery tests pass |
| Rehearse compatible rollback | Release engineer | P1 | 5 days | Restore prior version and verify data continuity |

## Credit reconciliation plan

1. Preserve a read-only snapshot. Identify failed attempts across the deployment window with a time margin for clock drift and late completions. Include client-side failures without a server job. Assign a case ID and restrict access to the review team.
2. Join account, request, job, retry and ledger identifiers. Distinguish attempts from logical jobs. Compare the result with the 312 reported failures. Escalate unmatched records and contradictory outcomes for manual review.
3. Exclude confirmed successful work and amounts already refunded. Determine each net incorrect posted debit from actual entries and the applicable historical policy. Never multiply the failure count by an assumed price.
4. After independent approval, lock each account and recheck state. Append compensating credits keyed uniquely to the original debit. Release a stranded hold only after ruling out active processing. Never both refund and release the same effect. Test a repeated batch for zero new effects.
5. Recompute balances, available credits and holds from the ledger. Compare totals before and after. Preserve case references, approvals, timestamps and exception decisions. Notify each verified customer privately of the adjustment and appeal route. Close only after a second reviewer confirms the reconciled totals and outstanding exceptions have owners.
