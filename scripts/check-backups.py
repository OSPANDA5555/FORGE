"""Read only COPY data in trusted local archives. Print aggregate counts only."""
import re
import subprocess
from pathlib import Path


def inspect(path):
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise RuntimeError("Check archive permissions")
    subprocess.run(["git", "check-ignore", "-q", str(path)], check=True)
    with path.open("rb") as archive:
        result = subprocess.run(
            ["docker", "compose", "exec", "-T", "db", "pg_restore", "--data-only",
             "--table=users", "--table=jobs", "--file=-"],
            stdin=archive, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    counts = {"email": 0, "prompt": 0}
    unknown = {"email": 0, "prompt": 0}
    field = None
    outside_examples = 0
    for line in result.stdout.decode().splitlines():
        if line.startswith("COPY public."):
            field = "email" if line.startswith("COPY public.users ") else "prompt"
            index = line.split("(", 1)[1].split(")", 1)[0].split(", ").index(field)
        elif line == r"\.":
            field = None
        elif field:
            value = line.split("\t")[index]
            counts[field] += 1
            if field == "email":
                outside_examples += int(not value.endswith(("@example.com", "@example.org", "@example.net")))
                known = re.fullmatch(
                    r"(?:smoke-[0-9a-f]{20}|studio-[0-9a-f]{16}|forge-journey|"
                    r"(?:luna|iris|sol)-[0-9a-f]{8}|orion-[0-9a-f]{10}|p4-[0-9a-f]{12})@example\.com",
                    value)
            else:
                known = value in {"Synthetic local observability check", "Synthetic coastal sunrise",
                                  "Fictional violet cloud", "Synthetic sunset above a copper mountain range"}
            unknown[field] += int(not known)
    if not all(counts.values()):
        raise RuntimeError("Expected populated demo tables")
    print("Archive rows", counts, "outside known fixture patterns", unknown,
          "outside example domains", outside_examples)
    return sum(unknown.values())


if __name__ == "__main__":
    archives = sorted(Path("backups").glob("*.dump"))
    if not archives:
        raise SystemExit("No archives to check")
    if sum(inspect(path) for path in archives):
        raise SystemExit("Private review needed. Unknown patterns alone do not establish real data.")
    print("PASS", len(archives), "private ignored archives, known demo email and prompt patterns")
