"""One consistent, aggregate-only snapshot. No access to individual records."""
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""
    CREATE TABLE recovery_activity (
      singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
      calls bigint NOT NULL DEFAULT 0
    );
    INSERT INTO recovery_activity DEFAULT VALUES;
    ALTER FUNCTION recover_job(uuid) RENAME TO recover_job_impl;
    REVOKE EXECUTE ON FUNCTION recover_job_impl(uuid) FROM forge_worker;
    CREATE FUNCTION recover_job(jid uuid) RETURNS text
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
    DECLARE outcome text;
    BEGIN
      outcome := recover_job_impl(jid);
      UPDATE recovery_activity SET calls=calls+1;
      RETURN outcome;
    END $$;
    REVOKE ALL ON FUNCTION recover_job(uuid) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION recover_job(uuid) TO forge_worker;
    """)
    op.execute(SNAPSHOT)


SNAPSHOT = """
CREATE FUNCTION operational_snapshot() RETURNS jsonb
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,public AS $$
  WITH effects AS (
    SELECT job_id, bool_or(kind='RESERVE') AS held, bool_or(kind='SETTLE') AS settled,
           bool_or(kind='RELEASE') AS released, sum(reserved_delta) AS outstanding
    FROM ledger WHERE job_id IS NOT NULL GROUP BY job_id
  ), candidates AS (
    SELECT job FROM recovery_candidates()
  ), bad_accounts AS (
    SELECT u.id FROM users u LEFT JOIN accounts a ON a.user_id=u.id
    LEFT JOIN (
      SELECT user_id, sum(balance_delta) AS total, sum(reserved_delta) AS held,
             bool_or(kind='INITIAL') AS allocated FROM ledger GROUP BY user_id
    ) t ON t.user_id=u.id
    WHERE a.user_id IS NULL OR t.allocated IS NOT TRUE OR a.balance IS DISTINCT FROM t.total
      OR a.reserved IS DISTINCT FROM t.held OR a.reserved NOT BETWEEN 0 AND a.balance
  ), bad_jobs AS (
    SELECT j.id FROM jobs j LEFT JOIN effects e ON e.job_id=j.id
    WHERE e.held IS NOT TRUE OR e.settled<>(j.status='SUCCEEDED')
       OR e.released<>(j.status IN ('FAILED','CANCELLED'))
  )
  SELECT jsonb_build_object(
    'jobs_pending',count(*) FILTER (WHERE status='PENDING'),
    'jobs_queued',count(*) FILTER (WHERE status='QUEUED'),
    'jobs_processing',count(*) FILTER (WHERE status='PROCESSING'),
    'jobs_completed_total',count(*) FILTER (WHERE status='SUCCEEDED'),
    'jobs_failed_total',count(*) FILTER (WHERE status='FAILED'),
    'job_retries_total',coalesce(sum(greatest(attempt_count-1,0)),0),
    'job_duration_seconds_total',coalesce(sum(extract(epoch FROM completed_at-started_at)),0),
    'job_durations_total',count(completed_at-started_at),
    'expired_leases',count(*) FILTER (WHERE status='PROCESSING' AND lease_until<=now()),
    'outbox_pending',(SELECT count(*) FROM outbox WHERE status<>'PUBLISHED'),
    'outbox_oldest_event_age_seconds',(SELECT greatest(0,extract(epoch FROM now()-min(created_at)))
                                       FROM outbox WHERE status<>'PUBLISHED'),
    'reconciliation_candidates',(SELECT count(*) FROM candidates),
    'reconciliation_calls_total',(SELECT calls FROM recovery_activity),
    'credit_settlements_total',(SELECT count(*) FROM effects WHERE settled),
    'credit_releases_total',(SELECT count(*) FROM effects WHERE released),
    'credit_abandoned_reservations',(SELECT count(*) FROM candidates c JOIN effects e
                                      ON e.job_id=c.job WHERE outstanding>0),
    'credit_invariant_violations',(SELECT count(*) FROM bad_accounts)+(SELECT count(*) FROM bad_jobs)
  ) FROM jobs
$$;
REVOKE ALL ON FUNCTION operational_snapshot() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION operational_snapshot() TO forge_monitor;
"""


def downgrade():
    op.execute("""
    DROP FUNCTION operational_snapshot();
    DROP FUNCTION recover_job(uuid);
    ALTER FUNCTION recover_job_impl(uuid) RENAME TO recover_job;
    GRANT EXECUTE ON FUNCTION recover_job(uuid) TO forge_worker;
    DROP TABLE recovery_activity;
    """)
