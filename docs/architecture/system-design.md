# FORGE system design

```mermaid
flowchart TB
  B[Browser] -->|loopback HTTP| N[Nginx assets and IP limits]
  N -->|API| F[Request firewall]
  F --> A[FastAPI and verified user]
  A -->|admission| L[(Private limit Redis)]
  N -.->|rate event UDP| A
  A -->|role forge_app| D[(PostgreSQL)]
  M[Alembic] -->|schema owner| D
  Q[Outbox dispatcher] -->|claim and record| D
  Q -->|JSON job ID| R[(Private Redis)]
  R -->|Celery delivery| W[Worker pool]
  W -->|claim and settle| D
  J[Browser check] --> N
  P[Prometheus] --> A
  P --> J
  P --> E[State exporter]
  E --> D
  E --> R
  G[Local Grafana] --> P
  P --> H[Alertmanager]
  H --> E
  C[Internal reconciliation command] -->|recheck stale jobs| D
```

PostgreSQL is authoritative for users, jobs, outbox and accounting. Nginx and authenticated Grafana publish separate loopback ports. Nginx serves the existing frontend and forwards API requests to the private backend. The browser polls the API for states. It receives no broker or database credentials. New generation attempts require the private rate counter. Processing uses an independent Redis broker. The dispatcher and worker run separate non-root processes. Their database credentials allow different routines. No Celery result store is required.

A single local database makes reservation and publication intent one atomic operation. Sending directly to Redis from an HTTP transaction risks lost work or delivery before commit. The [outbox](transactional-outbox.md) closes this gap. Lease checks prevent a previous attempt from completing a recovered job. A mock reference is a string, with no media server.

Broker or worker outages delay processing. Database unavailability blocks new transactions. HTTP liveness remains independent. Reconciliation is a manual internal operation. Application images are versioned and checked by the [release scripts](../runbooks/deployment.md). See the [monitoring design](observability.md) for failure signals and limitations. See [edge security](../security/edge-security.md) for blocking and failure behavior.

## Why Compose

This assessment needs one local host, persistent volumes, isolated test projects, private service DNS, resource limits and health checks. Compose declares these in a reviewable file and requires no cluster or paid provider. Kubernetes would add a control plane, workload definitions, ingress and storage administration without exercising a multi-node requirement. Terraform is useful for provisioning infrastructure resources, but there is no external infrastructure to create here. Single-host downtime and host-level failure remain accepted limitations. See the [network and dependency matrix](network-design.md).
