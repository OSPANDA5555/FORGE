from alembic import context
from sqlalchemy import create_engine

from backend.app.db import database_url
from backend.app.models import Base

engine = create_engine(database_url(migration=True), hide_parameters=True)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
