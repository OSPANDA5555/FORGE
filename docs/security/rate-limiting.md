# Rate limits and credit safety

These are local demonstration settings. They have not been sized for production or validated by a 50-user load test.

## Nginx per-peer limits

Each zone has 1 MiB shared memory keyed on the binary socket peer. The [Nginx leaky bucket](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html) admits an initial request and allows a bounded number of excess requests immediately with nodelay. Each admitted excess request consumes burst capacity until time replenishes it. A burst is not the sustained rate. Over-limit requests get JSON 429 with a conservative Retry-After of two seconds. Other traffic sharing that address may consume the next slot.

| Route group | Sustained requests/s | Excess burst | Reason |
|---|---:|---:|---|
| /api/auth/register | 1 | 5 | Argon2, profile and free allocation |
| /api/auth/login | 2 | 8 | Password verification and interactive retries |
| /api/generate | 5 | 20 | Expensive work has a second authenticated limit |
| /api/jobs and details | 60 | 100 | Studio polls every three seconds while active |
| /api/credits/* | 60 | 100 | Balance and history refresh together |
| /studio and three static assets | 100 | 150 | Page fan-out and proxy health checks |
| /, /health and remaining API paths | 20 | 40 | Low-cost reads, auth/me and price information |

The zones match paths regardless of method. Validation failures can consume slots. Unknown paths outside the routed surface return 404 directly. At 50 clients polling once every three seconds, one jobs request per refresh averages about 17/s and two credit reads average about 33/s. That estimate assumes even distribution. A synchronized sign-in burst from one shared address will be limited. A later authorized exercise should ramp users and record 429s separately.

## Per-user window

[guard.py](../../backend/app/guard.py) uses the existing pinned Redis image in a separate internal service called limits. Reusing the broker itself would require giving the API access to a network that Phase 7 verified was isolated. The admission store has no persistent volume, no public port and a separate generated credential. The default user ACL permits the script, basic client negotiation and counter operations on generate keys. The application has no broker password.

After authentication and request validation, a [Redis Lua operation](https://redis.io/docs/latest/develop/programmability/eval-intro/) increments one counter for the verified UUID, assigns a 30-second expiry on first use, and returns its value and TTL. Concurrent calls execute atomically. The 13th attempt and later return 429 with the remaining TTL rounded to at least one second. Attempts include replays, conflicts and subsequent quota failures. A rejected request never extends the window. Each subject can occupy only one short-lived key. A 32 MiB no-eviction cap bounds data memory. No token, IP, prompt or client key enters the counter.

A window starts on the first attempt. Adjacent windows permit a short burst around expiry. A restart loses counters. A timeout, command error or memory rejection returns 503 with Retry-After 5 before accounting begins. Previously accepted jobs still process. A broker outage leaves a durable SQL outbox. The dedicated limiter remains independent.

## Active quota and capacity

The default ACTIVE_JOB_LIMIT is 5, configurable from 1 through 10. The existing SQL function locks the account and checks idempotency and funds. The API counts pending, queued and processing rows under that same account lock before committing a new job. If the new row exceeds the cap, an exception rolls back the job, ledger, outbox and reservation. No dispatcher can see uncommitted work. A replay has the original server correlation and does not add a job. Insufficient credit or an input conflict can return 409 before this quota check.

All public submissions must use this transaction. The additional quota is enforced in service code. A compromised SQL role calling reserve_job directly would still face the Phase 7 accounting rules but would bypass the application quota. There is no hard global queue ceiling. The five-job ceiling bounds one user's outstanding work. The monitored queue depth and outbox age reveal pressure across accounts. Multiple accounts can still exhaust shared resources. The worker defaults to two processes, prefetch one, three attempts, a 105-second soft limit, 115-second hard limit and a 130-second SQL lease. Processing and retry do not hold database locks during simulation.
