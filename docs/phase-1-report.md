# Phase 1 verification

> Historical Phase 1 record. For the current PostgreSQL setup, implemented controls and remaining risks see the [Phase 2 report](reports/phase-2-report.md) and [database security notes](security/database-security.md).

**Phase 1 container verification passed.** The [README](../README.md) gives setup steps for both local Python and Docker Compose.

## Initial host checks

Codex used Python 3.12.14 in an isolated virtual environment outside the repository.

| Check | Observed result |
|---|---|
| python -m pytest -q | 8 passed in 0.21s on the recorded rerun. Tests cover the JSON index, health and cache policy, 404, 405 and Allow header, blocked .env path, sanitized 500, query omission and studio assets. |
| python -m pip check | No broken requirements found. A separate clean runtime-only install imported the app successfully. |
| python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log | Startup succeeded. The verification server was stopped after checks. |
| curl -fsS http://127.0.0.1:8000/health | Returned `{"status":"ok","scope":"application"}`. |
| Headless Chrome using temporary Playwright tooling | At 1366 and 375 pixels wide the studio reported online, had no horizontal overflow and disabled generation. Blocking the local health request produced unavailable. Restoring it recovered online without a reload. |
| Local Mermaid rendering in Chrome | Both diagrams rendered and were visually reviewed. |
| docker compose config --quiet | Exit 0. The daemon was unavailable during this initial check. The follow-up below resolved the gap. |

## Docker Desktop follow-up

Codex used the local desktop-linux context with Docker Engine 29.10.2 and Compose v5.8.1. The earlier eight pytest cases ran on the host. The following checks exercised the built image and its published port.

| Check | Observed result |
|---|---|
| `docker compose config --quiet` and `docker compose up --build -d` | Both exited 0. Compose built forge-app and started forge-app-1. |
| `docker compose ps` and `docker compose exec -T app id` | The app was running with UID and GID 10001. Host binding was `127.0.0.1:8000->8000/tcp`. |
| `docker compose exec -T app python -V` and `docker compose exec -T app python -m pip check` | Python 3.12.16. No broken requirements. Pip disabled its unwritable cache for the non-root user. |
| `docker compose exec -T app find /forge -type f` | Six files appeared under /forge, comprising two Python files, three frontend files and requirements.txt. No .env or tests appeared there. |
| Local HTTP checks using HTTPX | GET / and GET /health returned the expected JSON with 200. Health included Cache-Control no-store and application scope. GET /.env and GET /missing returned JSON 404. POST /health returned JSON 405 with GET in Allow. |
| Studio and assets | GET /studio, /style.css and /status.js each returned 200. Headless Chrome showed “API online” at widths of 1366 and 375 pixels with no horizontal overflow. Generation stayed disabled at both widths. |
| `docker compose stop app` followed by `docker compose start app` | The open studio showed “API unavailable” while stopped and recovered automatically without a page reload. Compose logs showed graceful shutdown, startup and two successful health requests after restart. |

The app was left running at [FORGE Studio](http://127.0.0.1:8000/studio) after verification. Run `docker compose down` from the repository root to stop it and free port 8000 before starting the host server.

## Exposure review

Reviewed public files, explicit route mappings, configuration, ignore rules and candidate Git files. The example contains only FORGE_LOG_LEVEL=INFO. Git ignored .env, .env.local and demo.key in a path check. A targeted text search for private key headers, credentials in URLs and common secret assignments found no matches. No real credentials identified. This limited review cannot guarantee absence of secrets. No commit, push or external target testing was performed.

## Remaining checks

Student verification remains open. The browser checks were one-off observations outside pytest. The validation error handler has no current route with required inputs. No claim is made about production readiness, real generation, service integrations, capacity or future controls.
