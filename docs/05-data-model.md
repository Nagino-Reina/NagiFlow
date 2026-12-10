# 05 Data Model & Storage

> Doc ID: NF-05

This document defines the records every subsystem builds on: projects, assets and their provenance, segments with their candidates and selections, tasks, and the record of actions. It also sets the rules for how a kind of work adds its own tables, so that each subsystem designs its data on the same core. The structure follows [ADR-0025](adr/0025-shared-structure-of-the-flows.md); [04 System Architecture](04-architecture.md) shows how the flows use it.

The tables of each kind of work (the rows of a manuscript, the clips of a timeline, presets) are designed with their subsystem and added here then. The core was written on 2026-12-05. The subsystem of projects and assets, designed on 2026-12-08, added removing and deleting for good, groups, the settings table and the record of changes that undo uses, and set the columns of its tables in [section 11](#11-tables-of-projects-and-assets).

## 1. Storage choice

One SQLite database holds the records of the whole installation, in write-ahead log mode with foreign keys switched on; asset files are kept in a data folder separate from the program ([ADR-0006](adr/0006-project-and-asset-storage.md)). The backend reads and writes through SQLAlchemy from its worker threads, one writer at a time, and changes the schema with Alembic ([ADR-0031](adr/0031-how-the-backend-uses-the-database.md)). At startup the tool refuses a SQLite library older than 3.51.3 unless it is 3.44.6 or 3.50.7 or a later release of those lines (ADR-0006 decision 1, [ADR-0024](adr/0024-python-version-of-the-backend.md)).

## 2. Rules shared by every table

| Rule | Value | Basis |
|---|---|---|
| Identifiers | UUID version 7 from `uuid.uuid7()`, stored with SQLAlchemy's `Uuid` type, which SQLite holds as `CHAR(32)` | ADR-0006 decision 4, ADR-0024 decision 3 |
| Times in media | Integers in flicks: 705,600,000 per second. A flick divides exactly into one frame at 24, 25, 30, 48, 50, 60, 90, 100 and 120 Hz and their NTSC forms (×1000/1001), and into one sample at 8, 16, 22.05, 24, 32, 44.1, 48, 88.2, 96 and 192 kHz, as stated by [its definition](https://github.com/facebookarchive/Flicks/blob/master/README.md). A 64-bit integer holds about 414 years | [ADR-0018](adr/0018-timeline-format-preview-and-output.md) decision 2 left the unit to this stage |
| Frame rates | Two integers, numerator and denominator, so that 30000/1001 is exact | ADR-0018 decision 2 |
| Times of events | Date and time in UTC | — |
| Licences | An SPDX licence identifier where one exists | [ADR-0015](adr/0015-licence-recording-and-reporting.md) decision 4 |
| Generated content | Marked with the IPTC Digital Source Type term for media created by a generative model | ADR-0006 decision 9 |
| Hashes | SHA-256, written as lowercase hexadecimal | ADR-0006 decision 3 |
| Removal | A nullable time `removed_at` on every table whose rows the creator can remove: null while the row is in use, the time of the removal otherwise. Lists leave removed rows out unless they ask for them | [ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md) decisions 1 and 3; [section 9](#9-removing-restoring-and-deleting-for-good) |
| Names of constraints | Every constraint and index has a name, given by one naming convention on the metadata | ADR-0031 decision 9; [section 11](#11-tables-of-projects-and-assets) |

The flick is a unit, not a dependency: no code of the project that defined it is used.

## 3. Schema of the core

Types are those of SQLAlchemy. "Enum" means a short text column limited to the values listed.

### project

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| name | String | Shown to the creator | Not null |
| created_at | DateTime | | Not null |
| removed_at | DateTime | | Nullable |

A project has no kind of work: it may hold the content of several kinds at once, each in the tables of its kind ([ADR-0033](adr/0033-a-project-has-no-kind-of-work.md)).

Removing a project marks the project alone. Its assets and other content are not marked: they are out of reach while the project is removed and return with it.

### character

A figure used in several projects, with assets of its own (FR-1.5). A character is not tied to projects by a record: its assets are offered to every project.

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| name | String | | Not null |
| created_at | DateTime | | Not null |
| removed_at | DateTime | | Nullable |

### licence

One recorded statement of terms, shared by every module, model and asset that carries it (ADR-0015 decision 4).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| spdx_id | String | SPDX identifier, when one exists | Nullable |
| name | String | Name of the licence when there is no SPDX identifier | Nullable |
| text_location | String | Where the text of the licence is | Nullable |
| commercial_use | Enum | `allowed`, `forbidden`, `conditional`, `unknown` | Not null, default `unknown` |
| attribution | Enum | `required`, `not_required`, `unknown` | Not null, default `unknown` |
| other_conditions | Text | Any further condition as recorded, such as a limit on revenue | Nullable |
| entered_by | Enum | `module`, `download`, `creator`: where the record came from | Not null |

Where the conditions come from (ADR-0015 follow-up): a module declares the terms of its engine and of the models it ships with; a download started from the interface records the terms shown before it (FR-7.11); the creator enters them when importing a file (FR-1.10). An item with no record is reported as not known, never as free of conditions.

### module

A module the tool has found (FR-1.9 lists modules among what went into an asset).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| name | String | As the module declares it | Not null |
| version | String | As the module declares it | Not null |
| folder | String | Path of the module's folder | Not null |
| licence_id | Uuid | Licence of the module code | Foreign key to `licence` |
| engine_licence_id | Uuid | Licence of the engine it runs | Foreign key to `licence`, nullable |
| protocol_version | String | The protocol version its declaration states | Not null |
| declaration_sha256 | String | Hash of `module.json` when it was read | Not null |
| interpreter_path | String | An existing interpreter the creator named, for a module whose environment is not built by uv | Nullable |
| settings | JSON | The values the creator set on this computer for the declaration's `settings`, such as the folder of the engine ([15](15-module-protocol.md) section 2) | Nullable |
| environment_built_at | DateTime | When `uv sync --locked` last succeeded for this version; an environment without it is not used (15 section 3) | Nullable |

One row per `name` and `version`, unique together, so that a generation keeps the version that made it (FR-1.2); a new version of a module adds a row. The new row takes the settings and the interpreter of the previous version where they are still valid against the new declaration, so that the creator does not enter them again. The functions a module provides, its parameters and its needs are read from its declaration, `module.json`, as [15 Module Protocol](15-module-protocol.md) defines.

### module_memory

Graphics memory and system memory measured while a module ran alone, which replace the figures of its declaration when the scheduler gives budgets ([ADR-0017](adr/0017-graphics-memory-sharing.md) decisions 1 and 7).

| Field | Type | Description | Constraints |
|---|---|---|---|
| module_id | Uuid | | Foreign key to `module`; primary key with `mode` |
| mode | String | A way of running from the declaration's `modes` | Not null |
| graphics_memory | Integer | MiB | Nullable |
| system_memory | Integer | MiB | Nullable |
| measured_at | DateTime | | Not null |

### function_default

The module that runs a function where several modules can ([ADR-0026](adr/0026-choosing-the-module-for-a-step.md) decisions 4 and 5).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| function | String | Identifier of the function, such as `speech_synthesis` | Not null |
| project_id | Uuid | Null for the tool's default; set for a project's | Foreign key to `project`, nullable; unique with `function`, with a partial unique index on `function` where `project_id` is null, since SQLite treats nulls as distinct in a unique constraint |
| module_name | String | The module's `name`; the installed version with that name runs | Not null |

### asset

Every piece of content the tool holds (FR-1.2). An output is one row and, unless it is held as records, one file or, for a model of several files, one folder in the data folder; neither is changed afterwards (FR-1.4, ADR-0006 decision 5, [ADR-0027](adr/0027-assets-held-as-folders.md)).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | Also the name of the asset's file or folder in the data folder | Primary key |
| kind | Enum | `text`, `audio`, `image`, `video`, `model`, `other` | Not null |
| held_as | Enum | `file`: one file; `folder`: one folder, whose files the asset's format names, for a model of several files (ADR-0027); `records`: rows of the tables of a kind of work, for content edited in place | Not null |
| scope | Enum | `global`, `project`, `character` (FR-1.5) | Not null |
| project_id | Uuid | When the scope is `project` | Foreign key to `project`, nullable |
| character_id | Uuid | When the scope is `character` | Foreign key to `character`, nullable |
| name | String | Shown to the creator | Not null |
| description | Text | What an assistant receives for a protected asset (FR-1.3) | Nullable |
| path | String | Of the file, or of the folder when `held_as` is `folder`, relative to the data folder (section 6) | Null when `held_as` is `records` |
| extension | String | File name extension | Null when `held_as` is `folder` or `records` |
| size | Integer | Bytes; for a folder, the sum of its files | Nullable |
| sha256 | String | Hash of the file; for an asset held as a folder, the hash of the listing of its files that ADR-0027 decision 4 defines | Null when `held_as` is `records` |
| protected | Boolean | Never leaves the machine (FR-1.3) | Not null, default false |
| removed_at | DateTime | Removing sets this; the path is never used again (ADR-0006 decision 5) | Nullable |
| purged_at | DateTime | When the asset's file or folder was deleted for good while its row was kept, because another asset was made from it (section 9) | Nullable |
| source | Text | Where it came from: an address, a person, a file name at import | Nullable |
| licence_id | Uuid | | Foreign key to `licence`, nullable |
| digital_source_type | String | IPTC term, for generated content | Nullable |
| created_at | DateTime | | Not null |

The scope fields are checked together: `project_id` is set exactly when the scope is `project`, and `character_id` exactly when it is `character`.

### asset_source_link

What an asset was made from (FR-1.2, FR-1.9): a model, a reference recording, a LoRA, a source image, a data set, or the edited content an output came from.

| Field | Type | Description | Constraints |
|---|---|---|---|
| asset_id | Uuid | The asset made | Foreign key to `asset`; primary key with `source_asset_id` and `role` |
| source_asset_id | Uuid | An asset that went into it | Foreign key to `asset` |
| role | String | What the source was used as, such as `model`, `reference`, `source`, `dataset` | Not null |
| content_revision | Integer | For a source held as records: the action after which the content was output | Nullable |

### model

The format of an asset whose kind is `model`, which decides the modules that can load it ([ADR-0026](adr/0026-choosing-the-module-for-a-step.md) decisions 1 and 2).

| Field | Type | Description | Constraints |
|---|---|---|---|
| asset_id | Uuid | | Primary key, foreign key to `asset` |
| format | String | A model format named as [15 Module Protocol](15-module-protocol.md) section 11 defines, such as `gpt-sovits-v2` | Not null |

### generation

How a generated asset was made (FR-1.2): enough to generate it again with the same settings.

| Field | Type | Description | Constraints |
|---|---|---|---|
| asset_id | Uuid | | Primary key, foreign key to `asset` |
| module_id | Uuid | | Foreign key to `module` |
| function | String | The function the step named, such as speech synthesis | Not null |
| settings | JSON | Parameters sent to the module | Not null |
| seed | Integer | | Nullable |
| returned | JSON | What the module stated about its output, such as frame rate or sample rate ([ADR-0021](adr/0021-video-generation-engines-feasibility.md) decision 7) | Nullable |

The models and other assets used are rows of `asset_source_link`.

### tag and asset_tag

Tags for searching (FR-1.7). `tag` has `id` and a unique `name`; `asset_tag` pairs `asset_id` with `tag_id`. A tag exists while an asset carries it: it is created when first used and its row is deleted with its last use.

Where an asset is used (FR-1.7) is not stored separately. It is found from three places, and the works that use an asset are the projects these lead to:

- `asset_source_link`: the assets made from it, and through each of them its project;
- `candidate`: the segments it is a candidate of, with whether it is selected, and through each segment its project;
- the tables of a kind of work that refer to assets, such as the clips of a timeline. Each kind of work lists those columns in its design, so that this lookup and the check before deleting for good (section 9) cover them.

### group, group_project and group_asset

Groups the creator names, to arrange projects and assets their own way (FR-1.11). A group only arranges: it changes neither the scope of an asset nor which assets a project can use.

| Table | Fields |
|---|---|
| group | `id`; `name`, unique; `created_at` |
| group_project | `group_id` and `project_id`, together the primary key |
| group_asset | `group_id` and `asset_id`, together the primary key |

- One group holds projects and assets alike, and a project or an asset can be in several groups. Groups are not nested.
- Deleting a group deletes its rows here and leaves its projects and assets as they are. Since nothing but the arrangement is lost, a group is not marked as removed: the deletion takes effect at once and is reversed with undo (section 10).
- A tag is a word on an asset to search by; a group is a named set that is browsed, and the only one of the two that holds projects.

### setting

The settings the creator changes in the interface, apart from those of a module, which are kept with the module ([11 Configuration](11-config.md) section 1).

| Field | Type | Description | Constraints |
|---|---|---|---|
| key | String | Name of the setting, in snake case | Primary key |
| value | JSON | | Not null |

A setting with no row has its default, which 11 lists. The first is `removal_period_days`.

### segment

What a step works on and checks (ADR-0025 decision 2).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| project_id | Uuid | | Foreign key to `project`, not null |
| step | String | The kind of step that produces its candidates, such as `speech`, `section-output`, `image` | Not null |
| created_at | DateTime | | Not null |

A row of a table of a kind of work that is worked on in a step refers to its segment, one to one.

### candidate

| Field | Type | Description | Constraints |
|---|---|---|---|
| segment_id | Uuid | | Foreign key to `segment`; primary key with `asset_id` |
| asset_id | Uuid | | Foreign key to `asset` |
| inputs_hash | String | Hash of the inputs it was made from (ADR-0025 decision 6) | Nullable for an imported candidate |
| subtask_id | Uuid | The subtask that produced it | Foreign key to `subtask`, nullable |
| created_at | DateTime | | Not null |

### selection

Which candidates are chosen, kept apart from the candidates (FR-1.4, FR-1.6).

| Field | Type | Description | Constraints |
|---|---|---|---|
| segment_id | Uuid | | Primary key with `position`; foreign key to `segment` |
| position | Integer | 1 is the selected candidate; further positions record a ranking | ≥ 1 |
| asset_id | Uuid | | Foreign key to `candidate` with `segment_id`; unique with `segment_id` |
| chosen_at | DateTime | | Not null |

### review and segment_mark

`review` has one row per segment that has been checked: `segment_id` (primary key), `passed` (Boolean) and `passed_at`. `segment_mark` holds the markers and notes of a segment (FR-3.2): `id`, `segment_id`, `start` and `end` in flicks when the mark covers a stretch of the selected candidate, and `text`.

### segment_dependency

| Field | Type | Description | Constraints |
|---|---|---|---|
| segment_id | Uuid | The segment that uses another's selection | Foreign key to `segment`; primary key with `depends_on` |
| depends_on | Uuid | | Foreign key to `segment` |

### task, subtask and progress_event

From [ADR-0005](adr/0005-job-scheduling.md) and [ADR-0017](adr/0017-graphics-memory-sharing.md).

| Table | Fields |
|---|---|
| task | `id`; `project_id` (nullable: the task list spans projects, FR-7.6); `operation` that created it; `kind`, the kind of work, which names the routine that runs its subtasks ([04](04-architecture.md) section 4.1); `function`, the module function it needs (nullable: an installation or an output by FFmpeg needs none); `module_id` of the module chosen when it first ran (nullable); `summary` for showing it in a list: what it is about, as for `action` (JSON); `state`: `waiting`, `running`, `finished`, `cancelled`, `failed`; `reason` it was cancelled or stopped by the tool (nullable); `position`, its place in the one order of tasks (04 section 4.2), a number set after the last task when it is created; `placed_by_creator` (Boolean, default false); `passed_over_since`, when the scheduler first took a later task before it (nullable); `cleared_at`, when the creator took it out of the list (nullable); `created_at`, `started_at`, `ended_at` |
| task_dependency | `task_id`; `depends_on`, a task whose result it waits for (ADR-0017 decision 5); primary key of both |
| subtask | `id`; `task_id`; `ordinal`; `segment_id` (nullable); `input`, what the routine of the task's kind needs to run it (JSON); `state` as for a task; `attempts`, how often it was started; `asset_id` of its result once the file is written (nullable); `error` of a failed subtask, with the error's `code` and `message` as the module or the backend gave them (JSON, nullable); `started_at`, `ended_at` (nullable) |
| progress_event | `id`, an increasing integer that a reconnecting browser sends back; `task_id`; `subtask_id` (nullable); `kind`: `task`, `step` or `log`; `payload` (JSON; 04 section 4.5); `created_at`. Rows are deleted an hour after their task ends |

`position` was nullable and set only by the creator until 2026-12-10; a place for every task, with a mark for those the creator moved, lets the list and the scheduler read one order ([F02](features/02-tasks-and-system-resources.md) section 2.2). The settings of a generation are not in `subtask.input` alone: the routine records them with the asset it makes (`generation`), which is what generating again reads.

### action

The record of every operation that makes a change: its origin (FR-7.3) and, for an edit, what undo and redo need (FR-7.8). How the rows are used is in [section 10](#10-undo-and-redo).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Integer | Increasing; also the content revision that `asset_source_link` refers to | Primary key |
| project_id | Uuid | The project whose content the action changed. Null for an action on anything outside a project: a project's own record, a global asset, a character and its assets, a group, a licence, a setting | Foreign key to `project`, nullable |
| operation | String | Name of the operation | Not null |
| origin | Enum | `screen`, `assistant`, and `backend` for what the tool does by itself, such as deleting removed content when its period ends | Not null |
| assistant_note | String | The name an assistant reports, kept unverified ([ADR-0007](adr/0007-assistant-interface.md) decision 5) | Nullable |
| summary | JSON | What the action was about, for showing it in a list: the resource, and the identifiers and names of up to a few of the records it changed with their count | Not null |
| changes | JSON | For an edit: the values it replaced and the values it set, by record (section 10). Null for an action that undo does not cover | Nullable |
| undone | Boolean | | Not null, default false |
| applies_to | Integer | For the action of undoing or redoing: the action that was undone or redone | Foreign key to `action`, nullable |
| created_at | DateTime | | Not null |

## 4. Relationships

```mermaid
erDiagram
    project ||--o{ asset : "scope project"
    character ||--o{ asset : "scope character"
    licence ||--o{ asset : ""
    licence ||--o{ module : ""
    module ||--o{ module_memory : "measured"
    project ||--o{ function_default : "overrides"
    asset ||--o| model : "format"
    asset ||--o{ asset_source_link : "made from"
    asset ||--o| generation : ""
    module ||--o{ generation : ""
    project ||--o{ segment : ""
    segment ||--o{ candidate : ""
    asset ||--o{ candidate : ""
    segment ||--o{ selection : ""
    segment ||--o| review : ""
    segment ||--o{ segment_mark : ""
    segment ||--o{ segment_dependency : "depends on"
    task ||--o{ subtask : ""
    task ||--o{ task_dependency : "waits for"
    subtask ||--o| candidate : "produces"
    task ||--o{ progress_event : ""
    project ||--o{ action : ""
    asset ||--o{ asset_tag : ""
    tag ||--o{ asset_tag : ""
    group ||--o{ group_project : ""
    project ||--o{ group_project : ""
    group ||--o{ group_asset : ""
    asset ||--o{ group_asset : ""
```

## 5. How a kind of work adds its tables

1. **Content goes in tables of the kind of work.** Fields that only one kind of work needs are never added to the core tables. The tables of a kind of work are named with a common prefix, such as `manuscript_`.
2. **Edited content belongs to an asset.** Content edited in place, such as a manuscript, has one `asset` row with `held_as` set to `records`, and its rows refer to that asset. An output of it records the asset and the action after which it was written (`asset_source_link.content_revision`).
3. **What a step works on refers to a segment.** A row that has candidates, such as a sentence, refers to its own segment. The step lists, in its subsystem's design, which inputs enter the hash of its candidates.
4. **Dependencies are rows of `segment_dependency`**, so that the same comparison finds what needs redoing downstream.
5. **Every change goes through an operation**, which writes the `action` row and, for an edit, the `changes` that undo uses (section 10).

For the audiobook, the manuscript is an asset held as records; its rows are sentences, each with a segment for its speech; a section to be output is a segment that depends on the segments of its sentences. The columns of these tables are designed with the subsystems of manuscript import and speech generation.

## 6. Data folder

| Path in the data folder | Holds | Basis |
|---|---|---|
| `nagiflow.db` | The database, with its write-ahead log beside it | ADR-0006 decision 1 |
| `assets/<year>-<month>/` | The assets created in that month in UTC, such as `assets/2026-12/`: `<id>.<extension>` for an asset held as a file, and a folder `<id>/` with the files its format names for an asset held as a folder | ADR-0006 decision 3, ADR-0027 decisions 1 and 2 |
| `uploads/` | Files received from the browser that no asset has taken yet, each named by an identifier; emptied of what is left over when the backend starts | [ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md) decisions 1 and 2 |
| `unclaimed/` | Files found under `assets/` at a start that no row refers to, kept for the period of removed content and then deleted | ADR-0032 decision 4 |
| `backups/` | Copies made by the tool's backup, and the copy of the database made before a migration | ADR-0006 decisions 2 and 7 |
| `logs/` | The backend's log, kept in a few files of limited size that replace the oldest; and `logs/modules/`, one file per start of a module with what it wrote to standard error, of which the latest few per module are kept | [04](04-architecture.md) section 6 |

Assets are grouped by the month they were created, in one level, so that a folder holds what one month makes: creating files slows down in a folder of 300,000 or more entries whose names begin alike on a volume that generates 8.3 short names, as the system volume does, and programs that list a folder slow down well before NTFS does (ADR-0027). An asset's file or folder never moves when its asset changes scope or project. Nothing derived from an asset, such as waveform peaks, is put in the folder of an asset held as a folder. The extension is kept because FFmpeg and the browser recognise files by it. With an identifier of 36 characters, the path of an asset's file inside the data folder is 52 characters plus its extension, well within the 260 characters Windows allows by default (ADR-0006).

The data folder has to be on a local disk; the tool warns when it is inside a folder synchronised to a cloud service or on a network drive (ADR-0006 decision 7). At a start the backend asks Windows for the type of the folder's drive ([GetDriveTypeW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdrivetypew), which reports a network drive as `DRIVE_REMOTE`) and whether the folder is under a sync root registered with the Cloud Files API ([CfGetSyncRootInfoByPath](https://learn.microsoft.com/en-us/windows/win32/api/cfapi/nf-cfapi-cfgetsyncrootinfobypath)). The warning is written to the log and shown in the settings of the tool. A synchronising program that registers no sync root is not recognised; which programs register one was not found in their documentation on 2026-12-08.

## 7. Migrations

Every change of schema is an Alembic migration, applied at startup after the database is backed up through SQLite's backup interface (ADR-0006 decision 2). Because SQLite supports few forms of `ALTER`, migrations use Alembic's batch mode, which rebuilds a table by copying it. A format with its own version, such as the timeline (ADR-0018 decision 3), converts older data when it is read.

## 8. Files exchanged with other programs

| File | Defined in |
|---|---|
| A manuscript's table as CSV | [ADR-0009](adr/0009-manuscript-import.md); columns with the manuscript subsystem; `start`, `end`, `speaker`, `text` when it carries times and speakers ([ADR-0014](adr/0014-speaker-diarization.md) decision 8) |
| A module's declaration, `module.json`, and its messages | [15 Module Protocol](15-module-protocol.md) |
| A project package | ZIP laid out as BagIt (ADR-0006 decision 8); details when FR-7.10 is scheduled |
| Subtitle files | SRT and WebVTT ([ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md)) |
| Timeline export | OpenTimelineIO (ADR-0018 decision 4) |

## 9. Removing, restoring and deleting for good

Removing is kept reversible, and what was removed is deleted for good after a period, so that almost nothing the creator or an assistant does loses work ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md)). Which deletions ask for confirmation is in [06 API Spec](06-api.md) section 2.1; this section states what happens to the records.

| Step | What changes |
|---|---|
| Removing a project, a character or an asset | Its `removed_at` is set to the time. Its files and every other record stay. A candidate is removed by removing its asset |
| Restoring | `removed_at` is cleared |
| The end of the period | An item whose `removed_at` is older than the setting `removal_period_days` is deleted for good by the backend. The setting is 30 unless the creator changes it, and null switches this off ([11 Configuration](11-config.md)) |
| Deleting for good before the period ends | The same deletion, started by the creator or an assistant for chosen removed items |

Only what is removed can be deleted for good; nothing goes from use to gone in one step.

**An asset deleted for good** loses its file or folder. What happens to its row depends on whether a kept record refers to it:

- When no kept record refers to it, the row goes, with its tags, its places in groups, and its rows in `model`, `generation` and `asset_source_link`. An asset held as records also loses its rows in the tables of its kind of work.
- When a kept asset was made from it, or a kept row of a kind of work refers to it, the row stays with `purged_at` set, together with its `licence`, `source`, `model`, `generation` and its own rows of `asset_source_link`, so that what the kept asset was made from can still be listed with its source and licence (FR-1.9). Its tags and its places in groups go.
- A row with `purged_at` appears in no list and cannot be restored. It is shown only where a kept record refers to it, marked as deleted, and it goes when the last such record goes.

**A project or a character deleted for good** loses everything that belongs to it: its assets by the rule above, its segments with their candidates, selections, reviews, marks and dependencies, its tasks, its rows of `function_default`, its places in groups and its `action` rows. One case is treated differently, as the project owner ruled on 2026-12-08: an asset of it that was not itself removed, and that a record outside it refers to, is kept whole and becomes a global asset, so that another project that uses it does not lose it.

The order in which records and files are deleted, and what a start of the backend does with a deletion that was interrupted, are in [ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md).

## 10. Undo and redo

Each edit is recorded with the values it replaced, so that the creator can take back several steps in a row, including after a restart (FR-7.8, [ADR-0006](adr/0006-project-and-asset-storage.md) decision 6).

| Rule | Value |
|---|---|
| Lines of undo | One for each project, holding the actions with that `project_id`; and one for everything outside a project, holding the actions whose `project_id` is null. The undo control of the interface acts on the line of the screen it is on |
| What a line covers | Operations that edit: changing a name, a description, tags, a scope, a source, a licence, the mark of not leaving the machine, the groups of a project or an asset; creating, renaming and deleting a group; removing and restoring. A later subsystem adds its editing operations |
| What it does not cover | Creating a project or a character and importing an asset, which are taken back by removing; deleting for good; generation (FR-7.8); a change of a setting. Their `action` rows have no `changes` |
| Whose actions | An action that came through the assistant interface is on the same line as the creator's and is undone the same way |

**`changes`** is a list with one entry for each record the action changed: its `resource`, the plural noun of [06](06-api.md) section 2; its `id`; `before`, the members it replaced with their earlier values; and `after`, the same members with the values it set. A set of tags or groups is written as the whole list. For a record the action created, `before` is null and `after` holds the whole record; for one it deleted, the reverse. One action can change several records, such as tags added to many assets at once, and is undone as one step.

**Undoing** takes the newest action of the line that has `changes` and is not undone, sets the `before` values, and marks it as undone. **Redoing** takes the oldest undone action that is newer than the newest action with `changes` that is not undone, sets the `after` values and clears the mark. A new edit therefore ends the redoing of what was undone before it, without anything being stored: "if they choose a new command after undoing some, everything in the list after the current command is discarded" ([Game Programming Patterns: Command](https://gameprogrammingpatterns.com/command.html)).

- Undoing and redoing are operations themselves. Each writes an `action` row with its origin and with `applies_to`, and without `changes`, so that it is recorded who took a step back and the lines are not affected.
- A member is set back only when its present value is the one the action set. A member that was changed since, for instance through the other line after an asset moved to another scope, is left as it is, and the answer names it. The step still counts as undone.
- When content is deleted for good, the entries of `changes` that refer to it are taken out, and an action left with none loses its `changes`.
- The rows are kept without a limit. The number was not measured; it is revisited when the table's size shows in the time of a backup or a query.

## 11. Tables of projects and assets

The tables this subsystem creates, with the constraints and indexes beyond those in section 3. The other tables of the core are created by the subsystem that first writes them: `module`, `module_memory`, `function_default`, `task`, `subtask` and `progress_event` with tasks and scheduling, and `generation`, `segment` and the tables around it with speech generation and review.

Names of constraints and indexes follow the convention Alembic's guide gives, set on the metadata ([The Importance of Naming Constraints](https://alembic.sqlalchemy.org/en/latest/naming.html)):

| Kind | Name |
|---|---|
| Primary key | `pk_<table>` |
| Foreign key | `fk_<table>_<column>_<referred table>` |
| Unique | `uq_<table>_<column>` |
| Check | `ck_<table>_<name of the rule>` |
| Index | `ix_<table>_<column>` |

A foreign key refuses the deletion of the row it refers to, except where the table below says the row goes with it.

| Table | Constraints | Indexes |
|---|---|---|
| project | `name` is not empty | `removed_at`, for rows where it is set |
| character | `name` is not empty | `removed_at`, for rows where it is set |
| licence | At least one of `spdx_id` and `name` is set | `spdx_id` |
| asset | `name` is not empty. `project_id` is set exactly when `scope` is `project`, and `character_id` exactly when it is `character`. `path` and `sha256` are null exactly when `held_as` is `records`; `extension` is set exactly when `held_as` is `file`. `path` is unique. `purged_at` is set only when `removed_at` is | `project_id`; `character_id`; `licence_id`; `removed_at`, for rows where it is set; `name` |
| asset_source_link | An asset is not its own source. The rows go with the asset made | `source_asset_id` |
| model | The row goes with its asset | — |
| tag | `name` is unique and not empty | — |
| asset_tag | The rows go with the asset and with the tag | `tag_id` |
| group | `name` is unique and not empty | — |
| group_project, group_asset | The rows go with the group and with the project or asset | `project_id`; `asset_id` |
| setting | — | — |
| action | `applies_to` refers to an earlier action | `project_id` with `id` |

- A list in order of creation reads the rows by `id`: an identifier of UUID version 7 begins with its time, and its stored form of 32 hexadecimal characters sorts the same way, so the primary key serves as the index and as the position a page continues from ([06](06-api.md) section 4).
- A search by part of a name is a `LIKE` with the text between wildcards, which SQLite matches without regard to case for ASCII letters only. Full-text search was not used: the tokenizer of SQLite's FTS5 that matches parts of words finds nothing for a query "of fewer than 3 unicode characters" ([FTS5](https://sqlite.org/fts5.html#the_trigram_tokenizer)), and a search for a Chinese name is often two characters. Immich, InvokeAI and ComfyUI search names the same way, as read on 2026-12-08. The index on `name` serves sorting, not this search; the time of the search is measured with the code on a table of several hundred thousand rows.
- `group` is a reserved word of SQL, which SQLAlchemy quotes; a statement written by hand in a migration has to quote it too.

## 12. Tables of the manuscript and its speech

Designed on 2026-12-10 with the subsystems of manuscript import and of speech generation and review; the screens are in [F04](features/04-manuscript.md) and [F05](features/05-speech-generation-and-review.md). They follow section 5: a manuscript is an asset held as records, and each sentence has a segment for its speech. Every table has `id` (Uuid, primary key) unless a primary key is named.

### manuscript

One per manuscript; a project may have several.

| Field | Type | Description | Constraints |
|---|---|---|---|
| asset_id | Uuid | The asset that is this manuscript; its name, project and removal are the asset's | Foreign key to `asset`, unique |
| quoted_terminator_ends | Boolean | Whether a sentence terminator inside quotation marks ends a sentence ([ADR-0009](adr/0009-manuscript-import.md) decision 6) | Not null, default true |
| ellipsis_ends | Boolean | Whether an ellipsis ends a sentence | Not null, default false |
| text_voice_id | Uuid | The voice of body text (F05 section 2.2) | Foreign key to `speech_voice`, nullable |
| title_voice_id | Uuid | The voice of headings | Foreign key to `speech_voice`, nullable |
| reading_notation | Enum | `zhuyin` or `pinyin`: how readings are shown | Not null, default `zhuyin` |
| pause_clause, pause_sentence, pause_paragraph, pause_title | Float | Seconds of silence after a sentence that ends a clause, after a sentence, after a paragraph, and around a heading ([F06](features/06-joining-and-audio-output.md) section 2.1) | Not null, defaults 0.3, 0.5, 0.9, 1.2 |
| lead_in, tail | Float | Seconds of silence at the start and the end of an output file | Not null, defaults 0.5, 1 |
| output_format | String | `m4a`, `mp3`, `flac` or `wav` | Not null, default `m4a` |
| output_channels | Integer | 1 or 2 | Not null, default 1 |
| book_title, author, narrator | String | Tags of the outputs; `book_title` null takes the asset's name | Nullable |
| cover_asset_id | Uuid | The cover image | Foreign key to `asset`, nullable |
| book_segment_id | Uuid | The segment of the whole book as one file (FR-3.11) | Foreign key to `segment`, nullable |

### manuscript_source

A file the manuscript was made from, so that a sentence can name its place in the original (FR-2.1).

| Field | Type | Description | Constraints |
|---|---|---|---|
| manuscript_id | Uuid | | Foreign key to `manuscript`, not null |
| asset_id | Uuid | The imported file | Foreign key to `asset`, not null |
| ordinal | Integer | Its place in the order of joining | Unique with `manuscript_id` |
| converter | String | `docx`, `pdf`, `text` or `csv`, and its version, so that a later change of a converter can be told from the result | Not null |
| choices | JSON | What the creator chose at import, such as `tracked_changes`: `accepted` or `rejected` | Nullable |
| imported_at | DateTime | | Not null |

### manuscript_part

A chapter or a section. A part without parts under it is what is joined and output as one file.

| Field | Type | Description | Constraints |
|---|---|---|---|
| manuscript_id | Uuid | | Foreign key to `manuscript`, not null |
| parent_id | Uuid | The chapter of a section; null for a chapter | Foreign key to `manuscript_part`, nullable |
| position | Float | Its place among the parts of the same parent | Not null |
| title | String | Shown in the contents. For a part whose heading is a sentence, the text of that sentence | Not null |
| segment_id | Uuid | The segment of its output, made by the subsystem of joining and output | Foreign key to `segment`, nullable |

### manuscript_sentence

| Field | Type | Description | Constraints |
|---|---|---|---|
| manuscript_id | Uuid | | Foreign key to `manuscript`, not null |
| part_id | Uuid | | Foreign key to `manuscript_part`, not null |
| position | Float | Its place among the sentences of its part; a sentence put between two takes a value between theirs | Not null; indexed with `part_id` |
| starts_paragraph | Boolean | True on the first sentence of a paragraph | Not null |
| kind | Enum | `title`, the heading of its part, or `text` | Not null |
| text | String | The sentence. As imported unless the creator changed it | Not null |
| imported_text | String | The text as imported, set when the creator first changes `text` | Nullable |
| source_id | Uuid | The file it came from | Foreign key to `manuscript_source`; null for a sentence added by hand |
| source_place | JSON | Where in the file: for docx the paragraph and the characters within it, for PDF the page and the characters, for CSV the row | Nullable |
| annotations | JSON | What the original carried beside the text: each with the characters concerned, a `kind` of `ruby` or `footnote`, and the content (ADR-0009 decision 3) | Nullable |
| start, end | Integer | Flicks in the recording, for a manuscript made from a recording ([ADR-0014](adr/0014-speaker-diarization.md) decision 8) | Nullable |
| speaker | String | The speaker's label, for the same | Nullable |
| segment_id | Uuid | The segment of its speech | Foreign key to `segment`, unique, not null |
| spoken_text | String | The text sent to the engine where it differs from `text` (FR-3.2) | Nullable |
| voice_id | Uuid | Its own voice | Foreign key to `speech_voice`, nullable |
| speed | Float | Its own speed | Nullable |
| pause_after | Float | Seconds of silence after it when its part is joined; null takes the rule of the subsystem of joining | Nullable |
| gain_db | Float | Change of its volume when its part is joined | Nullable |
| revision | Integer | Raised by every change, so that a save made from an older state is refused | Not null, default 0 |

The number of a sentence in the book is counted from the order of parts and positions and is not stored. A sentence removed by the creator is deleted with its segment's review and marks; its takes stay as assets of the project, and undo restores the row from the action's `changes` (section 10).

### manuscript_flag

Something the creator or an assistant noted as wrong in the original (FR-2.1).

| Field | Type | Description | Constraints |
|---|---|---|---|
| sentence_id | Uuid | | Foreign key to `manuscript_sentence`, not null |
| start, length | Integer | The characters of `text` concerned | Nullable |
| note | String | Such as the character that was meant | Not null |
| created_at | DateTime | | Not null |

### speech_voice

What a sentence is spoken with (F05 section 2.2).

| Field | Type | Description | Constraints |
|---|---|---|---|
| manuscript_id | Uuid | | Foreign key to `manuscript`, not null |
| name | String | | Not null; unique with `manuscript_id` |
| model_asset_id | Uuid | The voice model; null for a module that brings its own ([ADR-0026](adr/0026-choosing-the-module-for-a-step.md) decision 4) | Foreign key to `asset`, nullable |
| reference_asset_id | Uuid | The reference recording | Foreign key to `asset`, nullable |
| reference_text | String | What is said in the reference recording | Nullable |
| language | String | A BCP 47 tag | Not null |
| speed | Float | | Not null, default 1 |
| module_name | String | Set when the creator fixed the module; null follows the default of the function | Nullable |
| parameters | JSON | The module's further parameters, valid against its schema | Nullable |

### reading_rule

A reading decided for the whole manuscript (FR-3.3).

| Field | Type | Description | Constraints |
|---|---|---|---|
| manuscript_id | Uuid | | Foreign key to `manuscript`, not null |
| phrase | String | The characters it applies to | Not null; unique with `manuscript_id` |
| kind | Enum | `reading`: one character of the phrase is read as given; `alias`: other text is sent in place of the phrase | Not null |
| offset | Integer | For `reading`: which character of the phrase, from 0 | Nullable |
| value | String | The reading, as F05 section 4 spells it, or the text to send | Not null |

### sentence_reading

A reading set on one sentence, which wins over a rule.

| Field | Type | Description | Constraints |
|---|---|---|---|
| sentence_id | Uuid | | Foreign key to `manuscript_sentence`; primary key with `position` |
| position | Integer | The character of the text sent to the engine, from 0 | |
| character | String | The character there, so that a reading left behind by a change of the text is recognised and dropped | Not null |
| reading | String | | Not null |

### mark_kind

The creator's own marks (F05 section 2.4). `segment_mark` gains `kind_id`, a foreign key to `mark_kind`, nullable for a note without a mark.

| Field | Type | Description | Constraints |
|---|---|---|---|
| project_id | Uuid | | Foreign key to `project`, not null |
| name | String | | Not null; unique with `project_id` |
| colour | String | One of the interface's named colours | Not null |

### audio_peaks

The outline of a piece of audio, kept so that the browser draws a waveform without the file ([ADR-0013](adr/0013-waveform-and-playback.md) decision 4).

| Field | Type | Description | Constraints |
|---|---|---|---|
| asset_id | Uuid | | Primary key; foreign key to `asset` |
| points_per_second | Integer | 100 | Not null |
| data | Binary | For each point the lowest and the highest sample of the first channel, as two signed 8-bit values | Not null |

**What needs generating.** A sentence's inputs are hashed as F05 section 4 lists them; the hash is recorded on each candidate (`candidate.inputs_hash`), and a sentence needs generating when it has no selected candidate or the hash of its inputs as they stand differs from its selected candidate's. The comparison is made when sentences are listed; no flag is stored (ADR-0025 decision 6).

**Passed.** `review.passed` on a sentence's segment is the creator's pass. It is shown only while the sentence does not need generating; the row is kept, so that passing again after a change is one key.

**The output of a part.** A part without parts under it has a segment of the step `section-output`, made when the part is first listed for output, with a row of `segment_dependency` for each of its sentences' segments. Its candidates are the files output; `review.passed` on it is the creator's confirmation of the section; an output is out of date when the hash of F06 section 4 differs from its selected candidate's. What was measured on a file is kept in `generation.returned` under `loudness`: the integrated loudness, the true peak, the gain applied and whether a limiter was used.

**The checks of a take** (ADR-0012 decision 7) are kept in `generation.returned` with what the module stated, under `checks`: the names of the checks that failed and the measured values.
