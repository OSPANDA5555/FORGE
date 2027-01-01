import json

import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.main import app, logger

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as session:
        yield session


def assert_json(response, status, body):
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert response.json() == body


async def test_root(client):
    assert_json(await client.get("/"), 200, {
        "name": "FORGE", "health": "/health", "frontend": "/studio"
    })


async def test_health(client):
    response = await client.get("/health")
    assert_json(response, 200, {"status": "ok", "scope": "application"})
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("method,path,status,message", [
    ("GET", "/missing", 404, "Not found"),
    ("POST", "/health", 405, "Method not allowed"),
    ("GET", "/.env", 404, "Not found"),
])
async def test_errors(client, method, path, status, message):
    response = await client.request(method, path)
    assert_json(response, status, {"error": {"status": status, "message": message}})
    if status == 405:
        assert "GET" in response.headers["allow"]


async def test_unexpected_error(client, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("synthetic private detail")

    monkeypatch.setattr("backend.app.main.FileResponse", fail)
    assert_json(await client.get("/studio"), 500, {
        "error": {"status": 500, "message": "Internal server error"}
    })


async def test_logs_omit_query(client, monkeypatch):
    records = []
    monkeypatch.setattr(logger, "log", lambda level, line: records.append(json.loads(line)))
    await client.get("/health?example=synthetic")
    assert len(records) == 1 and "synthetic" not in str(records)
    row = records[0]
    assert row.pop("timestamp").endswith("+00:00")
    assert row.pop("duration_ms") >= 0 and row.pop("request_id")
    assert records == [{
        "service": "api",
        "event": "http_response", "level": "INFO", "method": "GET",
        "route": "/health", "status": 200,
    }]


async def test_studio(client):
    page = await client.get("/studio")
    assert page.status_code == 200
    assert "<button disabled>" in page.text
    for path in ("/style.css", "/status.js"):
        assert path in page.text
        assert (await client.get(path)).status_code == 200
