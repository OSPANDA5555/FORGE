"""Run real broker, worker and crash tests in a new disposable Compose project."""
import json
from pathlib import Path
import os
import secrets
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

project = "forge-it-" + secrets.token_hex(6)
environment = dict(os.environ, FORGE_DB="forge_test", FORGE_PORT="0", REDIS_HOST="redis",
                   REDIS_PORT="6379", WORKER_CONCURRENCY="2")
for key in ("LIMIT_PASSWORD", "MONITOR_PASSWORD", "OBSERVER_PASSWORD", "GF_SECURITY_ADMIN_PASSWORD", "JOURNEY_PASSWORD",
            "JWT_SECRET", "POSTGRES_PASSWORD", "APP_PASSWORD", "MIGRATION_PASSWORD",
            "WORKER_PASSWORD", "DISPATCH_PASSWORD", "REDIS_PASSWORD"):
    environment[key] = secrets.token_hex(32)


def compose(*args):
    result = subprocess.run(["docker", "compose", "-p", project, "-f", "compose.yaml",
                             "-f", "infrastructure/test.yaml", *args], env=environment,
                            capture_output=True, text=True, timeout=240)
    if result.returncode:
        diagnostic = result.stderr[-1200:]
        for key, value in environment.items():
            if key.endswith(("SECRET", "PASSWORD")) and value:
                diagnostic = diagnostic.replace(value, "[redacted]")
        raise RuntimeError(diagnostic)
    return result.stdout.strip()


def sql(statement):
    return compose("exec", "-T", "db", "psql", "-U", "postgres", "-d", "forge_test",
                   "-At", "-v", "ON_ERROR_STOP=1", "-c", statement)


