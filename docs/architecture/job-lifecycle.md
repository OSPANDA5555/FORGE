# Job lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> QUEUED: publication recorded
    PENDING --> PROCESSING: delivery before publisher confirmation
    QUEUED --> PROCESSING: worker claim
    QUEUED --> PENDING: stale delivery recovered
    PROCESSING --> PENDING: retry or lease recovery
    PROCESSING --> SUCCEEDED: valid token and settlement
    PROCESSING --> FAILED: permanent or exhausted
    PENDING --> CANCELLED: internal only
    QUEUED --> CANCELLED: internal only
    PROCESSING --> CANCELLED: internal only
```

The HTTP path commits PENDING and never waits for rendering. QUEUED requires a broker publish confirmation. A worker may receive the message first and claim a PENDING job while the event is SENDING. Publication confirmation never regresses a state that has advanced. Legacy Phase 2 service transitions are retained for internal tests, including cancellation and direct failure. Distributed execution goes through the fenced database functions. No cancellation endpoint is exposed.

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant D as PostgreSQL
    participant P as Dispatcher
    participant R as Redis
    participant W as Worker
    B->>A: Bearer, prompt, idempotency key
    A->>D: Lock account, insert job, reserve, insert event
    D-->>A: Commit
    A-->>B: 202 and status URL
    P->>D: Claim due row and commit
    P->>R: Send job UUID
    P->>D: Confirm matching publication claim
    R->>W: Deliver task
    W->>D: Claim job with fresh lease and commit
    Note over W: Simulate outside any transaction
    W->>D: Check token and time, commit result and credit effect
    W-->>R: Late acknowledgement
    B->>A: Poll own job history
    A->>D: Read committed state
    A-->>B: State and mock reference or sanitized failure
```

The server persists a correlation UUID with each job. Retries reuse it. Worker and dispatcher read it from the database. A job claim increments attempt_count and sets started_at on the first claim. A fresh UUID fences each attempt for 130 seconds. Duplicate deliveries that find no eligible job exit without changing balances. Terminal states carry completed_at. Processing duration in lifecycle logs measures simulation through committed finish for that attempt.

The dashboard polls every three seconds while the latest 100 jobs include active work, and backs off to eight seconds on failed refresh. Terminal histories stop job polling. The separate liveness indicator continues. A failed network submission retains its key for the same prompt in this page session. Changing prompts, signing out or reloading discards it. Check history before resubmitting after reload.
