"""Produce Markdown from the fixed, redacted CSV in the current directory."""
import csv
import statistics
from collections import Counter
from pathlib import Path

POLICY = {
    "public": ("Public assets", "200"),
    "anonymous": ("JWT required", "401"),
    "accounts": ("Valid synthetic credentials", "200"),
    "inspection": ("Active markup rule", "403"),
    "submit": ("Valid jobs", "202"),
    "balances": ("Owner totals", "200"),
    "active quota": ("Five active", "429"),
    "replay": ("Idempotent submission", "202"),
    "user window": ("12 attempts per 30 s", "429"),
    "poll": ("Three-second polling", "200"),
    "own lists": ("Owner filter", "200"),
    "pagination": ("Limits 1 and 100", "200"),
    "invalid page": ("Bounds check", "422"),
    "owner selector": ("Extra field forbidden", "422"),
    "own result": ("Owned job", "200"),
    "foreign result": ("Concealed detail", "404"),
    "internal": ("Private route", "404"),
    "normal reads": ("60/s, 250 ms pauses", "200"),
    "paced reads": ("60/s, 20 ms pauses", "200"),
    "bounded burst": ("60/s plus burst 100", "200 and 429"),
    "read recovery": ("After Retry-After", "200"),
    "window recovery": ("After 31 seconds", "202"),
}


def summarize(rows):
    counts = Counter(int(r["status"]) for r in rows)
    ok = sum(v for k, v in counts.items() if 200 <= k < 300)
    denied = sum(v for k, v in counts.items() if 400 <= k < 500 and k != 429)
    failures = sum(v for k, v in counts.items() if k >= 500)
    values = [len(rows), ok, counts[429], denied, failures,
              sum(int(r["records"]) for r in rows), sum(int(r["bytes"]) for r in rows),
              f'{statistics.mean(float(r["ms"]) for r in rows):.2f}']
    return " | ".join(map(str, values)), ", ".join(f"{k} × {v}" for k, v in sorted(counts.items()))


if __name__ == "__main__":
    with Path("measurements.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    print("# Controlled assessment results\n")
    print(rows[0]["utc"], "through", rows[-1]["utc"], "by request start, isolated forge-audit9.\n")
    print("| Scenario | Policy | Calls | 2xx | 429 | Other 4xx | 5xx | Records | Body bytes | Mean ms | Expected | Observed |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for name, (policy, expected) in POLICY.items():
        stats, codes = summarize([r for r in rows if r["scenario"] == name])
        print(f"| {name} | {policy} | {stats} | {expected} | {codes} |")
    stats, codes = summarize(rows)
    print(f"| Total | All | {stats} | No 5xx | {codes} |")
    print("\nRecords count returned list rows, detail and balance objects including repeats. Submission acknowledgments, assets and error objects count as zero. Mean latency includes rejections.")
