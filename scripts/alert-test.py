"""Bounded drills. Run only from a fresh, isolated copy with the test overrides."""
import json
import os
import secrets
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from common import base_url, config, dc, sql
from integration import http
import integration
from smoke import check


def stamp(*args):
    print(datetime.now(timezone.utc).isoformat(timespec="milliseconds"), *args, flush=True)


def prom(path, **params):
    return json.load(urlopen("http://127.0.0.1:19095/api/v1/" + path + "?" +
                             urlencode(params), timeout=4))["data"]


def sample(expr):
    rows = prom("query", query=expr)["result"]
    return float(rows[0]["value"][1]) if rows else None


def wait_for(predicate, seconds=120):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(1)
    raise RuntimeError("Timed out waiting for expected observation")


def alert(name, firing, seconds=120):
    def observed():
        matches = [a for a in prom("alerts")["alerts"] if a["labels"]["alertname"] == name]
        if firing:
            return any(a["state"] == "firing" for a in matches)
        return not matches
    wait_for(observed, seconds)
    stamp(name, "FIRING" if firing else "INACTIVE", "observed by 1s polling")


def job(key):
    return http("generate", {"prompt": "Synthetic night sky"}, token, key, 202)["job_id"]


def backlog():
    before = sample("forge_jobs_failed_total")
    worker = dc("ps", "-q", "worker")
    check(worker and "\n" not in worker, "Expected one worker")
    dc("stop", "worker")
    stamp("C worker stopped")
    try:
        failed = [job("failure-" + str(i)) for i in range(4)]
        for identifier in failed:
            dc("exec", "-T", "redis", "sh", "-ec",
               'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli SET test:fault:' + identifier + " permanent EX 300")
        wait_for(lambda: sample("forge_queue_depth") == 4)
        stamp("D queued four controlled failures", "depth", sample("forge_queue_depth"))
        alert("WorkerUnavailable", True)
        alert("QueueBacklogGrowing", True)
        stamp("heartbeat age", sample("forge_worker_heartbeat_age_seconds"))
        time.sleep(16)
    finally:
        subprocess.run(["docker", "start", worker], check=True, stdout=subprocess.DEVNULL)
        stamp("worker restarted")
    alert("WorkerUnavailable", False)
    alert("QueueBacklogGrowing", False)
    alert("HighGenerationFailureRate", True)
    check(sample("forge_jobs_failed_total") == before + 4, "Unexpected terminal count")
    check(all(http("jobs/" + i, token=token)["status"] == "FAILED" for i in failed), "Expected failure")
    stamp("B failed total", before, "to", sample("forge_jobs_failed_total"),
          "released", sample("forge_credit_releases_total"), "depth", sample("forge_queue_depth"))
    logs = dc("logs", "--no-color", "--no-log-prefix", "app", "dispatcher", "worker")
    check(token not in logs and "Synthetic night sky" not in logs, "Unexpected private data")
    rows = [json.loads(line) for line in logs.splitlines() if line.startswith("{") and failed[0] in line]
    check({r["service"] for r in rows} == {"api", "dispatcher", "worker"}
          and len({r["request_id"] for r in rows}) == 1, "Broken trace")
    for row in sorted(rows, key=lambda r: r["timestamp"]):
        print(json.dumps(row), flush=True)
    alert("HighGenerationFailureRate", False)


def switch_proxy(version):
    os.environ["FORGE_VERSION"] = version
    dc("up", "-d", "--no-deps", "--no-build", "--pull", "never", "--wait", "proxy")


def incident(good):
    path = Path("frontend/studio.js")
    original = path.read_bytes()
    bad = original.replace(b'fetch("/api/" + path',
                           b'fetch((path === "generate" ? "http://localhost:8000/api/" : "/api/") + path')
    check(bad != original, "Studio source changed")
    tag = "incident-" + secrets.token_hex(5)
    try:
        path.write_bytes(bad)
        os.environ["FORGE_VERSION"] = tag
        dc("build", "proxy")
    finally:
        path.write_bytes(original)
    wait_for(lambda: sample("forge_journey_success") == 1)
    try:
        start = time.monotonic()
        stamp("E starting incorrect generation URL release", tag)
        switch_proxy(tag)
        wait_for(lambda: b"localhost:8000/api" in urlopen(base + "/studio.js", timeout=4).read())
        stamp("bad JS confirmed, /health", urlopen(base + "/health").status)
        wait_for(lambda: sample("forge_journey_success") == 0)
        stamp("first observed journey failure", round(time.monotonic()-start, 2), "seconds")
        alert("GenerationJourneyFailed", True, 160)
        elapsed = time.monotonic() - start
        stamp("detection", round(elapsed, 2), "seconds from switch start, /health", urlopen(base + "/health").status)
        check(elapsed < 300, "Detection exceeded five minutes")
        time.sleep(16)
    finally:
        switch_proxy(good)
        stamp("restored", good)
    wait_for(lambda: sample("forge_journey_success") == 1)
    alert("GenerationJourneyFailed", False)
    check(urlopen(base + "/studio.js").read() == original, "Bad release still present")
    stamp("verified original JavaScript and tracked browser request")


if __name__ == "__main__":
    cfg = config()
    base = base_url()
    check(not Path(".git").exists() and cfg["name"] == "forge-rehearsal5" and
          base == "http://127.0.0.1:18085" and dc("port", "prometheus", "9090") == "127.0.0.1:19095"
          and cfg["services"]["worker"]["environment"].get("FORGE_MODE") == "test"
          and sql("SELECT current_database()") == "forge_test", "Requires disposable Phase 5 stack")
    state = json.loads(Path(".local/forge-rehearsal5/state.json").read_text())
    check(state["current"] == state["verified"], "Use a verified release")
    integration.base = base + "/api/"
    token = integration.account("probe-" + secrets.token_hex(6))
    wait_for(lambda: sample("forge_journey_success") == 1 and sample("forge_queue_depth") == 0)
    wait_for(lambda: not prom("alerts")["alerts"])
    before = sample("forge_jobs_completed_total")
    accepted_metric = 'forge_generation_submissions_total{result="accepted"}'
    accepted = sample(accepted_metric)
    tracked = job("normal")
    wait_for(lambda: http("jobs/" + tracked, token=token)["status"] == "SUCCEEDED")
    wait_for(lambda: sample("forge_jobs_completed_total") > before)
    # API and exporter targets have independent Prometheus scrape schedules.
    wait_for(lambda: sample(accepted_metric) > accepted)
    current = sample(accepted_metric)
    check(current > accepted, "Expected HTTP metric increase")
    stamp("A HTTP 202 counter", accepted, "to", current, "completed", before, "to", sample("forge_jobs_completed_total"))
    backlog()
    incident(state["verified"])
    wait_for(lambda: not prom("alerts")["alerts"])
    wait_for(lambda: sample("forge_credit_invariant_violations") == 0)
    stamp("PASS restored normal service, zero active alerts and zero invariant violations")
