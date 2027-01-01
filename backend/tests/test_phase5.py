"""Actual registry, SQL and broker checks on forge_test only."""
import json
import os
import time
from uuid import uuid4

import psycopg
import pytest
from prometheus_client import generate_latest
from redis import Redis, ResponseError
from sqlalchemy.exc import ProgrammingError

from backend.app import metrics, main
from backend.app.credits import create_pending
from backend.app.db import transaction
from backend.app.models import Job
from backend.app.schemas import Submission
from backend.tests.test_phase2 import anyio_backend, client, isolated, owner, pair
from monitoring.exporter import broker, snapshot, registry
from worker import dispatch, tasks
from worker.runtime import query


def sample(name, **labels):
    return metrics.registry.get_sample_value("forge_" + name, labels) or 0


@pytest.mark.anyio
async def test_metrics_and_redaction(client, monkeypatch):
    logs = []
    monkeypatch.setattr(main.logger, "log", lambda level, line: logs.append(json.loads(line)))
    path = "/api/jobs/{job_id}"
    labels = dict(method="GET", route=path, status="401")
    before = sample("http_requests_total", **labels)
    count = sample("http_request_duration_seconds_count", route=path)
    seconds = sample("http_request_duration_seconds_sum", route=path)
    for _ in range(2):
        private = str(uuid4())
        r = await client.get("/api/jobs/" + private + "?secret=private-query",
                             headers={"Authorization": "Bearer private-token", "X-Request-ID": "private-id"})
        assert r.status_code == 401
        rendered = generate_latest(metrics.registry).decode() + str(logs)
        assert private not in rendered and "private-" not in rendered
        assert logs[-1]["request_id"] == r.headers["x-request-id"]
    assert sample("http_requests_total", **labels) == before + 2
    assert sample("http_request_duration_seconds_count", route=path) == count + 2
    assert sample("http_request_duration_seconds_sum", route=path) > seconds
    assert sample("http_requests_in_progress") == 0
    assert (await client.get("/metrics")).status_code == 404


@pytest.mark.anyio
async def test_exception_is_measured_once(client, monkeypatch):
    def fail(*args):
        assert sample("http_requests_in_progress") == 1
        raise RuntimeError("never-label-this")
    monkeypatch.setattr(main, "FileResponse", fail)
    labels = dict(method="GET", route="/studio", status="500")
    before = sample("http_requests_total", **labels)
    assert (await client.get("/studio")).status_code == 500
    assert sample("http_requests_total", **labels) == before + 1
    assert b"never-label-this" not in generate_latest(metrics.registry)


@pytest.mark.anyio
async def test_reservation_rejection_is_not_corruption(client, pair, monkeypatch):
    # Exercise credit exhaustion at the maximum supported quota.
    monkeypatch.setattr("backend.app.guard.ACTIVE_LIMIT", 10)
    (_, headers), _ = pair
    before = snapshot()
    rejected = sample("credit_reservation_failures_total")
    accepted = sample("generation_submissions_total", result="accepted")
    for i in range(11):
        r = await client.post("/api/generate", headers={**headers, "Idempotency-Key": str(i)},
                              json={"prompt": "Private scene"})
        assert r.status_code == (202 if i < 10 else 409)
    assert sample("generation_submissions_total", result="accepted") == accepted + 10
    assert sample("credit_reservation_failures_total") == rejected + 1
    assert snapshot()["credit_invariant_violations"] == before["credit_invariant_violations"]


def test_real_queue_and_worker_heartbeat():
    store = Redis.from_url(dispatch.celery.conf.broker_url)
    store.delete("pulse:worker")
    assert "worker_heartbeat_age_seconds" not in broker()
    tasks.worker_heartbeat()
    assert 0 <= broker()["worker_heartbeat_age_seconds"] < 5
    depth = store.llen("forge")
    store.rpush("forge", "synthetic")
    assert broker()["queue_depth"] == depth + 1
    store.rpop("forge")
    assert broker()["queue_depth"] == depth
    restricted = Redis(host="redis", username="monitor", password=os.environ["OBSERVER_PASSWORD"])
    with pytest.raises(ResponseError):
        restricted.lrange("forge", 0, 1)
    with pytest.raises(ResponseError):
        restricted.get("test:private")


def test_snapshot_grants():
    with pytest.raises(ProgrammingError):
        query("worker", "SELECT operational_snapshot()")
    with psycopg.connect(host="db", dbname="forge_test", user="forge_monitor",
                         password=os.environ["MONITOR_PASSWORD"], autocommit=True) as db:
        for table in ("jobs", "accounts", "users", "outbox", "ledger"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                db.execute("SELECT * FROM " + table)
    assert b"forge_credit_invariant_violations " in generate_latest(registry)


def test_job_outbox_retries_and_correlation(owner):
    initial = snapshot()
    job = create_pending(owner, Submission(request_key="observer", prompt="Private scene"))
    queued = snapshot()
    assert queued["jobs_pending"] == initial["jobs_pending"] + 1
    assert queued["outbox_pending"] == initial["outbox_pending"] + 1
    assert queued["outbox_oldest_event_age_seconds"] > 0
    for attempt in (1, 2):
        if attempt == 2:
            time.sleep(1.1)
        while True:
            row = dispatch.claim()
            assert row and dispatch.record(row)
            if row.job == job.id:
                break
        lease = tasks.start(job.id)
        assert row.correlation == lease.correlation == job.request_id
        assert snapshot()["jobs_processing"] == initial["jobs_processing"] + 1
        outcome = "RETRY" if attempt == 1 else "SUCCESS"
        assert tasks.finish(job.id, lease.token, outcome) == ("RETRY" if attempt == 1 else "SUCCEEDED")
    assert tasks.finish(job.id, lease.token, "SUCCESS") == "STALE"
    final = snapshot()
    for key in ("jobs_completed_total", "credit_settlements_total", "job_retries_total"):
        assert final[key] == initial[key] + 1
    assert final["job_duration_seconds_total"] > initial["job_duration_seconds_total"]
    assert str(job.id) not in generate_latest(registry).decode()


def test_real_inconsistency_and_reconciliation(owner):
    job = create_pending(owner, Submission(request_key="review", prompt="Test only"))
    before = snapshot()
    with pytest.raises(ProgrammingError) as denied, transaction(owner) as session:
        session.get(Job, job.id).status = "FAILED"
    assert denied.value.orig.sqlstate == "42501"
    assert query("worker", "SELECT recover_job(:id)", id=job.id)[0][0] == "STALE"
    assert snapshot()["reconciliation_calls_total"] == before["reconciliation_calls_total"] + 1
    assert snapshot()["credit_invariant_violations"] == before["credit_invariant_violations"]


def test_concurrent_webhook_log_lines(capsys):
    from concurrent.futures import ThreadPoolExecutor
    from monitoring.exporter import receive

    def send(index):
        receive({"alerts": [{"status": "resolved", "labels": {"alertname": "WorkerUnavailable"},
                              "annotations": {"note": "private-" + str(index)}}]})
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(send, range(16)))
    log = capsys.readouterr().out
    assert "private-" not in log
    rows = [json.loads(line) for line in log.splitlines()]
    assert len(rows) == 16 and all(row["event"] == "notification" for row in rows)
