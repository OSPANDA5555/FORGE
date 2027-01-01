"""Compute exact client-side timings and ledger-derived performance metrics."""
import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path("evidence/phase-11")


def records(file):
    with file.open() as stream:
        return list(csv.DictReader(stream))


def percentile(values, p):
    return sorted(values)[math.ceil(len(values)*p/100)-1]


def mib(value):
    n,unit = re.fullmatch(r"([\d.]+)([KMGT]?i?B)",value).groups()
    return float(n)*{"B":1/1048576,"KiB":1/1024,"MiB":1,"GiB":1024}[unit]


def summarize(s):
    folder = root/s
    run = json.loads((folder/"run.json").read_text())
    http = records(folder/"requests.csv")
    jobs = records(folder/"ledger.csv")
    prom = json.loads((folder/"prometheus.json").read_text())
    start,end = run["start"],run["end"]
    initial = [r for r in http if r["route"]=="submit"]
    generation = [r for r in http if r["route"] in ("submit","retry")]
    starts = [float(r["start_epoch"]) for r in initial]
    intervals = [(float(r[f]),effect) for r in initial for f,effect in
                 (("start_epoch",1),("end_epoch",-1))]
    peak = active = 0
    for _,effect in sorted(intervals):
        active += effect
        peak = max(peak,active)
    codes = Counter(int(r["status"]) for r in http)
    ok = sum(v for k,v in codes.items() if 200<=k<300)
    result = dict(users=run["users"], seconds=end-start, http=len(http), successful=ok,
        failed=len(http)-ok, http_429=codes[429], http_4xx=sum(v for k,v in codes.items() if 400<=k<500),
        http_5xx=sum(v for k,v in codes.items() if k>=500), transport=codes[0],
        error_pct=100*(1-ok/len(http)), rps=len(http)/(end-start), logical=len(initial),
        start_spread_ms=(max(starts)-min(starts))*1000, peak_overlap=peak,
        submit_attempts=len(generation), accepted=sum(r["status"]=="202" for r in generation),
        first_accepted=sum(r["status"]=="202" for r in initial))
    for name,rows in (("http",http),("submit",initial),
                      ("accepted",[r for r in generation if r["status"]=="202"])):
        values=[float(r["ms"]) for r in rows]
        result[name+"_avg_ms"]=statistics.mean(values)
        for p in (50,95,99):
            result[f"{name}_p{p}_ms"]=percentile(values,p)
    for key in ("queue_depth","outbox_pending","jobs_processing","credit_invariant_violations"):
        if key in prom:
            result[key+"_peak"]=max(float(v) for _,v in prom[key])
    done = [r for r in jobs if r["state"]=="SUCCEEDED"]
    for label,a,b in (("wait","created","started"),("processing","started","finished"),
                      ("e2e","created","finished")):
        values=[float(r[b])-float(r[a]) for r in done]
        result[label+"_avg_s"]=statistics.mean(values)
        result[label+"_max_s"]=max(values)
    elapsed=max(float(r["finished"]) for r in done)-min(float(r["created"]) for r in done)
    result.update(completion_s=elapsed, jobs_per_min=60*len(done)/elapsed,
                  succeeded=len(done), job_failures=sum(r["state"]=="FAILED" for r in jobs),
                  cancelled=sum(r["state"]=="CANCELLED" for r in jobs),
                  unfinished=sum(not r["finished"] for r in jobs),
                  retried=sum(int(r["attempts"])>1 for r in jobs),
                  debited=sum(100-int(r["balance"]) for r in jobs),
                  reserved=sum(int(r["reserved"]) for r in jobs))
    resources=root/f"{s}-resources.csv"
    if resources.exists():
        cpu,mem=defaultdict(float),defaultdict(float)
        sessions=[]
        for r in records(resources):
            t=float(r["epoch"])
            if start<=t<=end:
                cpu[t]+=float(r["cpu_percent"])
                mem[t]+=mib(r["memory"])
                sessions.append(int(r["db_sessions"]))
        if sessions:
            result.update(cpu_peak_pct_one_core=max(cpu.values()), peak_mib=max(mem.values()),
                          peak_sessions=max(sessions), samples=len(cpu))
    (folder/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(s, result)


if __name__=="__main__":
    for scenario in sys.argv[1:]:
        summarize(scenario)
