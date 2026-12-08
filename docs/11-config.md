# 11 Configuration

> Doc ID: NF-11

This document lets whoever runs the tool set, on their own computer, where it keeps its data and where it finds its modules and engines, so that no file shipped with the tool holds the path of a particular computer (FR-7.4 in [03 Requirements](03-requirements.md)). Each subsystem adds the settings it needs ([13 Roadmap & Milestones](13-roadmap.md)).

## 1. Where settings are kept

| Settings | Kept in | Set by |
|---|---|---|
| The backend's | Environment variables whose names begin with `NAGIFLOW_`, read once when the backend starts | Whoever starts the backend; a change takes effect at the next start |
| The tool's, which the creator changes while it runs | The database ([05](05-data-model.md) `setting`) | The creator, in the interface, at Settings → The tool; a change takes effect at once (section 4) |
| A module's, on this computer, such as the folder of its engine | The database, with the module ([05](05-data-model.md) `module.settings`) | The creator, in the interface, at Settings → Modules ([07 UI/UX Design](07-uiux.md) section 9); the module declares which settings it has ([15 Module Protocol](15-module-protocol.md) section 2) |

The backend reads its settings with pydantic-settings, as FastAPI's guide to [settings and environment variables](https://fastapi.tiangolo.com/advanced/settings/) shows. Keeping a deployment's settings in environment variables, apart from the code, follows [The Twelve-Factor App](https://12factor.net/config). A module's settings are kept in the database instead, because the creator enters them in the interface and they travel with the module's record ([15](15-module-protocol.md) section 2).

## 2. Settings of the backend

| Variable | Default | Content |
|---|---|---|
| `NAGIFLOW_DATA_FOLDER` | `%LOCALAPPDATA%\NagiFlow` | The data folder of [05](05-data-model.md) section 6: the database, the assets, the backups and the logs. It has to be on a local disk |
| `NAGIFLOW_MODULE_FOLDERS` | The `modules` folder of the tool ([04](04-architecture.md) section 7) | Folders that hold module folders, separated by `;`. The backend looks for modules in each |
| `NAGIFLOW_PORT` | `8000`, Uvicorn's default | The port the backend listens on |

The default data folder is the one the library platformdirs gives for an application's data on Windows, without the level for a publisher that it adds by default ([platformdirs](https://github.com/tox-dev/platformdirs)).

The address the backend listens on is not a setting: it is `127.0.0.1`, so that the tool cannot be reached from another computer by mistake (NFR-4, NFR-8; [ADR-0007](adr/0007-assistant-interface.md)). The backend also refuses a request whose `Host` header names anything but `127.0.0.1` or `localhost`, so that a web page of another site cannot reach it through a domain name that resolves to this computer.

## 3. Fixed values

These values are part of the code and are listed here so that they are found in one place. Each is provisional: nothing was measured to choose it, and it changes when use shows it does not fit.

| Value | Set to | Used by |
|---|---|---|
| Size of one log file of the backend | 5 MiB | [04](04-architecture.md) section 6 |
| Log files of the backend kept beside the one being written | 3 | 04 section 6 |
| How often the shared worker asks each tab whether it is still there | Every 30 seconds; a tab that misses two questions in a row is dropped | [06 API Spec](06-api.md) section 6 |
| How often the backend looks for removed content whose period has ended | At every start, then every hour | [05](05-data-model.md) section 9 |
| How long an upload that no asset took is kept | One day | [ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md) decision 5 |

## 4. Settings of the tool

These are kept in the database and read and changed through the HTTP API ([06](06-api.md) section 9.1), so that the creator sets them where they work and a change needs no restart.

| Setting | Default | Content |
|---|---|---|
| `removal_period_days` | `30` | The number of days after which removed content is deleted for good, a whole number of at least 1; `null` switches the deletion off, and removed content then stays until the creator deletes it ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md) decision 3) |

A period made shorter applies to what is already removed: content removed longer ago than the new length is deleted at the next check. The interface says so where the setting is changed.
