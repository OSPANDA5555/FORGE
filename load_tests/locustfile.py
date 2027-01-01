"""Run only via python load_tests/locustfile.py A|B|C|D. No configurable target."""
if __name__ != "__main__":
    raise RuntimeError("Use the bounded standalone runner")

from gevent import monkey
monkey.patch_all()

import csv
import fcntl
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID

import gevent
import requests
from gevent.event import Event
from locust import HttpUser, task
from locust.env import Environment
from locust.exception import StopUser
from locust.stats import StatsCSV

BASE = "http://127.0.0.1:18111"
scenario, = sys.argv[1:]
count = {"A": 1, "B": 10, "C": 50, "D": 50}[scenario]
limit = {"A": 180, "B": 600, "C": 2700, "D": 2700}[scenario]
folder = Path("evidence/phase-11") / scenario
lock = Path(".local/forge-perf11/run.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def lab(*args):
    return subprocess.check_output(["sh", "load_tests/lab.sh", *args], text=True, timeout=45).strip()


def fixtures():
    require(lab("target") == "127.0.0.1:18111", "wrong local proxy")
    require(lab("sql", "select current_database()") == "forge_test", "wrong DB")
    for _ in range(12):
        if lab("sql", "select count(*) from jobs where status in ('PENDING','QUEUED','PROCESSING')") == "0":
            break
        gevent.sleep(10)
    else:
        raise RuntimeError("drain existing jobs first")
    session = requests.Session()
    session.trust_env = False
    for i in range(count):
        data = dict(email=f"{prefix}-{i}@example.com", password=secrets.token_hex(20))
        for route in ("register", "login"):
            response = session.post(BASE + "/api/auth/" + route, json=data,
                                    timeout=10, allow_redirects=False)
            require(response.status_code == 200, f"fixture {i} {route} {response.status_code}")
        accounts.append((i, data, response.json()["access_token"]))
        gevent.sleep(1.15)
    print("Authenticated distinct accounts", len(accounts), flush=True)


class Viewer(HttpUser):
    host = BASE

    def call(self, path, name, status=200, data=None, key=None):
        headers = {"Authorization": "Bearer " + self.token}
        if key:
            headers["Idempotency-Key"] = key
        begin = time.time()
        response = self.client.request("POST" if data else "GET", "/api/" + path, name=name,
                                       headers=headers, json=data, timeout=10, allow_redirects=False)
        end = time.time()
        writer.writerow([self.i, name, begin, end, response.status_code, (end-begin)*1000])
        log.flush()
        if response.status_code == 429 and key:
            return None
        require(response.status_code == status, f"{name} HTTP {response.status_code}")
        return response.json()

    def journey(self):
        global ready
        self.client.trust_env = False
        self.i, credentials, self.token = accounts.pop()
        initial = self.call("credits/balance", "initial")
        require(initial == dict(balance=100, reserved=0, available=100), "initial credits")
        ready += 1
        if ready == count:
            print("Barrier released", ready, time.time(), flush=True)
            barrier.set()
        require(barrier.wait(timeout=30), "barrier timeout")
        key = secrets.token_hex(16)
        body = {"prompt": "Fictional forest sunrise"}
        job = self.call("generate", "submit", 202, body, key)
        if job is None:
            gevent.sleep(2.2 + self.i * .25)
            job = self.call("generate", "retry", 202, body, key)
        require(job, "retry rejected")
        jid = str(UUID(job["job_id"]))
        require(job["status_url"] == "/api/jobs/" + jid, "status URL")
        refresh = started + 660 + self.i * 1.2
        while time.time() < started + limit:
            gevent.sleep(5)
            if time.time() > refresh:
                self.token = self.call("auth/login", "renew", data=credentials)["access_token"]
                refresh += 720
            row = self.call("jobs/" + jid, "poll")
            require(row["id"] == jid, "wrong job")
            if row["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
                final = self.call("credits/balance", "final")
                expected = 90 if row["status"] == "SUCCEEDED" else 100
                require(final == dict(balance=expected, available=expected, reserved=0), "final credits")
                results[self.i] = [jid, row["status"], initial["balance"], final["balance"]]
                return
        raise RuntimeError("pending at timeout")

    @task
    def once(self):
        try:
            self.journey()
        except Exception as exc:
            errors.append(str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
        finally:
            if len(errors) >= 3 or len(results) + len(errors) == count:
                done.set()
        raise StopUser()


accounts, results, errors = [], {}, []
barrier, done = Event(), Event()
ready = 0
prefix = "load11-" + secrets.token_hex(6)
require(not folder.exists(), "keep previous evidence, use a fresh output directory")
fixtures()
folder.mkdir()
env = Environment(user_classes=[Viewer])
runner = env.create_local_runner()
with (folder / "requests.csv").open("w") as log:
    writer = csv.writer(log)
    writer.writerow(["account","route","start_epoch","end_epoch","status","ms"])
    started = time.time()
    runner.start(count, spawn_rate=count)
    done.wait(timeout=limit)
    ended = time.time()
    runner.quit()
with (folder / "locust.csv").open("w") as out:
    StatsCSV(env, [.50, .95, .99]).requests_csv(csv.writer(out))
meta = dict(users=count, start=started, end=ended, prefix=prefix, results=results, errors=errors)
(folder / "run.json").write_text(json.dumps(meta, indent=2))
print("Completed", len(results), "errors", errors)
require(len(results) == count and not errors, "incomplete run")
