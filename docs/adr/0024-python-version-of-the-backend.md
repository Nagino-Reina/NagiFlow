# ADR-0024: Python Version of the Backend

- Status: Accepted
- Date: 2026-12-04
- Deciders: project owner

## Context
[ADR-0004](0004-backend-language-and-server.md) pins one minor version of Python for the backend, not older than 3.12, and fixes it once the libraries of the first stage are chosen. [ADR-0006](0006-project-and-asset-storage.md) adds two conditions: the Python build has to carry a SQLite library of version 3.51.3 or later, or one of the backported versions 3.44.6 and 3.50.7, confirmed on an actual installation; and a Python older than 3.14 needs a library for UUID version 7. The installation of ADR-0004 has uv provide Python, so the build that matters is the one uv installs.

The libraries loaded into the backend process in the first stage are named in ADR-0004 to ADR-0013: FastAPI and Uvicorn with their dependencies, SQLAlchemy and Alembic, the Model Context Protocol's Python package, psutil, nvidia-ml-py, lxml, pypdfium2 and soundfile. NumPy, OpenCC and a library for sample-rate conversion are likely to join them. OpenTimelineIO and BudouX follow in stage 3 ([ADR-0018](0018-timeline-format-preview-and-output.md), [ADR-0019](0019-subtitles-format-splitting-and-timing.md)). Modules choose their own Python ([ADR-0003](0003-engine-module-execution.md)) and are not covered here.

What the sources say, as read on 2026-12-04:

- The [Python release status page](https://devguide.python.org/versions/) lists 3.15 (first released 2026-10-09, end of life 2031-10) and 3.14 (2025-10-07, end of life 2030-10) as receiving bug fixes, and 3.13 (end of life 2029-10) and 3.12 (2028-10) as receiving security fixes only. [PEP 745](https://peps.python.org/pep-0745/) states that 3.14 receives bug-fix releases for about 24 months, until about the release of 3.16.0, and source-only security releases until about October 2030.
- uv installs builds of [`python-build-standalone`](https://github.com/astral-sh/python-build-standalone). In its release `20261201` (2026-12-01) the [list of dependencies](https://github.com/astral-sh/python-build-standalone/blob/20261201/pythonbuild/downloads.json) pins SQLite 3.54.1, and Windows builds of Python 3.14.10 and 3.15.2 are published.
- The Python Package Index, read through its JSON interface, offers packages for 64-bit Windows as follows:
  - For both 3.14 and 3.15, as a package for that version or as one that serves every version: FastAPI 0.165.1, Starlette 1.10.0, Pydantic 2.14.4, pydantic-core 2.50.5, Uvicorn 0.55.0, httptools 0.9.0, watchfiles 1.3.0, SQLAlchemy 2.1.9, greenlet 3.5.6, Alembic 1.20.1, `mcp` 2.3.0, psutil 7.2.2, nvidia-ml-py 13.615.71, lxml 6.2.1, pypdfium2 5.15.2, soundfile 0.14.0, NumPy 2.5.5, cffi 2.1.1, soxr 1.2.0 and BudouX 0.10.5.
  - For 3.14 but not 3.15: OpenCC 1.4.2 (2026-08-22) and samplerate 0.2.4.
  - For neither: OpenTimelineIO 0.18.1 (2025-11-09), whose Windows packages stop at 3.13. Its issue [Build wheels for python 3.14](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/issues/1968) is open.

A check on 2026-12-04, with Python installed by uv into a folder of its own and nothing else installed:

| uv | Python | SQLite in the build | `uuid.uuid7()` |
|---|---|---|---|
| 0.11.17 (2026-05-28) | 3.14.5 | 3.50.4 | present |
| 0.11.17 | 3.15.0b1 | 3.50.4 | present |
| 0.13.12 (2026-12-01) | 3.14.10 | 3.54.1 | present |
| 0.13.12 | 3.15.2 | 3.54.1 | present |

SQLite 3.50.4 fails the check of ADR-0006. An older uv offers only the builds it knew when it was released, so the SQLite a creator gets depends on the version of uv, not on the minor version of Python.

## Options Considered
1. **Python 3.14** — every library of the first stage has a package for it; `uuid.uuid7()` is in the standard library; bug fixes until about late 2027 and security fixes until 2030-10. OpenTimelineIO had no Windows package for it on 2026-12-04.
2. **Python 3.15** — the longest support, until 2031-10. OpenCC had no package for it on 2026-12-04, when 3.15 had been out for two months, so further libraries of later stages are more likely to lag. OpenTimelineIO had no package for it either.
3. **Python 3.13 or 3.12** — OpenTimelineIO has packages for both. Both already receive security fixes only, end earlier, and need a library for UUID version 7.

## Decision
We chose option 1, because it is the newest version for which every library of the first stage is available, which is the condition ADR-0004 set.

1. **Version.** The backend runs on Python 3.14. The minor version is pinned; the lock file of the backend's environment records the exact version installed.
2. **SQLite.** The startup check of ADR-0006 decision 1 stays and is the guarantee. The installation instructions name the lowest version of uv whose builds of 3.14 pass it; 0.13.12 is the version checked here, and an older uv is updated before installing.
3. **Identifiers.** UUID version 7 comes from the standard library's `uuid.uuid7()`; no library is added for it.

## Consequences
- Positive: no library of the first stage has to be built from source; identifiers need no extra dependency; the SQLite defect that ADR-0006 guards against is excluded by a check the tool performs itself.
- Negative / costs: bug fixes for 3.14 end about two years before those for 3.15, so a later move to a newer minor version is likely; a creator with an older uv has to update it first; as of 2026-12-04, OpenTimelineIO cannot be installed from a package on this version.
- Follow-ups:
  - Before stage 3 starts, OpenTimelineIO is checked again. If it still has no package for 3.14, the export of ADR-0018 decision 4 is compared between building it from source, writing the format without the package, and running the export in a process of its own with an older Python.
  - Which uv release first ships builds that pass the check was not determined; the instructions name the version that was checked.
  - Confidence is high. The decision is revisited when every library of the backend has packages for a newer minor version and the support of 3.14 nears its end, or if a library of a later stage is available only for another version.
