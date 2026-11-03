from alembic import context

import app.models  # noqa: F401  registers every table on Base.metadata
from app.database import Base, engine

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
