# F01 Projects and Assets

> Doc ID: NF-F01　Traces to: FR-1.1 to FR-1.5, FR-1.7, FR-1.10, FR-1.11, FR-7.8 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator keep each piece of work as a project and every file as an asset that can be found, described, arranged and taken back: it is where a book's recordings and manuscript enter the tool (Flow 1, step 1 of [02 User Flows](../02-user-flows.md)) and where any asset is looked up afterwards. It also gives every later feature three things to build on: the record of changes that undo uses, removing with a period before deletion, and the way a file enters the data folder.

Not part of it: comparing and selecting candidates, tasks, the content of a manuscript, converting an asset to another format on export, the licence report, backup and the interface for AI assistants, each of which has its own subsystem in [13 Roadmap & Milestones](../13-roadmap.md).

## 2. Behavior

Each part below starts from what the creator is doing and names the one thing they act on. Every value of a project or an asset is changed in one place, the detail panel ([07 UI/UX Design](../07-uiux.md) section 4); lists only choose what the panel shows. The regions are those of 07 section 2.

### 2.1 Choosing or starting a project

The creator arrives to continue a piece of work or to start one. They act on a project.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ NagiFlow                                             ↶ ↷ ▾  Pending  ⚙ │
├──────────────┬───────────────────────────────────────┬───────────────────┤
│ Asset panel  ║ Projects        [Search…] [Group ▾]   ║ 〈Project name〉  │
│ (2.3)        ║                        [New project]  ║ Name  [_________] │
│              ║ ┌───────────────────────────────────┐ ║ Kind  Audiobook   │
│              ║ │ Name          Kind       Created  │ ║ Groups [chip][+ ] │
│              ║ │▸The Long Road Audiobook  12-02    │ ║ Created 12-02     │
│              ║ │ Short Tales   Audiobook  11-28    │ ║                   │
│              ║ └───────────────────────────────────┘ ║ [Open] [Remove]   │
│              ║ Removed content (3) →                 ║                   │
├──────────────┴───────────────────────────────────────┴───────────────────┤
│ status bar                                                               │
└──────────────────────────────────────────────────────────────────────────┘
```

| Element | What it does | Why it is there |
|---|---|---|
| The list | One row for each project that is not removed, newest first; a click highlights a row, a double click or Enter opens the project | Finding the work to continue |
| Search and the group filter | Narrow the list by part of a name and by one group (FR-1.11) | A long list of projects, or a series kept in one group |
| New project | A dialog with the name, the kind of work and optional groups; creating opens the project | Starting a piece of work (Flow 1, step 1) |
| The detail panel | The highlighted project's name and groups, changed in place; Open; Remove | The one place where a project's values change |
| Removed content | Opens the view of 2.6; shown only when something is removed | Making removals visible where the creator starts, including those an assistant made ([ADR-0030](../adr/0030-when-an-operation-asks-for-confirmation.md)) |

- The kind of work is chosen when the project is created and shown, not changed, afterwards. While audiobooks are the only kind, the dialog shows it as fixed.
- Two projects may have the same name; they are told apart by their dates.
- An open project shows its name at the left of the main menu, which leads back to this list (07 section 2). Until a subsystem names the steps of its kind of work, the address of the project shows its name and its kind in the work area, with its assets in the asset panel.

### 2.2 Bringing files in

The creator has files from outside, such as recordings and a manuscript, and wants them in the tool with a note of where they came from. They act on the files they picked, which become assets.

```
┌ Import ─────────────────────────────────────────────────────┐
│ ( Files )  ( A model )                                      │
│                                                             │
│  Drop files here or [Choose files]                          │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Name               Kind      Size    Progress          │ │
│  │ [interview-01    ] Audio ▾   48 MB   ████████ done   ✕ │ │
│  │ [chapter-01      ] Text  ▾   31 kB   ███░░░░░ 40 %   ✕ │ │
│  └────────────────────────────────────────────────────────┘ │
│  For all of them                                            │
│  Belongs to  (This project) (Global) (Character ▾)          │
│  Source      [Recorded by the author, 2026-11        ]      │
│  Licence     [Not known                         ▾] [New…]   │
│  Tags        [chip][chip][+                        ]        │
│  Groups      [chip][+                              ]        │
│  [ ] Never leaves this computer                             │
│                                       [Cancel]  [Import 2]  │
└─────────────────────────────────────────────────────────────┘
```

| Element | What it does | Why it is there |
|---|---|---|
| Files / A model | Files makes one asset of each file. A model asks for the format and shows one place for each file the format lists ([15 Module Protocol](../15-module-protocol.md) section 11), making one asset of them | A voice of two files is one asset ([ADR-0027](../adr/0027-assets-held-as-folders.md)) |
| The rows | Each file with a name to correct, the kind guessed from its extension, and the progress of its upload, which starts as soon as the file is picked | The creator fills in the rest while large files travel |
| For all of them | Scope, source, licence, tags, groups and the mark of not leaving the computer, applied to every asset of this import | Files of one delivery share their origin (FR-1.10); each value can be changed per asset afterwards |
| Licence | Chooses a licence already recorded, or New… for the dialog below. Left alone, the asset is recorded as not known | [ADR-0015](../adr/0015-licence-recording-and-reporting.md) decision 6: not known is never shown as free of conditions |
| Import | Enabled when every upload has finished; creates the assets and closes | — |

- The dialog opens from Import in the asset panel and by dropping files on the asset panel. The scope starts as the one the panel shows.
- The kinds offered are text, audio and model, as stage 1 needs; image and video arrive with their stages (FR-1.10).
- Cancel, Escape or closing the page gives the import up; uploads that were sent are deleted.
- The new-licence dialog asks for an SPDX identifier or, when the licence has none, its name and where its text is; whether commercial use is allowed, forbidden, conditional or not known; whether attribution is required; and any other condition as text. While typing an identifier the field suggests those of the SPDX licence list.
- A licence the creator entered is corrected in the same dialog, opened by Edit… in the list of the licence field beside that licence. A licence that a module or a download entered has no Edit….

### 2.3 Finding an asset

The creator looks for an asset to read about or to use. They act on the list of the asset panel.

```
┌ Asset panel ───────────────┐
│ (Project)(Global)(Char. ▾) │   which assets: FR-1.5
│ 〈Character name〉 ▾   ⋮    │   only for Character: choose, new, rename, remove
│ [Search by name…    ] [⏷]  │   ⏷ opens the filters
│ Kind  (Text)(Audio)(Model) │
│ Tags  [chip][+ ]           │   filters, shown when opened
│ Group [All          ▾] [✎] │   ✎ manages groups (2.5)
│ ────────────────────────── │
│ ♪ interview-01          🔒 │
│ ♪ interview-02             │
│ ¶ chapter-01               │
│ ◆ narrator-voice           │
│ …                          │
│ [Import]                   │
└────────────────────────────┘
```

| Element | What it does | Why it is there |
|---|---|---|
| Project / Global / Character | Chooses whose assets are listed. Project is offered only inside a project | FR-1.5; a character's assets are at hand in every project without copying |
| The character line | Chooses the character, and through ⋮ creates, renames or removes one | A character exists to hold assets, so it is managed where its assets are |
| Search | Part of a name, applied as it is typed | FR-1.7 |
| Filters | Kind, tags (all of the chosen ones) and one group; a mark on ⏷ shows that a filter is on | FR-1.7, FR-1.11; kept folded so the list has the room of a narrow panel |
| The list | One row for each asset: a sign for its kind, its name, a lock when it never leaves the computer. Ctrl and Shift select several. It loads further rows as it is scrolled | Choosing what the detail panel shows |
| Import | Opens 2.2 | — |

- Highlighting an asset shows it in the detail panel and leaves the work area alone (07 section 4). On the screen of assets without a project (`/assets`), it also shows the asset in the work area, and the address names it, so that a reload returns to it.
- The work area of that screen shows what the asset is: for text in a plain format, the text; for a model, its format and files; for every asset, the two lists of 2.4 at full width. Audio is played by the shared player of [ADR-0013](../adr/0013-waveform-and-playback.md), which arrives with speech generation and review; until then an audio asset shows its values only.
- How the candidates of a step, of which a book has tens of thousands, appear in this list is designed with speech generation and review.

### 2.4 Reading and changing an asset

The creator wants to know what an asset is and where it came from, or to describe and arrange it. They act on the highlighted asset, or on all highlighted assets at once.

```
┌ Detail panel ──────────────────┐
│ ♪ interview-01                 │
│ Name        [interview-01    ] │
│ Description [                ] │
│ Belongs to  (Project)(Global)… │
│ Tags        [raw][author][+ ]  │
│ Groups      [Book one][+    ]  │
│ [x] Never leaves this computer │
│ Source      [Recorded by …   ] │
│ Licence     [Not known ▾][New…]│
│ ─ File ─────────────────────── │
│ Audio · wav · 48 MB            │
│ Added 2026-12-02 14:10         │
│ SHA-256 3fa9…c21e  [copy]      │
│ ─ Made from ────────────────── │
│ (nothing: imported)            │
│ ─ Used in ──────────────────── │
│ The Long Road · as a source    │
│                                │
│ [Export]            [Remove]   │
└────────────────────────────────┘
```

| Element | What it does | Why it is there |
|---|---|---|
| Name to Licence | Changed in place; a change is saved when the field is left or Enter is pressed and is taken back with undo (07 section 4) | FR-1.2, FR-1.3, FR-1.5, FR-1.7, FR-1.11 |
| Description | What an assistant is given in place of the content of an asset that never leaves the computer (FR-1.3); the hint under the field says so | — |
| File | Kind, format, size, time added and hash; a file that was not found is reported here | Telling two assets of one name apart; checking a file |
| Made from | The assets it was made from, each with what it was used as; one that was deleted for good is shown by name, marked as deleted | FR-1.2 |
| Used in | The projects that use it and as what | FR-1.7 |
| Export | Saves the file under the asset's name; a model of several files as a ZIP archive | FR-1.10 |
| Remove | Removes at once and reports it with a message that offers Undo and gives the date of deletion (2.6) | [ADR-0030](../adr/0030-when-an-operation-asks-for-confirmation.md) |

With several assets highlighted the panel shows how many, and the values that can be set for all: scope, source, licence, the mark, tags to add or take away, groups to add or take away, Remove. A change to several assets is one step of undo.

### 2.5 Arranging in groups

The creator wants their own order over projects and assets, such as a series in one group. They act on a group.

- A project or an asset is put in a group, or taken out, in the Groups field of its detail panel. Typing a name that no group has offers to create it, so a group is made at the moment it is needed.
- The group filter of the project list and of the asset panel browses by group.
- Manage groups (✎) opens a dialog that lists the groups with how many projects and assets each holds, renames one in place and deletes one. Deleting a group leaves its projects and assets as they are and is taken back with undo.
- A group can hold projects and assets together, and one item can be in several groups. Tags stay what they are in FR-1.7: words on an asset to search by.

### 2.6 Taking a removal back, and freeing space

The creator removed something by mistake, wants to see what an assistant removed, or needs disk space. They act on removed content.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ ← Back   Removed content                                 ↶ ↷ ▾  ⚙      │
├──────────────────────────────────────────────────────────────────────────┤
│ Removed content is deleted for good 30 days after its removal. [Change]  │
│ 3 items · 1.2 GB                                [Delete all for good]    │
│ ┌──────────────────────────────────────────────────────────────────────┐ │
│ │ Name             What       Removed    Deleted on   Size             │ │
│ │ Short Tales      Project    12-01      12-31        1.1 GB  [Restore]│ │
│ │ interview-07     Audio      12-06      01-05        52 MB   [Restore]│ │
│ │ old-voice        Model      12-07      01-06        260 MB  [Restore]│ │
│ └──────────────────────────────────────────────────────────────────────┘ │
│ Selected: 1                                  [Delete selected for good]  │
├──────────────────────────────────────────────────────────────────────────┤
│ status bar                                                               │
└──────────────────────────────────────────────────────────────────────────┘
```

