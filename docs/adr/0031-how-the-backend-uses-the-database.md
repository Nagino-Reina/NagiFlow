# ADR-0031: How the Backend Uses the Database

- Status: Proposed
- Date: 2026-12-08
- Deciders: project owner

## Context
[ADR-0006](0006-project-and-asset-storage.md) keeps every record in one SQLite database in write-ahead log mode, read and written through SQLAlchemy, with schema changes as Alembic migrations. It left open whether the backend calls the database from worker threads or through SQLAlchemy's asyncio extension. Projects and assets are the first subsystem that stores records ([13 Roadmap & Milestones](../13-roadmap.md)), so the way every later subsystem opens a session, writes and migrates is set here.

The backend is one FastAPI process on Uvicorn ([ADR-0004](0004-backend-language-and-server.md)). Requests from several tabs, the work of the scheduler and the deletion of removed content ([ADR-0030](0030-when-an-operation-asks-for-confirmation.md)) can each want to write at the same moment. Every change writes its `action` row with it ([05 Data Model & Storage](../05-data-model.md) section 5), and everything has to be there after a restart (NFR-6).

What the sources say, as read on 2026-12-08:

- SQLAlchemy describes its asyncio driver for SQLite: "aiosqlite is a wrapper around pysqlite that uses a background thread for each connection. It does not actually use non-blocking IO, as SQLite databases are not socket-based. However it does provide a working asyncio interface that's useful for testing and prototyping purposes" (the dialect's documentation, [aiosqlite](https://docs.sqlalchemy.org/en/21/dialects/sqlite.html#module-sqlalchemy.dialects.sqlite.aiosqlite)).
- FastAPI's guide to [SQL databases](https://fastapi.tiangolo.com/tutorial/sql-databases/) writes its path functions with `def` and gives each request a session from a dependency with `yield`. FastAPI runs such a function "in an external threadpool that is then awaited" ([Concurrency and async / await](https://fastapi.tiangolo.com/async/)). The installed FastAPI 0.165.2 enters and leaves a `def` dependency with `yield` through the thread pool as two separate calls, so the two can run on different threads.
- SQLAlchemy states that a session "cannot be shared among concurrent threads or asyncio tasks without careful synchronization" and advises a session per request, created at its start and closed at its end ([Session Basics](https://docs.sqlalchemy.org/en/21/orm/session_basics.html)). For a database in a file its SQLite dialect uses a pool of connections and sets `check_same_thread` to `False` by itself.
- SQLite allows "only one writer at a time" ([Write-Ahead Logging](https://sqlite.org/wal.html)). A transaction begun in the default way starts as a read; when it then writes while another connection has written, it fails at once with `SQLITE_BUSY`, and no waiting time helps, because its view of the data is out of date ([Transactions](https://sqlite.org/lang_transaction.html)).
- Python's `sqlite3` recommends setting `autocommit` to `False`, and the older way of controlling transactions stops being the default in a later version of Python ([sqlite3](https://docs.python.org/3.14/library/sqlite3.html)). SQLAlchemy's documentation gives the same advice for Python 3.12 and later, and shows `PRAGMA foreign_keys=ON` sent from an event on every new connection, with `autocommit` switched on for that statement because the driver does not apply it otherwise. Its other recipe, in which SQLAlchemy sends `BEGIN` itself, rests on the older way.
- SQLite keeps a database in write-ahead log mode free of corruption with `synchronous=NORMAL`, at the cost that a committed transaction "might roll back following a power loss" ([PRAGMA synchronous](https://sqlite.org/pragma.html#pragma_synchronous)).
- Alembic changes a table on SQLite by copying it, and dropping a constraint in that mode "requires a constraint name", which a naming convention on the metadata provides ([Running “Batch” Migrations for SQLite](https://alembic.sqlalchemy.org/en/latest/batch.html)). A program applies migrations by calling `command.upgrade(config, "head")` ([Commands](https://alembic.sqlalchemy.org/en/latest/api/commands.html)).

A trial on 2026-12-08 on the development computer (Python 3.14.10, SQLite 3.54.1, SQLAlchemy 2.1.10) had eight threads each read a row and then write it 200 times, with two more threads reading throughout:

| Way of writing | Writes that succeeded, of 1,600 | Longest single attempt | Reads by the two readers meanwhile |
|---|---|---|---|
| Transactions begun the default way, waiting up to 5 s for a lock | 244; the rest failed with "database is locked" | 0.02 s | 660 in 0.5 s |
| The same without waiting | 247 | 0.03 s | 731 in 0.5 s |
| Every transaction begun with `BEGIN IMMEDIATE`, through the older way of controlling transactions | 1,600 | 1.55 s | 6,459 in 1.7 s |
| A lock in the process around each read-then-write, with `autocommit` set to `False` | 1,600 | 0.06 s | 20,287 in 4.1 s |

No update was lost in any run. A first version of the third way, with the driver's `autocommit` set to `True`, failed because the driver's `commit` and `rollback` then do nothing.

## Options Considered
**How the backend calls the database**

1. **From worker threads, with SQLAlchemy's ordinary sessions** — what FastAPI's guide shows. A request that uses the database occupies a thread of the pool for its duration; the code is plain function calls.
2. **Through the asyncio extension and aiosqlite** — one style with the rest of an asynchronous server. The driver is itself a thread per connection, its documentation places it with testing and prototyping, and on 2026-12-05 its package listed no support for Python 3.14 ([04 System Architecture](../04-architecture.md) section 8.1).
3. **One thread of the backend's own that owns the only connection, with requests queued to it** — no two writers ever meet. It is the aiosqlite design written again by the project, and a slow read holds everything behind it.

**How two writers are kept from failing**

1. **Nothing; a failed write is tried again** — the trial lost five writes in six.
2. **`BEGIN IMMEDIATE` for every transaction** — every write succeeded. It needs the way of controlling transactions that Python is retiring, one writer waited 1.55 s while others overtook it, and reads take the write lock too unless reading and writing sessions are configured apart.
3. **A lock in the backend process that an operation takes before it reads what it will change** — every write succeeded with the recommended `autocommit=False`, no attempt took longer than 0.06 s, and reads are untouched. It works only while one process writes the database, which ADR-0004 decision 2 and ADR-0006 already require.

## Decision
We chose option 1 for calling the database and option 3 for writers, because the first is what both frameworks document for SQLite and the trial showed the third to be the only one that neither fails nor rests on a retiring mode.

1. **Worker threads.** An operation that uses the database is a `def` function, which FastAPI runs in its thread pool. The event stream and other asynchronous functions do not touch the database directly.
2. **One session for one request.** A dependency opens a session when a request starts and closes it when the request ends. A session is never kept between requests or handed to another thread. Work outside a request, such as the scheduler or the deletion of removed content, opens a session of its own for each unit of work.
3. **Connections.** The engine is created with `autocommit` set to `False`. An event on each new connection switches on foreign keys and write-ahead log mode. `synchronous` stays at SQLite's default of `FULL`: the tool writes seldom, and a selection or a passed state that was shown as saved must survive a power loss (NFR-6).
4. **One writer at a time, by a lock.** An operation that changes data takes one lock of the backend process before its first statement and releases it after its commit or rollback. An operation that only reads does not take it. The lock is the only way to write: no code writes outside it.
5. **Short write transactions.** Hashing, copying and any other work on files happens before the lock is taken or after it is released. Inside it an operation reads what it needs, writes its records and commits.
6. **The record of an action is in the same transaction** as the change it describes, so that neither exists without the other (ADR-0006 decision 6).
7. **A notice of a change is sent after the commit**, from the worker thread to the event stream's own thread, so that a page that reads again on the notice finds the new data ([06 API Spec](../06-api.md) section 6).
8. **Startup.** Before it accepts a request the backend checks the version of the SQLite library (ADR-0006 decision 1), creates the data folder when it is missing, and applies the migrations that are due with `command.upgrade`. When a database exists and a migration is due, it is first copied through SQLite's backup interface into the data folder's `backups/` (ADR-0006 decision 2). A failure of any of these stops the start with the reason in the log.
9. **Migrations.** Alembic runs in batch mode, and the metadata carries a naming convention from the first table on, so that every constraint has a name. A migration is written and read by a person; one generated by comparison is a draft to correct.
10. **Tests use a database in a file** in a temporary folder, because a database in memory gets another pool and another behaviour between threads than the one the tool runs with.

## Consequences
- Positive: the code that reads and writes is ordinary function calls; two requests that write never fail on each other; the mode of transactions is the one Python and SQLAlchemy recommend; a migration cannot run on a database that was not copied first.
- Negative / costs: every operation that changes data has to go through the lock, which a review of each new operation has to check; a write waits for the one before it, so a transaction that grows long delays every other writer; a request that uses the database holds a thread of the pool; `FULL` costs a flush to disk for every commit, which matters when a task writes thousands of results in a row; a second process writing the same database would bypass the lock.
- Follow-ups:
  - The number of pooled connections against the number of worker threads is set with the code and listed in [11 Configuration](../11-config.md).
  - The cost of `FULL` is measured when tasks and scheduling writes the results of a book's sentences; batching several results into one transaction is the first remedy, `NORMAL` the second.
  - This settles the follow-up of ADR-0006 on worker threads and the asyncio extension.
  - Confidence is high for worker threads and moderate for the lock, which was tried on one computer with a small table. It is revisited if writes queue noticeably behind each other, or if a second process has to write the database, which ADR-0006 already names as the case for a database with a server.
