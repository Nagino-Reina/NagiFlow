"""The files of the data folder: uploads, the files and folders of assets,
and what a start finds left over."""

import hashlib
import os
import shutil
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

CHUNK = 1024 * 1024


@dataclass(frozen=True)
class Upload:
    id: UUID
    size: int
    sha256: str


class Receiving:
    """A file being written as it arrives, hashed on the way."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.size = 0
        self._hash = hashlib.sha256()
        self._file = path.open("wb")

    def write(self, chunk: bytes) -> None:
        self._file.write(chunk)
        self._hash.update(chunk)
        self.size += len(chunk)

    def finish(self) -> str:
        self._file.close()
        return self._hash.hexdigest()

    def give_up(self) -> None:
        self._file.close()
        self.path.unlink(missing_ok=True)


def free_space(folder: Path) -> int:
    return shutil.disk_usage(folder).free


def asset_location(id: UUID, created_at: datetime, extension: str | None) -> str:
    """The path of an asset's file, or of its folder when it has no
    extension to carry, relative to the data folder."""
    name = str(id) if not extension else f"{id}.{extension}"
    return f"assets/{created_at:%Y-%m}/{name}"


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def hash_listing(hashes: dict[str, str]) -> str:
    """The hash of a folder: of the listing of its files with their hashes,
    as GNU sha256sum prints it."""
    listing = "".join(f"{hashes[name]}  {name}\n" for name in sorted(hashes))
    return hashlib.sha256(listing.encode()).hexdigest()


def files_of(folder: Path) -> list[tuple[str, Path]]:
    return sorted(
        (path.relative_to(folder).as_posix(), path)
        for path in folder.rglob("*")
        if path.is_file()
    )


def delete(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def move(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(source, target)


class Pieces:
    """What a ZIP archive is written into, so that it is sent while it is
    made."""

    def __init__(self) -> None:
        self._pieces: list[bytes] = []

    def write(self, data: bytes) -> int:
        self._pieces.append(bytes(data))
        return len(data)

    def flush(self) -> None:
        pass

    def take(self) -> bytes:
        data = b"".join(self._pieces)
        self._pieces.clear()
        return data


def zip_stream(files: list[tuple[str, Path]]) -> Iterator[bytes]:
    pieces = Pieces()
    with zipfile.ZipFile(pieces, "w", zipfile.ZIP_STORED) as archive:  # type: ignore[arg-type]
        for name, path in files:
            entry = zipfile.ZipInfo.from_file(path, name)
            entry.compress_type = zipfile.ZIP_STORED
            with (
                archive.open(entry, "w", force_zip64=True) as written,
                path.open("rb") as source,
            ):
                while chunk := source.read(CHUNK):
                    written.write(chunk)
                    yield pieces.take()
    yield pieces.take()
