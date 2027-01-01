import os
import random
from functools import cache

from sqlalchemy import URL, create_engine, text

TEST = os.getenv("FORGE_MODE") == "test" and os.getenv("FORGE_DB") == "forge_test"


@cache
def engine(role):
    password = os.environ[role.upper() + "_PASSWORD"]
    url = URL.create("postgresql+psycopg", username="forge_" + role, password=password,
                     host="db", database=os.environ["FORGE_DB"])
    return create_engine(url, hide_parameters=True, pool_pre_ping=True,
                         connect_args={"connect_timeout": 4, "options": "-c statement_timeout=8000"})


def query(role, sql, **params):
    with engine(role).begin() as conn:
        return conn.execute(text(sql), params).all()


def backoff(attempt):
    return random.uniform(1, min(60, 2 ** min(6, attempt)))
