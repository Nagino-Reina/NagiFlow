# 09 Test Strategy

> Doc ID: NF-09

This document states what the tests of the backend and of the interface have to show and how they are run, so that a change is committed with evidence that it works, including when something fails. The working rules of `AGENT.md` apply: focused tests for the changed behaviour; failure paths for persistence, idempotency, timing and recovery; isolated temporary workspaces and synthetic media; real models only when a task requires them.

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

## 3. HTTP API

The tests in `tests/api/` call the application through Starlette's `TestClient`, without a server process, with a temporary folder as the data folder. Operations made only for a test are added to the application inside the test; none is part of the product.

| Area | What the tests show |
|---|---|
| Errors | An unknown path under `/api`, a request that fails validation, an error an operation raises and an exception nothing handled are each answered in the format and media type of [06 API Spec](06-api.md) section 5; the text of an unhandled exception does not reach the answer |
| Event stream | A `changed` notice sent by an operation reaches an open connection in the form of 06 section 6; after a connection ends, the sender no longer holds it |
| Description | The description the application writes equals `frontend/openapi.json`, so that an operation changed without generating the types again fails (06 section 7); every operation's `operationId` is its function's name |
| `Host` header | A request naming another host is refused ([11 Configuration](11-config.md) section 2) |

Not covered by these tests: the `progress` event and resuming with `Last-Event-ID`, which need the table of progress events; and the serving of the built interface, which is checked in a browser.

## 4. Interface

The tests in `frontend/` run with Vitest in jsdom, as create-vue sets it up. They cover logic that is wrong without any sign on the screen; how a screen looks and behaves is checked in a browser, because Vuetify's guide recommends a real browser for tests of its components.

| Area | What the tests show |
|---|---|
| Dividers | The size after a drag or a key stays within the limits of [07 UI/UX Design](07-uiux.md) section 3; each key of 07 section 8 gives the size it should |
| Tabs of the shared worker | A tab that answers is kept, one that leaves two questions unanswered is dropped, and a dropped tab that answers late is taken back and told that it missed events (06 section 6) |
| Refreshing | A `changed` event invalidates the queries of its resource and no others; a reconnection invalidates all (06 section 8) |
| Errors | An error body becomes the translated message of its code, and `title` with `detail` when the code has no message |
| Generated files | Generating `src/api/` again from `openapi.json` gives the committed files |

Run them with `npm run test:unit -- --run` in `frontend/`, with `npm run type-check` and `npm run lint`.

What is checked in a browser when the shared layout or the event stream changes, with the backend serving the built interface and again through the development server:

- the regions and dividers at window widths of 1600, 1280 and 900 px, the keys of the dividers, and the sizes after a reload;
- the three appearances;
- the banner when the backend is stopped and started again;
- several tabs of one browser session sharing one worker and one connection;
- the requests of the page: none to another computer, and no font file.

On 2026-12-08 these passed in Edge; the 10 tests of the HTTP API took under a second and the 26 of the interface about two.
