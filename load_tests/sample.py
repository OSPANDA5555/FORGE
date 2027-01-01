"""Collect per-container Docker statistics and database connection counts."""
import csv
from pathlib import Path
import subprocess
import sys
import time

scenario, = sys.argv[1:]
assert scenario in ("A","B","C","D")
path = Path("evidence/phase-11")
project = "forge-perf11"
def read(*args):
    return subprocess.check_output(args, text=True, timeout=35).strip()

names = read("docker","ps","--filter","label=com.docker.compose.project="+project,
             "--format","{{.Names}}").splitlines()
if len(names) != 12 or not all(n.startswith(project+"-") for n in names):
    raise SystemExit("Expected 12 local services")
end = time.time() + 3000
with (path / f"{scenario}-resources.csv").open("x") as file:
    writer = csv.writer(file)
    writer.writerow(["epoch","service","cpu_percent","memory","db_sessions"])
    while time.time() < end:
        try:
            sessions = read("sh","load_tests/lab.sh","sql",
                            "select count(*) from pg_stat_activity where datname=current_database() and pid<>pg_backend_pid()")
            stats = read("docker","stats","--no-stream","--format",
                         "{{.Name}} {{.CPUPerc}} {{.MemUsage}}",*names)
            now = time.time()
            for line in stats.splitlines():
                service,cpu,mem,*_ = line.split()
                writer.writerow([now,service[len(project)+1:-2],cpu.rstrip("%"),mem,sessions])
            file.flush()
        except subprocess.SubprocessError:
            print("Sample unavailable", time.time(), flush=True)
        if (path/scenario/"run.json").exists():
            break
        time.sleep(20)
