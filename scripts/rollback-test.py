"""Exercise rollback only in a disposable local rehearsal with synthetic data."""
import json
import subprocess
from pathlib import Path
from urllib.request import urlopen

from common import base_url, config, dc, run, sql
from release import schema, version
from rollback_assets import RUNTIME
from smoke import check


def require_restored(target, action):
    state = json.loads(state_file.read_text())
    check(state["current"] == state["verified"] == target, "Wrong recovered release")
    check(state["last"]["action"] == action and state["last"]["smoke"] == "passed",
          "Recovery smoke missing")
    images = json.loads((directory / (target + ".json")).read_text())["images"]
    for name in (*RUNTIME, "dispatcher"):
        expected = images["worker" if name == "dispatcher" else name]
        check(run("docker", "inspect", "-f", "{{.Image}}", dc("ps", "-q", name)) == expected,
              "Unexpected running image for " + name)
    check(schema() == "0004" and dc("ps", "-q", "db") == database, "Database changed")
    check(original_job in sql("SELECT id FROM jobs").splitlines(), "Baseline job missing")
    check(urlopen(base_url() + "/studio.js", timeout=10).read() == original, "Wrong studio")
    active = dc("exec", "-T", "prometheus", "cat", "/etc/prometheus/alerts.yml")
    check(active == original_rules.decode().strip(), "Wrong mounted rules")
    check(rules.read_bytes() != original_rules, "Recovery modified the source tree")
    print("PASS", action, target, "runtime IDs, studio, mounted rules, schema, DB and original job")


cfg = config()
project = cfg["name"]
check(project.startswith("forge-rehearsal") and not Path(".git").exists()
      and base_url() != "http://127.0.0.1:8000"
      and cfg["services"]["worker"]["environment"].get("FORGE_MODE") == "test"
      and sql("SELECT current_database()") == "forge_test", "Requires isolated test project")
directory = Path(".local") / project
state_file = directory / "state.json"
good = json.loads(state_file.read_text())["verified"]
check(good == version(), "Use the original verified checkout")
database = dc("ps", "-q", "db")
original_job = sql("SELECT id FROM jobs ORDER BY created_at LIMIT 1")
check(original_job, "Missing baseline job")
studio = Path("frontend/studio.js")
rules = Path("monitoring/alerts.yml")
original, original_rules = studio.read_bytes(), rules.read_bytes()
bad = original.replace(b'api("generate"', b'api("disabled"')
check(original != bad, "Expected original generation call")

try:
    # Only remove a project-specific, unused rehearsal tag. Never touch a live service.
    migration = f"{project}-migrate:{good}"
    if run("docker", "image", "ls", "-q", migration):
        run("docker", "image", "rm", migration)
    check(not run("docker", "image", "ls", "-q", migration), "Migration tag still present")
    print("PASS isolated migration tag absent", good)
    rules.write_bytes(original_rules + b"\n# rehearsal change\n")
    studio.write_bytes(bad)
    result = subprocess.run(["sh", "scripts/deploy.sh"])
    events = [json.loads(line) for line in (directory / "history.jsonl").read_text().splitlines()]
    check(result.returncode != 0 and events[-2]["version"] == version()
          and events[-2]["smoke"] == "failed", "Expected failed candidate")
    require_restored(good, "auto-rollback")
    print("PASS failed deploy returned nonzero after successful recovery")

    # A second healthy release makes the original proxy image unused.
    studio.write_bytes(original + b"\n// rollback rehearsal\n")
    subprocess.run(["sh", "scripts/deploy.sh"], check=True)
    check(json.loads(state_file.read_text())["verified"] == version(), "Promotion missing")
    check("rehearsal change" in dc("exec", "-T", "prometheus", "cat",
                                  "/etc/prometheus/alerts.yml"), "New rules not mounted")
    run("docker", "image", "rm", f"{project}-proxy:{good}")
    print("PASS removed unused isolated proxy tag", good)
    subprocess.run(["sh", "scripts/rollback.sh"], check=True)
    require_restored(good, "rollback")
finally:
    studio.write_bytes(original)
    rules.write_bytes(original_rules)
