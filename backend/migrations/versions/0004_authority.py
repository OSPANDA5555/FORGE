"""Make registration and reservation the only API accounting paths."""
from alembic import op

revision = "0004"
down_revision = "0003"

TABLES = ("users", "accounts", "jobs", "ledger")
JOB_COLUMNS = "id,user_id,request_id,attempt_count,started_at,completed_at,result_ref,failure,request_key,prompt,status,cost,created_at,updated_at"


def policies(identity):
    for table in TABLES:
        key = "id" if table == "users" else "user_id"
        op.execute(f"ALTER POLICY own ON {table} USING ({key}={identity}) WITH CHECK ({key}={identity})")


def upgrade():
    op.execute("""
    ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
    CREATE FUNCTION app_owner() RETURNS uuid LANGUAGE sql STABLE
    SET search_path=pg_catalog,pg_temp AS $$
      SELECT CASE WHEN pg_input_is_valid(current_setting('forge.owner',true),'uuid')
        THEN current_setting('forge.owner',true)::uuid END
    $$;
    GRANT EXECUTE ON FUNCTION app_owner() TO forge_app;
    """)
    policies("public.app_owner()")
    op.execute(f"""
    REVOKE INSERT ON accounts,jobs,ledger FROM forge_app;
    REVOKE UPDATE(balance,reserved) ON accounts FROM forge_app;
    REVOKE UPDATE(status,updated_at) ON jobs FROM forge_app;
    REVOKE INSERT(job_id) ON outbox FROM forge_app;
    DROP POLICY enqueue ON outbox;
    REVOKE SELECT ON jobs FROM forge_app;
    GRANT SELECT({JOB_COLUMNS}) ON jobs TO forge_app;

    CREATE FUNCTION provision_account() RETURNS trigger LANGUAGE plpgsql
    SECURITY DEFINER SET search_path=pg_catalog,public,pg_temp AS $$
    BEGIN
      INSERT INTO accounts(user_id,balance,reserved) VALUES(NEW.id,100,0);
      INSERT INTO ledger(id,user_id,kind,balance_delta,reserved_delta)
        VALUES(gen_random_uuid(),NEW.id,'INITIAL',100,0);
      RETURN NEW;
    END $$;
    CREATE TRIGGER provision AFTER INSERT ON users
      FOR EACH ROW EXECUTE FUNCTION provision_account();
    """)
    op.execute(SUBMIT)
    op.execute(CANCEL)


SUBMIT = """
CREATE FUNCTION reserve_job(k text, scene text, correlation uuid) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public,pg_temp AS $$
DECLARE
  actor uuid := app_owner();
  existing jobs%ROWTYPE;
  jid uuid := gen_random_uuid();
  available integer;
BEGIN
  IF actor IS NULL THEN RAISE insufficient_privilege; END IF;
  IF k IS NULL OR k !~ '^[A-Za-z0-9_.-]{1,128}$' OR correlation IS NULL
     OR scene IS NULL OR length(scene)>2000 OR scene !~ '[^[:space:]]' THEN
    RAISE invalid_parameter_value;
  END IF;
  SELECT balance-reserved INTO available FROM accounts WHERE user_id=actor FOR UPDATE;
  IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
  SELECT * INTO existing FROM jobs WHERE user_id=actor AND request_key=k;
  IF FOUND THEN
    IF existing.prompt<>scene THEN RAISE SQLSTATE 'F7001'; END IF;
    RETURN existing.id;
  END IF;
  IF available<10 THEN RAISE SQLSTATE 'F7002'; END IF;
  INSERT INTO jobs(id,user_id,request_id,request_key,prompt,status,cost)
    VALUES(jid,actor,correlation,k,scene,'PENDING',10);
  UPDATE accounts SET reserved=reserved+10 WHERE user_id=actor;
  INSERT INTO ledger(id,user_id,job_id,kind,balance_delta,reserved_delta)
    VALUES(gen_random_uuid(),actor,jid,'RESERVE',0,10);
  INSERT INTO outbox(job_id) VALUES(jid);
  RETURN jid;
END $$;
GRANT EXECUTE ON FUNCTION reserve_job(text,text,uuid) TO forge_app;
"""

# Preserve internal cancellation without granting a generic status or balance setter.
CANCEL = """
CREATE FUNCTION cancel_waiting(jid uuid) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public,pg_temp AS $$
DECLARE j jobs%ROWTYPE;
BEGIN
  PERFORM FROM accounts WHERE user_id=(SELECT user_id FROM jobs WHERE id=jid) FOR UPDATE;
  SELECT * INTO j FROM jobs WHERE id=jid FOR UPDATE;
  IF NOT FOUND OR j.status NOT IN ('PENDING','QUEUED') THEN RETURN false; END IF;
  UPDATE jobs SET status='CANCELLED',updated_at=now(),completed_at=now() WHERE id=jid;
  UPDATE accounts SET reserved=reserved-j.cost WHERE user_id=j.user_id;
  INSERT INTO ledger(id,user_id,job_id,kind,balance_delta,reserved_delta)
    VALUES(gen_random_uuid(),j.user_id,jid,'RELEASE',0,-j.cost);
  DELETE FROM outbox WHERE job_id=jid;
  RETURN true;
END $$;
GRANT EXECUTE ON FUNCTION cancel_waiting(uuid) TO forge_worker;
"""


def downgrade():
    policies("nullif(current_setting('forge.owner',true),'')::uuid")
    op.execute(f"""
    DROP FUNCTION cancel_waiting(uuid),reserve_job(text,text,uuid);
    DROP TRIGGER provision ON users;
    DROP FUNCTION provision_account(),app_owner();
    REVOKE SELECT({JOB_COLUMNS}) ON jobs FROM forge_app;
    GRANT SELECT ON jobs TO forge_app;
    GRANT INSERT ON accounts,jobs,ledger TO forge_app;
    GRANT UPDATE(balance,reserved) ON accounts TO forge_app;
    GRANT UPDATE(status,updated_at) ON jobs TO forge_app;
    GRANT INSERT(job_id) ON outbox TO forge_app;
    CREATE POLICY enqueue ON outbox FOR INSERT TO forge_app WITH CHECK
      (EXISTS (SELECT FROM jobs j WHERE j.id=job_id AND j.status='PENDING'));
    ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO PUBLIC;
    """)
