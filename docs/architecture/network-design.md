# Local infrastructure and network design

```mermaid
flowchart LR
  B[Browser] -->|127.0.0.1 port 8000| N[Nginx 8080]
  N -->|edge| A[FastAPI 8000]
  A -->|admission| L[(Limits 6379)]
  A -->|database| D[(PostgreSQL 5432)]
  M[Alembic] -->|database| D
  W[Celery] -->|database| D
  Q[Dispatcher] -->|database| D
  W -->|broker| R[(Redis 6379)]
  Q -->|broker| R
  D --- V[(data volume)]
  R --- P[(broker volume)]
```

## Port and dependency matrix

| Service | Networks | Listens or publishes | Startup dependency | Health signal |
|---|---|---|---|---|
| proxy | edge, browser | Container 8080, host 127.0.0.1:8000 by default | Healthy app | GET /studio |
| limits | admission | Private 6379 | Ephemeral counters | Authenticated PING |
| app | edge, database, telemetry, admission | Container 8000, 9100 and UDP 9103 | Successful migration and healthy limits on setup | GET /ready using runtime SQL role |
| db | database | Container 5432 only | Persistent volume and first-init scripts | TCP pg_isready |
| redis | broker | Container 6379 only | Broker volume and password | Authenticated PING |
| worker | database, broker | No published ports | Healthy Redis and completed migration | Targeted Celery ping |
| dispatcher | database, broker | No published ports | Same as worker | Loop heartbeat newer than 45 s |
| migrate | database | None | Healthy db | One-shot exit status and exact schema head |
| exporter | database, broker, telemetry | Private 9101 | SQL and Redis for data | HTTP /health and source gauges |
| journey | browser | Private 9102 | Proxy for checks | Metrics HTTP and journey timestamp |
| prometheus | telemetry, browser | Private 9090 | Persistent metrics volume | /-/ready |
| alertmanager | telemetry | Private 9093 | Persistent group state | /-/ready |
| grafana | telemetry, console | 127.0.0.1:3000 by default | Private operator credential | /api/health |
| reconciliation | worker context | None | SQL available | Manual command exit and scan results |

The deployment scripts enforce these gates explicitly when launching tagged services without automatic dependency recreation. The internal networks do not publish host ports. Services sharing a network can communicate in both directions. Segmentation reduces reachability but does not replace JWT validation, SQL grants, row ownership, authenticated Redis or host access control. The tests profile joins database, broker and admission for integration checks only.

The browser uses relative /api/ and /health paths. Only /studio, the three named assets, /, /health and /api/ are routed. /ready is private. Nginx resolves app through Docker DNS with a short cache so replacements need no hardcoded IP. It forwards its own request ID. The API returns the stored correlation for accepted or replayed submissions. The proxy hides backend banners, suppresses version details and logs only fixed rate rejection fields, limits bodies to 32 KiB and returns generic JSON for oversized requests and unavailable upstreams.

A live process can return /health while /ready fails. Readiness checks SQL availability, identity, required relation privileges, login function access and write mode. It is a probe, not a transactional test of all business paths. Broker outages delay processing. Limiter outages reject new generation requests even while /ready succeeds. A dispatcher heartbeat indicates loop progress even when a broker retry has been scheduled. Inspect job state and logs for delivery failures. Unhealthy Compose services are not automatically restarted solely because of health status. Process exits follow the restart policy.
