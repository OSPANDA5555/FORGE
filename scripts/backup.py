"""Create local custom archives or restore into a newly allocated scratch DB."""
import argparse
import os
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from common import dbname, dc, sql
from smoke import check

PREFIX = ["docker", "compose", "exec", "-T", "db"]


def dump():
    database = dbname()
    folder = Path("backups")
    folder.mkdir(exist_ok=True, mode=0o700)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"{database}-{stamp}.dump"
    temp = path.with_suffix(".partial")
    with temp.open("xb") as output:
        subprocess.run(PREFIX + ["pg_dump", "-U", "postgres", "-Fc", "-d", database],
                       stdout=output, check=True)
    temp.replace(path)
    print(path)


def restore(path):
    check(path.is_file() and path.suffix == ".dump", "Select a trusted local .dump archive")
    target = "restore_" + secrets.token_hex(10)
    check(target != dbname(), "Cannot restore into the active database")
    dc("exec", "-T", "db", "createdb", "-U", "postgres", "-T", "template0", target)
    try:
        print("Isolated scratch database", target)
        with path.open("rb") as archive:
            subprocess.run(PREFIX + ["pg_restore", "--exit-on-error", "--single-transaction",
                                     "-U", "postgres", "-d", target], stdin=archive, check=True)
        for table in ("users", "accounts", "jobs", "ledger", "outbox"):
            count = int(sql("SELECT count(*) FROM " + table, target))
            print(table, count)
            check(count > 0, "Expected a populated synthetic snapshot")
        issues = sql("""
            WITH totals AS (
              SELECT user_id,sum(balance_delta) AS balance,sum(reserved_delta) AS held
              FROM ledger GROUP BY user_id
            )
            SELECT count(*) FROM users u
              LEFT JOIN accounts a ON a.user_id=u.id
              LEFT JOIN totals t ON t.user_id=u.id
            WHERE a.user_id IS NULL OR a.balance<0 OR a.reserved NOT BETWEEN 0 AND a.balance
               OR a.balance IS DISTINCT FROM t.balance OR a.reserved IS DISTINCT FROM t.held
               OR a.reserved<>(SELECT coalesce(sum(cost),0) FROM jobs j
                   WHERE j.user_id=u.id AND j.status IN ('PENDING','QUEUED','PROCESSING'))
        """, target)
        check(issues == "0", "Account or ledger mismatch")
        print("PASS restored balances, reservations and ledger totals. Violations", issues)
    finally:
        dc("exec", "-T", "db", "dropdb", "-U", "postgres", target)
        print("Removed only scratch database", target)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-restore", type=Path)
    args = parser.parse_args()
    if args.test_restore:
        restore(args.test_restore)
    else:
        dump()