| Element | What it does | Why it is there |
|---|---|---|
| The sentence at the top | States the period as it is set, or that removed content is kept until deleted by hand; Change leads to the setting | The date of each row follows from it |
| The list | Removed projects, characters and assets with the date of removal, the date of deletion and the space they hold. An asset of a removed project is part of its project's row | Seeing what is removed, how much space it holds and when it goes |
| Restore | Brings the item back at once | — |
| Delete for good | For the selected rows or for all. Asks with the dialog of 07 section 6 when an item is of a kind that needs it, naming those items and any asset that will be kept as global because another project uses it; otherwise runs at once | [06 API Spec](../06-api.md) section 2.1 |

- The view is a full page at `/removed`, reached from the project list, from the menu of the asset panel and from the message that reports a removal.
- Removing never asks. The message reads, for example, “Removed interview-07. It is deleted for good on 2027-01-05. [Undo]”.
- Undo after a removal and Restore in this view do the same thing.

### 2.7 Taking an edit back

The creator changed something and wants the earlier state. They act on the last change of the place they are in.

| Element | What it does |
|---|---|
| ↶ and ↷ in the main menu | Undo and redo the next step of the line of the screen: inside a project, that project's; elsewhere, the line of everything outside projects ([05 Data Model & Storage](../05-data-model.md) section 10). Each names its step in its tooltip, such as “Undo: rename interview-01”, and is disabled when there is none |
| ▾ beside them | The recent actions of the line, newest first, each with what it did, when, and whether it came from the screen or from an assistant (FR-7.3) |
| Keys | Ctrl+Z undoes; Ctrl+Y and Ctrl+Shift+Z redo. While the caret is in a text field the keys keep the browser's own meaning for that field |

