"""Opening the data folder when the backend starts."""

import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

from nagiflow.store.database import DATABASE_FILE, Database
from nagiflow.store.files import Upload
from nagiflow.store.location import location_warnings
from nagiflow.store.migrate import migrate

logger = logging.getLogger(__name__)


def sqlite_is_supported(version: tuple[int, int, int]) -> bool:
    if version[:2] == (3, 44):
        return version >= (3, 44, 6)
    if version[:2] == (3, 50):
        return version >= (3, 50, 7)
    return version >= (3, 51, 3)


@dataclass
class Store:
    data_folder: Path
    database: Database
    warnings: list[str] = field(default_factory=list)
    # The uploads received since the start, which are the only ones there
    # are: a start deletes what an earlier run left.
    received: dict[UUID, Upload] = field(default_factory=dict)

    @property
    def assets(self) -> Path:
        return self.data_folder / "assets"

    @property
    def uploads(self) -> Path:
        return self.data_folder / "uploads"

    @property
    def unclaimed(self) -> Path:
        return self.data_folder / "unclaimed"

    def close(self) -> None:
        self.database.close()


def open_store(data_folder: Path) -> Store:
    version = sqlite3.sqlite_version_info
    if not sqlite_is_supported(version):
        raise RuntimeError(
            f"SQLite {sqlite3.sqlite_version} is too old: 3.51.3, 3.50.7 or "
            "3.44.6 is needed, or a later release of those lines"
        )
    for name in ("assets", "uploads", "unclaimed", "backups"):
        (data_folder / name).mkdir(parents=True, exist_ok=True)
    database = data_folder / DATABASE_FILE
    copy = migrate(database, data_folder / "backups")
    if copy is not None:
        logger.info("The database was copied to %s before a migration", copy)
    warnings = location_warnings(data_folder)
    for warning in warnings:
        logger.warning("The data folder %s: %s", data_folder, warning)
    return Store(data_folder, Database(database), warnings)
