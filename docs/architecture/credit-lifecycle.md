# Credit lifecycle

One simulated job costs 10 integer credits. Available equals balance minus reserved. The API returns the server price at GET /api/generation-cost. The database enforces the same integer cost.

```mermaid
flowchart TD
  A[Lock own account] --> B{Key exists?}
  B -->|Same prompt| C[Return prior job]
  B -->|Different prompt| D[Conflict]
  B -->|No| E{Available at least 10?}
  E -->|No| D
  E -->|Yes| F[Commit job plus RESERVE plus outbox]
  F --> G[Worker claims lease]
  G --> H{Outcome}
  H -->|Transient| I[Keep hold and retry]
  I --> G
  H -->|Success| J[Commit SUCCEEDED and SETTLE]
  H -->|Permanent or exhausted| K[Commit FAILED and RELEASE]
```

| Example | Total | Reserved | Available |
|---|---:|---:|---:|
| INITIAL | 100 | 0 | 100 |
| RESERVE | 100 | 10 | 90 |
| Retry while held | 100 | 10 | 90 |
| SETTLE on success | 90 | 0 | 90 |
| RELEASE instead on failure | 100 | 0 | 100 |

Writers needing both rows lock account before job. Claims that only update a job do not lock accounts. No transaction spans simulation or Redis publication. A replayed submission compares the stored normalized prompt under the account lock. The unique (user_id, request_key) pair enforces this boundary under contention. Worker finalization rechecks PROCESSING, matching lease and deadline under lock. One transaction commits the job outcome, ledger effect, released reservation and any deduction. Terminal or stale calls have no effect.

One initial entry per user, one kind per job and one combined SETTLE or RELEASE per job are database-enforced. Negative or excess reservations violate constraints. Reconciliation can retry abandoned work or release an exhausted hold. Terminal ledger mismatches require review. No general administrative adjustment endpoint exists.

Revision 0004 makes the trigger responsible for INITIAL and reserve_job responsible for the job, RESERVE, account hold and outbox event. An internal worker cancellation can release a pending or queued job and remove its outbox event atomically. Processing jobs use fenced completion or recovery. Neither path allows a caller to choose an adjustment. Compare SUM(balance_delta) and SUM(reserved_delta) grouped by user with the account columns. Held credits must also equal the cost of all pending, queued and processing jobs. A discrepancy requires investigation before any correction.