- Undo covers the edits listed in 05 section 10. Importing and creating are taken back by removing; deleting for good is not taken back.
- When a value was changed again since the step, undo leaves that value and says which one it left.
- The steps are still there after the tool is closed and opened again.

### 2.8 Setting the period

At Settings → The tool the creator switches the deletion of removed content on or off and sets its number of days ([11 Configuration](../11-config.md) section 4). Making the period shorter states how many removed items it will delete at the next check. The same page shows a warning when the data folder is on a network drive or inside a folder synchronised to a cloud service (05 section 6).

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| The same file is imported twice | Two assets, each with its own file (ADR-0006); their hashes are equal, which the detail panel shows |
| An upload fails or the connection drops | The row shows the reason and offers to send the file again; the other rows continue |
| The disk has no room for a file | The upload is refused before it starts, with the message of `insufficient_storage` on its row |
| The backend stops during an import | Uploads that no asset took are deleted at the next start; assets that were created stay ([ADR-0032](../adr/0032-how-files-enter-and-leave-the-data-folder.md)) |
| The files given for a model are not those its format lists | The import is refused and the missing or surplus file is named |
| An asset's file is missing from the data folder | The asset is listed with a warning sign, its panel says the file was not found, and Export is disabled |
| An asset that is used is removed | It is removed like any other. Where it is used it shows as removed; how a step shows that is designed with the step |
| A project is removed while it is open in another tab | That tab shows that the project was removed and offers Restore |
| A removed project holds an asset that was removed before it | Restoring the project does not restore that asset; it appears in the view of removed content again by itself |
| A project deleted for good holds assets another project uses | They are kept and become global; the question names them |
| An asset deleted for good was used to make a kept asset | Its file goes; the kept asset still lists it by name, with source and licence, marked as deleted |
| The period is switched off | Rows show no date of deletion, and the sentence at the top says that removed content is kept until deleted by hand |
| A group is named like another | The name is refused under the field |
| Undo is asked for in two tabs at once | The second is refused with `action_not_next`, and its tab reads the state again |
| The backend cannot be reached | The banner of 07 section 5; fields keep what was typed and report the failure beside them |

