# 05 Data Model & Storage

> Doc ID: NF-05

This document defines the records every subsystem builds on: projects, assets and their provenance, segments with their candidates and selections, tasks, and the record of actions. It also sets the rules for how a kind of work adds its own tables, so that each subsystem designs its data on the same core. The structure follows [ADR-0025](adr/0025-shared-structure-of-the-flows.md); [04 System Architecture](04-architecture.md) shows how the flows use it.

The tables of each kind of work (the rows of a manuscript, the clips of a timeline, presets) are designed with their subsystem and added here then. This version, of 2026-12-05, holds the core.

## 1. Storage choice

One SQLite database holds the records of the whole installation, in write-ahead log mode with foreign keys switched on; asset files are kept in a data folder separate from the program ([ADR-0006](adr/0006-project-and-asset-storage.md)). The backend reads and writes through SQLAlchemy and changes the schema with Alembic. At startup the tool refuses a SQLite library older than 3.51.3 unless it is 3.44.6 or 3.50.7 or a later release of those lines (ADR-0006 decision 1, [ADR-0024](adr/0024-python-version-of-the-backend.md)).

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

The flick is a unit, not a dependency: no code of the project that defined it is used.

## 3. Schema of the core

Types are those of SQLAlchemy. "Enum" means a short text column limited to the values listed.

### project

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| name | String | Shown to the creator | Not null |
| created_at | DateTime | | Not null |

### character

A figure used in several projects, with assets of its own (FR-1.5).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | | Primary key |
| name | String | | Not null |
| created_at | DateTime | | Not null |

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

Every piece of content the tool holds (FR-1.2). An output is one row and, unless it is held as records, one folder of its own in the data folder; neither is changed afterwards (FR-1.4, ADR-0006 decision 5, [ADR-0027](adr/0027-assets-held-as-folders.md)).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Uuid | Also the name of the asset's folder in the data folder, and of its file when it is held as a file | Primary key |
| kind | Enum | `text`, `audio`, `image`, `video`, `model`, `other` | Not null |
| held_as | Enum | `file`: the one file in the asset's folder; `folder`: the asset's folder as a whole, whose files the asset's format names, for a model of several files (ADR-0027); `records`: rows of the tables of a kind of work, for content edited in place | Not null |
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
| removed | Boolean | Removing changes this; the path is never used again (ADR-0006 decision 5) | Not null, default false |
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

Tags for searching (FR-1.7). `tag` has `id` and a unique `name`; `asset_tag` pairs `asset_id` with `tag_id`. Where an asset is used is found from `asset_source_link`, `candidate` and the tables of each kind of work that refer to assets; it is not stored separately.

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
| task | `id`; `project_id` (nullable: the task list spans projects, FR-7.6); `operation` that created it; `state`: `waiting`, `running`, `finished`, `cancelled`, `failed`; `position` set by the creator (nullable); `created_at`, `started_at`, `ended_at` |
| subtask | `id`; `task_id`; `ordinal`; `segment_id` (nullable); `state` as for a task; `asset_id` of its result once the file is written (nullable); `error` of a failed subtask, with the error's `code` and `message` as the module or the backend gave them (JSON, nullable) |
| progress_event | `id`, an increasing integer that a reconnecting browser sends back; `task_id`; `subtask_id` (nullable); `payload` (JSON); `created_at` |

### action

The record of every operation that makes a change: its origin (FR-7.3) and, for an edit, its undo record (FR-7.8).

| Field | Type | Description | Constraints |
|---|---|---|---|
| id | Integer | Increasing; also the content revision that `asset_source_link` refers to | Primary key |
| project_id | Uuid | | Foreign key to `project`, nullable |
| operation | String | Name of the operation | Not null |
| origin | Enum | `screen`, `assistant` | Not null |
| assistant_note | String | The name an assistant reports, kept unverified ([ADR-0007](adr/0007-assistant-interface.md) decision 5) | Nullable |
| undo | JSON | What reverses the edit | Nullable |
| undone | Boolean | | Not null, default false |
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
    subtask ||--o| candidate : "produces"
    task ||--o{ progress_event : ""
    project ||--o{ action : ""
```

## 5. How a kind of work adds its tables

1. **Content goes in tables of the kind of work.** Fields that only one kind of work needs are never added to the core tables. The tables of a kind of work are named with a common prefix, such as `manuscript_`.
2. **Edited content belongs to an asset.** Content edited in place, such as a manuscript, has one `asset` row with `held_as` set to `records`, and its rows refer to that asset. An output of it records the asset and the action after which it was written (`asset_source_link.content_revision`).
3. **What a step works on refers to a segment.** A row that has candidates, such as a sentence, refers to its own segment. The step lists, in its subsystem's design, which inputs enter the hash of its candidates.
4. **Dependencies are rows of `segment_dependency`**, so that the same comparison finds what needs redoing downstream.
5. **Every change goes through an operation**, which writes the `action` row and, for an edit, its undo record.

For the audiobook, the manuscript is an asset held as records; its rows are sentences, each with a segment for its speech; a section to be output is a segment that depends on the segments of its sentences. The columns of these tables are designed with the subsystems of manuscript import and speech generation.

## 6. Data folder

| Path in the data folder | Holds | Basis |
|---|---|---|
| `nagiflow.db` | The database, with its write-ahead log beside it | ADR-0006 decision 1 |
| `assets/<year>-<month>/<id>/` | One folder per asset, under the year and month of its creation in UTC, such as `assets/2026-12/<id>/`. It holds `<id>.<extension>` for an asset held as a file, or the files its format names for an asset held as a folder | ADR-0006 decision 3, ADR-0027 decisions 1 and 2 |
| `backups/` | Copies made by the tool's backup | ADR-0006 decision 7 |
| `logs/` | The backend's log, kept in a few files of limited size that replace the oldest; and `logs/modules/`, one file per start of a module with what it wrote to standard error, of which the latest few per module are kept | [04](04-architecture.md) section 6 |

Asset folders are grouped by the month they were created, in one level, so that a folder holds what one month makes: creating files slows down in a folder of 300,000 or more entries whose names begin alike on a volume that generates 8.3 short names, as the system volume does, and programs that list a folder slow down well before NTFS does (ADR-0027). A folder never moves when its asset changes scope or project. Nothing derived from an asset, such as waveform peaks, is put in its folder. The extension is kept because FFmpeg and the browser recognise files by it. With an identifier of 36 characters, the path of a file inside the data folder is 89 characters plus its extension, well within the 260 characters Windows allows by default (ADR-0006).

The data folder has to be on a local disk; the tool warns when it is inside a folder synchronised to a cloud service or on a network drive (ADR-0006 decision 7).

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