def http(path, body=None, token=None, key=None, expect=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if key:
        headers["Idempotency-Key"] = key
    req = Request(base + path, data=json.dumps(body).encode() if body else None, headers=headers)
    try:
        response = urlopen(req, timeout=8)
    except HTTPError as exc:
        response = exc
    assert response.status == expect, (path, response.status)
    return json.load(response)


def account(name):
    data = {"email": name + "@example.com", "password": secrets.token_hex(16)}
    http("auth/register", data, expect=200)
    return http("auth/login", data)["access_token"]


def submit(key):
    data = http("generate", {"prompt": "Fictional stars"}, user, key, 202)
    print("HTTP 202", key, data["job_id"], data["status"], flush=True)
    return data["job_id"]


def balance(total, reserved):
    actual = http("credits/balance", token=user)
    print("Balance", actual, flush=True)
    assert actual == {"balance": total, "reserved": reserved, "available": total - reserved}


def until(check, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(0.25)
    raise AssertionError("Timed out waiting for " + str(check))


def wait_job(job, target, attempts=None):
    def check():
        row = http("jobs/" + job, token=user)
        return row if row["status"] == target else None
    row = until(check)
    print(job, row["status"], "attempts", row["attempt_count"], row["failure"], flush=True)
    if attempts:
        assert row["attempt_count"] == attempts
    return row


def recover(apply=False):
    output = compose("exec", "-T", "worker", "python", "-m", "worker.reconcile",
                     *(["--apply"] if apply else []))
    print(output, flush=True)
    return output


def exercise():
    global base, user
    compose("up", "--build", "-d", "--wait", "proxy", "redis")
    compose("build", "worker", "exporter")
    base = "http://" + compose("port", "proxy", "8080") + "/api/"
    user = account("luna")
    other = account("orion")
    print("Isolated test stack ready, 3-second simulation mode", flush=True)
    # A one-shot dispatcher exits between Redis accepting a message and SQL confirmation.
    first = submit("publisher-crash")
    http("jobs/" + first, token=other, expect=404)
    print("Cross-user GET returned 404")
    balance(100, 10)
    compose("run", "--rm", "--no-deps", "dispatcher", "python", "-c",
            "import os; from worker.dispatch import claim,publish; publish(claim()); os._exit(0)")
    assert sql("select status from outbox") == "SENDING"
    sql("update outbox set due=now()-interval '1 second'")
    compose("up", "-d", "--no-deps", "dispatcher")
    wait_job(first, "QUEUED")
    assert sql("select attempts from outbox") == "2"
    print("Publisher crash after send, claim expiry advanced, published twice", flush=True)
    compose("up", "-d", "--no-deps", "worker")
    wait_job(first, "SUCCEEDED", 1)
    balance(90, 0)
    # Stop the worker before setting private, test-only faults.
    compose("stop", "worker")
    jobs = {}
    for fault in ("once", "permanent", "exhaust"):
        job = jobs[fault] = submit(fault)
        compose("exec", "-T", "redis", "sh", "-c",
                'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli SET test:fault:' + job + " " + fault)
    balance(90, 30)
    compose("start", "worker")
    wait_job(jobs["permanent"], "FAILED", 1)
    wait_job(jobs["once"], "SUCCEEDED", 2)
    wait_job(jobs["exhaust"], "FAILED", 3)
    balance(80, 0)
    assert sql("select count(*) from ledger where kind='RELEASE'") == "2"
    print("Permanent and exhausted failures each released 10 credits", flush=True)

    lost = submit("worker-crash")
    wait_job(lost, "PROCESSING")
    compose("kill", "-s", "SIGKILL", "worker")
    print("Worker killed during PROCESSING", flush=True)
    old = sql(f"select lease_id from jobs where id='{lost}'")
    # Simulate passage of time only on the disposable database.
    sql(f"update jobs set lease_until=now()-interval '1 second' where id='{lost}'")
    compose("start", "worker")
    assert "DRY_RUN" in recover()
    wait_job(lost, "PROCESSING")
    balance(80, 10)
    assert "RETRY" in recover(True)
    wait_job(lost, "PROCESSING", 2)
    assert sql(f"select finish_attempt('{lost}','{old}','SUCCESS',1)") == "STALE"
    print("Old lease completion rejected as STALE")
    assert '"count": 0' in recover(True)
    wait_job(lost, "SUCCEEDED", 2)
    balance(70, 0)

    compose("stop", "redis")
    print("Redis stopped", flush=True)
    outage = submit("broker-down")
    until(lambda: sql(f"select last_error from outbox where job_id='{outage}'") == "Broker unavailable")
    wait_job(outage, "PENDING")
    balance(70, 10)
    compose("start", "redis")
    print("Redis restarted, waiting for durable retry", flush=True)
    wait_job(outage, "SUCCEEDED", 1)
    balance(60, 0)
    assert sql("select count(*) from ledger where kind='SETTLE'") == "4"
    # Age synthetic timestamps in this project, never the developer volume.
    compose("stop", "dispatcher")
    delayed = submit("unpublished")
    sql(f"update jobs set updated_at=now()-interval '4 minutes' where id='{delayed}'")
    assert "UNPUBLISHED" in recover()
    sql(f"delete from outbox where job_id='{delayed}'")
    assert "PENDING" in recover()
    assert "REQUEUED" in recover(True)
    assert '"count": 0' in recover(True)
    sql(f"update jobs set status='QUEUED',updated_at=now()-interval '4 minutes' where id='{delayed}'")
    sql(f"update outbox set status='PUBLISHED',published_at=now()-interval '4 minutes' where job_id='{delayed}'")
    assert "QUEUED" in recover()
    assert "REQUEUED" in recover(True)
    # Force final lease expiry and prove that reconciliation releases only once.
    sql(f"update jobs set status='PROCESSING',attempt_count=3,lease_until=now()-interval '1 second' where id='{delayed}'")
    assert "EXHAUSTED" in recover()
    assert "FAILED" in recover(True)
    assert '"count": 0' in recover(True)
    balance(60, 0)
    sql(Path(__file__).with_name("integrity-test.sql").read_text())
    print("PASS constraints | three account bounds, state, request key, ledger FK, one outcome")

    def review_counts():
        return json.loads(compose("run", "--rm", "--no-deps", "exporter", "python", "-c",
                                  "import json; from monitoring.exporter import snapshot; "
                                  "print(json.dumps(snapshot()))"))

    review = submit("review")
    before = review_counts()
    sql(f"update jobs set status='FAILED' where id='{review}'")
    after = review_counts()
    for metric in ("credit_invariant_violations", "credit_abandoned_reservations",
                   "reconciliation_candidates"):
        assert after[metric] == before[metric] + 1, metric
    print("PASS monitor detected inconsistent fixture in all three counters")
    assert "MANUAL_REVIEW" in recover(True)
    balance(60, 10)
    print("Inconsistent terminal test fixture flagged for manual review, no guessed refund")
    logs = compose("logs", "--no-color", "--no-log-prefix", "worker", "dispatcher", "app")
    assert user not in logs and other not in logs and "Fictional stars" not in logs
    assert all(value not in logs for key, value in environment.items()
               if key in {"APP_PASSWORD", "DISPATCH_PASSWORD", "WORKER_PASSWORD",
                          "POSTGRES_PASSWORD", "REDIS_PASSWORD", "JWT_SECRET"})
    for line in logs.splitlines():
        if line.startswith("{") and any(word in line for word in
                ("retry_scheduled", "publication_retry", "credits_released", "ignored_delivery")):
            print(line)
    assert "retry_scheduled" in logs and "ignored_delivery" in logs
    print("PASS distributed checks, 4 settlements, 3 releases plus one deliberately inconsistent fixture. No test tokens or service secrets in logs.")


if __name__ == "__main__":
    try:
        exercise()
    finally:
        compose("down", "-v")
