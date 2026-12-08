"""Run by Alembic for every command; the caller supplies the connection."""

from alembic import context

from nagiflow.store import tables  # noqa: F401
from nagiflow.store.base import Base

context.configure(
    connection=context.config.attributes["connection"],
    target_metadata=Base.metadata,
    render_as_batch=True,
)
with context.begin_transaction():
    context.run_migrations()
