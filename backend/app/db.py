"""One transaction per unit of work. Never put an identity on a pooled session."""
import os
from contextlib import contextmanager
from functools import cache
from uuid import UUID

from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import sessionmaker


def database_url(*, migration=False):
    return URL.create(
        "postgresql+psycopg",
        username="forge_owner" if migration else "forge_app",
        password=os.environ["MIGRATION_PASSWORD" if migration else "APP_PASSWORD"],
        host="db",
        database=os.getenv("FORGE_DB", "forge"),
    )


@cache
def runtime_engine():
    return create_engine(database_url(), pool_pre_ping=True, hide_parameters=True,
                           connect_args={"connect_timeout": 5})


@cache
def sessions():
    return sessionmaker(runtime_engine(), expire_on_commit=False)


@contextmanager
def transaction(owner: UUID | None = None):
    with sessions().begin() as session:
        if owner is not None:
            session.execute(text("SELECT set_config('forge.owner', :owner, true)"),
                            {"owner": str(owner)})
        yield session
