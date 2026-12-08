"""Changes of schema: finding out whether one is due, copying the database
first, and applying them."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection

from nagiflow.store.database import create_database_engine


def alembic_config(connection: Connection | None = None) -> Config:
    config = Config()
    config.set_main_option("script_location", "nagiflow.store:migrations")
    config.attributes["connection"] = connection
    return config


def newest_revision() -> str | None:
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def revision_of(connection: Connection) -> str | None:
    return MigrationContext.configure(connection).get_current_revision()


def back_up(database: Path, folder: Path, revision: str | None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    target = folder / f"nagiflow-{revision or 'empty'}-{stamp}.db"
    with (
        closing(sqlite3.connect(database)) as source,
        closing(sqlite3.connect(target)) as copy,
    ):
        source.backup(copy)
    return target


def migrate(database: Path, backups: Path) -> Path | None:
    """Brings the database to the newest revision. Returns the copy made
    before, when a database was there and a migration was due."""
    existed = database.exists()
    # A migration rebuilds a table by copying it, which a foreign key that is
    # checked would refuse, so this connection does not check them.
    engine = create_database_engine(database, foreign_keys=False, pooled=False)
    try:
        with engine.connect() as connection:
            revision = revision_of(connection)
            connection.rollback()
            if revision == newest_revision():
                return None
            copy = back_up(database, backups, revision) if existed else None
            command.upgrade(alembic_config(connection), "head")
            connection.commit()
            return copy
    finally:
        engine.dispose()
