# 08 Dev Environment & Onboarding

> Doc ID: NF-08

This document lets a developer set up the backend and the interface on Windows 11, run their checks and find where each part lives. Each subsystem adds what it needs installed and set ([13 Roadmap & Milestones](13-roadmap.md)). The instructions for creators who install the tool (FR-7.4 in [03 Requirements](03-requirements.md)) are written separately, once there is something to install.

## 1. What to install

| Program | Version | Basis |
|---|---|---|
| Windows 11 | — | NFR-1; the module manager uses Windows job objects ([15 Module Protocol](15-module-protocol.md) section 3) |
| uv | 0.13.12 or later; a standalone install updates itself with `uv self update` | [ADR-0024](adr/0024-python-version-of-the-backend.md) decision 2: the Python 3.14 that uv 0.11.17 provides carries SQLite 3.50.4, which fails the check of ADR-0006; with uv 0.13.12, Python 3.14.10 carried SQLite 3.54.1 on 2026-12-04 |
| Node.js with npm | 24.12 or later; the project was set up with Node.js 24.15.0 and npm 11.12.1. Node.js 26 is the release in active long-term support since 2026-10-28 and also meets the requirement | create-vue 3.24.0, which produced `frontend/`, states `^22.18.0 \|\| >=24.12.0` |
| Git | — | — |

uv installs the Python versions the project and its test module ask for. Before working offline, install both once:

```powershell
uv python install 3.14 3.10
```

## 2. Setting up

At the root of the repository:

```powershell
uv sync
```

This builds `.venv` with Python 3.14, pinned by `.python-version` and `requires-python` (ADR-0024 decision 1), installs the backend package from `src/` in editable form, and installs the `dev` dependency group: pytest, pytest-asyncio and ruff. `uv.lock` records the exact versions and is committed.

The backend depends on `fastapi[standard-no-fastapi-cloud-cli]`: the set of packages FastAPI's own installation guide names, without its tool for deploying to FastAPI Cloud. The set holds Uvicorn, pydantic-settings and the packages the test client needs.

Then, in `frontend/`:

```powershell
npm install
```

This installs the interface's packages at the versions `package-lock.json` records. The file is committed.

The audiobook utilities in `tools/` and their tests run in environments of their own, as `AGENT.md` describes; this environment does not serve them.

## 3. Where things are

| Path | Holds |
|---|---|
| `src/nagiflow/` | The backend package ([04 System Architecture](04-architecture.md) section 7) |
| `src/nagiflow/modules/` | The module manager and the protocol of [15](15-module-protocol.md): declarations, environments, job objects, module processes, choosing a module, the check command |
| `src/nagiflow/modules/runtime/` | The module side of the protocol, which runs inside each module's environment (15 section 4.2) |
| `src/nagiflow/api/` | The HTTP API: the application, the error format, the event stream, the script that writes the OpenAPI description, and one file per group of operations ([06 API Spec](06-api.md)) |
| `src/nagiflow/settings.py`, `src/nagiflow/logs.py` | The backend's settings ([11 Configuration](11-config.md)) and its log (04 section 6) |
| `src/nagiflow/interface/` | The built interface files; not committed |
| `frontend/` | The interface's sources ([07 UI/UX Design](07-uiux.md)) |
| `frontend/openapi.json`, `frontend/src/api/` | The description of the HTTP API and the types and functions generated from it; committed, never edited by hand (06 section 7) |
| `frontend/src/layout/` | The shared layout and its dividers (07 sections 2 and 3) |
| `frontend/src/events/` | The shared worker that holds the event stream, and the page's side of it (06 section 6) |
| `frontend/src/data/` | What every screen uses to read server data: refreshing after an event, and turning an error into a message (06 section 8) |
| `frontend/src/locales/` | The interface's text, one file per language (NFR-9) |
| `tests/` | Tests of the backend ([09 Test Strategy](09-testing.md)) |
| `tests/api/` | Tests of the HTTP API |
| `tests/modules/tone/` | A module for tests, with no engine |
| `modules/` | Module folders for production work (04 section 7) |
| `modules/gpt-sovits/` | Speech synthesis with an existing GPT-SoVITS installation, named by the setting `engine_folder` |

## 4. Commands

| Task | Command |
|---|---|
| Run the tests of the module protocol | `uv run pytest tests/modules` |
| Lint | `uv run ruff check src tests` |
| Check formatting | `uv run ruff format --check src tests` |
| Check a module folder against the protocol | `uv run python -m nagiflow.modules.check <folder>`; add `--offline` to build its environment from uv's cache only, `--settings <file>` for the values of its settings and `--parameters <file>` for the parameters of its run |
| Run the tests of the HTTP API | `uv run pytest tests/api` |
| Start the backend | `uv run nagiflow`. It listens on `127.0.0.1` at the port of [11](11-config.md) and serves the built interface when `src/nagiflow/interface/` exists |

In `frontend/`:

| Task | Command |
|---|---|
| Start the development server of the interface | `npm run dev`, with the backend running. It forwards requests under `/api` to the backend (06 section 8) |
| Write the description of the HTTP API and generate the types and functions | `npm run api`, after adding or changing an operation |
| Build the interface into `src/nagiflow/interface/` | `npm run build` |
| Check types | `npm run type-check` |
| Lint | `npm run lint` |
| Format | `npm run format` |
| Run the tests of the interface | `npm run test:unit -- --run` |

## 5. Lint and formatting settings

ruff's default rules apply. Of the docstring rules, ruff 0.17.6 enables only the one against empty docstrings, which suits the project: comments and docstrings explain only code that is hard to follow. One setting in `pyproject.toml` changes the defaults:

| Setting | Value | Reason |
|---|---|---|
| `per-file-target-version` | `py39` for `src/nagiflow/modules/runtime/`, `py310` for `tests/modules/tone/` and `modules/gpt-sovits/` | Those files run in a module's environment, not on Python 3.14; without the setting, rules and the formatter would write syntax that Python 3.9 or 3.10 cannot read |

Line length, quotes and indentation are ruff's defaults. The commands name `src` and `tests` because the audiobook utilities in `tools/` were written before these rules and do not pass them.

The interface keeps the lint and formatting settings that create-vue 3.24.0 wrote for the choices TypeScript, ESLint and Prettier; with ESLint it also sets up oxlint, which runs first. One change is made to them: the generated folder `src/api/` is left out of linting and formatting, as the generator's guide recommends.
