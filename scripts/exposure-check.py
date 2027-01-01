"""Check candidate files for known local credentials without printing their contents."""
import re
import subprocess
from pathlib import Path

from setup import NAMES, validate

env = dict(line.split("=", 1) for line in Path(".env").read_text().splitlines()
           if line.partition("=")[0] in NAMES)
validate(env)
values = [env[key].encode() for key in NAMES]
paths = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"])
files = [Path(name) for name in paths.decode().split("\0") if name]
pattern = re.compile(rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|eyJ[\w-]{10,}\.[\w-]+\.[\w-]+")
for path in files:
    if path.parts[0] == "backups" or path.name.endswith((".dump", ".backup", ".pgdump", ".dump.gz",
                                                        ".sql.gz", ".sql.bz2", ".sql.xz")):
        raise SystemExit("Backup in repository candidate files")
    if path.is_symlink():
        raise SystemExit("Review symbolic links separately")
    data = path.read_bytes()
    if any(secret in data for secret in values) or pattern.search(data):
        raise SystemExit("Potential credential in " + str(path))
subprocess.run(["git", "check-ignore", "-q", ".env"], check=True)
print("PASS", len(files), "candidate files. No configured secret, JWT pattern or private key header. .env ignored.")
