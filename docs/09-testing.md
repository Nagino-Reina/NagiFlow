# 09 Test Strategy

> Doc ID: NF-09

This document states what the backend's tests have to show and how they are run, so that a change is committed with evidence that it works, including when something fails. The working rules of `AGENT.md` apply: focused tests for the changed behaviour; failure paths for persistence, idempotency, timing and recovery; isolated temporary workspaces and synthetic media; real models only when a task requires them.

## 1. Tools and settings

Tests use pytest with pytest-asyncio; versions are locked in `uv.lock`. The settings in `pyproject.toml`:

| Setting | Value | Reason |
|---|---|---|
| Configuration table | `[tool.pytest]` | pytest 9 reads its settings natively from TOML |
| `--import-mode` | `importlib` | pytest recommends it for new projects ([Good Integration Practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)) |
| `strict` | `true` | Unknown markers, settings and similar mistakes fail instead of warning; safe because the version of pytest is locked |
| `testpaths` | `tests` | `tools/` holds unittest suites of the audiobook utilities, which run on another Python |
| `asyncio_mode` | `auto` | The backend uses asyncio only, so every async test runs on it without a marker |
| `asyncio_default_fixture_loop_scope` | `function` | Each test has its own event loop; leaving it unset makes pytest-asyncio warn |

Run the tests of the area that changed, for example `uv run pytest tests/modules`.

## 2. Module protocol

The tests in `tests/modules/` exercise [15 Module Protocol](15-module-protocol.md) against the module in `tests/modules/tone/`. That module runs in an environment of Python 3.10 that the tests build with `uv sync --locked --offline` in a temporary copy, so no file in the repository changes. It writes a sine tone for the text it is given, and its parameter `behaviour` makes it fail on purpose: it can ignore a cancellation, end its process, print to standard output, start a process of its own or report a lack of memory. A second script in the same folder, `misbehave.py`, breaks the transport itself: a line over 1 MiB, a line that is not JSON, a `shutdown` that never ends.

| Area | What the tests show |
|---|---|
| Declaration | The test module's declaration is read; a missing field, an unknown protocol version, a name that breaks the pattern, a function not defined in 15, an unknown common parameter, an invalid parameter schema, a common parameter missing from the schema, an example that does not match and two modes of one name are each refused with their reason; so is a file with a byte order mark |
| Settings | A setting given to the manager reaches the module before `load`; a module whose required setting is missing, or whose folder setting names no folder, is not started; an invalid settings schema refuses the declaration |
| Finding modules | Faulty declarations and every folder of a duplicated name are listed as unusable; a folder without a declaration is ignored |
| Choosing a module | Each rule of [ADR-0026](adr/0026-choosing-the-module-for-a-step.md): one candidate, the project's default, the tool's default when the project's is not a candidate, asking the creator, no candidate, a recorded module, a recorded module that is missing with the modules of the same format offered |
| Environment | A lock file that no longer matches stops the build |
| Life of a process | Initialize, load in the mode that fits the budget, run with progress and a WAV file whose stated properties match the file, a clean shutdown |
| Process tree | Every process of the module, including one it starts itself, is in the job and ends when the job is closed; all end when the process holding the job is killed outright |
| Cancelling | A cancelled run is answered with `Cancelled` within two seconds and writes no file, and the next run succeeds; a run that finishes before the module acts returns its result; a module that ignores the cancellation is ended after `longest_step` plus the margin |
| Errors | `Busy`, `NotLoaded`, `UnsupportedProtocolVersion` with its data, `OutOfMemory` with the module still serving, a handshake that differs from the declaration |
| Failures | A crash fails the request in progress and leaves no process; a line over 1 MiB or not JSON ends the module; a module that does not exit after `shutdown` is ended |
| Standard output | Prints through `print`, `sys.__stdout__` and descriptor 1 do not reach the messages; a print of a character outside the Windows code page does not fail |
| Check command | `python -m nagiflow.modules.check` passes the test module |

On 2026-12-04 the 43 tests took about 15 seconds on the development computer and passed four runs in a row; afterwards no process of the test module was left.

A real engine is not part of the tests. On 2026-12-05 the check command passed the module in `modules/gpt-sovits/` with GPT-SoVITS on the development computer's graphics card, from `load` through a run and a cancellation.

Not covered: Python 3.9 for the module side, an environment built by Python's own `venv`, a module of kind `interpreter`, an engine with job objects of its own, Ctrl+C in a console, several modules running at once, and another host.
