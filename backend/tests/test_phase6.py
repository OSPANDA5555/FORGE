"""Security contracts for the isolated FORGE application and two synthetic owners."""
import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError

from backend.app import api, auth
from backend.app.db import transaction
from backend.app.main import app, logger
from backend.app.models import Job
from backend.tests.test_phase2 import anyio_backend, client, credentials, isolated, pair, snapshot
from worker import dispatch, tasks


def test_api_contract_has_no_public_operation_controls():
    expected = {
        "GET": {"/api/auth/me", "/api/credits/balance", "/api/credits/history",
                "/api/jobs", "/api/jobs/{job_id}", "/api/generation-cost"},
        "POST": {"/api/auth/register", "/api/auth/login", "/api/generate"},
    }
    operations = {(method, path) for path, spec in app.openapi()["paths"].items()
                  if path.startswith("/api/") for method in spec}
    assert operations == {(method.lower(), path) for method, paths in expected.items() for path in paths}
    assert app.openapi_url is None and app.docs_url is None and app.redoc_url is None
    print("Nine API operations. No credit adjustment, cancellation, settlement, role or recovery route.")


@pytest.mark.anyio
async def test_uniform_registration_no_second_allocation(client):
    data = credentials("test")
    replies = await asyncio.gather(*(client.post("/api/auth/register", json=data) for _ in range(3)))
    assert all(r.status_code == 200 and r.json() == {"message": "Sign in to continue"} for r in replies)
    with transaction() as db:
        owner = db.scalar(text("select id from login_record(:email)"), {"email": data["email"]})
    assert snapshot(owner) == (100, 0, 100, 1)
    print("Three concurrent registrations. Identical acknowledgments, one allocation.")


@pytest.mark.anyio
async def test_bearer_contract(client, pair, monkeypatch):
    (owner, headers), _ = pair
    now = datetime.now(UTC)
    claims = {"sub": str(owner), "iss": "forge", "aud": "studio", "iat": now,
              "exp": now + timedelta(minutes=1)}
    test_key = secrets.token_bytes(64)
    with monkeypatch.context() as patch:
        patch.setattr(auth, "signing_key", lambda: test_key)
        other_algorithm = jwt.encode(claims, test_key, algorithm="HS384")
        rejected = await client.get("/api/auth/me", headers={"Authorization": "Bearer " + other_algorithm})
        assert rejected.status_code == 401
    for value in ("Basic invalid", "Bearer ", "Bearer malformed"):
        response = await client.get("/api/auth/me", headers={"Authorization": value})
        assert response.status_code == 401
        assert response.json() == {"error": {"status": 401, "message": "Invalid credentials or token"}}
        assert response.headers["www-authenticate"] == "Bearer"
    repeated = list(headers.items()) * 2
    assert (await client.get("/api/auth/me", headers=repeated)).status_code == 401
    assert (await client.get("/api/generation-cost")).status_code == 401
    print("Invalid scheme, missing bearer, unsupported algorithm and ambiguous headers returned 401.")


