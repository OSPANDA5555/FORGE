"""Collect fresh samples on demand. Never reuse stale data after a failed read."""
import os
import time

import psycopg
import uvicorn
from fastapi import FastAPI, Response
from prometheus_client import CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from backend.app.events import event

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def snapshot():
    with psycopg.connect(host="db", dbname=os.environ["FORGE_DB"], user="forge_monitor",
                         password=os.environ["MONITOR_PASSWORD"], connect_timeout=2,
                         options="-c statement_timeout=1500") as db:
        return db.execute("SELECT operational_snapshot()").fetchone()[0]


def broker():
    store = Redis(host="redis", username="monitor", password=os.environ["OBSERVER_PASSWORD"],
                  socket_timeout=0.5, socket_connect_timeout=0.5, retry=Retry(NoBackoff(), 0))
    with store.pipeline(transaction=False) as batch:
        depth, worker, dispatcher = batch.llen("forge").get("pulse:worker").get("pulse:dispatcher").execute()
    values = {"queue_depth": depth}
    for service, pulse in (("worker", worker), ("dispatcher", dispatcher)):
        if pulse is not None:
            values[service + "_heartbeat_age_seconds"] = max(0, time.time() - float(pulse))
    return values


class Collector:
    def collect(self):
        for source, read in (("postgres", snapshot), ("redis", broker)):
            try:
                values = read()
            except (psycopg.Error, RedisError, ValueError):
                yield GaugeMetricFamily(f"forge_{source}_up", "Source readable", value=0)
                continue
            yield GaugeMetricFamily(f"forge_{source}_up", "Source readable", value=1)
            for name, value in values.items():
                kind = CounterMetricFamily if name.endswith("_total") else GaugeMetricFamily
                yield kind("forge_" + name, name.replace("_", " "), value=value)


registry = CollectorRegistry()
registry.register(Collector())


@app.get("/metrics")
def metrics():
    return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/alerts")
def receive(payload: dict):
    # Local webhook. Never forward arbitrary annotations, links or label values.
    for alert in payload.get("alerts", []):
        labels = alert.get("labels", {})
        name = labels.get("alertname")
        state = alert.get("status")
        if name in {"WorkerUnavailable", "QueueBacklogGrowing", "HighGenerationFailureRate",
                    "OutboxDispatchStalled", "CreditInvariantViolation", "GenerationJourneyFailed",
                    "TelemetryMissing", "RepeatedAuthorizationFailures", "AbnormalAPIRequestVolume"} and state in {"firing", "resolved"}:
            event("exporter", "notification", alert=name, state=state)
    return {"received": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9101, access_log=False, log_level="warning")
