# Edge security and route inventory

```mermaid
flowchart TB
  B[Studio or local client] -->|loopback 8000| N[Nginx peer rate zones and 32 KiB cap]
  N -->|assets| S[Static Studio files]
  N -->|API| F[JSON request inspection]
  F -->|allowed| A[FastAPI validation and verified identity]
  A -->|generation attempts| L[(Private limiter Redis)]
  A -->|reservation and active quota| D[(PostgreSQL and outbox)]
  D --> Q[Dispatcher]
  Q --> R[(Broker Redis)]
  R --> W[Celery workers]
  W -->|fenced completion| D
  N -.->|fixed UDP marker| M[API security counters]
  F -.-> M
  A -.-> M
  M -->|scraped by| P[Prometheus]
  P --> G[Local Grafana]
```

### Audit of the previous release

The Phase 7 image already bound the edge to loopback, overwrote forwarded addresses and enforced request and response controls. Its [configuration comparison](../../evidence/phase-8/compare.txt) shows the previous catch-all API proxy and zero limit zones. Phase 8 retains that proxy and adds seven rate zones plus an application-specific inspection step. FastAPI still has nine API operations.

| Surface | Visibility and cost |
|---|---|
| GET /, /health | Public JSON metadata and process liveness. No dependency claims. |
| GET /studio, /style.css, /studio.js, /status.js | Public fixed assets. No uploads, directory listing or media storage. |
| POST /api/auth/register and /api/auth/login | Public, expensive Argon2 work. Registration allocates a new account only on insertion. Login verifies the password even for an unknown email. |
| GET /api/auth/me and /api/generation-cost | Verified user, profile and numeric price. No role modification. |
| POST /api/generate | Verified user, admission counters, SQL hold, outbox and eventual worker time. Most expensive workflow. |
| GET /api/jobs and /api/jobs/{job_id} | Scoped job pages and individual status including mock references. Frequent polling expected. |
| GET /api/credits/balance and /api/credits/history | Private accounting data, bounded history pages. |
| /ready, /metrics, /docs, /redoc, /openapi.json | Public proxy returns 404. Internal readiness and separate metrics listeners remain private. |
| Other services | [Network matrix](../architecture/network-design.md). Grafana uses its own authenticated loopback port. PostgreSQL, both Redis services, Prometheus, Alertmanager and exporters have no host binding. |

Nginx keeps 10-second client header and body timeouts, a 15-second send timeout, 3-second upstream connection timeout, 10-second upstream send and 15-second read timeouts. These are operation or idle limits. They do not impose a single wall-clock deadline on a whole request. Oversized bodies return JSON 413. Upstream 502 and 504 map to generic 503. Responses retain no-store, nosniff, DENY framing, no-referrer and the restrictive same-origin content policy. No cross-origin access grant is added.

### Client identity

The direct peer determines every rate bucket. Docker may present a shared gateway for loopback callers. The proxy replaces X-Forwarded-For, scheme and request ID, drops X-Real-IP, Forwarded and X-Forwarded-Host, and Uvicorn ignores proxy headers. The API constructs its own correlation and verifies its own JWT. An IP identifies a network source, sometimes a whole household or office. It cannot establish account ownership.

A future CDN deployment would require an origin firewall, a reviewed provider address list and one verified client-address header accepted only from those sources. Without that work every request could appear to come from the CDN. No CDN configuration is enabled here.
