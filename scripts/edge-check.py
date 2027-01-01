"""Bounded HTTP checks. Only the random disposable project stops its own limiter."""
import argparse
import json
import time
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import integration as lab


def record(*data):
    print(datetime.now(timezone.utc).isoformat(), *data, flush=True)


def send(path, body=None, token=None, key=None, number=0):
    headers = {"Content-Type": "application/json", "X-Forwarded-For": f"192.0.2.{number}",
               "X-Real-IP": f"192.0.2.{number}", "Forwarded": f"for=192.0.2.{number}"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if key:
        headers["Idempotency-Key"] = key
    data = json.dumps(body).encode() if body is not None else None
    try:
        response = urlopen(Request(lab.base + path, data=data, headers=headers), timeout=8)
    except HTTPError as exc:
        response = exc
    status = response.status
    payload = json.load(response)
    if status >= 400:
        assert payload["error"]["status"] == status
    if status == 429:
        assert int(response.headers["Retry-After"]) > 0
    return status, payload


def burst():
    assert send("auth/me")[0] == 401
    assert send("generate", {"prompt": "<script></script>"})[0] == 403
    record("Authentication required 401 | inert markup rejected 403")
    codes = [send("auth/login", {}, number=i)[0] for i in range(1, 15)]
    record("14 invalid forms, varying forwarded identity headers", codes)
    assert 429 in codes and set(codes) <= {422, 429}
    time.sleep(2.1)
    assert send("auth/login", {})[0] == 422
    record("Retry-After positive | after 2.1 s validation resumed 422")


def isolated():
    lab.compose("up", "-d", "--build", "--wait", "proxy")
    lab.base = "http://" + lab.compose("port", "proxy", "8080") + "/api/"
    lab.compose("exec", "-T", "proxy", "nginx", "-t")
    record("Nginx config OK | API inspection active | local disposable stack")
    first, second = lab.account("scene-a"), lab.account("scene-b")
    record("Two synthetic registrations and logins 200")
    scene = {"prompt": "Director's cut: café & rain < 2 cm"}
    assert send("generate", {"prompt": "<script></script>"}, first, "blocked")[0] == 403
    assert send("credits/balance", token=first)[1]["reserved"] == 0
    for i in range(5):
        code, row = send("generate", scene, first, str(i))
        assert code == 202
    path = "jobs/" + row["job_id"]
    assert all(send(path, token=first)[0] == 200 for _ in range(8))
    assert send(path, token=second)[0] == 404
    record("5 valid prompts 202 | 8 polls 200 | foreign detail 404")
    assert send("generate", scene, first, "extra")[0] == 429
    assert send("generate", scene, first, "0")[0] == 202
    assert send("credits/balance", token=first)[1]["reserved"] == 50
    assert len(send("jobs", token=first)[1]) == 5
    record("Sixth active job 429 | replay 202 | jobs 5 held 50")
    for _ in range(5):
        assert send("generate", scene, first, "0")[0] == 202
    assert send("generate", scene, first, "0")[0] == 429
    record("User attempt 13 rejected 429")
    burst()
    # Let the original fixed window expire naturally before testing a real outage.
    time.sleep(31)
    assert send("generate", scene, first, "0")[0] == 202
    assert send("credits/balance", token=first)[1]["reserved"] == 50
    record("Natural window expiry | replay 202 | held 50")
    for path, size in [("auth/register", 9), ("generate", 24)]:
        codes = [send(path, {})[0] for _ in range(size)]
        assert 429 in codes and codes[0] != 429
        record(path, "bounded invalid forms", size, "edge 429 count", codes.count(429))
    time.sleep(2.1)
    lab.compose("stop", "limits")
    assert send("generate", scene, second, "outage")[0] == 503
    assert send("credits/balance", token=second)[1]["reserved"] == 0
    assert send("jobs", token=second)[1] == []
    record("Limiter stopped | generation 503 | no jobs, zero held")
    lab.compose("up", "-d", "--wait", "limits")
    assert send("generate", scene, second, "back")[0] == 202
    record("Limiter restored | generation 202")
    logs = lab.compose("logs", "--no-color", "--no-log-prefix", "proxy", "app")
    for secret in (first, second, scene["prompt"], "192.0.2.", "<script>", "@example.com",
                   lab.environment["LIMIT_PASSWORD"]):
        assert secret not in logs
    for line in logs.splitlines():
        if line.startswith("{"):
            event = json.loads(line)
            if event.get("security") or event.get("event") == "edge_rate":
                print(json.dumps({k: event[k] for k in ("timestamp", "event", "security", "rule", "status")
                                  if k in event}))
    metrics = lab.compose("exec", "-T", "app", "python", "-c",
                          "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:9100/metrics').read().decode())")
    for reason in ["edge_rate", "user_rate", "quota", "limit_unavailable", "waf_block",
                   "hidden_or_missing", "authentication"]:
        line = next(row for row in metrics.splitlines()
                    if row.startswith('forge_security_events_total{reason="' + reason + '"}'))
        record(line)
        assert float(line.split()[-1]) >= 1
    record("PASS sanitized logs and rejection classifications")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Only the bounded loopback validation burst")
    if parser.parse_args().demo:
        lab.base = "http://127.0.0.1:8000/api/"
        burst()
    else:
        try:
            isolated()
        finally:
            lab.compose("down", "-v")
