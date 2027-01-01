"""Local and CI checks. Only allowlisted metadata goes into the reports."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from policy import REQUIRED, disposition, eligible

REPORTS = Path(".security-reports")
TARGETS = ("api", "queue", "proxy", "migrate", "exporter", "journey")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def execute(*args, codes=(0,), cwd=None, timeout=900):
    require(shutil.which(args[0]), "Missing required tool " + args[0])
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                            errors="replace")
    require(result.returncode in codes, f"{args[0]} failed with exit {result.returncode}")
    return result


def output(*args, **kwargs):
    return execute(*args, **kwargs).stdout.strip()


def revision():
    rev = execute("git", "rev-parse", "--verify", "HEAD", codes=(0, 128))
    if rev.returncode == 0:
        return rev.stdout.strip()
    require(not os.getenv("GITHUB_ACTIONS"), "CI requires a checkout")
    sys.path.insert(0, str(Path("scripts").resolve()))
    from release import version
    return version()


def save(name, data):
    REPORTS.mkdir(mode=0o700, exist_ok=True)
    report = dict(utc=datetime.now(timezone.utc).isoformat(), revision=revision(), **data)
    (REPORTS / (name + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            print(f"**{name}** `{report['revision']}` {report['utc']} {data['summary']}", file=summary)
    print(name, report["utc"], report["revision"], data.get("summary", ""), flush=True)


def finding(severity, **fields):
    return dict(severity=severity, decision=disposition(severity), **fields)


def finish(name, rows, **details):
    counts = dict(Counter(row["severity"] for row in rows))
    blocked = any(row["decision"] == "block" for row in rows)
    status = "BLOCK" if blocked else "WARN" if rows else "PASS"
    save(name, dict(summary=f"{status} {counts}", findings=rows, **details))
    return int(blocked)


def build():
    tag = revision()
    images = {}
    (REPORTS / "build.json").unlink(missing_ok=True)
    for target in TARGETS:
        image = f"forge-check-{target}:{tag}"
        execute("docker", "build", "--target", target, "--tag", image, ".")
        images[image] = output("docker", "image", "inspect", "-f", "{{.Id}}", image)
        print("Built", image, images[image], flush=True)
    execute("docker", "run", "--rm", "--network", "none",
            images[f"forge-check-journey:{tag}"], "node", "-e",
            "require('playwright-core').chromium.launch({executablePath:'/usr/bin/chromium'})"
            ".then(browser => browser.close())", timeout=60)
    save("build", dict(images=images, summary=f"{len(images)} runtime targets, browser launched"))
    return 0


def containers():
    manifest = json.loads((REPORTS / "build.json").read_text())
    rev = revision()
    images = manifest["images"]
    require(manifest["revision"] == rev and set(images) == {f"forge-check-{t}:{rev}" for t in TARGETS},
            "Missing or stale build inventory")
    if not os.getenv("DOCKER_HOST"):
        os.environ["DOCKER_HOST"] = output("docker", "context", "inspect", "--format",
                                          "{{.Endpoints.docker.Host}}")
    require(os.environ["DOCKER_HOST"].startswith("unix://"), "Use a local Docker daemon")
    rows, seen = [], set()
    execute("trivy", "image", "--download-db-only", "--no-progress")
    version = output("trivy", "--version")
    for image, identity in images.items():
        current = output("docker", "image", "inspect", "-f", "{{.Id}}", image)
        require(current == identity, "Image changed since build")
        if identity in seen:
            continue
        result = execute("trivy", "image", "--image-src", "docker", "--skip-db-update",
                         "--offline-scan", "--no-progress", "--scanners", "vuln",
                         "--ignore-unfixed=false", "--exit-code", "10", "--format", "json",
                         image, codes=(0, 10))
        data = json.loads(result.stdout)
        require(data["Metadata"]["ImageID"] == identity, "Scanned image differs from build")
        require(any(item.get("Packages") for item in data["Results"]), "Empty image inventory")
        count = len(rows)
        for item in data["Results"]:
            for v in item.get("Vulnerabilities", []):
                rows.append(finding(v.get("Severity", "UNKNOWN"), image=image,
                                    package=v["PkgName"], installed=v["InstalledVersion"],
                                    advisory=v["VulnerabilityID"], fixed=v.get("FixedVersion"),
                                    status="open"))
        require((len(rows) > count) == (result.returncode == 10), "Trivy exit/report mismatch")
        seen.add(identity)
        print(image, "findings", len(rows) - count, flush=True)
    return finish("containers", rows, images=images, unique=len(seen), tool=version)


def normalize(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def dependencies():
    groups = [{}, {}]
    manifests = set(Path(".").glob("requirements*.txt"))
    expected = {"requirements.txt", "requirements-dev.txt", "requirements-monitoring.txt",
                "requirements-queue.txt", "requirements-queue.lock.txt"}
    require(expected <= {p.name for p in manifests}, "Missing requirements file")
    for path in sorted(manifests):
        for line in path.read_text().splitlines():
            if line.startswith("-r ") and Path(line[3:]) in manifests:
                continue
            if not line or line.startswith("#"):
                continue
            name, version = line.split("==")
            packages = ["psycopg", "psycopg-binary"] if name == "psycopg[binary]" else [name]
            for package in packages:
                key = normalize(package)
                require(re.fullmatch(r"[a-z0-9-]+", key) and re.fullmatch(r"[0-9.]+", version),
                        "Unsupported Python pin")
                group = groups[int("queue" in path.name)]
                require(group.setdefault(key, version) == version, "Conflicting pins")
    rows = []
    for pins in groups:
        require(pins, "Empty Python manifest")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pins.txt"
            path.write_text("".join(f"{k}=={v}\n" for k, v in pins.items()))
            run = execute("pip-audit", "--strict", "--disable-pip", "--no-deps", "-r", str(path),
                          "--format", "json", codes=(0, 1))
        packages = json.loads(run.stdout)["dependencies"]
        require({normalize(p["name"]): p["version"] for p in packages} == pins, "Incomplete audit")
        before = len(rows)
        for p in packages:
            for v in p["vulns"]:
                rows.append(finding("UNKNOWN", package=p["name"], installed=p["version"],
                                    advisory=v["id"], fixed=v["fix_versions"], status="review"))
        require(bool(run.returncode) == (len(rows) > before), "Python audit mismatch")
    run = execute("npm", "audit", "--ignore-scripts", "--package-lock-only", "--json",
                  cwd="monitoring", codes=(0, 1))
    data = json.loads(run.stdout)
    node = data["metadata"]["dependencies"]["total"]
    require(node and "error" not in data and bool(run.returncode) == bool(data["vulnerabilities"]),
            "Incomplete Node audit")
    lock = json.loads(Path("monitoring/package-lock.json").read_text())["packages"]
    for name, v in data["vulnerabilities"].items():
        for item in v["nodes"]:
            rows.append(finding(v["severity"].upper(), package=name, installed=lock[item]["version"],
                                advisory=[a["source"] if isinstance(a, dict) else a for a in v["via"]],
                                fixed=v["fixAvailable"], status="review"))
    require(all(v["nodes"] for v in data["vulnerabilities"].values()),
            "Incomplete npm findings")
    return finish("dependencies", rows, python=list(map(len, groups)), node=node,
                  tool=[output("pip-audit", "--version"), output("npm", "--version")])


def static():
    run = execute("bandit", "-r", "backend/app", "backend/migrations", "worker", "monitoring",
                  "-f", "json", codes=(0, 1))
    data = json.loads(run.stdout)
    require(not data["errors"] and data["metrics"]["_totals"]["loc"] > 0, "Incomplete Bandit run")
    rows = [finding(r["issue_severity"], rule=r["test_id"], path=r["filename"], line=r["line_number"])
            for r in data["results"]]
    require(bool(rows) == bool(run.returncode), "Bandit mismatch")
    return finish("static", rows, tool=output("bandit", "--version").splitlines()[0])


def candidates():
    paths = output("git", "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return [Path(p) for p in paths.split("\0") if p and Path(p).exists()]


def secrets():
    require(output("git", "rev-parse", "--is-shallow-repository") == "false", "Full history required")
    commits = int(output("git", "rev-list", "--all", "--count"))
    paths = candidates()
    require(paths and (commits or not os.getenv("GITHUB_ACTIONS")), "Empty scan scope")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "tree"
        for path in paths:
            require(not path.is_symlink() and path.is_file(), "Unsupported scan input")
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
        scans = [("dir", str(root))]
        if commits:
            scans.append(("git", ".", "--log-opts=--all"))
        for args in scans:
            report = Path(tmp) / (args[0] + ".json")
            run = execute("gitleaks", *args, "--redact=100", "--no-banner", "--exit-code", "10",
                          "--ignore-gitleaks-allow", "--report-format", "json", "--report-path",
                          str(report), codes=(0, 10))
            hits = json.loads(report.read_text())
            require(isinstance(hits, list) and bool(hits) == bool(run.returncode), "Secret scan mismatch")
            for hit in hits:
                rows.append(finding("SECRET", scope=args[0], rule=hit["RuleID"],
                                    path=hit["File"].removeprefix(str(root) + "/")))
    return finish("secrets", rows, commits=commits, files=len(paths), tool=output("gitleaks", "version"))


def repository():
    for path in candidates():
        require(path.name == ".env.example" or not re.search(
            r"(^\.env($|\.)|\.(pem|key|p12|dump|pgdump|backup|sql.gz)$)", path.name),
            "Sensitive file in candidate tree")
        if path.suffix == ".py":
            ast.parse(path.read_text())
    for line in Path(".env.example").read_text().splitlines():
        key, _, value = line.partition("=")
        require(not key.endswith(("SECRET", "PASSWORD", "TOKEN", "KEY")) or not value,
                "Example must contain blank secrets")
    execute("actionlint", ".github/workflows/devsecops.yml")
    image = re.search(r"image: (prom/prometheus:\S+)", Path("compose.yaml").read_text())[1]
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy("monitoring/alerts.yml", tmp)
        shutil.copy("security/ci/alerts-test.yml", tmp)
        for op, file in [("check", "alerts.yml"), ("test", "alerts-test.yml")]:
            if shutil.which("promtool"):
                execute("promtool", op, "rules", file, cwd=tmp)
            else:
                execute("docker", "run", "--rm", "--network", "none", "-u", str(os.getuid()),
                        "-v", tmp + ":/rules:ro", "-w", "/rules", "--entrypoint", "/bin/promtool",
                        image, op, "rules", file)
    save("repository", dict(summary="PASS Python, environment, workflow and alert rules",
                            tool=output("actionlint", "-version").splitlines()[0], prometheus=image))
    return 0


def regression():
    counts = {}
    for suite in ("security/phase9", "security/ci"):
        run = execute(sys.executable, "-m", "unittest", "discover", "-s", suite)
        count = re.search(r"Ran ([1-9]\d*) tests?", run.stderr)
        require(count and run.stderr.strip().endswith("OK"), "Incomplete unit tests")
        counts[suite] = int(count[1])
    require(not sys.flags.optimize, "Assertions required")
    run = execute("sh", "scripts/test.sh")
    count = re.search(r"=+ ([1-9]\d*) passed in ", run.stdout + run.stderr)
    require(count, "Expected pytest passes without skips")
    counts["pytest"] = int(count[1])
    for script, marker in [("integration", "PASS distributed checks"),
                           ("edge-check", "PASS sanitized logs")]:
        print("Running", script, flush=True)
        run = execute(sys.executable, "-u", "scripts/" + script + ".py", codes=(0, 1))
        if run.returncode:
            # Report only line numbers from the test, never exception text or command arguments.
            locations = re.findall(r'/' + re.escape(script) + r'\.py", line (\d+)', run.stderr)
            kinds = re.findall(r"^(?:[\w.]+\.)?([A-Za-z]+Error|[A-Za-z]+Exception)[:$]", run.stderr, re.M)
            raise RuntimeError(f"{script} failed at test lines {locations}, types {kinds}")
        require(marker in run.stdout, script + " incomplete")
        counts[script] = "passed"
    save("regression", dict(summary=f"PASS {counts}, 0 failed, 0 skipped"))
    return 0


def gate(outcomes):
    allowed = eligible(outcomes)
    save("gate", dict(summary="ELIGIBLE" if allowed else "BLOCK", outcomes=outcomes))
    return int(not allowed)


CHECKS = {
    "repository": repository,
    "secrets": secrets,
    "dependencies": dependencies,
    "static": static,
    "regression": regression,
    "build": build,
    "containers": containers,
}


def check(name):
    try:
        if name == "gate":
            return gate({k: v["result"] for k, v in json.loads(os.environ["NEEDS"]).items()})
        return CHECKS[name]()
    except Exception as exc:
        message = str(exc) if type(exc) is RuntimeError else type(exc).__name__
        print(name, "ERROR", message, flush=True)
        save(name, dict(summary="ERROR " + message))
        return 2


if __name__ == "__main__":
    os.umask(0o077)
    name = sys.argv[1] if len(sys.argv) == 2 else ""
    if name == "all":
        (REPORTS / "gate.json").unlink(missing_ok=True)
        outcomes = {}
        for job in REQUIRED:
            code = check("build") if job == "containers" else 0
            outcomes[job] = "failure" if code or check(job) else "success"
        sys.exit(gate(outcomes))
    if name not in (*REQUIRED, "gate", "build"):
        sys.exit(2)
    sys.exit(check(name))
