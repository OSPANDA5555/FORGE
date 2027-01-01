"""FORGE local studio and account API."""
import asyncio
import json
import logging
import os
import time
from datetime import UTC, datetime

from prometheus_client import start_http_server
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from uuid import uuid4
from starlette.exceptions import HTTPException

from . import api, auth, metrics, guard
from .db import transaction


@asynccontextmanager
async def lifespan(app):
    auth.signing_key()
    server = transport = None
    if os.getenv("FORGE_METRICS") == "1":
        transport, _ = await asyncio.get_running_loop().create_datagram_endpoint(
            guard.EdgeEvents, local_addr=("0.0.0.0", 9103))
        server, _ = start_http_server(9100, registry=metrics.registry)
    try:
        yield
    finally:
        if transport:
            transport.close()
        if server:
            server.shutdown()
            server.server_close()


FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app = FastAPI(lifespan=lifespan, title="FORGE", docs_url=None, redoc_url=None, openapi_url=None)


async def require_json(request: Request):
    if request.method == "POST":
        media = request.headers.getlist("content-type")
        if len(media) != 1 or media[0].partition(";")[0].strip().lower() != "application/json":
            raise HTTPException(415)


app.include_router(auth.router, dependencies=[Depends(require_json)])
app.include_router(api.router, dependencies=[Depends(require_json)])

logger = logging.getLogger("forge")
logger.setLevel(os.getenv("FORGE_LOG_LEVEL", "INFO").upper())
logger.propagate = False
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())


@app.middleware("http")
async def log_request(request: Request, call_next):
    request.state.request_id = uuid4()
    started = time.monotonic()
    metrics.active.inc()
    rule = None
    try:
        rule = await guard.inspect_request(request)
        if rule:
            request.state.security = "waf_block"
            response = error(403, "Request rejected")
        else:
            response = await call_next(request)
    except Exception:
        response = error(500, "Internal server error")
    finally:
        metrics.active.dec()
    elapsed = time.monotonic() - started
    status = response.status_code
    route = getattr(request.scope.get("route"), "path", "unmatched")
    method = request.method if request.method in {"GET", "POST", "HEAD", "OPTIONS", "DELETE", "PUT", "PATCH"} else "OTHER"
    reason = getattr(request.state, "security", None)
    if not reason:
        if status == 401:
            reason = "authentication"
        elif status == 403:
            reason = "authorization"
        elif status == 404 and route == "/api/jobs/{job_id}":
            reason = "hidden_or_missing"
    if reason:
        metrics.security.labels(reason).inc()
    metrics.observe(method, route, status, elapsed)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers.setdefault("X-Request-ID", str(request.state.request_id))
    level = logging.ERROR if status >= 500 else logging.INFO
    logger.log(level, json.dumps({
        "timestamp": datetime.now(UTC).isoformat(), "service": "api",
        "event": "http_response", "level": logging.getLevelName(level),
        **({"security": reason, "rule": rule} if reason else {}),
        "method": method, "route": route, "status": status,
        "request_id": response.headers["X-Request-ID"], "duration_ms": round(elapsed * 1000, 3),
    }))
    return response


def error(status: int, message: str, headers=None) -> JSONResponse:
    return JSONResponse(
        {"error": {"status": status, "message": message}},
        status_code=status,
        headers=headers,
    )


@app.exception_handler(OperationalError)
async def unavailable(request: Request, exc: OperationalError):
    return error(503, "Service unavailable")


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    message = {429: "Too many requests", 503: "Service unavailable", 401: "Invalid credentials or token", 403: "Forbidden",
               415: "Expected application/json", 404: "Not found", 405: "Method not allowed"}.get(
        exc.status_code, "Request failed"
    )
    return error(exc.status_code, message, exc.headers)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    return error(422, "Invalid request")


@app.exception_handler(Exception)
async def internal_error(request: Request, exc: Exception):
    return error(500, "Internal server error")


@app.get("/")
async def index():
    return {"name": "FORGE", "health": "/health", "frontend": "/studio"}


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok", "scope": "application"},
                        headers={"Cache-Control": "no-store"})


@app.get("/studio")
async def studio():
    return FileResponse(FRONTEND / "index.html")


@app.get("/style.css")
async def stylesheet():
    return FileResponse(FRONTEND / "style.css")


@app.get("/status.js")
async def status_script():
    return FileResponse(FRONTEND / "status.js")


@app.get("/studio.js")
async def studio_script():
    return FileResponse(FRONTEND / "studio.js")

@app.get("/ready")
def readiness():
    # Do not require Redis. Accepted jobs have a durable SQL outbox.
    try:
        with transaction() as session:
            session.execute(text("SET LOCAL statement_timeout = '2s'"))
            ok = session.scalar(text("""
                SELECT current_user='forge_app'
                  AND NOT pg_is_in_recovery()
                  AND current_setting('transaction_read_only')='off'
                  AND has_function_privilege('reserve_job(text,text,uuid)','EXECUTE')
                  AND has_table_privilege('accounts','SELECT')
                  AND has_table_privilege('ledger','SELECT')
                  AND has_column_privilege('jobs','id','SELECT')
                  AND has_column_privilege('users','email','SELECT')
                  AND has_function_privilege('login_record(text)','EXECUTE')
            """))
    except SQLAlchemyError:
        ok = False
    return JSONResponse({"status": "ready" if ok else "unavailable"},
                        status_code=200 if ok else 503, headers={"Cache-Control": "no-store"})
