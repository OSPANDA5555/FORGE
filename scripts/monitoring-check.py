"""Read-only checks through Docker DNS and the two loopback user interfaces."""
import base64
import json
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from common import base_url, config, dc
from setup import NAMES
from smoke import check

services = config()["services"]
values = {}
for service in services.values():
    values.update(service.get("environment", {}))
dashboard = json.loads(Path("monitoring/dashboards/overview.json").read_text())
check(dashboard["title"] == "FORGE - Operational Overview", "Unexpected title")
print(dc("exec", "-T", "prometheus", "promtool", "check", "config", "/etc/prometheus/prometheus.yml"))
print(dc("exec", "-T", "alertmanager", "amtool", "check-config", "/etc/alertmanager/alertmanager.yml"))
for path in ("/metrics", "/api/metrics", "/ready", "/api/v1/targets"):
    try:
        urlopen(base_url() + path, timeout=4)
        raise RuntimeError("Public monitoring endpoint")
    except HTTPError as exc:
        check(exc.code == 404, "Unexpected public status")
address = dc("port", "grafana", "3000")
check(address.startswith("127.0.0.1:"), "Non-local dashboard")
url = "http://" + address + "/api/dashboards/uid/" + dashboard["uid"]
try:
    urlopen(url, timeout=5)
    raise RuntimeError("Anonymous dashboard access")
except HTTPError as exc:
    check(exc.code in (401, 403), "Unexpected anonymous response")
raw = ("operator:" + values["GF_SECURITY_ADMIN_PASSWORD"]).encode()
req = Request(url, headers={"Authorization": "Basic " + base64.b64encode(raw).decode()})
live = json.load(urlopen(req, timeout=5))["dashboard"]
check(live["title"] == dashboard["title"] and len(live["panels"]) == 22, "Provisioning mismatch")
queries = [(p["title"], t["expr"]) for p in live["panels"] for t in p["targets"]]
check(queries == [(p["title"], t["expr"]) for p in dashboard["panels"] for t in p["targets"]],
      "Live dashboard differs from source")
print("PASS restricted public routes, Grafana anonymous denial, authenticated dashboard matches source")
# Run from the exporter so the host never needs a published Prometheus API.
probe = """
import json,time
from urllib.request import urlopen
from urllib.parse import urlencode
def api(path, **params):
    url = 'http://prometheus:9090/api/v1/' + path + '?' + urlencode(params)
    response = json.load(urlopen(url, timeout=8))
    assert response['status']=='success' and not response.get('warnings')
    return response['data']
targets = api('targets')['activeTargets']
assert len(targets)==4 and all(t['health']=='up' for t in targets)
print('UP',sorted(t['labels']['job'] for t in targets))
rules = api('rules')['groups'][0]['rules']
assert {"RepeatedAuthorizationFailures", "AbnormalAPIRequestVolume"} <= {r["name"] for r in rules}
assert len(rules)==9 and all(rule['health']=='ok' for rule in rules)
for url in ['http://app:9100/metrics','http://exporter:9101/metrics']:
    print(urlopen(url,timeout=5).read().decode())
for expr in ['forge_postgres_up','forge_redis_up','forge_journey_success','forge_worker_heartbeat_age_seconds < bool 12',
             'time() - forge_journey_last_check_seconds < bool 60', 'forge_credit_invariant_violations == bool 0']:
    assert api('query',query=expr)['result'][0]['value'][1]=='1', expr
now=time.time()
for title, expr in queries:
    rows = api('query_range', query=expr, start=now-600, end=now, step=5)['result']
    samples = sum(value not in ('NaN','+Inf','-Inf') for row in rows for _,value in row['values'])
    print('PASS', title, expr, 'finite samples', samples)
"""
output = subprocess.check_output(["docker", "compose", "exec", "-T", "exporter", "python", "-"],
                                 input="queries = " + repr(queries) + "\n" + probe, text=True)
output += dc("exec", "-T", "journey", "wget", "-qO-", "http://127.0.0.1:9102/metrics")
check(not any(values[key] in output + json.dumps(dashboard) for key in NAMES), "Exposed credential")
for term in ("Bearer ", "user_id=", "job_id=", "@example.com", "prompt=", "eyJ", "password="):
    check(term not in output, "Unexpected sensitive field")
for line in output.splitlines():
    if line.startswith(("UP ", "PASS ")):
        print(line)
print("PASS", len(queries), "live PromQL queries, metric redaction and nine healthy rules")
