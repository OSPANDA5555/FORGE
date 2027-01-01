# Infrastructure audit · Phase 4

Scope was limited to local FORGE images, Docker configuration, existing source, synthetic records and isolated test projects. The Phase 3 service stack passed its functional baseline. Findings cover operational risks, with no external security testing.

| Area | Original observation | Remediation and verification |
|---|---|---|
| Ingress | FastAPI published loopback directly. No reverse proxy or deployed-asset regression check. The existing frontend already used relative paths. | Only Nginx publishes 127.0.0.1. HTML, CSS and JS served by Nginx. A disposable absolute localhost API script failed smoke validation. |
| Networks | All services shared the default network. Database and broker already had no host mappings. | Edge, database and broker networks. Runtime inspection and TCP probes verified permitted and denied pairs. |
| Images | Floating Python and PostgreSQL bases. Queue dependencies resolved twice. SQLAlchemy pulled an implicit greenlet version. | Pinned digests, explicit greenlet, queue lock installed once, wheel-only pip and separate build targets. Build metadata and packaged files compared across projects. Digests require periodic review for updates. |
| Privileges | Application UID 10001 existed. Writable root filesystems, default Linux capabilities and missing memory limits remained. | Non-root Nginx, API, queue and Redis. Read-only roots with temporary storage and dropped capabilities. PostgreSQL uses its image entrypoint to prepare storage and drops privileges. Runtime PID 1 was UID 70. |
| Health | API health showed liveness only. Worker ping and dispatcher progress signal existed. | Added SQL-backed readiness, proxy static probe, dependency-specific checks. Verified database outage 503 and broker outage 200 on private readiness while liveness stayed 200. |
| Shutdown | Dispatcher had no SIGTERM handler. Worker already allowed warm shutdown. | Dispatcher now stops acquiring work on termination, and finishes the current iteration within the available grace. Forced interruption relies on outbox recovery. |
| Secrets | Generated values were ignored. No insecure password defaults found. Missing and weak credentials could pass some setup paths. | Validate distinct random-format values in setup and release tools. Reject unsafe placeholders. Ignore dumps and state. Sampled served assets, image metadata and recent logs. Docker operators can inspect credentials. |
| Storage and rollback | Named volumes existed. No repeatable release history or tested restore procedure. | Image manifests, exact schema guard, explicit smoke gate, synthetic failure rehearsal and scratch restore. Volume loss, host compromise and incompatible migrations still require independent recovery planning. |
| Configuration | Browser was same-origin but no protection against the fictional incident. Generation delay was hardcoded. | Browser asset test, proxy smoke and incident rehearsal. Bounded runtime delay 30–90 seconds with separate isolated test override. |

## Remaining limits

The stack is local HTTP with no public TLS, WAF, bot protection, high availability or managed secret storage. API and proxy share an edge network. Docker network isolation does not authenticate users. The worker and dispatcher share broker authentication. Database owner and Docker privileges remain sensitive. Checks do not cover all historical log entries, every image layer byte, vulnerable dependencies or production hardening. The known duplicate-email disclosure remains tracked in [findings](findings-register.md).

The image recipe pins [official Nginx image](https://raw.githubusercontent.com/docker-library/official-images/master/library/nginx) inputs. Operational references include [Nginx proxy behavior](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) and [PostgreSQL restore](https://www.postgresql.org/docs/16/app-pgrestore.html). Local findings are based on observed behavior in [Phase 4 evidence](../../evidence/phase-4/).
