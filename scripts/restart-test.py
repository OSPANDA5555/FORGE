"""Exercise real dependency outages only in a separate rehearsal project."""
import json
import time
from urllib.request import urlopen

from common import base_url, config, dc, sql
from smoke import check

check(config()["name"].startswith("forge-rehearsal") and base_url() != "http://127.0.0.1:8000",
      "A separate disposable project is required")
base = base_url()


def records():
    return sql("""SELECT count(*),sum(balance),sum(reserved),
        (SELECT count(*) FROM jobs),(SELECT count(*) FROM ledger),
        (SELECT count(*) FROM outbox) FROM accounts""")


def health(expected):
    script = """
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
try:
    result=urlopen('http://127.0.0.1:8000/ready',timeout=8).status
except ConnectionError:
    result=0
except HTTPError as exc:
    result=exc.code
except URLError:
    result=0
print(result)
"""
    observed = dc("exec", "-T", "app", "python", "-c", script)
    live = urlopen(base + "/health", timeout=6).status
    check(observed == str(expected) and live == 200, f"Unexpected {observed} / {live}")
    print("readiness", observed, "liveness", live)


def wait_ready():
    for _ in range(30):
        try:
            health(200)
            return
        except Exception:
            time.sleep(1)
    raise RuntimeError("Application did not recover")


before = records()
print("Snapshot accounts|balance|reserved|jobs|ledger|outbox", before)
dc("restart", "app")
wait_ready()
check(records() == before, "Record change across API restart")
print("PASS API restart", records())
for service, expected in [("redis", 200), ("db", 503)]:
    try:
        dc("stop", service)
        print(service, "stopped")
        health(expected)
    finally:
        dc("start", service)
    wait_ready()
    print("PASS", service, "restarted")
check(records() == before, "Record change across dependency restarts")
print("PASS persistent records", records())
