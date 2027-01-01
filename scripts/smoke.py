"""Public-path checks using throwaway fictional users. No credentials in output."""
import json
import re
import secrets
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def browser_assets(source):
    check(not re.search(r"(localhost|127\.\d+\.\d+\.\d+|\[::1\]|0\.0\.0\.0)(:\d+)?/api", source, re.I),
          "frontend contains an absolute loopback API URL")
    check('fetch("/api/"' in source and 'api("generate"' in source, "relative API path missing")


def smoke(base, *, legacy_registration=False):
    def request(path, body=None, token=None, expected=200, key=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if key:
            headers["Idempotency-Key"] = key
        data = json.dumps(body).encode() if body is not None else None
        try:
            response = urlopen(Request(base + path, data, headers), timeout=18)
        except HTTPError as error:
            response = error
        check(response.status == expected, f"{path} returned {response.status}, expected {expected}")
        if path == "/api/generate":
            check(response.headers.get("X-Request-ID") and response.headers.get("Location"),
                  "missing correlation or status URL")
        raw = response.read().decode()
        return json.loads(raw) if "application/json" in response.headers.get("Content-Type", "") else raw

    def account():
        user = {"email": "smoke-" + secrets.token_hex(10) + "@example.com",
                "password": secrets.token_hex(24)}
        request("/api/auth/register", user, expected=201 if legacy_registration else 200)
        return request("/api/auth/login", user)["access_token"]

    html = request("/studio")
    check("FORGE" in html and "/studio.js" in html, "studio missing")
    assets = html + "".join(request(p) for p in ("/studio.js", "/status.js", "/style.css"))
    browser_assets(assets)
    request("/ready", expected=404)
    request("/.env", expected=404)
    request("/api/auth/login", {"data": "x" * 34000}, expected=413)
    check(request("/health")["status"] == "ok", "liveness")
    print("PASS proxy assets, relative API path, liveness, private readiness, body limit")
    first, second = account(), account()
    balance = "/api/credits/balance"
    check(request(balance, token=first) == dict(balance=100, available=100, reserved=0), "initial balance")
    started = time.monotonic()
    job = request("/api/generate", {"prompt": "Synthetic coastal sunrise"}, first, 202,
                  secrets.token_hex(16))
    path = job["status_url"]
    check(path == "/api/jobs/" + job["job_id"], "invalid job location")
    request(path, token=second, expected=404)
    print("PASS auth, initial credits 100, POST /api/generate 202, foreign GET 404", job["job_id"])
    previous = None
    while time.monotonic() - started < 180:
        row = request(path, token=first)
        if row["status"] != previous:
            previous = row["status"]
            print("Job", previous, round(time.monotonic() - started, 2), "seconds")
        if previous in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(2)
    check(previous == "SUCCEEDED" and row["result_ref"] == "mock://forge/" + job["job_id"],
          "simulation did not complete successfully by deadline")
    check(request(balance, token=first) == dict(balance=90, available=90, reserved=0), "balance mismatch")
    history = request("/api/credits/history", token=first)
    check(sorted(item["kind"] for item in history) == ["INITIAL", "RESERVE", "SETTLE"], "ledger mismatch")
    print("PASS one settlement, 90 total, 0 reserved, 90 available")
