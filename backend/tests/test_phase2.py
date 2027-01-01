"""PostgreSQL only. Run with sh scripts/test.sh."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

import jwt
import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import ProgrammingError

from backend.app import auth
from worker import dispatch, tasks
from worker.runtime import engine, query
from backend.app.credits import CreditConflict, create_pending
from backend.app.db import runtime_engine, transaction
from backend.app.main import app, logger
from backend.app.models import Account, Entry, Job
from backend.app.schemas import Submission


@pytest.fixture(scope="module", autouse=True)
def isolated():
    assert os.environ.get("FORGE_DB") == "forge_test"
    with transaction() as db:
        assert tuple(db.execute(text("select current_database(), current_user")).one()) == (
            "forge_test", "forge_app")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://local") as http:
            yield http


def credentials(name):
    return {"email": f"{name}-{uuid4().hex}@example.com", "password": secrets.token_urlsafe(18)}


async def signup(client, name):
    data = credentials(name)
    response = await client.post("/api/auth/register", json=data)
    assert response.status_code == 200
    assert response.json() == {"message": "Sign in to continue"}
    login = await client.post("/api/auth/login", json=data)
    assert login.status_code == 200
    token = login.json()["access_token"]
    with transaction() as db:
        row = db.execute(text("select * from login_record(:email)"), {"email": data["email"]}).one()
        assert row.password_hash.startswith("$argon2id$")
    return row.id, {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def pair(client):
    return await signup(client, "luna"), await signup(client, "orion")


@pytest.fixture
def owner():
    # Internal fixtures use the same registration transaction as the API.
    data = credentials("nova")
    auth.register(auth.Credentials(**data))
    with transaction() as db:
        return db.scalar(text("select id from login_record(:email)"), {"email": data["email"]})


def submit(owner, key="demo", prompt="Synthetic sunset"):
    return create_pending(owner, Submission(request_key=key, prompt=prompt), active_limit=10)


def snapshot(owner):
    with transaction(owner) as db:
        account = db.get(Account, owner)
        entries = db.scalars(select(Entry)).all()
        assert sum(row.balance_delta for row in entries) == account.balance
        assert sum(row.reserved_delta for row in entries) == account.reserved
        return account.balance, account.reserved, account.available, len(entries)


@pytest.mark.anyio
async def test_registration_login_duplicate_and_log_redaction(client, monkeypatch):
    logs = []
    monkeypatch.setattr(logger, "log", lambda level, line: logs.append(line))
    data = credentials("echo")
    register = "/api/auth/register"
    first = await client.post(register, json=data)
    duplicate = dict(data, email=data["email"].upper(), password=secrets.token_hex(16))
    repeated = await client.post(register, json=duplicate)
    assert first.status_code == repeated.status_code == 200
    assert first.content == repeated.content
    assert (await client.post("/api/auth/login", json=duplicate)).status_code == 401
    token = (await client.post("/api/auth/login", json=data)).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    me = await client.get("/api/auth/me", headers=headers)
    assert me.json() == {"email": data["email"], "role": "user"}
    assert me.headers["cache-control"] == "no-store"
    for wrong in [dict(data, password=secrets.token_hex(16)), credentials("unknown")]:
        rejected = await client.post("/api/auth/login", json=wrong)
        assert rejected.status_code == 401
        assert rejected.json()["error"]["status"] == 401
    assert logs and all(value not in "".join(logs) for value in [token, data["password"]])


@pytest.mark.anyio
async def test_privilege_escalation_rejected_and_admin_guard(client):
    data = credentials("vega")
    for bad in [dict(data, role="admin"), dict(data, email="bad"), dict(data, password="short")]:
        response = await client.post("/api/auth/register", json=bad)
        assert response.status_code == 422
        assert bad["password"] not in response.text
    _, headers = await signup(client, "orion")
    probe = FastAPI()
    probe.get("/probe", dependencies=[Depends(auth.require_admin)])(lambda: True)
    async with AsyncClient(transport=ASGITransport(app=probe), base_url="http://local") as test:
        assert (await test.get("/probe", headers=headers)).status_code == 403
    print("SELF-ASSIGNED ADMIN 422 | REGULAR USER ON TEST-ONLY ADMIN ROUTE 403")


@pytest.mark.anyio
async def test_unauthenticated_and_invalid_tokens(client, owner):
    for path in ("auth/me", "credits/balance", "credits/history", "jobs", f"jobs/{uuid4()}"):
        assert (await client.get("/api/" + path)).status_code == 401
    now = datetime.now(UTC)
    claims = dict(sub=str(owner), aud="studio", iss="forge", iat=now - timedelta(hours=1))
    expired = jwt.encode(dict(claims, exp=now - timedelta(minutes=1)), auth.signing_key())
    forged = jwt.encode(dict(claims, exp=now + timedelta(minutes=1)), secrets.token_bytes(32))
    for value in ("malformed", expired, forged, jwt.encode(claims, auth.signing_key())):
        response = await client.get("/api/auth/me", headers={"Authorization": "Bearer " + value})
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.anyio
async def test_placeholder_secret_refused_at_startup(monkeypatch):
    for invalid in ["", "change-me", "0" * 64, "0123456789abcdef" * 4]:
        monkeypatch.setenv("JWT_SECRET", invalid)
        with pytest.raises(RuntimeError):
            async with app.router.lifespan_context(app):
                pytest.fail("unsafe startup")


@pytest.mark.anyio
async def test_cross_user_job_and_credit_isolation(client, pair):
    (a, luna), (b, orion) = pair
    job = submit(a)
    path = f"/api/jobs/{job.id}"
    assert (await client.get(path, headers=luna)).json()["status"] == "PENDING"
    denied = await client.get(path, headers=orion)
    missing = await client.get(f"/api/jobs/{uuid4()}", headers=orion)
    assert denied.status_code == missing.status_code == 404
    assert denied.json() == missing.json()
    assert (await client.get("/api/jobs", headers=orion)).json() == []
    assert (await client.get("/api/jobs", headers=luna)).json()[0]["id"] == str(job.id)
    other = await client.get(f"/api/credits/balance?user_id={a}", headers=orion)
    assert other.json() == {"balance": 100, "reserved": 0, "available": 100}
    assert (await client.get("/api/credits/balance", headers=luna)).json()["available"] == 90
    assert len((await client.get("/api/credits/history", headers=orion)).json()) == 1
    assert (await client.get("/api/credits/history?offset=1&limit=1", headers=luna)).json()[0]["kind"] == "INITIAL"
    for path in ("jobs?limit=101", "jobs?offset=-1", "credits/history?user_id=x", "jobs/bad"):
        assert (await client.get("/api/" + path, headers=luna)).status_code == 422
    for path in ("jobs", "credits/balance"):
        assert (await client.post("/api/" + path, headers=luna)).status_code == 405
    with pytest.raises(ProgrammingError) as denied, transaction(b) as db:
        db.execute(text("update jobs set status='FAILED' where id=:id"), {"id": job.id})
    assert denied.value.orig.sqlstate == "42501"
    assert submit(b).id != job.id
    print("LUNA OWN JOB 200 | ORION CROSS-USER 404 = MISSING 404 | AVAILABLE 90 vs 100")


@pytest.mark.anyio
async def test_runtime_rls_and_pool_reset(pair):
    (a, _), (b, _) = pair
    submit(a)
    with transaction(b) as db:
        assert tuple(db.execute(text("select rolsuper,rolbypassrls from pg_roles where rolname=current_user")).one()) == (False, False)
        for table, key in [("users", "id"), ("accounts", "user_id"), ("jobs", "user_id"), ("ledger", "user_id")]:
            assert db.scalar(text(f"select count(*) from {table} where {key}=:a"), {"a": a}) == 0
    with pytest.raises(ProgrammingError) as denied, transaction(b) as db:
        db.execute(text("update accounts set reserved=10 where user_id=:a"), {"a": a})
    assert denied.value.orig.sqlstate == "42501"
    with runtime_engine().connect() as conn:
        with conn.begin():
            conn.execute(text("select set_config('forge.owner',:a,true)"), {"a": str(a)})
            assert conn.scalar(text("select count(*) from jobs")) == 1
        with conn.begin():
            assert conn.scalar(text("select count(*) from jobs")) == 0
    assert snapshot(a) == (100, 10, 90, 2)
    print("forge_app NOSUPERUSER NOBYPASSRLS | FOREIGN ROWS 0 IN 4 TABLES | SAME CONNECTION AFTER COMMIT 0")


@pytest.mark.parametrize("sql", [
    "update users set role='admin'", "delete from ledger", "update ledger set kind='SETTLE'",
    "select password_hash from users", "create table public.forbidden(x int)",
    "set role forge_owner", "truncate ledger",
])
def test_runtime_grants(owner, sql):
    with pytest.raises(ProgrammingError) as exc:
        with transaction(owner) as db:
            db.execute(text(sql))
    assert exc.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("change", ["balance=-1", "reserved=-1", "reserved=101"])
def test_account_writes_denied(owner, change):
    with pytest.raises(ProgrammingError) as denied:
        with transaction(owner) as db:
            db.execute(text("update accounts set " + change))
    assert denied.value.orig.sqlstate == "42501"
    assert snapshot(owner) == (100, 0, 100, 1)


def test_reservation_duplicate_and_conflicting_key(owner):
    assert snapshot(owner) == (100, 0, 100, 1)
    job = submit(owner)
    assert submit(owner).id == job.id
    with pytest.raises(CreditConflict, match="Idempotency"):
        submit(owner, prompt="Different")
    with pytest.raises(ValidationError):
        Submission(request_key="abc", prompt="synthetic", cost=1)
    assert snapshot(owner) == (100, 10, 90, 2)


def begin_attempt(job_id):
    while True:
        row = dispatch.claim()
        assert row and dispatch.record(row)
        if row.job == job_id:
            return tasks.start(job_id)


def test_settlement_once_and_state_machine(owner):
    job = submit(owner)
    assert tasks.start(job.id) is None
    lease = begin_attempt(job.id)
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "SUCCEEDED"
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "STALE"
    assert tasks.finish(job.id, lease.token, "PERMANENT") == "STALE"
    assert submit(owner).status == "SUCCEEDED"
    assert snapshot(owner) == (90, 0, 90, 3)
    with pytest.raises(ProgrammingError) as denied:
        with transaction(owner) as db:
            db.add(Entry(user_id=owner, job_id=job.id, kind="SETTLE",
                         balance_delta=-10, reserved_delta=-10))
    assert denied.value.orig.sqlstate == "42501"
    print("TWO SUCCESS CALLS | ONE SETTLEMENT | TOTAL 90 RESERVED 0 | DUPLICATE INSERT REJECTED")


@pytest.mark.parametrize("target", ["FAILED", "CANCELLED"])
def test_release_once(owner, target):
    job = submit(owner)
    if target == "FAILED":
        lease = begin_attempt(job.id)
        assert tasks.finish(job.id, lease.token, "PERMANENT") == target
        assert tasks.finish(job.id, lease.token, "PERMANENT") == "STALE"
    else:
        results = [query("worker", "select cancel_waiting(:j)", j=job.id)[0][0] for _ in range(2)]
        assert results == [True, False]
    assert submit(owner).status == target
    assert snapshot(owner) == (100, 0, 100, 3)


def test_rollback_after_flush(owner):
    with pytest.raises(RuntimeError), transaction(owner) as db:
        assert db.scalar(text("select reserve_job('demo','Synthetic',gen_random_uuid())"))
        raise RuntimeError("synthetic interruption")
    assert snapshot(owner) == (100, 0, 100, 1)
    with transaction(owner) as db:
        assert db.scalar(select(Job)) is None


def test_concurrent_overspending_prevented(owner):
    start = Barrier(12, timeout=15)

    def attempt(i):
        start.wait()
        try:
            return submit(owner, str(i)).id
        except CreditConflict as exc:
            assert "Insufficient" in str(exc)
            return None

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(attempt, range(12)))
    assert results.count(None) == 2
    assert snapshot(owner) == (100, 100, 0, 11)
    with transaction(owner) as db:
        assert len(db.scalars(select(Job)).all()) == 10
    print("12 CONCURRENT RESERVATIONS | 10 COMMITTED | 2 REJECTED | RESERVED 100 AVAILABLE 0")


def test_parallel_identical_submissions_and_settlements(owner):
    with ThreadPoolExecutor(max_workers=6) as pool:
        ids = list(pool.map(lambda _: submit(owner).id, range(6)))
    assert len(set(ids)) == 1
    assert snapshot(owner) == (100, 10, 90, 2)
    lease = begin_attempt(ids[0])
    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(lambda _: tasks.finish(ids[0], lease.token, "SUCCESS"), range(6)))
    assert outcomes.count("SUCCEEDED") == 1 and outcomes.count("STALE") == 5
    assert snapshot(owner) == (90, 0, 90, 3)
    print(f"PARALLEL RETRIES | {len(ids)} REQUESTS | {len(set(ids))} JOB | {len(outcomes)} SUCCESS CALLS | 1 CHARGE")


def test_settlement_rollback_and_retry(owner):
    job = submit(owner)
    lease = begin_attempt(job.id)
    with pytest.raises(RuntimeError), engine("worker").begin() as conn:
        assert conn.scalar(text("select finish_attempt(:j,:t,'SUCCESS',1)"),
                           dict(j=job.id, t=lease.token)) == "SUCCEEDED"
        raise RuntimeError("interrupted settlement")
    assert submit(owner).status == "PROCESSING"
    assert snapshot(owner) == (100, 10, 90, 2)
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "SUCCEEDED"
    assert snapshot(owner) == (90, 0, 90, 3)


@pytest.mark.anyio
async def test_rls_rejects_foreign_insert_and_rollback_clears_owner(pair):
    (a, _), (b, _) = pair
    with runtime_engine().connect() as conn:
        with pytest.raises(ProgrammingError) as exc:
            with conn.begin():
                conn.execute(text("select set_config('forge.owner',:a,true)"), {"a": str(a)})
                conn.execute(text("""
                    insert into jobs(id,user_id,request_key,prompt,cost,status)
                    values (:id,:b,'foreign','Synthetic',10,'PENDING')
                """), {"id": uuid4(), "b": b})
        assert exc.value.orig.sqlstate == "42501"
        with conn.begin():
            assert conn.scalar(text("select count(*) from accounts")) == 0
    print("FOREIGN JOB INSERT DENIED 42501 | SAME CONNECTION AFTER ROLLBACK 0")
