# ADR-0025: The Structure Shared by the Production Flows and How It Is Stored

- Status: Accepted
- Date: 2026-12-04
- Deciders: project owner

## Context
The five kinds of work in [01 Vision & Scope](../01-vision.md) are to be made "with a consistent interface and way of working" (goal 1). The flows in [02 User Flows](../02-user-flows.md) share the following, each stated by at least two flows or by requirements that cover several:

| Shared point | Source |
|---|---|
| A piece of work is a project; a step takes assets in, runs a module or an edit, and produces assets | FR-1.1, FR-1.2; design principles 3 and 12 |
| What a step works on (a sentence, an image, a video clip) can have several candidates; one is selected and the others are kept | FR-1.4, FR-1.6, FR-3.2, FR-4.1, FR-5.12 |
| The output of each step is checked when it is ready; what was checked carries states such as passed, markers and notes | the practice common to every flow in 02; FR-3.2 |
| A change redoes only what it affects; what depends on it downstream is updated or flagged | FR-3.2, FR-3.3, FR-5.1, FR-5.2, FR-6.1 |
| Long-running work is a task that can be cancelled and continued | FR-7.2; [ADR-0005](0005-job-scheduling.md) |
| Any step can be used on its own, and any asset can be imported and exported on its own | design principle 12; FR-1.10 |

Earlier records fix parts of this. Each output is one immutable record and one file, and the selection is recorded separately ([ADR-0006](0006-project-and-asset-storage.md) decision 5). Editing operations write records for undo (ADR-0006 decision 6). A subtitle records the narration sentence it comes from and is made again or flagged when that sentence changes ([ADR-0019](0019-subtitles-format-splitting-and-timing.md) decision 1). Mouth shapes are kept per sentence so that a changed sentence is the only one recomputed ([ADR-0022](0022-character-animation.md) decision 8). A timeline clip refers to an asset and a range of it ([ADR-0018](0018-timeline-format-preview-and-output.md) decision 1).

On 2026-12-04, before this record, the project owner set two points and chose two names:

- Manuscripts, narration scripts, timelines and presets are edited in place, and the tool has a function that produces the corresponding file from them. That function is called output, the word that Flow 1 step 11, Flow 2 step 5, FR-3.4 and FR-5.3 already use; it is distinct from exporting a single asset (FR-1.10).
- What a step works on is called a segment, the word editing programs such as CapCut use, in their Chinese interfaces, for a piece of material. The parts of a task, which ADR-0005 calls its items, are called subtasks.

Flow 3 and Flow 5 are not complete: the flow that turns an external asset into a character is to be defined before stage 4 (FR-6.2), and Flow 5 is provisional. They are not used to shape this record.

What similar systems do, as read on 2026-12-04:

