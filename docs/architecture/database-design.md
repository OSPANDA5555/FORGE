# Database design

PostgreSQL 16 is authoritative for accounts and job state. SQLAlchemy 2 synchronous sessions run in FastAPI's synchronous handlers, keeping blocking SQL and Argon2 calls off the async event loop. Alembic revisions 0001 through 0004 own DDL, checks, grants and policies. ORM mappings cover the application fields. Review SQL explicitly before generating future diffs because policies, partial indexes and other invariants live in the migration.

```mermaid
erDiagram
    USERS ||--|| ACCOUNTS : owns
    ACCOUNTS ||--o{ JOBS : requests
    ACCOUNTS ||--|{ LEDGER : records
    JOBS o|--o{ LEDGER : references
    JOBS ||--o| OUTBOX : dispatches
    RECOVERY_ACTIVITY {
        boolean singleton PK
        bigint calls
    }
    OUTBOX {
        uuid job_id PK,FK
        text status
        int attempts
        uuid claim
        timestamptz due
        timestamptz published_at
    }
    USERS {
        uuid id PK
        text email UK
        text password_hash
        text role
        timestamptz created_at
    }
    ACCOUNTS {
        uuid user_id PK,FK
        int balance
        int reserved
        timestamptz created_at
    }
    JOBS {
        uuid id PK
        uuid user_id FK
        text request_key
        uuid request_id
        int attempt_count
        timestamptz started_at
        timestamptz completed_at
        uuid lease_id
        timestamptz lease_until
        text result_ref
        text failure
        text prompt
        text status
        int cost
        timestamptz created_at
        timestamptz updated_at
    }
    LEDGER {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        text kind
        int balance_delta
        int reserved_delta
        timestamptz created_at
    }
```

The singleton counts recovery calls across jobs. Attempts and mock output are columns of jobs. Alembic tracks the current revision separately.

An AFTER INSERT trigger provisions each new account. Registration commits the user, account and first ledger entry together. A shared account primary key permits at most one account per user. Addresses are normalized to lowercase ASCII and unique. UUIDs identify records. Ownership checks remain necessary even with UUIDs. Timestamps use PostgreSQL timestamptz and UTC in the container. The studio displays the browser's local time.

The composite foreign key from ledger (user_id, job_id) to jobs prevents linking another account's job. An initial entry has no job. Partial unique indexes allow one initial allocation per user and one terminal effect per job. The unique job and kind pair prevents duplicate reserves. The database checks each permitted pair of deltas, legal states and nonnegative bounded balances. Restricted SQL routines enforce transition order and update ledger and account together.

Owner, creation time and UUID indexes support stable newest-first pages. Offset paging can shift when new records arrive. Status and update time support stale-job review. Use the manual reconciliation command for recovery. SQLAlchemy uses a bounded pool with pre-ping and one session per transaction. Exceptions roll back the transaction.
