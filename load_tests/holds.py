"""Separate reconciliation candidates from ledger corruption during long queues."""
import json
import sys
from pathlib import Path
import requests

client=requests.Session()
client.trust_env=False
for s in sys.argv[1:]:
    if s not in ("A","B","C","D"):
        raise SystemExit("unknown run")
    directory=Path("evidence/phase-11")/s
    run=json.loads((directory/"run.json").read_text())
    result={}
    for name in ("credit_abandoned_reservations","expired_leases","reconciliation_candidates"):
        response=client.get("http://127.0.0.1:19111/api/v1/query_range",timeout=10,
            allow_redirects=False,params=dict(query="forge_"+name,start=int(run["start"]),
            end=int(run["end"])+10,step=5))
        series=response.json()["data"]["result"][0]["values"]
        print(s,name,"peak",max(float(x[1]) for x in series),"last",series[-1][1])
        result[name]=series
    (directory/"holds.json").write_text(json.dumps(result))
