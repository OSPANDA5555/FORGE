"""Fixed read-only observation of the isolated FORGE project's existing metrics."""
import collections
import csv
import json
import subprocess
import sys
from pathlib import Path

from assessment import now, require, verify_target

# Single Prometheus query inside the private telemetry network.
PROBE = """
import http.client, json
from urllib.parse import urlencode
expr = '{__name__=~"forge_security_events_total|forge_journey_success|forge_http_requests_total|forge_http_request_duration_seconds_count|forge_http_request_duration_seconds_sum"}'
c = http.client.HTTPConnection('prometheus', 9090, timeout=4)
c.request("GET", "/api/v1/query?" + urlencode({"query": expr}))
r = c.getresponse()
assert r.status == 200
out = {}
for item in json.load(r)["data"]["result"]:
    labels = item["metric"]
    name = labels["__name__"]
    v = float(item["value"][1])
    if name == "forge_security_events_total":
        out[labels["reason"]] = v
    elif name == "forge_journey_success":
        out["journey"] = v
    elif labels.get("route") == "/api/jobs":
        out[name] = out.get(name, 0) + v
print(json.dumps(out))
"""


def check(before, after, rows):
    counts = collections.Counter(r["scenario"] for r in rows if int(r["status"]) >= 400)
    expected = dict(authentication=counts["anonymous"], authorization=0,
                    hidden_or_missing=counts["foreign result"], waf_block=counts["inspection"],
                    user_rate=counts["user window"], quota=counts["active quota"],
                    edge_rate=counts["bounded burst"], limit_unavailable=0)
    for reason, total in expected.items():
        delta = after[reason] - before[reason]
        print(reason, "expected", total, "observed", delta)
        require(delta == total, "Counter discrepancy")
    require(before["journey"] == after["journey"] == 1, "Journey unavailable")
    print("Journey success at both samples")
    seen = sum(r["route"] == "/api/jobs" and int(r["status"]) != 429 for r in rows)
    volume, samples, seconds = (after.get(name, 0) - before.get(name, 0)
                                for name in ("forge_http_requests_total",
                                             "forge_http_request_duration_seconds_count",
                                             "forge_http_request_duration_seconds_sum"))
    require(volume >= seen and samples == volume and seconds > 0, "Volume or duration mismatch")
    print("Jobs list API volume", volume, "harness forwarded", seen,
          "mean server milliseconds", round(1000 * seconds / samples, 3))


def main():
    require(sys.argv[1:] in (["before"], ["after"]), "Use before or after")
    verify_target()
    raw = subprocess.check_output(["docker", "compose", "exec", "-T", "exporter", "python", "-"],
                                  input=PROBE, text=True, timeout=10)
    data = json.loads(raw)
    print(now(), sys.argv[1], data)
    with open(sys.argv[1] + ".json", "x") as f:
        json.dump(data, f, indent=2)
    if sys.argv[1] == "after":
        with open("measurements.csv") as f:
            check(json.loads(Path("before.json").read_text()), data, list(csv.DictReader(f)))


if __name__ == "__main__":
    main()

