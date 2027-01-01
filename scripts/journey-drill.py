"""Measure the fictional URL regression in a disposable, loopback-only project."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

from alert_helpers import probe

def main():
    if not subprocess.check_output(["docker","context","inspect","--format",
            "{{.Endpoints.docker.Host}}"],text=True).startswith("unix://"):
        raise RuntimeError("Local Docker required")
    env = dict(os.environ, FORGE_PORT="18112", GRAFANA_PORT="13112", FORGE_DB="forge_test")
    name = "forge-alert-" + secrets.token_hex(5)
    original = Path("frontend/studio.js").read_bytes()
    faulty = original.replace(b'fetch("/api/" + path',
        b'fetch((path === "generate" ? "http://localhost:8000/api/" : "/api/") + path')
    if original == faulty:
        raise RuntimeError("Unexpected client")
    with tempfile.TemporaryDirectory(dir=Path(".local").resolve()) as tmp:
        base = Path(tmp)
        subprocess.run([sys.executable,str(Path("scripts/setup.py").resolve())],cwd=tmp,check=True)
        asset = base/"studio.js"
        asset.write_bytes(original)
        asset.chmod(0o644)
        override = base/"asset.json"
        override.write_text(json.dumps({"services":{"proxy":{"volumes":[str(asset)+":/srv/studio/studio.js:ro"]}}}))
        def compose(*args, **kw):
            return subprocess.run(["docker","compose","-p",name,"--env-file",str(base/".env"),
                "-f","compose.yaml","-f","load_tests/local.yaml","-f","infrastructure/test.yaml",
                "-f",str(override),*args],env=env,check=True,**kw)
        try:
            compose("up","-d","--wait","--wait-timeout","240","--no-build","--pull","never")
            probe(asset, original, faulty)
            logs = compose("logs","--no-log-prefix","exporter",capture_output=True,text=True).stdout
            for line in logs.splitlines():
                if line.startswith("{") and "GenerationJourneyFailed" in line:
                    row = json.loads(line)
                    print(row.get("timestamp"), "receiver", row.get("alert"), row.get("state"))
        finally:
            asset.write_bytes(original)
            compose("down","-v")

if __name__ == "__main__":
    Path(".local").mkdir(mode=0o700,exist_ok=True)
    main()
