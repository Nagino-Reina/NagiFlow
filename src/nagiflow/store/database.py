"""The database: its connections, its sessions and the lock of the one
writer."""

import threading
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

DATABASE_FILE = "nagiflow.db"

# Together the number of worker threads the server runs at most, so that a
# request never waits for a connection while a thread is free.
POOL_SIZE = 10
MAX_OVERFLOW = 30


def create_database_engine(
    path: Path, *, foreign_keys: bool = True, pooled: bool = True
) -> Engine:
    url = URL.create("sqlite", database=str(path))
    connect_args = {"autocommit": False}
    if pooled:
        engine = create_engine(
            url,
            connect_args=connect_args,
            pool_size=POOL_SIZE,
            max_overflow=MAX_OVERFLOW,
        )
    else:
        engine = create_engine(url, connect_args=connect_args, poolclass=NullPool)

    @event.listens_for(engine, "connect")
    def set_pragmas(dbapi_connection: Any, connection_record: Any) -> None:
        # Neither statement takes effect inside a transaction, and the driver
        # opens one before every statement unless it commits by itself.
        dbapi_connection.autocommit = True
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute(f"PRAGMA foreign_keys={'ON' if foreign_keys else 'OFF'}")
        cursor.close()
        dbapi_connection.autocommit = False

    return engine


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.engine = create_database_engine(path)
        self.write_lock = threading.Lock()
        self._new_session = sessionmaker(self.engine)

    def session(self) -> Session:
        return self._new_session()

    def close(self) -> None:
        self.engine.dispose()
