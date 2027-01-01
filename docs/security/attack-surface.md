# FORGE interface inventory

This inventory uses route declarations and the local Compose and Nginx configurations. "Public" means reachable without a FORGE account from the developer's loopback interface. Protected routes require a single valid Bearer credential. Both user and admin have only their own records on these routes. No admin bypass is implemented.

```mermaid
flowchart TB
  B[Local browser] --> N[Nginx on loopback]
  N --> S[Studio and static assets]
  N --> U[Public index and health]
  N --> A[Registration and login]
  N --> T[Bearer authentication]
  T --> R[Profile and credit reads]
  T --> J[Own job reads and generation]
  A --> D[(PostgreSQL)]
  R --> D
  J --> D
  D --> Q[Outbox dispatcher]
  Q --> K[(Redis)]
  K --> W[Celery worker]
  W --> D
  O[Local operator] --> G[Authenticated Grafana]
  G --> P[Private monitoring]
  O --> C[Internal reconciliation CLI]
  C --> D
```

## HTTP contracts

| Method and path | Authentication and role | Ownership, input and validation | Risk to control |
|---|---|---|---|
| GET / | Public | No input, fixed application links | Debug or internal link exposure |
| GET /health | Public | No input, application liveness only | Overstating dependency health |
| GET /studio | Public | Fixed HTML file, no filename input | Browser script and form policy |
| GET /style.css, /status.js, /studio.js | Public | Fixed static files, Nginx also handles HEAD | Embedded secrets or stale assets |
| POST /api/auth/register | Public | JSON email and password only, ASCII normalized email, nonblank password of 12–128 characters. Server generates ID and assigns user role. | Role injection, direct email disclosure, extra allocations |
| POST /api/auth/login | Public | Same credential model, no caller-selected role | Account disclosure, credential logging |
| GET /api/auth/me | Bearer, either role | Profile from verified subject only | Excess profile fields |
| GET /api/credits/balance | Bearer, either role | Current account only. No owner selector. Unused query arguments cannot change identity. | Foreign balance access |
| GET /api/credits/history | Bearer, either role | Owner-filtered ledger, validated Page | Foreign ledger data, large response |
| GET /api/generation-cost | Bearer, either role | No input. Server reports the current integer cost. | Trusting UI pricing |
| POST /api/generate | Bearer, either role | Own job only. JSON prompt, trimmed 1–2000 characters, no NUL. Mandatory Idempotency-Key of 1–128 letters, digits, underscores, dots or hyphens. | Duplicate reservations, cost manipulation |
| GET /api/jobs | Bearer, either role | Owner-filtered history, validated Page | Unnecessary fields or other owners' work |
| GET /api/jobs/{job_id} | Bearer, either role | UUID and owner match. Missing and foreign jobs share 404. | Unauthorized mock result access |
| GET /ready | Internal app listener only | No caller input, application SQL readiness | Revealing dependency state |

Page accepts limit 1–100 and offset 0–100000, defaulting to 20 and 0. Extra pagination and JSON fields are forbidden. The public proxy caps request bodies at 32 KiB. The API provides compatibility routes for the same static files. Only Nginx serves them to ordinary clients. The index and health checks need no credentials. The schema is generated in process for regression assertions only. No Swagger UI, ReDoc or OpenAPI path is enabled.

## Non-browser interfaces

- PostgreSQL holds identities, hashes, balances, ledger entries, jobs, prompts and outbox state. A mock result is a string on an authorized job response. There is no file server, download route or media object store.
- The dispatcher claims events and publishes a UUID. Celery reads from the private broker. Settlement, release, retries and reconciliation run in service code. There is no HTTP job mutation, cancellation, admin panel, role editor or credit adjustment route. A role guard exists for future use and has a test-only consumer.
- Internal HTTP includes application metrics on 9100, exporter GET /health and GET /metrics plus POST /alerts on 9101, and browser check GET /metrics on 9102. Prometheus on 9090 and Alertmanager on 9093 expose only internal operator interfaces. Grafana on 127.0.0.1:3000 is a distinct operator application with sign-in. Its health route is separate from authenticated dashboard data.
- Docker operators control the release process, environment, mounted data and backups. The browser never needs those capabilities. See [network matrix](../architecture/network-design.md), [trust diagram](../architecture/trust-boundaries.md) and [observability design](../architecture/observability.md).