## 4. Interface / Contract

- Records: `project`, `character`, `licence`, `asset`, `asset_source_link`, `model`, `tag`, `asset_tag`, `group`, `group_project`, `group_asset`, `setting`, `action` in [05](../05-data-model.md) sections 3 and 9 to 11.
- Operations: [06](../06-api.md) section 9.1. Every element of section 2 that reads or changes data calls one of them; none calls another path.
- Addresses added to 07 section 1: `/assets/{id}` for one asset, and `/removed`.
- Components come from Vuetify: the virtual data table for the lists, the combobox with chips for tags and groups, the file upload for dropping and choosing files, the queue of snackbars for the messages, the empty state for an empty list. No further component library is needed for this feature.
- The suggestions for SPDX identifiers need the SPDX licence list in the interface, since the tool does not fetch it (NFR-4). The candidate is the npm package `spdx-license-list` (CC0-1.0; version 6.12.0 of 2026-07-24), which is not published by the SPDX project; adding it is decided with the code.
- Each text of these screens is a message of Vue I18n, and each code of 06 section 9.1 has one (NFR-9).

## 5. Configuration

- `removal_period_days`, and the fixed values for how often the period is checked and how long an untaken upload is kept: [11](../11-config.md) sections 3 and 4.
- The size of the regions and the folded state of the filters are preferences kept in the browser (07 section 10).

## 6. Acceptance

- [ ] A project is created, renamed, opened, removed and restored; after switching to another project and back it shows what it showed before (FR-1.1).
- [ ] An audio file and a text file are imported with a source and a licence, appear in the asset panel, and show both when opened (FR-1.2, FR-1.10).
- [ ] The two files of a GPT-SoVITS voice are imported as one model asset with its format (ADR-0027).
- [ ] An asset is exported as a file under its name (FR-1.10).
- [ ] An asset is assigned to a project, to the global scope and to a character; an asset of a character is listed inside a second project without copying (FR-1.5).
- [ ] An asset is marked as never leaving the computer, and the mark shows in the list (FR-1.3; the refusal itself belongs to the features that send content).
- [ ] A search by part of a name and a filter by a tag each list only the matching assets; an asset lists the projects that use it (FR-1.7).
- [ ] A group is created, a project and an asset are put in it, and filtering by it shows only them (FR-1.11).
- [ ] A change of a name, of tags and of a scope is undone and redone, several steps in a row, also after the backend was restarted (FR-7.8, NFR-6).
- [ ] A removed asset is restored from the view of removed content; one whose period has ended is gone from the data folder; deleting an imported asset for good ahead of its period asks first (ADR-0030).
- [ ] After the backend is stopped in the middle of an import and started again, no asset lacks its file (ADR-0032).

## Related

[ADR-0006](../adr/0006-project-and-asset-storage.md), [ADR-0015](../adr/0015-licence-recording-and-reporting.md), [ADR-0027](../adr/0027-assets-held-as-folders.md), [ADR-0030](../adr/0030-when-an-operation-asks-for-confirmation.md), [ADR-0031](../adr/0031-how-the-backend-uses-the-database.md), [ADR-0032](../adr/0032-how-files-enter-and-leave-the-data-folder.md); [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md), [11](../11-config.md).
