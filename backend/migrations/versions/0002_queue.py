"""Durable publication and fenced processing. Only the owner can access raw state."""
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""
    ALTER TABLE jobs
      ADD COLUMN request_id uuid NOT NULL DEFAULT gen_random_uuid(),
      ADD COLUMN attempt_count int NOT NULL DEFAULT 0 CHECK (attempt_count BETWEEN 0 AND 3),
      ADD COLUMN started_at timestamptz,
      ADD COLUMN completed_at timestamptz,
      ADD COLUMN result_ref text,
      ADD COLUMN failure text,
      ADD COLUMN lease_id uuid,
      ADD COLUMN lease_until timestamptz;
    CREATE INDEX job_leases ON jobs(lease_until) WHERE status='PROCESSING';
    CREATE TABLE outbox (
      job_id uuid PRIMARY KEY REFERENCES jobs(id),
      status text NOT NULL DEFAULT 'READY' CHECK(status IN ('READY','SENDING','PUBLISHED')),
      attempts int NOT NULL DEFAULT 0 CHECK(attempts>=0),
      created_at timestamptz NOT NULL DEFAULT now(),
      due timestamptz NOT NULL DEFAULT now(),
      claim uuid,
      published_at timestamptz,
      last_error text,
      CHECK ((status='SENDING') = (claim IS NOT NULL))
    );
    CREATE INDEX dispatch_due ON outbox(due) WHERE status <> 'PUBLISHED';
    ALTER TABLE outbox ENABLE ROW LEVEL SECURITY;
    GRANT INSERT(job_id) ON outbox TO forge_app;
    CREATE POLICY enqueue ON outbox FOR INSERT TO forge_app WITH CHECK
      (EXISTS (SELECT FROM jobs j WHERE j.id=job_id AND j.status='PENDING'));
    INSERT INTO outbox(job_id) SELECT id FROM jobs WHERE status IN ('PENDING','QUEUED');
    UPDATE jobs SET lease_until=now() WHERE status='PROCESSING';

    CREATE FUNCTION take_event() RETURNS TABLE(job uuid, correlation uuid, ticket uuid, attempt int)
    LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
      WITH candidate AS (
        SELECT o.job_id, j.request_id FROM outbox o JOIN jobs j ON j.id=o.job_id
        WHERE o.status <> 'PUBLISHED' AND o.due<=now() AND j.status IN ('PENDING','QUEUED')
        ORDER BY o.due LIMIT 1 FOR UPDATE OF o SKIP LOCKED
      )
      UPDATE outbox o SET status='SENDING', claim=gen_random_uuid(),
        attempts=attempts+1, due=now()+interval '30 seconds'
      FROM candidate c WHERE o.job_id=c.job_id
      RETURNING o.job_id,c.request_id,o.claim,o.attempts
    $$;

    CREATE FUNCTION published(jid uuid, ticket uuid, delay float8) RETURNS boolean
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
    BEGIN
      PERFORM FROM jobs WHERE id=jid FOR UPDATE;
      IF delay IS NULL THEN
        UPDATE outbox SET status='PUBLISHED',published_at=now(),claim=NULL,last_error=NULL
          WHERE job_id=jid AND claim=ticket;
        IF NOT FOUND THEN RETURN false; END IF;
        UPDATE jobs SET status='QUEUED',updated_at=now() WHERE id=jid AND status='PENDING';
      ELSE
        UPDATE outbox SET status='READY',claim=NULL,last_error='Broker unavailable',
          due=now()+make_interval(secs=>least(60,greatest(1,delay)))
          WHERE job_id=jid AND claim=ticket;
        IF NOT FOUND THEN RETURN false; END IF;
      END IF;
      RETURN true;
    END $$;

    CREATE FUNCTION start_attempt(jid uuid) RETURNS TABLE(correlation uuid, token uuid, attempt int)
    LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
      UPDATE jobs j SET status='PROCESSING', attempt_count=attempt_count+1,
          lease_id=gen_random_uuid(),lease_until=clock_timestamp()+interval '130 seconds',
          started_at=coalesce(started_at,now()),updated_at=now()
      WHERE j.id=jid AND j.status IN ('QUEUED','PENDING') AND attempt_count<3
        AND EXISTS(SELECT FROM outbox WHERE job_id=jid AND status IN ('SENDING','PUBLISHED'))
      RETURNING request_id,lease_id,attempt_count
    $$;
    """)
    op.execute(SETTLE)
    op.execute(RECOVERY)
    for role, names in ROUTINES.items():
        for signature in names:
            op.execute(f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC")
            op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO {role}")


ROUTINES = {
    "forge_dispatch": ["take_event()", "published(uuid,uuid,float8)"],
    "forge_worker": ["start_attempt(uuid)", "finish_attempt(uuid,uuid,text,float8)",
                     "recovery_candidates()", "recover_job(uuid)"],
}

# The private routine is shared by worker completion and recovery of expired leases.
SETTLE = """
CREATE FUNCTION close_attempt(jid uuid, token uuid, outcome text, delay float8, recovery boolean)
RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE j jobs%ROWTYPE;
BEGIN
  PERFORM FROM accounts WHERE user_id=(SELECT user_id FROM jobs WHERE id=jid) FOR UPDATE;
  SELECT * INTO j FROM jobs WHERE id=jid FOR UPDATE;
  IF NOT FOUND OR j.status <> 'PROCESSING' THEN RETURN 'STALE'; END IF;
  IF recovery THEN
    IF j.lease_until IS NULL OR j.lease_until>clock_timestamp() THEN RETURN 'STALE'; END IF;
  ELSIF token IS NULL OR j.lease_id IS DISTINCT FROM token OR
        j.lease_until IS NULL OR j.lease_until<=clock_timestamp() THEN
    RETURN 'STALE';
  END IF;
  IF outcome='RETRY' AND j.attempt_count<3 THEN
    UPDATE jobs SET status='PENDING',lease_id=NULL,lease_until=NULL,updated_at=now() WHERE id=jid;
    INSERT INTO outbox(job_id,due) VALUES(jid,now()+make_interval(secs=>least(60,greatest(1,delay))))
    ON CONFLICT(job_id) DO UPDATE SET status='READY',claim=NULL,due=excluded.due,published_at=NULL;
    RETURN 'RETRY';
  END IF;
  IF outcome IS NULL OR outcome NOT IN ('SUCCESS','PERMANENT','RETRY') THEN RETURN 'STALE'; END IF;
  UPDATE accounts SET reserved=reserved-j.cost,
    balance=balance-CASE WHEN outcome='SUCCESS' THEN j.cost ELSE 0 END WHERE user_id=j.user_id;
  INSERT INTO ledger(id,user_id,job_id,kind,balance_delta,reserved_delta)
    VALUES(gen_random_uuid(),j.user_id,jid,
      CASE WHEN outcome='SUCCESS' THEN 'SETTLE' ELSE 'RELEASE' END,
      CASE WHEN outcome='SUCCESS' THEN -j.cost ELSE 0 END,-j.cost);
  UPDATE jobs SET status=CASE WHEN outcome='SUCCESS' THEN 'SUCCEEDED' ELSE 'FAILED' END,
    result_ref=CASE WHEN outcome='SUCCESS' THEN 'mock://forge/' || jid::text END,
    failure=CASE outcome WHEN 'PERMANENT' THEN 'Simulation failed'
                         WHEN 'RETRY' THEN 'Simulation retry limit reached' END,
    completed_at=now(),updated_at=now(),lease_until=NULL,lease_id=NULL WHERE id=jid;
  RETURN CASE WHEN outcome='SUCCESS' THEN 'SUCCEEDED' ELSE 'FAILED' END;
