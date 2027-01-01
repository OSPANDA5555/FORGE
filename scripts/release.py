"""Single-host release state. Only smoke-tested versions become rollback targets."""
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import rollback_assets as assets

from common import base_url, config, dc, ready, run, sql
from setup import prepare
from smoke import check, smoke

SCHEMA = "0004"
IMAGES = ("app", "worker", "proxy", "migrate", "exporter", "journey")



def digest(paths, root=Path(".")):
    value = hashlib.sha256()
    for path in sorted(paths):
        value.update(str(path.relative_to(root)).encode() + b"\0")
        value.update(hashlib.sha256(path.read_bytes()).digest())
    return value.hexdigest()[:16]


def version(root=Path(".")):
    patterns = ("Dockerfile", ".dockerignore", "compose.yaml", "alembic.ini", "requirements*.txt",
                "frontend/*.js", "frontend/*.css", "frontend/*.html", "worker/*.py",
                "backend/app/*.py", "backend/migrations/**/*.py", "infrastructure/nginx.conf",
                "monitoring/package*.json", "monitoring/*.py", "monitoring/*.cjs", "monitoring/**/*.yml",
                "monitoring/dashboards/*.json", "infrastructure/*.sql")
    return "src-" + digest((p for pattern in patterns for p in root.glob(pattern)), root)


def save(path, state):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2) + "\n")
    temp.replace(path)


def image_ids():
    services = config()["services"]
    return {s: run("docker", "image", "inspect", services[s]["image"], "--format", "{{.Id}}")
            for s in IMAGES}


def schema():
    return sql("SELECT version_num FROM alembic_version")


def roll_services():
    # Never run Alembic implicitly during rollback. Warm shutdown lets Celery finish.
    for group in (("app", "worker", "dispatcher"), ("proxy",),
                  ("exporter", "journey", "alertmanager", "prometheus", "grafana")):
        dc("up", "-d", "--no-build", "--pull", "never", "--no-deps", "--wait",
           "--wait-timeout", "180", *group)
    ready()
    print("Serving", base_url())


def spec(root=Path(".")):
    monitoring = root / "monitoring"
    return digest([root / "compose.yaml", *monitoring.rglob("*.yml"),
                   *monitoring.rglob("*.json")], root)


def verified_manifest(directory, target):
    check(target and Path(target).name == target, "No previous verified release")
    history = (directory / "history.jsonl").read_text().splitlines()
    passed = any(row["version"] == target and row["outcome"] == row["smoke"] == "passed"
                 for row in map(json.loads, history))
    check(passed, "No successful smoke history for rollback target")
    return json.loads((directory / (target + ".json")).read_text())


def capture_verified(directory, target, root):
    manifest = verified_manifest(directory, target)
    check(version(root) == target and spec(root) == manifest["compose"],
          "Source or monitoring configuration does not match the verified release")
    check(assets.checksum(root / "compose.yaml") == assets.checksum(Path("compose.yaml")),
          "Historical Compose file differs")
    os.environ["FORGE_VERSION"] = target
    assets.capture(directory, target, config(), manifest, root)


def check_fallback(directory, target):
    manifest = verified_manifest(directory, target)
    check(manifest["schema"] == schema() == SCHEMA, "Incompatible schema")
    os.environ["FORGE_VERSION"] = target
    root = assets.validate(directory, target, config(), manifest)
    print("PASS verified runtime IDs, monitoring snapshot, Compose files and schema", target)
    return manifest, root


def record_result(directory, state, record):
    state["last"] = record
    save(directory / "state.json", state)
    with (directory / "history.jsonl").open("a") as history:
        history.write(json.dumps(record) + "\n")
    print(json.dumps(record))


def deploy(action, state, directory, fallback=None):
    rollback = action in ("rollback", "auto-rollback")
    target = (fallback or state.get("previous")) if rollback else version()
    check(target, "No previous verified release is recorded")
    prior = state.get("verified")
    original_files = os.environ.get("COMPOSE_FILE")
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "action": action,
              "version": target, "outcome": "failed", "smoke": "not run"}
    switching = False
    try:
        if rollback:
            manifest, root = check_fallback(directory, target)
        else:
            if prior and prior != target:
                check_fallback(directory, prior)
            os.environ["FORGE_VERSION"] = target
            cfg = config()
            release = directory / (target + ".json")
            if release.exists():
                check(json.loads(release.read_text())["images"] == image_ids(), "Release images changed")
            else:
                dc("build", *IMAGES)
            dc("pull", "--policy", "missing", "prometheus", "grafana", "alertmanager")
            dc("up", "-d", "--wait", "db", "redis", "limits")
            database = cfg["services"]["db"]["environment"]["POSTGRES_DB"]
            # A file replaced on the host may leave an old bind mount in a running DB.
            run("docker", "compose", "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1",
                "-U", "postgres", "-d", database, input=Path("infrastructure/roles.sql").read_text())
            dc("run", "--rm", "--no-deps", "--pull", "never", "migrate")
            check(schema() == SCHEMA, "Unexpected migration revision")
            print("PASS migration", SCHEMA)
            manifest = {"images": image_ids(), "schema": SCHEMA, "compose": spec(),
                        "uniform_registration": True}
            save(release, manifest)
            assets.capture(directory, target, cfg, manifest, Path("."))
            root = directory / "rollback" / target / "monitoring"
        os.environ["FORGE_MONITOR_CONFIG"] = manifest["compose"]
        assets.overlay(root)
        print(action, target, "project", directory.name)
        previous = state.get("previous")
        if prior != target:
            state["previous"] = prior
        state["current"] = target
        save(directory / "state.json", state)
        switching = True
        roll_services()
        record["smoke"] = "failed"
        smoke(base_url(), legacy_registration=not manifest.get("uniform_registration", False))
        record.update(outcome="passed", smoke="passed")
        if prior != target:
            state["prior_verified"] = prior
        elif previous == target:
            state["previous"] = state.get("prior_verified")
        state["verified"] = target
    finally:
        if original_files is None:
            os.environ.pop("COMPOSE_FILE", None)
        else:
            os.environ["COMPOSE_FILE"] = original_files
        record_result(directory, state, record)
        if switching and not rollback and prior and prior != target and record["outcome"] == "failed":
            print("Candidate failed. Restoring verified release", prior)
            deploy("auto-rollback", state, directory, fallback=prior)


def main(action):
    os.umask(0o077)
    check(shutil.which("docker"), "Docker and the Compose plugin are required")
    dc("version")
    run("docker", "info", "--format", "{{.ServerVersion}}")
    if action == "setup":
        prepare()
    directory = Path(".local") / config()["name"]
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "release.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = directory / "state.json"
        state = json.loads(path.read_text()) if path.exists() else {}
        if action == "status":
            print(json.dumps(state, indent=2))
            print(dc("ps", "--format", "table {{.Service}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"))
            ready()
        elif action == "capture":
            capture_verified(directory, sys.argv[2], Path(sys.argv[3]))
        elif action == "rollback-check":
            check_fallback(directory, state.get("previous"))
        elif action == "smoke-test":
            ready()
            release = directory / (state["current"] + ".json")
            manifest = json.loads(release.read_text())
            smoke(base_url(), legacy_registration=not manifest.get("uniform_registration", False))
        elif action in ("setup", "deploy", "rollback"):
            deploy(action, state, directory)
        else:
            raise ValueError("Unknown release operation")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"FORGE operation stopped: {exc}")
