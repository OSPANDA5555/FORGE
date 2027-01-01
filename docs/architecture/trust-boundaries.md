# Phase 8 trust boundaries

```mermaid
flowchart TB
  B[Local browser] -->|loopback HTTP| N[Nginx and Studio]
  O[Trusted operator] -->|separate sign-in| G[Grafana]
  subgraph Application
    N -->|JSON| A[FastAPI]
    W[Worker and recovery CLI]
    Q[Outbox dispatcher]
  end
  subgraph Private_data
    D[(PostgreSQL)]
    R[(Redis)]
  end
  subgraph Monitoring
    P[Prometheus] --> H[Alertmanager]
    P --> E[Exporter]
    H -->|local notifications| E
    P --> J[Browser check]
  end
  G --> P
  J --> N
  A -->|private counters| L[(Admission Redis)]
  A -->|RLS and reservation| D
  W -->|lease routines| D
  Q -->|claim routines| D
  Q -->|publish| R
  R -->|job ID| W
  P -->|metrics| A
  E -->|aggregate| D
  E -->|restricted reads| R
```

The browser is outside the application trust boundary. The public origin allows same-origin JavaScript and fetch, blocks native form posts and disables caching. Ownership is checked in the API and scoped SQL transactions. The monitoring login is separate. Privileged releases and Alembic are operated through Docker, outside HTTP routing. See the [interface inventory](../security/attack-surface.md).

- Browser input is untrusted. The API validates JWTs, derives ownership and cost, binds database parameters and rejects client-selected extra fields. All user reads retain explicit owner filters and RLS. Never log the Authorization header.
- Separate internal database and broker networks limit reachability. Nginx joins edge and the browser probe network. The app cannot connect directly to Redis. A shared Redis password protects broker connections. A compromised broker principal could disrupt availability and deliver task identifiers. Only the job UUID is an application task argument. PostgreSQL supplies the correlation, owner, cost and processing token.
- SQL role separation constrains trusted service code. Worker and dispatcher share no JWT key or application DB password. A worker can complete jobs it claims. Protect its credentials and Docker access. A broker delivery alone cannot dictate the charge.
- Database initialization and Alembic are privileged operations. The recovery command uses worker privileges. Test-only administrator SQL in the fault harness runs in a disposable project. Local HTTP and Docker environment configuration are unsuitable for public deployment.

- Nginx forwards approved API paths, strips upstream version details and keeps /ready outside public routing. Proxy configuration is trusted. Server-side authorization still applies to every protected request.
- Release operators control image references, Compose and local credentials. Backup archives contain authentication hashes and must be handled as private data. Scratch restoration uses the same trusted PostgreSQL cluster. Review the [network inventory](network-design.md) and [audit](../security/infrastructure-audit.md).

- A separate telemetry network connects metrics producers, Prometheus, Alertmanager and Grafana. The state exporter bridges data networks using a restricted Redis ACL and SQL aggregate login. It receives no JWT, migration or worker secret. The journey process joins the browser network only. It can reach the proxy and Prometheus and uses a dedicated regular account.
- Grafana is a privileged local administration surface. Protect its private credentials. No monitoring service mounts the Docker socket. Host and co-network access are trust assumptions. See [monitoring security](../runbooks/monitoring.md#monitoring-security-review).

## Phase 7 SQL boundary

The API verifies a signed subject and binds it within each transaction. PostgreSQL trusts the API to choose that subject. A forgotten owner filter still encounters [RLS](../security/rls-policy-reference.md). Anyone controlling the SQL login can choose another subject. Registration uses a fresh server UUID before authentication. The restricted lookup for login works without an identity.

A second boundary lies at each owner-executed function. Reservation takes a key, prompt and correlation ID. Charge, owner and initial status come from trusted SQL. Processing requires an eligible job and settlement requires its current lease. The dispatcher handles IDs and tickets. Recovery shares worker authority. The exporter receives aggregate counts. Only the migration login can change these functions among FORGE roles.

## Phase 8 admission

Nginx applies rate limits to its direct peer, replaces forwarded address and scheme, and removes Forwarded, X-Real-IP and X-Forwarded-Host. Uvicorn ignores proxy headers. A client header cannot set an authenticated subject. The inspection middleware sees decoded JSON before the API handlers. The dedicated Redis credential permits bounded counter operations on generate keys only. Admission Redis has no host binding or broker network. The UDP notification path carries a fixed event marker. A trusted-network process could spoof or drop a marker. These metrics inform operators and never authorize requests.
