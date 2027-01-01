"""Build the numeric tables from the saved run summaries."""
from datetime import datetime, timezone
import json
import random
from summarize import records, root

scenarios = "ABCD"
runs = [json.loads((root/s/"summary.json").read_text()) for s in scenarios]
rows = [
    ("seconds","Client duration (s)"),("http","Requests"),("successful","2xx"),("failed","Non-2xx"),
    ("http_4xx","4xx"),("http_429","429"),("http_5xx","5xx"),("transport","Transport errors"),
    ("rps","Responses/s"),("error_pct","HTTP error (%)"),("http_avg_ms","Mean HTTP (ms)"),
    ("http_p50_ms","HTTP p50 (ms)"),("http_p95_ms","HTTP p95 (ms)"),("http_p99_ms","HTTP p99 (ms)"),
    ("start_spread_ms","First POST start spread (ms)"),("peak_overlap","Client overlap"),
    ("submit_p95_ms","First POST p95 (ms)"),("submit_p99_ms","First POST p99 (ms)"),
    ("accepted_p95_ms","202 p95 (ms)"),("accepted_p99_ms","202 p99 (ms)"),
    ("logical","Logical jobs"),("first_accepted","Immediate 202"),("accepted","All 202"),
    ("succeeded","Successes"),("job_failures","Job failures"),("retried","Worker retries (jobs)"),
    ("cancelled","Cancelled"),("unfinished","Unfinished"),("queue_depth_peak","Peak ready"),
    ("jobs_processing_peak","Peak processing"),("outbox_pending_peak","Peak unpublished"),
    ("wait_avg_s","Mean queue wait (s)"),("wait_max_s","Max queue wait (s)"),
    ("processing_avg_s","Mean processing (s)"),("e2e_avg_s","Mean creation to completion (s)"),
    ("completion_s","Batch makespan (s)"),("jobs_per_min","Jobs/min"),
    ("debited","Credits debited"),("reserved","Final reserved"),("credit_invariant_violations_peak","Peak inconsistencies"),
    ("cpu_peak_pct_one_core","Peak project CPU (% of one core)"),("peak_mib","Peak project memory (MiB)"),
    ("peak_sessions","Peak database sessions"),("samples","Resource samples")]
def fmt(v):
    return f"{v:.3f}" if isinstance(v,float) else str(v)

lines=["# Recorded scenario measurements","","| Metric | A | B | C | D |","|---|---:|---:|---:|---:|"]
for k,title in rows:
    lines.append("| "+title+" | "+" | ".join(fmt(m.get(k,"Unavailable")) for m in runs)+" |")
lines.extend(["","## Timing and simulation audit",""])
for s,m in zip(scenarios,runs):
    meta=json.loads((root/s/"run.json").read_text())
    utc=[datetime.fromtimestamp(meta[k],timezone.utc).isoformat(timespec="seconds") for k in ("start","end")]
    lines.append(f"- {s} ran from {utc[0]} to {utc[1]}.")
    if s in "CD":
        ledger=records(root/s/"ledger.csv")
        durations=[float(r["finished"])-float(r["started"]) for r in ledger]
        planned=[random.Random(11000+i).randint(30,90) for i in range(50)]
        drift=max(abs(a-b) for a,b in zip(sorted(durations),sorted(planned)))
        lines.append(f"  Processing totalled {sum(durations):.3f} slot seconds against {sum(planned)} scheduled. Maximum absolute difference between sorted durations and draws was {drift:.3f} s. Estimated slot occupancy was {100*sum(durations)/(m['completion_s']*m['jobs_processing_peak']):.2f}%.")
(root/"measurements.md").write_text("\n".join(lines)+"\n")
notes={
    "rps":"Includes polling and renewals",
    "submit_p95_ms":"Includes fast rejections","submit_p99_ms":"Tail of 50 first attempts",
    "accepted_p95_ms":"Accepted attempts only","error_pct":"Delta in percentage points",
    "accepted":"After same-key retries","succeeded":"Confirmed in PostgreSQL",
    "queue_depth_peak":"Sampled ready messages","wait_avg_s":"Includes publication",
    "completion_s":"First creation to last finish","jobs_per_min":"Completed work rate",
    "credit_invariant_violations_peak":"Also checked final ledgers"}
lines=["# Four slots compared with two","","| Metric | Baseline | Four slots | D − C | Relative | Interpretation |",
       "|---|---:|---:|---:|---:|---|"]
for k,title in rows:
    if k in notes:
        a,b=runs[2][k],runs[3][k]
        pct=f"{100*(b-a)/a:+.2f}%" if a else "Undefined"
        lines.append(f"| {title} | {fmt(a)} | {fmt(b)} | {b-a:+.3f} | {pct} | {notes[k]} |")
(root/"comparison.md").write_text("\n".join(lines)+"\n")
