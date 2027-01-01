"""Local rollback material. Never archive Compose environment values or data volumes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from common import run
from smoke import check

# Migration runs only on forward deployments. The dispatcher uses the worker image.
RUNTIME = ("app", "worker", "proxy", "exporter", "journey")
MOUNTS = {
    "prometheus": {"prometheus.yml": "/etc/prometheus/prometheus.yml",
                   "alerts.yml": "/etc/prometheus/alerts.yml"},
    "alertmanager": {"alertmanager.yml": "/etc/alertmanager/alertmanager.yml"},
    "grafana": {"provisioning": "/etc/grafana/provisioning", "dashboards": "/etc/forge"},
}


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def topology():
    files = os.environ.get("COMPOSE_FILE", "compose.yaml").split(os.pathsep)
    if "COMPOSE_FILE" not in os.environ:
        files.extend(str(p) for p in Path(".").glob("compose.override.y*ml"))
    return [(str(p), checksum(Path(p))) for p in files]


def contents(root):
    result = {}
    for path in sorted(root.rglob("*")):
        check(not path.is_symlink(), "Unexpected symlink in monitoring snapshot")
        if path.is_file():
            result[str(path.relative_to(root))] = checksum(path)
    return result


def runtime_refs(cfg):
    return {s: cfg["services"][s]["image"] for s in RUNTIME}


def require_images(refs, expected, archive=None):
    missing = False
    for service, ref in refs.items():
        actual = run("docker", "image", "ls", "--no-trunc", "--format", "{{.ID}}", ref)
        check(not actual or actual == expected[service], "Changed runtime tag for " + service)
        missing |= not actual
    if missing:
        check(archive is not None, "Runtime images missing before capture")
        run("docker", "image", "load", "--input", str(archive))
        print("Restored missing runtime tags from verified local archive")
    for service, ref in refs.items():
        actual = run("docker", "image", "inspect", "-f", "{{.Id}}", ref)
        check(actual == expected[service], "Runtime image mismatch for " + service)


def capture(directory, target, cfg, manifest, source):
    parent = directory / "rollback"
    parent.mkdir(mode=0o700, exist_ok=True)
    dest = parent / target
    if dest.exists():
        validate(directory, target, cfg, manifest)
        return
    refs = runtime_refs(cfg)
    require_images(refs, manifest["images"])
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp)
        root = stage / "monitoring"
        root.mkdir()
        for mounts in MOUNTS.values():
            for name in mounts:
                src = source / "monitoring" / name
                check(not src.is_symlink(), "Unexpected monitoring symlink")
                if src.is_dir():
                    contents(src)
                    shutil.copytree(src, root / name)
                else:
                    shutil.copy2(src, root / name)
        archive = stage / "runtime.tar"
        run("docker", "image", "save", "--output", str(archive), *refs.values())
        metadata = {"release": target, "compose": manifest["compose"],
                    "topology": topology(), "files": contents(root),
                    "archive": checksum(archive), "refs": refs}
        (stage / "metadata.json").write_text(json.dumps(metadata, indent=2))
        stage.rename(dest)
    print("Captured five runtime images and monitoring files", target)


def validate(directory, target, cfg, manifest):
    folder = directory / "rollback" / target
    metadata = json.loads((folder / "metadata.json").read_text())
    check(metadata["release"] == target and metadata["compose"] == manifest["compose"],
          "Rollback snapshot belongs to a different release")
    check(metadata["topology"] == [list(item) for item in topology()],
          "Compose topology changed. Review manually.")
    check(metadata["refs"] == runtime_refs(cfg), "Runtime image references changed")
    root = folder / "monitoring"
    check(contents(root) == metadata["files"], "Monitoring snapshot changed")
    archive = folder / "runtime.tar"
    check(checksum(archive) == metadata["archive"], "Runtime archive changed")
    require_images(metadata["refs"], manifest["images"], archive)
    return root


def overlay(root):
    services = {}
    for service, mounts in MOUNTS.items():
        volumes = [{"type": "bind", "source": str((root / src).resolve()),
                    "target": target, "read_only": True} for src, target in mounts.items()]
        services[service] = {"volumes": volumes}
    path = root.parent / "mounts.json"
    path.write_text(json.dumps({"services": services}, indent=2))
    files = [name for name, _ in topology()]
    os.environ["COMPOSE_FILE"] = os.pathsep.join(files + [str(path.resolve())])
