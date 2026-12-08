import sqlite3
import threading
from contextlib import closing
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid7

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError, OperationalError

from nagiflow.operations.work import Work
from nagiflow.store.base import Base
from nagiflow.store.database import DATABASE_FILE, create_database_engine
from nagiflow.store.migrate import migrate, newest_revision
from nagiflow.store.startup import Store, open_store, sqlite_is_supported
from nagiflow.store.tables import Action, Asset, Project, Setting


def schema(path: Path) -> dict[str, Any]:
    """Everything the database states about its tables, in a form that two
    databases can be compared by."""
    engine = create_database_engine(path, pooled=False)
    try:
        look = inspect(engine)
        found = {}
        for table in look.get_table_names():
            if table == "alembic_version":
                continue
            found[table] = {
                "columns": {
                    column["name"]: (
                        str(column["type"]),
                        column["nullable"],
                        column["default"],
                        column["primary_key"],
                    )
                    for column in look.get_columns(table)
                },
                "primary_key": look.get_pk_constraint(table),
                "foreign_keys": sorted(
                    (
                        key["name"],
                        tuple(key["constrained_columns"]),
                        key["referred_table"],
                        tuple(key["referred_columns"]),
                        key["options"].get("ondelete"),
                    )
                    for key in look.get_foreign_keys(table)
                ),
                "checks": sorted(
                    (check["name"], check["sqltext"])
                    for check in look.get_check_constraints(table)
                ),
                "unique": sorted(
                    (unique["name"], tuple(unique["column_names"]))
                    for unique in look.get_unique_constraints(table)
                ),
                "indexes": sorted(
                    (
                        index["name"],
                        tuple(index["column_names"]),
                        index["unique"],
                        str(index.get("dialect_options", {}).get("sqlite_where")),
                    )
                    for index in look.get_indexes(table)
                ),
                "options": look.get_table_options(table),
            }
        return found
    finally:
        engine.dispose()


def test_migrations_build_the_tables_the_code_declares(tmp_path: Path) -> None:
    migrated = tmp_path / "migrated.db"
    assert migrate(migrated, tmp_path / "backups") is None

    declared = tmp_path / "declared.db"
    engine = create_database_engine(declared, pooled=False)
    Base.metadata.create_all(engine)
    engine.dispose()

    built = schema(migrated)
    assert set(built) == set(Base.metadata.tables)
    assert built == schema(declared)
    # Every constraint has a name, which a later migration needs to drop it.
    # The key of `action` is the exception: SQLite takes AUTOINCREMENT only
    # in the definition of the column, where a key has no name.
    for name, table in built.items():
        assert table["primary_key"]["name"] or name == "action"
        assert all(key[0] for key in table["foreign_keys"])
        assert all(check[0] for check in table["checks"])
        assert all(unique[0] for unique in table["unique"])


def test_database_is_copied_before_a_migration_and_not_otherwise(
    tmp_path: Path,
) -> None:
    database = tmp_path / DATABASE_FILE
    backups = tmp_path / "backups"
    with closing(sqlite3.connect(database)) as earlier:
        earlier.execute("CREATE TABLE kept (word TEXT)")
        earlier.execute("INSERT INTO kept VALUES ('before')")
        earlier.commit()

    copy = migrate(database, backups)
    assert copy is not None and copy.parent == backups
    with closing(sqlite3.connect(copy)) as copied:
        assert copied.execute("SELECT word FROM kept").fetchall() == [("before",)]
        tables = copied.execute("SELECT name FROM sqlite_master").fetchall()
        assert ("project",) not in tables
    with closing(sqlite3.connect(database)) as now:
        assert now.execute("SELECT version_num FROM alembic_version").fetchall() == [
            (newest_revision(),)
        ]

    assert migrate(database, backups) is None
    assert list(backups.iterdir()) == [copy]


def test_start_on_an_empty_folder_makes_no_copy(data_folder: Path) -> None:
    store = open_store(data_folder)
    try:
        # The write-ahead log and its index come and go beside the database.
        names = {path.name for path in data_folder.iterdir()}
        assert names - {f"{DATABASE_FILE}-wal", f"{DATABASE_FILE}-shm"} == {
            "assets",
            "backups",
            DATABASE_FILE,
            "unclaimed",
            "uploads",
        }
        assert list((data_folder / "backups").iterdir()) == []
    finally:
        store.close()