END $$;
REVOKE ALL ON FUNCTION close_attempt(uuid,uuid,text,float8,boolean) FROM PUBLIC;
CREATE FUNCTION finish_attempt(jid uuid, token uuid, outcome text, delay float8)
RETURNS text LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
  SELECT close_attempt(jid,token,outcome,delay,false)
$$;
"""

RECOVERY = """
CREATE FUNCTION recovery_candidates() RETURNS TABLE(job uuid, correlation uuid, reason text, attempt int)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
  SELECT j.id,j.request_id,
    CASE WHEN j.status='PROCESSING' THEN
      CASE WHEN j.attempt_count>=3 THEN 'EXHAUSTED' ELSE 'EXPIRED' END
    WHEN j.status IN ('PENDING','QUEUED') THEN
      CASE WHEN o.status<>'PUBLISHED' THEN 'UNPUBLISHED' ELSE j.status END
    ELSE 'REVIEW_LEDGER' END,j.attempt_count
  FROM jobs j LEFT JOIN outbox o ON o.job_id=j.id
  WHERE (j.status='PROCESSING' AND j.lease_until<=now())
     OR (j.status IN ('PENDING','QUEUED') AND j.updated_at<now()-interval '180 seconds'
         AND (o.job_id IS NULL OR (o.status='PUBLISHED' AND o.published_at<now()-interval '180 seconds')
            OR (o.status<>'PUBLISHED' AND o.due<=now())))
     OR (j.status IN ('SUCCEEDED','FAILED','CANCELLED') AND
         (SELECT coalesce(sum(reserved_delta),0) FROM ledger WHERE job_id=j.id)<>0)
$$;
CREATE FUNCTION recover_job(jid uuid) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE j jobs%ROWTYPE;
BEGIN
  IF EXISTS(SELECT FROM jobs WHERE id=jid AND status='PROCESSING') THEN
    RETURN close_attempt(jid,NULL,'RETRY',1,true);
  END IF;
  SELECT * INTO j FROM jobs WHERE id=jid FOR UPDATE;
  IF NOT FOUND OR j.status NOT IN ('PENDING','QUEUED') OR j.updated_at>=now()-interval '180 seconds'
    THEN RETURN 'STALE'; END IF;
  INSERT INTO outbox(job_id) VALUES(jid) ON CONFLICT(job_id) DO UPDATE
    SET status='READY',claim=NULL,due=now(),published_at=NULL
    WHERE (outbox.status='PUBLISHED' AND outbox.published_at<now()-interval '180 seconds')
       OR (outbox.status='SENDING' AND outbox.due<=now());
  IF NOT FOUND THEN RETURN 'AWAITING_DISPATCH'; END IF;
  UPDATE jobs SET status='PENDING',updated_at=now() WHERE id=jid;
  RETURN 'REQUEUED';
END $$;
"""


def downgrade():
    for signatures in ROUTINES.values():
        for signature in reversed(signatures):
            op.execute(f"DROP FUNCTION {signature}")
    op.execute("DROP FUNCTION close_attempt(uuid,uuid,text,float8,boolean)")
    op.execute("DROP TABLE outbox")
    op.execute("""
    ALTER TABLE jobs DROP COLUMN request_id, DROP COLUMN attempt_count, DROP COLUMN started_at,
      DROP COLUMN completed_at, DROP COLUMN result_ref, DROP COLUMN failure,
      DROP COLUMN lease_id, DROP COLUMN lease_until
    """)
