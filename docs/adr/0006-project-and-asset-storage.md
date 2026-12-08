# ADR-0006: Storage of Projects and Assets

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
The tool keeps the working state of each project (FR-1.1 in [03 Requirements](../03-requirements.md)) and one asset library shared across projects, in which each asset records its source, licence, and the model, settings and seed that produced it (FR-1.2) and belongs to the global scope, a project or a character (FR-1.5). New output never overwrites earlier output, and the selection is recorded separately (FR-1.4). Assets are searched and looked up for where they are used (FR-1.7). Edits can be undone and redone (FR-7.8), projects and the library can be backed up and restored (FR-7.9), and a project can be packaged with its assets for another computer (FR-7.10). Everything is still there after the tool is closed and opened again (NFR-6). [ADR-0005](0005-job-scheduling.md) places the task, item and progress-event tables in the tool's database.

The criteria: no separately installed service (FR-7.4, NFR-4); it runs on Windows 11 (NFR-1); queries span projects, characters and tasks; large media and model files are handled without loading them into a database; backup yields a consistent copy; public standards are preferred (design principle 4 in [01 Vision & Scope](../01-vision.md)); and everything loaded into the backend process fits [ADR-0002](0002-third-party-licensing.md).

What the sources say, as read on 2026-11-26:

- SQLite's documentation names [device-local storage with low writer concurrency](https://sqlite.org/whentouse.html) as its ground and lists media cataloguing and editing suites among the desktop applications that use it as a file format. It allows one writer at a time. In [write-ahead log mode](https://sqlite.org/wal.html) readers and the writer do not block each other, and every process using the database must be on the same computer. The same page describes a defect in that mode, affecting two or more connections that write, fixed in version 3.51.3 and backported to 3.44.6 and 3.50.7.
- SQLite warns that [a copy made by a background backup program in the middle of a transaction can be corrupt](https://sqlite.org/howtocorrupt.html). Python's `sqlite3` module provides [a backup call that works while the database is in use](https://docs.python.org/3/library/sqlite3.html). The documentation of Hydrus Network, a media library built on SQLite, warns [against keeping the live database in a folder that syncs continuously to a cloud service](https://hydrusnetwork.github.io/hydrus/getting_started_installing.html).
- SQLite documents [an undo and redo log kept in the database and filled by triggers](https://sqlite.org/undoredo.html), and calls its code a demonstration of the technique rather than a drop-in module.
- [SQLAlchemy](https://pypi.org/project/SQLAlchemy/) 2.1.9 (2026-11-16) and [Alembic](https://pypi.org/project/alembic/) 1.20.1 (2026-10-22) are under the MIT licence. Because SQLite supports few forms of `ALTER`, [Alembic rebuilds a table by copying it](https://alembic.sqlalchemy.org/en/latest/batch.html). SQLAlchemy's documentation states that [foreign keys must be switched on for every connection](https://docs.sqlalchemy.org/en/21/dialects/sqlite.html), and describes its asyncio driver for SQLite as a background thread per connection.
- InvokeAI [names image files by UUID](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/app/services/names/names_default.py). Pandrator treats [finished outputs as immutable records with a SHA-256 of each file](https://github.com/lukaszliniewicz/Pandrator/blob/main/pandrator/web/artifacts.py), marks the selected take in [a column of its takes table](https://github.com/lukaszliniewicz/Pandrator/blob/main/pandrator/web/models.py), and exports a session as [a versioned bundle with a manifest of checksums](https://github.com/lukaszliniewicz/Pandrator/blob/main/pandrator/web/bundles.py). ComfyUI's asset records [never transform a row in place when the bytes at a path change](https://github.com/comfyanonymous/ComfyUI/blob/master/app/assets/docs/README.md).
- On Windows [a path is limited to 260 characters unless a registry value is set](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation).
- [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html) defines UUID version 7, whose value is ordered by time; Python's [`uuid.uuid7()` was added in version 3.14](https://docs.python.org/3/library/uuid.html). Python's [`hashlib` always provides SHA-256](https://docs.python.org/3/library/hashlib.html), and [`zipfile` writes archives larger than 4 GiB](https://docs.python.org/3/library/zipfile.html). [RFC 8493](https://www.rfc-editor.org/rfc/rfc8493.html) defines BagIt, a folder layout for transferring files with a manifest of checksums.
- The IPTC Digital Source Type vocabulary has [a term for media created with a generative model](https://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia), published under CC BY 4.0.

## Options Considered
**Where the records are kept**

1. One SQLite database for the installation — sharing characters and assets across projects, finding where an asset is used and listing the tasks of every project are queries within one database. Taking a project to another computer needs an export.
2. One SQLite database per project — a project is a file that can be carried. Shared assets, characters and the task list still need a second, common database, and the two have to be kept consistent.
3. A database with its own server process, or a database built for analysis — a helper reported that embedded PostgreSQL has no maintained Python distribution and that DuckDB is designed for analytical workloads; these reports were not verified. SQLite meets the criteria without them.
4. Plain files per project, such as JSON — no query across projects, and Python's documentation states the atomicity of replacing a file only as a POSIX requirement.

**How asset files are named**

1. A generated identifier as the file name, with the content hash in a column — the file has its name from the first byte written, which suits generation that may be interrupted; the hash still verifies the file and serves packaging. Identical content is stored once per asset.
2. The content hash as the file name — identical content is stored once. The name is known only after the whole file is written, and a model of several gigabytes has to be hashed before it has a place.

**Undo and redo**

1. Each editing operation writes a record that holds what is needed to reverse it — the records name operations a person recognises and cover exactly the edits FR-7.8 names.
2. Triggers that log the reverse of every row change, as SQLite documents — nothing is written per operation, and the log does not distinguish an edit from the changes the scheduler makes, so the tables have to be scoped with care.

## Decision
We chose the first option under each heading, because one database answers the cross-project questions the requirements ask, and identifier names with a recorded hash fit files that are written over minutes and almost never repeat.

1. **Database.** One SQLite database holds the records of the whole installation, in write-ahead log mode with foreign keys switched on. At startup the tool refuses a SQLite library older than 3.51.3 unless it is one of the backported versions.
2. **Access and schema changes.** The backend reads and writes through SQLAlchemy, and schema changes are Alembic migrations. The database is backed up automatically before a migration runs.
3. **Files.** Asset files are kept in a data folder separate from the program. The database records each path relative to that folder, so the folder can be moved as a whole. File names are identifiers the tool generates, never names the creator typed, which keeps paths short and free of reserved characters. Each file's SHA-256 is recorded.
4. **Identifiers.** Records and files are identified by UUID version 7.
5. **Versions.** Each output is one immutable record and one file. Which output is selected is recorded separately. Removing an output changes its status; a path is never used again.
6. **Undo and redo.** Each editing operation writes a record with the data needed to reverse it. The records are kept per project in the database and survive a restart.
7. **Backup.** The tool's backup copies the database through SQLite's backup interface and then the asset files, so that both show one point in time. The data folder has to be on a local disk; the tool warns when it is inside a folder synchronised to a cloud service or on a network drive.
8. **Packaging.** A package is a ZIP archive that holds the project's records, the assets it uses and a manifest with the SHA-256 of every file, laid out as BagIt. Models the project needs that are not in the package are listed by name.
9. **Provenance.** The licence of an asset is recorded as an SPDX licence identifier ([ADR-0002](0002-third-party-licensing.md)). That an asset was generated is recorded with the term of the IPTC Digital Source Type vocabulary. Writing provenance into the files themselves is not part of this decision.

## Consequences
- Positive: no service to install; one place to back up; versions, selections and where an asset is used are ordinary queries; a damaged or missing file is detected by its hash.
- Negative / costs: one writer at a time, so long write transactions are avoided; schema changes on SQLite rebuild tables; identical files imported twice are stored twice; taking a project elsewhere needs the export of decision 8; every editing operation needs its reversal written and tested.
- Follow-ups:
  - The Python version left open in [ADR-0004](0004-backend-language-and-server.md) has to ship a SQLite library that passes the check of decision 1; this is confirmed on an actual installation. A Python older than 3.14 needs a library for UUID version 7. Confirmed on 2026-12-04 in [ADR-0024](0024-python-version-of-the-backend.md): Python 3.14.10 installed by uv 0.13.12 carries SQLite 3.54.1 and `uuid.uuid7()`; 3.14.5 installed by uv 0.11.17 carries SQLite 3.50.4, which fails decision 1.
  - Whether the backend calls the database from worker threads or through SQLAlchemy's asyncio extension is decided in the architecture stage. Decided on 2026-12-08 in [ADR-0031](0031-how-the-backend-uses-the-database.md): worker threads, with one writer at a time. Decision 6 was filled in the same day in [05 Data Model & Storage](../05-data-model.md) section 10: besides the line of each project there is one line of undo for what lies outside a project.
  - How the files are divided into subfolders, and the full record layout, are designed in the architecture and data documents.
  - Decision 5 was extended on 2026-12-05 by [ADR-0027](0027-assets-held-as-folders.md): assets are kept under one level of folders for the year and month of their creation, each named by its identifier; a model of several files is one record and one folder.
  - The details of the package format are fixed when FR-7.10 is scheduled.
  - Embedding provenance in files, for example as C2PA manifests, was not evaluated beyond a helper's report.
  - Confidence is high for the split between database and files and moderate for undo and redo. The decision is revisited if several hosts have to write to the same database, which calls for a database with a server, or if the editing operations prove too many to write reversals for, in which case the trigger technique is compared again.
