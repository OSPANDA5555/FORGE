"""Fixed local FORGE assessment. No target, path, credential or volume arguments."""
import csv
import http.client
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

HOST = "127.0.0.1"
PORT = 18089
MAX_CALLS = 300
MAX_SECONDS = 100
MAX_BYTES = 131072
JOBS = "/api/jobs"
HISTORY = "/api/credits/history"
BALANCE = "/api/credits/balance"
GENERATE = "/api/generate"
PUBLIC = ["/", "/health", "/studio", "/studio.js", "/status.js", "/style.css"]
JOB_FIELDS = set("id status cost created_at updated_at attempt_count started_at completed_at failure result_ref".split())
ENTRY_FIELDS = set("kind job_id balance_delta reserved_delta created_at".split())


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def verify_target():
    require(os.getenv("COMPOSE_PROJECT_NAME") == "forge-audit9"
            and os.getenv("FORGE_DB") == "forge_test"
            and os.getenv("FORGE_PORT") == str(PORT)
            and os.getenv("COMPOSE_FILE") == "compose.yaml:infrastructure/test.yaml",
            "Wrong project or configuration")
    require(not os.getenv("DOCKER_HOST") and not os.getenv("DOCKER_CONTEXT"), "Unexpected Docker override")
    endpoint = subprocess.check_output(["docker", "context", "inspect", "--format",
                                        "{{.Endpoints.docker.Host}}"], text=True, timeout=5)
    require(endpoint.startswith("unix://"), "Local Docker required")
    binding = subprocess.check_output(["docker", "compose", "port", "proxy", "8080"],
                                      text=True, timeout=5).strip()
    require(binding == f"{HOST}:{PORT}", "Wrong local binding")
    subprocess.run(["docker", "compose", "exec", "-T", "app", "python", "-c",
                    "import os,sys;sys.exit(os.getenv('FORGE_DB')!='forge_test')"],
                   check=True, timeout=5)


def safe_route(path, owned):
    if path in PUBLIC + [BALANCE, GENERATE, "/api/auth/register", "/api/auth/login",
                          "/ready", "/metrics", "/api/auth/me", "/api/generation-cost"]:
        return path
    for path_base in [JOBS, HISTORY]:
        if path in [path_base + suffix for suffix in
                    ("", "?limit=1", "?limit=1&offset=1", "?limit=100", "?limit=101",
                     "?limit=0", "?offset=100001", "?user_id=other")]:
            return path_base
    if path in {JOBS + "/" + job for job in owned}:
        return JOBS + "/{id}"
    raise RuntimeError("Unapproved route")


class Run:
    def __init__(self):
        self.rows = []
        self.ids = set()
        self.conn = http.client.HTTPConnection(HOST, PORT, timeout=4)
        self.end = time.monotonic() + MAX_SECONDS

    def call(self, scenario, path, token=None, body=None, key=None, expected=(200,)):
        route = safe_route(path, self.ids)
        require(len(self.rows) < MAX_CALLS and time.monotonic() < self.end, "Budget exhausted")
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if key:
            headers["Idempotency-Key"] = key
        data = json.dumps(body).encode() if body is not None else None
        method = "POST" if data else "GET"
        conn = self.conn
        stamp, start = now(), time.perf_counter()
        try:
            conn.request(method, path, data, headers)
            response = conn.getresponse()
            raw = response.read(MAX_BYTES + 1)
        except Exception:
            conn.close()
            raise
        elapsed = round((time.perf_counter() - start) * 1000, 3)
        status = response.status
        record = dict(utc=stamp, scenario=scenario, method=method, route=route, status=status,
                      ms=elapsed, bytes=len(raw), records=0, retry_s=0)
        self.rows.append(record)
        require(len(raw) <= MAX_BYTES and status in expected and status < 500,
                f"Unexpected response in {scenario} HTTP {status}")
        if status == 429:
            record["retry_s"] = int(response.getheader("Retry-After", "0"))
            require(record["retry_s"] > 0, "Missing cooldown")
        if path in PUBLIC[2:]:
            require(raw and b"-----BEGIN PRIVATE KEY" not in raw, "Unexpected asset")
            return None
        value = json.loads(raw)
        if status >= 400:
            require(set(value) == {"error"} and set(value["error"]) == {"message", "status"}
                    and value["error"]["status"] == status, "Unexpected error fields")
            return status
        if route in (JOBS, HISTORY):
            require(isinstance(value, list), "Expected list")
            record["records"] = len(value)
            fields = JOB_FIELDS if route == JOBS else ENTRY_FIELDS
            require(all(set(row) == fields for row in value), "Unexpected fields")
        elif route == JOBS + "/{id}":
            require(set(value) == JOB_FIELDS, "Unexpected detail fields")
            record["records"] = 1
        elif route == BALANCE:
            require(set(value) == {"balance", "reserved", "available"}, "Unexpected balance fields")
            record["records"] = 1
        return value


def register(run, name):
    account = {"email": f"audit-{name}-{secrets.token_hex(6)}@example.com",
               "password": secrets.token_hex(20)}
    run.call("accounts", "/api/auth/register", body=account)
    return run.call("accounts", "/api/auth/login", body=account)["access_token"]


def create(run, token, key, scenario="submit", expected=(202,)):
    response = run.call(scenario, GENERATE, token, {"prompt": "Fictional blue lighthouse"},
                        key, expected)
    if expected == (202,):
        job = str(UUID(response["job_id"]))
        run.ids.add(job)
        return job
    return response


