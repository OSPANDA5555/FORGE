-- Disposable fixtures only. No authorization inference from privileged DML.
DO $$
DECLARE j jobs%ROWTYPE; another uuid;
BEGIN
  IF current_database()<>'forge_test' THEN RAISE EXCEPTION 'test only'; END IF;
  SELECT * INTO STRICT j FROM jobs WHERE status='SUCCEEDED' LIMIT 1;
  SELECT user_id INTO STRICT another FROM accounts WHERE user_id<>j.user_id LIMIT 1;
  BEGIN
    UPDATE accounts SET balance=-1 WHERE user_id=j.user_id;
    RAISE EXCEPTION 'negative balance accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  BEGIN
    UPDATE accounts SET reserved=-1 WHERE user_id=j.user_id;
    RAISE EXCEPTION 'negative reservation accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  BEGIN
    UPDATE accounts SET reserved=balance+1 WHERE user_id=j.user_id;
    RAISE EXCEPTION 'overspend accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  BEGIN
    UPDATE jobs SET status='INVALID' WHERE id=j.id;
    RAISE EXCEPTION 'invalid state accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  BEGIN
    INSERT INTO jobs(id,user_id,request_key,prompt,status,cost)
      VALUES(gen_random_uuid(),j.user_id,j.request_key,'synthetic','PENDING',10);
    RAISE EXCEPTION 'duplicate key accepted';
  EXCEPTION WHEN unique_violation THEN NULL; END;
  BEGIN
    UPDATE ledger SET user_id=another WHERE job_id=j.id;
    RAISE EXCEPTION 'foreign ledger link accepted';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  BEGIN
    INSERT INTO ledger(id,user_id,job_id,kind,balance_delta,reserved_delta)
      VALUES(gen_random_uuid(),j.user_id,j.id,'RELEASE',0,-10);
    RAISE EXCEPTION 'second outcome accepted';
  EXCEPTION WHEN unique_violation THEN NULL; END;
END $$;
