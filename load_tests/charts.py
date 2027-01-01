"""Render transparent, dependency-free SVG charts directly from recorded observations."""
import json
from collections import defaultdict
from pathlib import Path
from summarize import records, percentile, root

out = root / "charts"
out.mkdir(exist_ok=True)
colors = ["#166491","#c05218"]
runs = [root/"C", root/"D"]
metrics = [json.loads((d/"summary.json").read_text()) for d in runs]


def label(x,y,text,size=15,anchor="start",color="#1c364b"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{text}</text>'


def frame(title, subtitle):
    body=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 490" font-family="Arial,sans-serif">',
          '<rect width="1040" height="490" fill="#f9fbfc"/>',label(38,43,title,25),
          label(38,72,subtitle)]
    for i,name in enumerate(["C · baseline","D · comparison"]):
        body.append(label(715+i*143,44,name,16,color=colors[i]))
    return body


def save(body,name):
    (out/(name+".svg")).write_text("\n".join(body+["</svg>"]))


def line(name,title,unit,series):
    body=frame(title,unit)
    xmax=max(x for points in series for x,y in points)
    ymax=max(y for points in series for x,y in points) or 1
    for k in range(6):
        y=410-k*61
        body.append(f'<path d="M96 {y}H995" stroke="#cad7df"/>')
        body.append(label(81,y+5,f"{ymax*k/5:.1f}",anchor="end"))
        body.append(label(96+k*179.8,438,f"{xmax*k/300:.1f}",anchor="middle"))
    for color,points in zip(colors,series):
        coords=" ".join(f"{96+x*899/xmax:.2f},{410-y*305/ymax:.2f}" for x,y in points)
        body.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.6"/>')
    body.append(label(540,470,"Minutes since Locust start",anchor="middle"))
    save(body,name)


def bars(name,title,subtitle,fields):
    body=frame(title,subtitle)
    for index,(key,text) in enumerate(fields):
        y=116+index*72
        body.append(label(38,y+15,text))
        values=[m[key] for m in metrics]
        for i,v in enumerate(values):
            width=615*v/(max(values) or 1)
            body.append(f'<rect x="255" y="{y+i*22}" width="{width}" height="17" fill="{colors[i]}"/>')
            body.append(label(267+width,y+14+i*22,f"{v:,.2f}"))
    save(body,name)


traffic, latency, queues, progress = [],[],[],[]
for directory in runs:
    run=json.loads((directory/"run.json").read_text())
    start=run["start"]
    bins=defaultdict(list)
    for row in records(directory/"requests.csv"):
        bins[int((float(row["end_epoch"])-start)//30)].append(float(row["ms"]))
    traffic.append([(k*30,len(v)/min(30,run["end"]-start-k*30)) for k,v in sorted(bins.items())])
    latency.append([(k*30,percentile(v,95)) for k,v in sorted(bins.items())])
    raw=json.loads((directory/"prometheus.json").read_text())
    queues.append([(t-start,float(v)) for t,v in raw["queue_depth"] if t>=start])
    finished=sorted(float(j["finished"])-start for j in records(directory/"ledger.csv") if j["state"]=="SUCCEEDED")
    progress.append([(0,0)]+[(t,n+1) for n,t in enumerate(finished)])

line("throughput","API request rate","Client responses per second · 30 s windows at bin start, final window prorated",traffic)
line("latency","API response time","Client p95 in milliseconds · nonempty 30 s windows, all endpoints and outcomes",latency)
line("queue","Redis queue depth","Ready messages · five-second Prometheus samples, excludes in-flight tasks",queues)
line("completion","Completed jobs","Cumulative PostgreSQL successes · points joined at actual completion times",progress)
bars("comparison","Workload comparison","Each pair is scaled independently. Compare bars within a row only.",
     [("completion_s","Completion (s)"),("wait_avg_s","Mean wait (s)"),("jobs_per_min","Jobs per minute"),
      ("submit_p95_ms","First POST p95 (ms)"),("queue_depth_peak","Peak ready messages")])
for m in metrics:
    m["other"]=m["http_4xx"]-m["http_429"]
bars("outcomes","HTTP response distribution","Request counts · independent scale per row, includes retries and polling",
     [("successful","2xx"),("http_429","429 rate limit"),("other","Other 4xx"),("http_5xx","5xx"),("transport","Transport errors")])