- Kitsu's backend, Zou, at commit `61148b7`: shots, assets and the other things a studio produces "are all rows in the entity table … there is no table for each type" ([entity.py](https://github.com/cgwire/zou/blob/61148b7/zou/app/models/entity.py), with fields of each type in a JSON column). The same file states the cost: "There is no ORM subclass for each type. Thus questions such as "is this a shot?" are in the services". Each submitted file is a new row with a revision number; the main preview of an entity is a column that points at one of them; comments point at any object by its identifier and type. No record marks downstream work as out of date; a status automation moves the next task to ready when earlier tasks are done.
- AYON's backend, at commit `05172bb`: one `folders` table with a `folder_type` column, and products, versions and representations below it, each version a new row ([schema.project.sql](https://github.com/ynput/ayon-backend/blob/05172bb/schemas/schema.project.sql)). A generic `links` table records an input and an output. Out-of-date versions are shown in the program that loads them, not stored in the database.
- Autodesk Flow Production Tracking keeps a type per kind of thing, with custom entity types that an administrator switches on; tasks, versions and notes are generic and link to an entity of any type ([Entities](https://help.autodesk.com/cloudhelp/ENU/SG-Producer/files/pr-project-tracking/SG_Producer_pr_project_tracking_pr_entities_html.html)). Its [API tips](https://developers.shotgridsoftware.com/python-api/cookbook/usage_tips.html) note that a custom type keeps its internal name, such as `CustomEntity01`, in every call.
- Pandrator, an open-source audiobook tool, at commit `68d7390`, combines both ([models.py](https://github.com/lukaszliniewicz/Pandrator/blob/68d7390/pandrator/web/models.py)): generic tables for outputs (`artifacts`), for which output was made from which (`artifact_edges`, relation `derived_from` by default) and for the output selected at a stage (`session_stage_selections`, which "may intentionally point at a historical (``stale``) artifact"); and tables of its own kind for sentences (`generation_segments`) and their takes (`audio_takes`), where the selected take is a boolean column and each take records a `settings_hash` of the settings it was made with.
- InvokeAI and ComfyUI keep one generic table of images or assets, with no structure for candidates of one thing, selection or review (a helper's report on their schemas, not verified further).

## Options Considered
1. **Shared tables only** — what a step works on, its candidates, the selection, review states and dependencies are generic tables, and the content of each kind of work (the text and readings of a sentence, the clips of a timeline) is kept in JSON columns. A new kind of work adds no tables, and FR-1.6's one method for every type of asset follows directly. The content edited every day has no typed columns, queries have to open JSON, and the code that tells kinds apart moves into the services, as Zou states.
2. **Tables per kind of work** — sentences, takes, image batches and so on each get their own tables, and only rules and interfaces are shared. Concrete and easy to read. Candidates, selection, review and finding what to redo are written again for every kind, against goal 1 and FR-1.6. None of the systems read does this.
3. **Shared tables for the shared structure, and tables of each kind of work for its own content** — the approach of Pandrator, and of Flow Production Tracking for versions, tasks and notes. Selection, review and finding what to redo are written once; the content edited every day has typed columns; a new kind of work adds the tables of its own content only. The two sets of tables have to be kept consistent, and reading the content of a kind of work takes one more join.

## Decision
The project owner chose option 3.

1. **Two sets of tables.** One set, shared by every kind of work, holds assets and their provenance, segments, candidates and selections, review states, and dependencies between segments. Each kind of work adds tables for its own content, such as the rows of a manuscript, the clips of a timeline or the presets of image generation; each row of such a table refers to one segment.
2. **Segment.** A segment is what a step works on and checks: a sentence of narration, the visual of a row of a narration script, a subtitle, an image being worked on, a training run, a section to be output. A segment belongs to a project and to the kind of step that produces it.
3. **Candidates.** Every candidate of a segment is an asset, immutable as ADR-0006 decides. Generating again, converting a recording, editing outside the tool (FR-4.5) and refining add a candidate; nothing replaces one. The stages saved by one training run are candidates of that run (FR-3.6, FR-4.4). Where the requirements speak of takes (FR-3.2), the takes are the candidates of a sentence.
4. **Selection.** Which candidate of a segment is selected is a record of its own, apart from the candidates, so that changing it keeps every candidate. A ranking of candidates (FR-1.6) is recorded in the same place.
5. **Review.** Passed, markers and notes are recorded per segment. Redoing one segment leaves the review state of every other segment as it is (FR-3.2).
6. **What needs redoing is computed, not stored.** Each candidate records a hash of the inputs it was made from: the content of its segment as sent to the module (for a sentence, the text and the readings), the module and its settings, and the selected assets of the segments it depends on. A segment needs redoing when the hash of its inputs as they stand differs from that of its selected candidate. FR-3.3's list of affected sentences is this comparison. No flag is stored that could be left behind.
7. **Dependencies.** A segment records the segments whose selections it uses: a section to be output depends on its sentences, a subtitle on its narration sentence, the mouth shapes of a sentence on its speech. Because a dependency's selection is part of the inputs of decision 6, a change upstream shows downstream by the same comparison. Whether a step then redoes the segment automatically or flags it for the creator is decided per step (FR-5.1, FR-5.2).
8. **Editable content and output.** Manuscripts, narration scripts, timelines, presets and reading rules are rows of the tables of their kind of work. They are changed by editing operations that write undo records (ADR-0006 decision 6), and they are assets of their project (FR-1.2) without being files. Output is an operation that writes such content, as it stands, into a file; the file is a new asset that records the content it was output from. Exporting a manuscript (FR-2.5) is an output to a CSV file of [ADR-0009](0009-manuscript-import.md).
9. **Subtasks.** The parts of a task that ADR-0005 calls its items are called subtasks: a task is one row and each of its subtasks is one row, as ADR-0005 decision 1 states. A subtask produces a candidate for one segment. The decisions of ADR-0005 and [ADR-0017](0017-graphics-memory-sharing.md) are unchanged.

## Consequences
- Positive: selection, review and finding what to redo are built and tested once for every kind of work; the content edited every day has columns that can be checked and indexed; a new kind of work adds the tables of its content only; output and export stay two distinct functions.
- Negative / costs: the two sets of tables have to stay consistent, which the operations that write them enforce; reading the content of a kind of work joins it to its segment; the inputs that enter the hash of each step have to be listed with care, since an input left out is a change that is never noticed; "segment" reads less naturally for an image or a training run than for a sentence, so screens name a segment by what it is (a sentence, an image) and the word is used in documents and code.
- Follow-ups:
  - The tables and their columns are designed in `docs/05-data-model.md`; how the five flows map onto segments is shown in `docs/04-architecture.md`.
  - Which inputs enter the hash is listed per step in the design of the subsystem that owns the step.
  - Confidence is moderate. Flows 1, 2 and 4 fit; Flow 3 and Flow 5 are not complete and were not used. The structure is first exercised by running one sentence through a speech module into an asset played in the browser, before any subsystem is built in depth. On 2026-12-05 that run was narrowed to a trial that writes no tables ([04](../04-architecture.md) section 8.1); the structure is checked instead when each subsystem designs its data model, and exercised in code by the subsystems that build it ([13](../13-roadmap.md)). The decision is revisited if a subsystem's design, or the first kind of work after audiobooks, needs something the shared tables cannot express without a column for one kind of work only.
