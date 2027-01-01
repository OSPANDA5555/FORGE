"""Export a scoped, read-only ledger comparison and genuine time series."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import requests

scenario, = sys.argv[1:]
if scenario not in ("A","B","C","D"):
    raise SystemExit("bad scenario")
folder = Path("evidence/phase-11") / scenario
run = json.loads((folder/"run.json").read_text())
prefix = run["prefix"]
if not re.fullmatch("load11-[0-9a-f]{12}", prefix):
    raise SystemExit("wrong scope")
query = f"""
select split_part(split_part(u.email,'@',1),'-',3)::int, j.id,j.status,j.attempt_count,
extract(epoch from j.created_at),extract(epoch from j.started_at),extract(epoch from j.completed_at),
a.balance,a.reserved,
count(*) filter(where kind='INITIAL'),count(*) filter(where kind='RESERVE'),
count(*) filter(where kind='SETTLE'),count(*) filter(where kind='RELEASE'),
sum(balance_delta),sum(reserved_delta),count(*) filter(where l.job_id<>j.id)
from users u join accounts a on a.user_id=u.id left join jobs j on j.user_id=u.id
left join ledger l on l.user_id=u.id where u.email like '{prefix}-%@example.com'
group by u.email,j.id,a.balance,a.reserved order by 1
"""
raw = subprocess.check_output(["sh","load_tests/lab.sh","sql",query], text=True, timeout=45)
rows = [line.split("|") for line in raw.splitlines()]
with (folder/"ledger.csv").open("w") as file:
    writer = csv.writer(file)
    writer.writerow("account job state attempts created started finished balance reserved initial reserve settle release ledger_balance ledger_reserved wrong_job".split())
    writer.writerows(rows)

client = requests.Session()
client.trust_env = False
metrics = "queue_depth outbox_pending jobs_processing jobs_queued jobs_completed_total jobs_failed_total credit_invariant_violations job_retries_total reconciliation_calls_total"
series = {}
for metric in metrics.split():
    response = client.get("http://127.0.0.1:19111/api/v1/query_range", timeout=10,
                          allow_redirects=False, params=dict(query="forge_"+metric,
                          start=int(run["start"])-20, end=min(int(time.time()),int(run["end"])+15),step=5))
    data = response.json()["data"]["result"]
    if data:
        series[metric] = data[0]["values"]
(folder/"prometheus.json").write_text(json.dumps(series))
if len(rows)!=run["users"] or len({r[0] for r in rows})!=len(rows):
    raise SystemExit("user/job count mismatch")
for account,job,status,attempts,created,started,finished,*values in rows:
    if run["results"].get(account) != [job,status,100,90] or status!="SUCCEEDED" or values!=[
            "90","0","1","1","1","0","90","0","0"]:
        raise SystemExit("API or ledger mismatch, account "+account)
print(scenario, len(rows), "unique owners matched, settled once each, net debit",10*len(rows),
      "reserved 0, Prometheus series",len(series))
