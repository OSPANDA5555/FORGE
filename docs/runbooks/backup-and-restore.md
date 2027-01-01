# PostgreSQL backup and isolated verification

```sh
archive=$(python3 scripts/backup.py) && python3 scripts/backup.py --test-restore "$archive"
```

Run after a successful deployment with populated synthetic records. The dump uses the local container's PostgreSQL client and pg_dump -Fc. It writes a private temporary file and renames it only after successful exit. Backups use mode 0600 inside ignored backups/. Both archives and incomplete files can contain sensitive password hashes. Protect them and never attach them to evidence.

Restore accepts only a trusted local archive. It generates a new random restore_ database name using template0 on the same server, executes pg_restore --single-transaction --exit-on-error and checks that users, accounts, jobs, ledger and outbox exist and are populated. It verifies nonnegative balances and reservations, held amounts against active jobs, and balance and reservation totals against ledger deltas. The finally block drops only the scratch database created by the check. There is no option to target the active database.

This logical snapshot does not include cluster roles, role passwords, host settings, Redis contents or changes committed after the dump. The scratch test shares the original cluster and existing role definitions. It does not establish off-host disaster recovery. For a real restoration, isolate writers and workers, provision matching roles and versions, restore separately, validate invariants, reconcile outstanding work and obtain operator approval before any cutover. Preserve the original database until review is complete. Maintain independent encrypted backups before handling valuable data.
