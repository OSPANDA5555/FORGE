"""Isolated real PostgreSQL and Redis. No dispatcher daemon in this suite."""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from redis import Redis
from sqlalchemy.exc import ProgrammingError

from backend.app.credits import create_pending
from backend.app.schemas import Submission
from backend.tests.test_phase2 import anyio_backend, client, isolated, owner, pair, snapshot
from worker import dispatch, tasks
from worker.runtime import query


@pytest.mark.anyio
async def test_submit_and_replay(client, pair, capsys):
    (uid, headers), (_, second) = pair
    data = {"prompt": "Synthetic comet"}
    path = "/api/generate"
    assert (await client.post(path, json=data)).status_code == 401
    assert (await client.post(path, json=data, headers=headers)).status_code == 422
    headers = {**headers, "Idempotency-Key": "same"}
    for invalid in [{"prompt": " "}, {**data, "cost": 0}, {**data, "fault": "once"}]:
        assert (await client.post(path, headers=headers, json=invalid)).status_code == 422

    before = time.monotonic()
    responses = await asyncio.gather(*(client.post(path, headers=headers, json=data)
                                        for _ in range(6)))
    assert time.monotonic() - before < 10
    assert all(r.status_code == 202 for r in responses)
    assert len({r.json()["job_id"] for r in responses}) == 1
    first = responses[0]
    location = first.headers["location"]
    assert location == first.json()["status_url"]
    assert first.json()["status"] == "PENDING"
    assert snapshot(uid) == (100, 10, 90, 2)
    other = await client.get(location, headers=second)
    assert other.status_code == 404
    assert (await client.post(path, headers=headers, json={"prompt": "different"})).status_code == 409
    captured = capsys.readouterr().out
    assert first.headers["x-request-id"] in captured
    assert data["prompt"] not in captured and headers["Authorization"].split()[1] not in captured
    print("Six concurrent 202 responses, one job and one hold. Other user HTTP", other.status_code)


@pytest.mark.anyio
async def test_insufficient_credit(client, pair, monkeypatch):
    # Exercise credit exhaustion at the maximum supported quota.
    monkeypatch.setattr("backend.app.guard.ACTIVE_LIMIT", 10)
    (uid, headers), _ = pair
    for i in range(11):
        response = await client.post("/api/generate", json={"prompt": "demo"},
                                     headers={**headers, "Idempotency-Key": str(i)})
        assert response.status_code == (202 if i < 10 else 409)
    assert snapshot(uid) == (100, 100, 0, 11)


@pytest.mark.parametrize("role,sql", [
    ("worker", "select * from users"),
    ("worker", "update accounts set balance=500"),
    ("worker", "select * from take_event()"),
    ("dispatch", "select * from jobs"),
    ("dispatch", "select * from start_attempt(gen_random_uuid())"),
    ("dispatch", "delete from outbox"),
    ("dispatch", "select * from ledger"),
])
def test_service_permissions(role, sql):
    with pytest.raises(ProgrammingError) as exc:
        query(role, sql)
    assert exc.value.orig.sqlstate == "42501"


def test_dispatch_and_fenced_claims(owner):
    job = create_pending(owner, Submission(request_key="queue", prompt="Private synthetic scene"))
    store = Redis.from_url(dispatch.celery.conf.broker_url)
    while True:
        row = dispatch.claim()
        assert row
        dispatch.publish(row)
        assert dispatch.record(row)
        if row.job == job.id:
            break
    assert not dispatch.record(row)
    assert store.llen("forge") > 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        claims = [x for x in pool.map(tasks.start, [job.id] * 6) if x]
    assert len(claims) == 1
    assert tasks.finish(job.id, uuid4(), "SUCCESS") == "STALE"
    assert tasks.finish(job.id, claims[0].token, "SUCCESS") == "SUCCEEDED"
    assert tasks.start(job.id) is None
    assert tasks.finish(job.id, claims[0].token, "SUCCESS") == "STALE"
    assert snapshot(owner) == (90, 0, 90, 3)
    print("Redis LPUSH observed, six concurrent claims, one lease, one charge")


def test_malformed_identifier_is_ignored(capsys):
    tasks.generate.run("invalid")
    assert "invalid_task" in capsys.readouterr().out


@pytest.mark.anyio
async def test_outbox_failure_rolls_back_everything(client, pair, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    (uid, headers), _ = pair
    execute = Session.scalar

    def fail_outbox(session, statement, *args, **kwargs):
        result = execute(session, statement, *args, **kwargs)
        if "reserve_job" in str(statement):
            raise OperationalError("synthetic internal detail", None, Exception())
        return result

    with monkeypatch.context() as patch:
        patch.setattr(Session, "scalar", fail_outbox)
        response = await client.post("/api/generate", json={"prompt": "mock"},
                                     headers={**headers, "Idempotency-Key": "abort"})
        assert response.status_code == 503
        assert "internal detail" not in response.text
    assert snapshot(uid) == (100, 0, 100, 1)
    assert (await client.get("/api/jobs", headers=headers)).json() == []
