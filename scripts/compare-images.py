"""Compare OCI payloads for matching versions built in two independent Compose projects."""
import json
import re
import sys
from pathlib import Path

from common import config, run
from smoke import check

project = config()["name"]
other = sys.argv[1]
check(re.fullmatch("[a-z0-9_-]+", other), "Invalid comparison project")
tag = json.loads((Path(".local") / project / "state.json").read_text())["verified"]
for suffix in ["app", "proxy", "queue", "migrate", "journey", "exporter"]:
    names = [f"{p}-{suffix}:{tag}" for p in (project, other)]
    a, b = json.loads(run("docker", "image", "inspect", *names))
    print(suffix, "same image ID", a["Id"] == b["Id"],
          "same layers", a["RootFS"]["Layers"] == b["RootFS"]["Layers"])
    for image in (a, b):
        image["Config"]["Labels"].pop("com.docker.compose.project", None)
    check(a["Config"] == b["Config"], "Image runtime configuration differs")
    if suffix == "journey":
        args = ["sha256sum /probe/journey.cjs /probe/package-lock.json; chromium --version; node -v"]
    elif suffix == "proxy":
        args = ["find /srv/studio /etc/nginx/nginx.conf -type f -exec sha256sum {} + | sort"]
    else:
        inventory = (
            "from importlib.metadata import distributions; "
            "print(sorted((d.name, d.version) for d in distributions()))"
        )
        args = ["find /forge -type f -exec sha256sum {} + | sort; "
                f'python -c "{inventory}"']
    results = [run("docker", "run", "--rm", "--network=none", "--entrypoint", "sh",
                   name, "-ec", *args) for name in names]
    check(results[0] == results[1] and results[0], "Packaged files or dependencies differ")
    print("PASS", tag, suffix, "same file hashes, runtime config except project label and package versions where applicable")
