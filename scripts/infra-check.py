"""Read-only verification against the current FORGE deployment."""
import json
import subprocess
from pathlib import Path
from urllib.request import urlopen

from common import base_url, config, dc, ready, run
from setup import NAMES, validate
from smoke import browser_assets, check

cfg = config()
values = {}
for service in cfg["services"].values():
    values.update(service.get("environment", {}))
secrets = [values[name] for name in NAMES]
for bad in ("", "change-me", "0" * 64, values["POSTGRES_PASSWORD"]):
    try:
        validate({**values, "JWT_SECRET": bad})
    except ValueError:
        continue
    raise RuntimeError("Unsafe placeholder accepted")
print("PASS blank, placeholder, low-diversity and reused credentials rejected")

expected = {
    "limits": {"admission"}, "app": {"edge", "database", "telemetry", "admission"}, "proxy": {"edge", "browser"}, "db": {"database"},
    "exporter": {"telemetry", "database", "broker"}, "prometheus": {"telemetry", "browser"},
    "alertmanager": {"telemetry"}, "grafana": {"console", "telemetry"}, "journey": {"browser"},
    "worker": {"broker", "database"}, "dispatcher": {"broker", "database"}, "redis": {"broker"},
}
db_credentials = {"APP_PASSWORD", "MIGRATION_PASSWORD", "POSTGRES_PASSWORD",
                  "MONITOR_PASSWORD", "WORKER_PASSWORD", "DISPATCH_PASSWORD"}
expected_credentials = {"app": "APP_PASSWORD", "worker": "WORKER_PASSWORD",
                        "dispatcher": "DISPATCH_PASSWORD", "exporter": "MONITOR_PASSWORD",
                        "migrate": "MIGRATION_PASSWORD"}
for service, credential in expected_credentials.items():
    keys = set(cfg["services"][service]["environment"])
    check(keys & db_credentials == {credential}, service + " database credential scope")
print("PASS migration, API, worker, dispatcher and exporter database credentials separated")
addresses = {}
for service, networks in expected.items():
    container = dc("ps", "-q", service)
    actual = json.loads(run("docker", "inspect", container))[0]
    check(actual["State"]["Health"]["Status"] == "healthy", service + " unhealthy")
    if service != "db":
        keys = {entry.partition("=")[0] for entry in actual["Config"]["Env"]}
        required = {expected_credentials[service]} if service in expected_credentials else set()
        check(keys & db_credentials == required, service + " running database credential scope")
    links = actual["NetworkSettings"]["Networks"]
    check(set(links) == {cfg["name"] + "_" + n for n in networks}, "network mismatch")
    addresses[service] = next(iter(links.values()))["IPAddress"]
    published = actual["HostConfig"]["PortBindings"] or {}
    if service == "grafana":
        check(list(published) == ["3000/tcp"] and published["3000/tcp"][0]["HostIp"] == "127.0.0.1",
              "dashboard port")
    elif service == "proxy":
        check(list(published) == ["8080/tcp"] and published["8080/tcp"][0]["HostIp"] == "127.0.0.1",
              "entry port")
    else:
        check(not published, service + " exposes a host port")
    uid = dc("exec", "-T", service, "awk", "/^Uid:/{print $2}", "/proc/1/status")
    check(uid.isdigit() and uid != "0", service + " PID 1 is privileged")
    if service != "db":
        check(actual["HostConfig"]["ReadonlyRootfs"], "writable root")
    check(actual["HostConfig"]["Memory"] > 0, "missing memory limit")
    image = actual["Image"]
    metadata = run("docker", "image", "inspect", image) + run("docker", "history", "--no-trunc", image)
    check(not any(secret in metadata for secret in secrets), "secret in image metadata")
    print("PASS", service, "healthy, PID 1 uid", uid, "networks", sorted(networks),
          "published" if published else "private", str(published) if published else "")

probe = """
import socket,sys
try:
    socket.create_connection((sys.argv[1], int(sys.argv[2])),timeout=2).close()
    actual=True
except OSError:
    actual=False
assert actual == (sys.argv[3]=='yes')
"""
for origin, target, port, allowed in [
    ("app", "limits", "6379", "yes"), ("app", "db", "5432", "yes"), ("app", "redis", "6379", "no"),
    ("worker", "redis", "6379", "yes"), ("dispatcher", "db", "5432", "yes"),
    ("worker", "proxy", "8080", "no"),
]:
    dc("exec", "-T", origin, "python", "-c", probe, addresses[target], port, allowed)
    print("PASS TCP", origin, "to", target, port, "reachable" if allowed == "yes" else "blocked")
base = base_url()
assets = "".join(urlopen(base + path, timeout=6).read().decode()
                 for path in ("/studio", "/style.css", "/studio.js", "/status.js"))
browser_assets(assets)
logs = dc("logs", "--no-color", "--tail", "500")
check(all(secret not in assets + logs for secret in secrets), "secret in served asset or recent logs")
check("Bearer eyJ" not in logs, "Bearer value in logs")
ready()
print("PASS relative browser API and no configured secret in image metadata, frontend or sampled logs")