def verify_owner(run, token, ids, foreign):
    for base in [JOBS, HISTORY]:
        rows = run.call("own lists", base, token)
        key = "id" if base == JOBS else "job_id"
        require({r[key] for r in rows if r[key]} == set(ids), "Ownership mismatch")
        require(len(rows) == (len(ids) if base == JOBS else 1 + 2 * len(ids)), "Wrong list length")
        for suffix, wanted in [("?limit=1", rows[:1]), ("?limit=1&offset=1", rows[1:2]),
                               ("?limit=100", rows)]:
            require(run.call("pagination", base + suffix, token) == wanted, "Paging mismatch")
        for suffix in ("?limit=0", "?limit=101", "?offset=100001"):
            run.call("invalid page", base + suffix, token, expected=(422,))
        run.call("owner selector", base + "?user_id=other", token, expected=(422,))
    own = run.call("own result", JOBS + "/" + ids[0], token)
    require(own["result_ref"] == "mock://forge/" + ids[0], "Wrong result")
    run.call("foreign result", JOBS + "/" + foreign, token, expected=(404,))
    run.call("internal", "/ready", token, expected=(404,))
    run.call("internal", "/metrics", token, expected=(404,))
    require(run.call("balances", BALANCE, token)["balance"] == 100 - 10 * len(ids),
            "Settlement mismatch")


def assess(run):
    for path in PUBLIC:
        run.call("public", path)
    for path in [JOBS, HISTORY, BALANCE, "/api/auth/me", "/api/generation-cost"]:
        run.call("anonymous", path, expected=(401,))
    a, b = register(run, "a"), register(run, "b")
    run.call("inspection", GENERATE, a, {"prompt": "<script></script>"}, "fixture", (403,))
    first = time.monotonic()
    ids = [create(run, a, str(i)) for i in range(5)]
    held = run.call("balances", BALANCE, a)
    require(held == {"balance": 100, "reserved": 50, "available": 50}, "Unexpected fixture timing")
    create(run, a, "extra", "active quota", (429,))
    for _ in range(6):
        require(create(run, a, "0", "replay") == ids[0], "Replay mismatch")
    create(run, a, "0", "user window", (429,))
    require(run.call("balances", BALANCE, a) == held, "Rejected hold changed accounting")
    other = create(run, b, "0")
    run.call("anonymous", JOBS + "/" + other, expected=(401,))
    print(now(), "A five jobs, sixth rejected, user attempt 13 rejected. Total 100, held 50. B accepted.")
    states = set()
    for _ in range(10):
        last = run.call("poll", JOBS + "/" + other, b)
        current = run.call("poll", JOBS, a)
        require({row["id"] for row in current} == set(ids), "Wrong records during poll")
        states.update(row["status"] for row in current + [last])
        if all(row["status"] == "SUCCEEDED" for row in current + [last]):
            break
        time.sleep(3)
    else:
        raise RuntimeError("Jobs did not complete")
    print(now(), "States observed", sorted(states))
    verify_owner(run, a, ids, other)
    verify_owner(run, b, [other], ids[0])
    print(now(), "PASS A jobs 5 history 11 balance 50. B jobs 1 history 3 balance 90.")
    print(now(), "PASS both own results 200, foreign details 404, owner selectors 422, internal paths 404")
    time.sleep(2)
    for scenario, count, pause in [("normal reads", 5, 0.25), ("paced reads", 8, 0.020),
                                   ("bounded burst", 155, 0), ("read recovery", 3, 0.1)]:
        for _ in range(count):
            allowed = (200, 429) if scenario == "bounded burst" else (200,)
            rows = run.call(scenario, JOBS + "?limit=1", a, expected=allowed)
            if rows != 429:
                require(len(rows) == 1 and rows[0]["id"] in ids, "Unexpected record")
            if pause:
                time.sleep(pause)
        if scenario == "bounded burst":
            limited = [row for row in run.rows if row["scenario"] == scenario and row["status"] == 429]
            print(now(), "Burst responses", count, "HTTP 429", len(limited))
            require(limited, "Threshold not reached in bounded run")
            time.sleep(limited[-1]["retry_s"] + 0.2)
    time.sleep(max(0, first + 31 - time.monotonic()))
    require(create(run, a, "0", "window recovery") == ids[0], "Window recovery mismatch")
    require(run.call("balances", BALANCE, a) == {"balance": 50, "reserved": 0, "available": 50},
            "Unexpected final balance")
    print(now(), "PASS read cooldown and window recovery, unchanged final credits")


def timeout(*_):
    raise TimeoutError("Assessment deadline reached")


def main():
    require(len(sys.argv) == 1, "No target or other arguments accepted")
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(MAX_SECONDS)
    require(not Path("measurements.csv").exists(), "Use a fresh evidence directory")
    verify_target()
    run = Run()
    try:
        print(now(), "START forge-audit9 isolated HTTP assessment")
        assess(run)
        print(now(), "PASS", len(run.rows), "HTTP requests")
    finally:
        run.conn.close()
        signal.alarm(0)
        if run.rows:
            with open("measurements.csv", "x", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=run.rows[0])
                writer.writeheader()
                writer.writerows(run.rows)


if __name__ == "__main__":
    main()