@pytest.mark.anyio
async def test_completed_result_and_ledger_belong_to_one_owner(client, pair):
    (first, own), (second, other) = pair
    headers = {**own, "Idempotency-Key": "bound-input"}
    prompt = "A traveller's map of the fictional Côte d'Azur"
    response = await client.post("/api/generate", headers=headers, json={"prompt": prompt})
    assert response.status_code == 202
    path = response.json()["status_url"]
    with transaction(first) as db:
        job = db.scalars(select(Job).filter_by(user_id=first)).one()
        assert job.prompt == prompt and job.cost == 10
    while True:
        row = dispatch.claim()
        assert row and dispatch.record(row)
        if row.job == job.id:
            break
    lease = tasks.start(job.id)
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "SUCCEEDED"
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "STALE"
    result = (await client.get(path, headers=own)).json()
    assert result["result_ref"] == f"mock://forge/{job.id}"
    assert not {"prompt", "user_id", "request_key", "lease_id"} & result.keys()
    hidden = await client.get(path, headers=other)
    missing = await client.get(f"/api/jobs/{uuid4()}", headers=other)
    assert hidden.status_code == missing.status_code == 404 and hidden.json() == missing.json()
    assert (await client.get("/api/jobs", headers=own)).json() == [result]
    assert (await client.get("/api/jobs", headers=other)).json() == []
    for h, balance, count in ((own, 90, 3), (other, 100, 1)):
        assert (await client.get("/api/credits/balance", headers=h)).json()["balance"] == balance
        history = (await client.get("/api/credits/history", headers=h)).json()
        assert len(history) == count
        assert all(e["job_id"] is None or (h == own and e["job_id"] == str(job.id)) for e in history)
    for h in (own, other):
        assert (await client.patch(path, headers=h, json={"status": "FAILED"})).status_code == 405
        assert (await client.patch("/api/auth/me", headers=h, json={"role": "admin"})).status_code == 405
    assert snapshot(first) == (90, 0, 90, 3) and snapshot(second) == (100, 0, 100, 1)
    print("Owner mock result 200, foreign and missing 404. Distinct histories, one settlement, PATCH 405.")


@pytest.mark.anyio
async def test_generation_validation_keeps_ledger_unchanged(client, pair):
    (owner, auth_headers), _ = pair
    headers = {**auth_headers, "Idempotency-Key": "validation"}
    for payload in ({}, {"prompt": 12}, {"prompt": "x" * 2001}, {"prompt": "  "},
                    {"prompt": "demo", "cost": -10}, {"prompt": "demo", "cost": "zero"},
                    {"prompt": "demo", "user_id": str(uuid4())}, {"prompt": "demo", "status": "SUCCEEDED"}):
        response = await client.post("/api/generate", headers=headers, json=payload)
        assert response.status_code == 422
        assert response.json() == {"error": {"status": 422, "message": "Invalid request"}}
    for path in ("jobs/not-a-uuid", "jobs?limit=0", "credits/history?offset=100001"):
        assert (await client.get("/api/" + path, headers=auth_headers)).status_code == 422
    assert (await client.get("/api/generation-cost", headers=auth_headers)).json() == {"credits": 10}
    assert snapshot(owner) == (100, 0, 100, 1)
    print("Invalid input and client-selected costs rejected. Price 10, balance 100, held 0.")


@pytest.mark.anyio
async def test_request_media_and_errors(client):
    for path in ("/api/auth/login", "/api/auth/register", "/api/generate"):
        response = await client.post(path, content="synthetic", headers={"Content-Type": "text/plain"})
        assert response.status_code == 415
        assert response.json() == {"error": {"status": 415, "message": "Expected application/json"}}
        assert response.headers["cache-control"] == "no-store"
    malformed = await client.post("/api/auth/login", content="{", headers={"Content-Type": "application/json"})
    assert malformed.status_code == 422 and malformed.json()["error"]["message"] == "Invalid request"


@pytest.mark.anyio
async def test_sanitized_dependency_and_handler_errors(client, pair, monkeypatch):
    (_, headers), _ = pair
    logs = []
    monkeypatch.setattr(logger, "log", lambda level, line: logs.append(line))
    for failure, expected in ((OperationalError("private-fixture", None, Exception()), 503),
                              (RuntimeError("private-fixture"), 500)):
        def unavailable(*args):
            raise failure
        monkeypatch.setattr(api, "transaction", unavailable)
        response = await client.get("/api/credits/balance", headers=headers)
        assert response.status_code == expected and response.json()["error"]["status"] == expected
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-request-id"] in logs[-1]
        assert all(word not in response.text + logs[-1]
                   for word in ("private-fixture", "Traceback", headers["Authorization"].split()[1]))
    print("Simulated dependency and handler exceptions yielded sanitized 503 and 500 with correlation IDs.")
