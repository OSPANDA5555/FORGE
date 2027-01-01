"""Prepare only missing credentials. Never replace a persistent volume's secrets."""
import os
import re
import secrets
from pathlib import Path

NAMES = ("LIMIT_PASSWORD", "POSTGRES_PASSWORD", "MIGRATION_PASSWORD", "APP_PASSWORD", "JWT_SECRET",
         "REDIS_PASSWORD", "WORKER_PASSWORD", "DISPATCH_PASSWORD",
         "MONITOR_PASSWORD", "OBSERVER_PASSWORD", "GF_SECURITY_ADMIN_PASSWORD", "JOURNEY_PASSWORD")


def validate(values):
    seen = set()
    for key in NAMES:
        value = values.get(key, "")
        if (not re.fullmatch("[0-9a-f]{64}", value) or len(set(value)) < 12
                or value[:32] == value[32:] or value in seen):
            raise ValueError(f"Unsafe, missing or reused {key}. Use unique random 32-byte hex values.")
        seen.add(value)


def prepare():
    path = Path(".env")
    if path.is_symlink():
        raise ValueError("Refusing a symlink for .env")
    content = path.read_text() if path.exists() else ""
    current = {}
    for line in content.splitlines():
        key, _, value = line.partition("=")
        if key.strip() in NAMES:
            if key.strip() in current:
                raise ValueError("Duplicate environment key")
            current[key.strip()] = value.strip()
    additions = {k: secrets.token_hex(32) for k in NAMES if k not in current}
    validate({**current, **additions})
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a") as file:
        os.fchmod(file.fileno(), 0o600)
        if additions and content and not content.endswith("\n"):
            file.write("\n")
        for name, value in additions.items():
            file.write(f"{name}={value}\n")


if __name__ == "__main__":
    prepare()
