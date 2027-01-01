"""Freeze Phase 2 invariants and grants independently of later ORM changes."""
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute("""
    CREATE TABLE users (
        id uuid PRIMARY KEY,
        email text UNIQUE NOT NULL CHECK (email = lower(email)),
        password_hash text NOT NULL,
        role text NOT NULL DEFAULT 'user' CHECK (role IN ('user','admin')),
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE accounts (
        user_id uuid PRIMARY KEY REFERENCES users(id),
        balance integer NOT NULL CHECK (balance >= 0),
        reserved integer NOT NULL CHECK (reserved BETWEEN 0 AND balance),
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE jobs (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES accounts(user_id),
        request_key text NOT NULL CHECK (length(request_key) BETWEEN 1 AND 128),
        prompt text NOT NULL CHECK (length(prompt) BETWEEN 1 AND 2000),
        status text NOT NULL CHECK (status IN
            ('PENDING','QUEUED','PROCESSING','SUCCEEDED','FAILED','CANCELLED')),
        cost integer NOT NULL CHECK (cost = 10),
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (user_id, request_key),
        UNIQUE (user_id, id)
    );
    CREATE INDEX job_history ON jobs(user_id, created_at DESC, id DESC);
    CREATE INDEX job_age ON jobs(status, updated_at);
    CREATE TABLE ledger (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES accounts(user_id),
        job_id uuid,
        kind text NOT NULL,
        balance_delta integer NOT NULL,
        reserved_delta integer NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now(),
        FOREIGN KEY (user_id,job_id) REFERENCES jobs(user_id,id),
        UNIQUE (job_id,kind),
        CHECK (
          (job_id IS NULL AND kind='INITIAL' AND balance_delta=100 AND reserved_delta=0)
          OR (job_id IS NOT NULL AND (
            (kind='RESERVE' AND balance_delta=0 AND reserved_delta=10)
            OR (kind='SETTLE' AND balance_delta=-10 AND reserved_delta=-10)
            OR (kind='RELEASE' AND balance_delta=0 AND reserved_delta=-10)
          ))
        )
    );
    CREATE UNIQUE INDEX one_initial ON ledger(user_id) WHERE kind='INITIAL';
    CREATE UNIQUE INDEX one_outcome ON ledger(job_id) WHERE kind IN ('SETTLE','RELEASE');
    CREATE INDEX credit_history ON ledger(user_id, created_at DESC, id DESC);

    GRANT SELECT (id,email,role,created_at), INSERT (id,email,password_hash) ON users TO forge_app;
    GRANT SELECT, INSERT ON accounts, jobs, ledger TO forge_app;
    GRANT UPDATE (balance,reserved) ON accounts TO forge_app;
    GRANT UPDATE (status,updated_at) ON jobs TO forge_app;

    CREATE FUNCTION public.login_record(address text)
    RETURNS TABLE (id uuid, password_hash text)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog
    AS $$ SELECT u.id,u.password_hash FROM public.users u WHERE u.email=address $$;
    REVOKE ALL ON FUNCTION public.login_record(text) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION public.login_record(text) TO forge_app;
    """)
    for table in ("users", "accounts", "jobs", "ledger"):
        column = "id" if table == "users" else "user_id"
        condition = f"{column} = nullif(current_setting('forge.owner', true), '')::uuid"
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY own ON {table} TO forge_app "
                   f"USING ({condition}) WITH CHECK ({condition})")


def downgrade():
    op.execute("DROP FUNCTION public.login_record(text)")
    op.execute("DROP TABLE ledger, jobs, accounts, users")
