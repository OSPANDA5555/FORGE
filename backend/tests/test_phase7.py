"""Direct checks through the real service logins on a disposable PostgreSQL cluster."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from backend.app.credits import CreditConflict
from backend.app.db import database_url, transaction
from backend.tests.test_phase2 import anyio_backend, client, isolated, owner, pair, snapshot, submit
from worker.runtime import engine, query


@pytest.mark.anyio
async def test_two_way_ownership(pair):
    (a, _), (b, _) = pair
    jobs = {a: submit(a), b: submit(b)}
    for actor, other in [(a, b), (b, a)]:
        with transaction(actor) as db:
            for table, column, count in [("users", "id", 1), ("accounts", "user_id", 1),
                                         ("jobs", "user_id", 1), ("ledger", "user_id", 2)]:
                assert db.scalars(text(f"select {column} from {table}")).all() == [actor] * count
            assert db.scalar(text("select id from jobs")) == jobs[actor].id
        for sql in ["insert into users(id,email,password_hash) values(:other,'test@example.com','dummy')",
                    "update accounts set balance=1 where user_id=:other",
                    "update jobs set cost=1 where user_id=:other"]:
            with pytest.raises(ProgrammingError) as denied, transaction(actor) as db:
                db.execute(text(sql), dict(other=other))
            assert denied.value.orig.sqlstate == "42501"
            if sql.startswith("insert"):
                assert "row-level security" in str(denied.value.orig)
        assert snapshot(other) == (100, 10, 90, 2)
    print("A and B each saw 1 profile, 1 account, 1 job, 2 ledger rows. Foreign rows 0 both ways.")
    print("Foreign profile INSERT rejected by WITH CHECK. Account/job UPDATE denied by grants. SQLSTATE 42501.")


@pytest.mark.anyio
async def test_pool_reuse(pair):
    pool = create_engine(database_url(), pool_size=1, max_overflow=0, hide_parameters=True)
    pids = set()
    try:
        for (actor, _), rollback in zip(pair, [False, True]):
            with pool.begin() as conn:
                pids.add(conn.scalar(text("select pg_backend_pid()")))
                conn.execute(text("select set_config('forge.owner',:id,true)"), dict(id=str(actor)))
                assert conn.scalar(text("select user_id from accounts")) == actor
                if rollback:
                    conn.rollback()
            for value in [None, "invalid"]:
                with pytest.raises(ProgrammingError) as denied, pool.begin() as conn:
                    pids.add(conn.scalar(text("select pg_backend_pid()")))
                    if value:
                        conn.execute(text("select set_config('forge.owner',:id,true)"), dict(id=value))
                    assert conn.scalar(text("select app_owner()")) is None
                    for table in ("users", "jobs", "accounts", "ledger"):
                        assert conn.scalar(text(f"select count(*) from {table}")) == 0
                    conn.execute(text("select reserve_job('missing','Synthetic',gen_random_uuid())"))
                assert denied.value.orig.sqlstate == "42501"
        assert len(pids) == 1
        print("One physical backend PID", pids.pop(), "across 6 checkouts. A commit, B rollback.")
        print("Missing and malformed context after each return: 0 rows in four tables, reserve denied 42501.")
    finally:
        pool.dispose()


@pytest.mark.parametrize("role", ["app", "worker", "dispatch", "monitor"])
def test_service_boundaries(role):
    with engine(role).begin() as db:
        row = db.execute(text("""
            select current_user, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication,
              has_schema_privilege('public','create'), has_database_privilege(current_database(),'temp'),
              exists(select from pg_auth_members where member=r.oid),
              exists(select from pg_tables where schemaname='public' and tableowner=current_user)
            from pg_roles r where rolname=current_user
        """)).one()
        assert row[0] == 'forge_' + role and not any(row[1:])
    forbidden = ["create table public.denied(i int)", "select password_hash from users",
                 "update users set password_hash='dummy'", "update accounts set balance=110",
                 "delete from ledger", "update ledger set kind='RELEASE'",
                 "insert into ledger(kind) values('INITIAL')", "select lease_id from jobs",
                 "select * from outbox", "select * from recovery_activity",
                 "select close_attempt(null,null,'SUCCESS',1,false)"]
    if role != "app":
        forbidden += ["select email from users", "select prompt from jobs", "select * from ledger",
                      "select * from login_record('dummy@example.com')",
                      "select reserve_job('test','Synthetic',gen_random_uuid())"]
    if role != "worker":
        forbidden += ["select cancel_waiting(null)", "select * from start_attempt(null)",
                      "select recover_job(null)"]
    if role != "dispatch":
        forbidden.append("select * from take_event()")
    if role != "monitor":
        forbidden.append("select operational_snapshot()")
    else:
        assert "jobs_pending" in query(role, "select operational_snapshot()")[0][0]
    for statement in forbidden:
        with pytest.raises(ProgrammingError) as denied, engine(role).begin() as db:
            db.execute(text(statement))
        assert denied.value.orig.sqlstate == "42501", statement
    print(row[0], "no privileged flags, memberships, table ownership or schema CREATE.",
          len(forbidden), "prohibited operations denied 42501.")


def test_last_ten_credits(owner):
    for i in range(9):
        submit(owner, str(i))
    gate = Barrier(2, timeout=10)

    def attempt(key):
        gate.wait()
        try:
            submit(owner, key)
            return True
        except CreditConflict as exc:
            assert "Insufficient" in str(exc)
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(attempt, ["left", "right"])) == 1
    assert snapshot(owner) == (100, 100, 0, 11)
    print("Final 10 available, 2 contenders, 1 commit, 1 rejection, 0 available. Ledger agrees.")