@pytest.fixture
def store(data_folder: Path) -> Any:
    opened = open_store(data_folder)
    yield opened
    opened.close()


def test_connections_check_foreign_keys_and_use_the_log(store: Store) -> None:
    with store.database.engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert connection.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
        assert connection.exec_driver_sql("PRAGMA synchronous").scalar() == 2


def test_time_is_stored_in_utc_and_read_back_with_its_zone(store: Store) -> None:
    taipei = timezone(timedelta(hours=8))
    with Work(store) as work, work.change("create_project") as change:
        project = Project(
            name="A",
            kind="audiobook",
            created_at=datetime(2026, 12, 8, 20, 0, tzinfo=taipei),
        )
        change.session.add(project)
    with Work(store) as work:
        read = work.session.scalars(select(Project)).one()
        assert read.created_at == datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
        assert read.created_at.tzinfo is UTC
    with closing(sqlite3.connect(store.database.path)) as raw:
        assert raw.execute("SELECT created_at FROM project").fetchall() == [
            ("2026-12-08 12:00:00.000000",)
        ]


def test_constraints_refuse_what_the_data_model_forbids(store: Store) -> None:
    def refused(**values: Any) -> bool:
        with Work(store) as work:
            try:
                with work.change("create_asset") as change:
                    change.session.add(Asset(**values))
            except IntegrityError:
                return True
            return False

    good = {
        "kind": "audio",
        "held_as": "file",
        "scope": "global",
        "name": "a",
        "path": "assets/2026-12/a.wav",
        "extension": "wav",
        "sha256": "0" * 64,
    }
    assert not refused(**good)
    assert refused(**good | {"path": "p2", "name": ""})
    assert refused(**good | {"path": "p3", "kind": "noise"})
    assert refused(**good | {"path": "p4", "scope": "project"})
    assert refused(**good | {"path": "p5", "extension": None})
    assert refused(**good | {"path": "p6", "purged_at": datetime.now(UTC)})
    # A project that does not exist.
    assert refused(**good | {"path": "p7", "scope": "project", "project_id": uuid7()})


def test_writers_in_many_threads_all_succeed(store: Store) -> None:
    with Work(store) as work, work.change("update_settings") as change:
        change.session.add(Setting(key="count", value=0))

    threads = 8
    rounds = 50
    failures: list[Exception] = []

    def write() -> None:
        try:
            for _ in range(rounds):
                with Work(store) as work:
                    # A read before the lock, as a request makes one.
                    work.session.get(Setting, "count")
                    with work.change("update_settings") as change:
                        setting = change.session.get(Setting, "count")
                        assert setting is not None
                        setting.value = setting.value + 1
                        change.record("settings", [])
        except (OperationalError, AssertionError) as error:
            failures.append(error)

    workers = [threading.Thread(target=write) for _ in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=60)

    assert failures == []
    with Work(store) as work:
        assert work.session.get(Setting, "count").value == threads * rounds  # type: ignore[union-attr]
        actions = work.session.scalars(select(Action.id).order_by(Action.id)).all()
        assert len(actions) == threads * rounds
        assert actions == sorted(set(actions))


def test_failed_change_leaves_nothing_and_releases_the_lock(store: Store) -> None:
    with Work(store) as work:
        with pytest.raises(RuntimeError), work.change("create_project") as change:
            change.session.add(Project(name="A", kind="audiobook"))
            change.record("projects", [])
            raise RuntimeError("stopped half way")
        assert work.session.scalars(select(Project)).all() == []
        assert work.session.scalars(select(Action)).all() == []
        with work.change("create_project") as change:
            change.session.add(Project(name="B", kind="audiobook"))
        assert [p.name for p in work.session.scalars(select(Project))] == ["B"]


def test_sqlite_versions_that_are_refused() -> None:
    assert sqlite_is_supported((3, 51, 3))
    assert sqlite_is_supported((3, 54, 1))
    assert sqlite_is_supported((3, 50, 7))
    assert sqlite_is_supported((3, 44, 6))
    assert not sqlite_is_supported((3, 51, 2))
    assert not sqlite_is_supported((3, 50, 6))
    assert not sqlite_is_supported((3, 44, 5))
    assert not sqlite_is_supported((3, 49, 9))
