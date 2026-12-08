# F01 Projects and Assets

> Doc ID: NF-F01　Traces to: FR-1.1 to FR-1.5, FR-1.7, FR-1.10, FR-1.11, FR-7.8 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator keep each piece of work as a project and every file as an asset that can be found, described, arranged and taken back: it is where a book's recordings and manuscript enter the tool (Flow 1, step 1 of [02 User Flows](../02-user-flows.md)) and where any asset is looked up afterwards. It also gives every later feature three things to build on: the record of changes that undo uses, removing with a period before deletion, and the way a file enters the data folder.

Not part of it: comparing and selecting candidates, tasks, the content of a manuscript, converting an asset to another format on export, the licence report, backup and the interface for AI assistants, each of which has its own subsystem in [13 Roadmap & Milestones](../13-roadmap.md).

## 2. Behavior

Each part below starts from what the creator is doing and counts the clicks it takes. The screens follow what comparable tools do, named with each part and listed in [section 2.9](#29-where-these-screens-come-from); a first design that gave every operation a control of its own was rejected by the project owner on 2026-12-08. The project owner accepted the screens below on the same day as a first version, to be revised from real use. The regions are those of [07 UI/UX Design](../07-uiux.md) section 2.

Three rules hold for every part:

- The thing most often wanted takes the fewest clicks, and nothing is highlighted first in order to act on it somewhere else.
- A control appears only when it has something to offer: a choice with one option, a filter over nothing and a list of one are not shown.
- A value of an asset is read and changed in the detail panel (07 section 4), for one asset and for several alike.

### 2.1 Switching to a project, or starting one

The creator arrives to continue a piece of work or to start one. Opening another project takes two clicks: the project's name, then the project.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ The Long Road ▾                                      ↶ ↷   Pending  ⚙  │
├─┬────────────────────────────┬───────────────────────────────────────────┤
│ │ [Search projects…        ] │                                           │
│ │ ✓ The Long Road          ⋯ │   (the regions of 07 section 2)           │
│ │   Short Tales            ⋯ │                                           │
│ │   Sample Reading         ⋯ │                                           │
│ │ ────────────────────────── │                                           │
│ │ + New project…             │                                           │
│ │ Removed content (3)        │                                           │
│ └────────────────────────────┘                                           │
```

| Element | What it does | Clicks | Operation of [06](../06-api.md) section 9.1 |
|---|---|---|---|
| The project's name at the left of the main menu | Opens the menu of projects. With no project open it reads “Choose a project” | 1 | `list_projects` |
| A project in the menu | Opens that project. The open one carries a check mark. The order is by when each was last opened in this browser, most recent first | 2 in all | `get_project` |
| Search | Narrows the menu by part of a name as it is typed. Shown when the projects do not fit the menu without scrolling | — | `list_projects` |
| Group filter | Narrows the menu to one group. Shown once at least one project is in a group (FR-1.11) | — | `list_projects`, `list_groups` |
| ⋯ on a row | Rename, which turns the name into a field in the row; Groups, a list of groups to tick, with a field for a new one; Remove | 3 | `update_project`, `create_group`, `delete_project` |
| New project… | Asks for the name only, creates the project and opens it | 2, and the name | `create_project` |
| Removed content | Opens the page of 2.6. Shown when something is removed, with how many | 2 | `list_removed_items` |

- The tool opens on the project that was open last. With no project at all, the work area says so and offers one button, New project.
- A project of the first stage is an audiobook, and no screen asks or shows that. How the kind of work is chosen is designed when a second kind exists.
- Two projects may have the same name. The menu then shows the date each was created beside its name.
- Removing a project that is open leads to the project opened before it, and the message offers Undo.
- Until a subsystem names the steps of the kind of work, an open project shows its assets as 2.3 describes for the screen without a project, limited by the scope chosen in the asset panel.

### 2.2 Bringing files in

The creator has files from outside, such as recordings and a manuscript, and wants them in the tool with a note of where they came from. Dropping the files is the whole import; the note is written once for all of them in the detail panel.

```
┌ Asset panel ───────────────┐              ┌ Detail panel ────────────────┐
│ [This project          ▾]  │              │ 3 assets, just imported      │
│ [Search by name…    ] [⏷]  │              │ Source  [Recorded by the au…]│
│ ────────────────────────── │              │ Licence [Not known        ▾] │
│ ♪ interview-04   ██████ ✓  │              │ Tags    [raw][+            ] │
│ ♪ interview-05   ███░░ 60% │              │ Groups  [+                 ] │
│ ¶ chapter-03     █░░░░ 20% │              │ [ ] Never leaves this comp…  │
│ ♪ interview-01          🔒 │              │ Belongs to [This project  ▾] │
│ …                          │              │                              │
│ [Import            ][ ▾ ]  │              │                     [Remove] │
└────────────────────────────┘              └──────────────────────────────┘
```

| Step | What happens | Operation |
|---|---|---|
| Files are dropped on the asset panel, or chosen after a click on Import | Each file appears at the top of the list at once with the progress of its upload, named after the file, its kind taken from its extension, in the scope the panel shows | `create_upload` |
| An upload ends | The file becomes an asset with the licence not known ([ADR-0015](../adr/0015-licence-recording-and-reporting.md) decision 6: not known is never shown as free of conditions) | `create_asset` |
| The last upload ends | The assets of this import are highlighted together, so the detail panel shows their shared fields, and the caret is in Source. What is typed there is set on all of them as one step of undo | `update_assets` |
| ✕ on a row that is still uploading | Gives that file up | `delete_upload` |

- FR-1.10 asks for the source and the licence to be recorded at import. The project owner ruled on 2026-12-08 that they are asked for in the detail panel directly after the files arrive, not in a form before them: the creator may go on without filling them in, and the licence then stays not known.
- A name or a kind that was guessed wrongly is corrected in the detail panel like any other value.
- A model made of several files is one asset ([ADR-0027](../adr/0027-assets-held-as-folders.md)), and which file is which depends on its format. Import model…, in the menu beside Import, opens a dialog with the format, one place for each file the format lists ([15 Module Protocol](../15-module-protocol.md) section 11), and Import. This is the one import that asks before it starts (`list_model_formats`, `create_upload`, `create_asset`).
- The kinds offered are text, audio and model, as stage 1 needs; image and video arrive with their stages (FR-1.10).
- Closing the page during an upload gives up the files that had not become assets; those that had are kept.

### 2.3 Finding an asset

The creator looks for an asset to read about or to use. One click on a row shows it.

```
┌ Asset panel ───────────────┐      ┌ menu of the scope ──────────┐
│ [This project          ▾]  │      │ ✓ This project              │
│ [Search by name…    ] [⏷]  │      │   Global                    │
│ (Audio ✕) (raw ✕)          │      │ Characters                  │
│ ────────────────────────── │      │   Narrator                ⋯ │
│ ♪ interview-01          🔒 │      │   Nagi                    ⋯ │
│ ♪ interview-02             │      │   + New character…          │
│ ¶ chapter-01               │      │ ─────────────────────────── │
│ ◆ narrator-voice           │      │ Removed content (3)         │
│ …                          │      └─────────────────────────────┘
│ [Import            ][ ▾ ]  │
└────────────────────────────┘
```

| Element | What it does | Clicks | Operation |
|---|---|---|---|
| The scope at the top | One menu that names every place assets belong to: this project (inside a project), global, and each character by name. Choosing one lists its assets | 2 | `list_assets`, `list_characters`, `get_character` |
| ⋯ on a character, and New character… | Rename and Remove for that character; a new one asks for its name | 3 | `update_character`, `delete_character`, `create_character` |
| Search | Part of a name, applied as it is typed; always shown | — | `list_assets` |
| ⏷ | Opens a menu over the list with the kinds, the tags and the groups to filter by; it does not push the list down | 2 | `list_tags`, `list_groups` |
| The chips under the search | Each filter that is on, with ✕ to take it off. Shown only while a filter is on | 1 | — |
| A row | A sign for its kind, its name, a lock when it never leaves the computer. A click highlights it and shows it in the detail panel; Ctrl and Shift highlight several. The list loads further rows as it is scrolled | 1 | `get_asset` |
| The menu of a row | By the right mouse button, by ⋯ at the end of the row under the pointer or the focus, and by Shift+F10: Add to group, Export, Remove; with several rows highlighted it acts on all of them | 2 | `update_assets`, `get_asset_content`, `delete_assets` |
| Import and ▾ | 2.2 | — | — |

- On the screen of assets without a project (`/assets`), highlighting an asset also shows it in the work area, and the address names it, so that a reload returns to it. The work area shows what the asset is: for text in a plain format, the text; for a model, its format and files; for every asset, what it was made from and where it is used, at full width. Audio is played by the shared player of [ADR-0013](../adr/0013-waveform-and-playback.md), which arrives with speech generation and review; until then an audio asset shows its values only.
- Inside a step of a project, highlighting an asset leaves the work area alone (07 section 4).
- How the candidates of a step, of which a book has tens of thousands, appear in this list is designed with speech generation and review.

### 2.4 Reading and changing an asset

The creator wants to know what an asset is and where it came from, or to describe and arrange it. They change a value by typing over it.

```
┌ Detail panel ──────────────────┐
│ ♪ interview-01                 │
│ Name        [interview-01    ] │
│ Description [                ] │
│ Source      [Recorded by …   ] │
│ Licence     [Not known     ▾ ] │   last item of the list: New licence…
│ Tags        [raw][author][+ ]  │
│ Groups      [Book one][+    ]  │
│ [x] Never leaves this computer │
│ Belongs to  [This project  ▾ ] │
│ ▸ File                         │   audio · wav · 48 MB · added 2026-12-02
│ ▸ Made from                    │
│ ▸ Used in (1)                  │
│                                │
│ [Export]            [Remove]   │
└────────────────────────────────┘
```

| Element | What it does | Operation |
|---|---|---|
| Name to Belongs to | Changed in place; saved when the field is left or Enter is pressed, taken back with undo (07 section 4) | `update_asset` |
| Description | What an assistant is given in place of the content of an asset that never leaves the computer (FR-1.3); the hint under the field says so when the mark is set | `update_asset` |
| Licence | The licences already recorded; the last item, New licence…, opens the dialog below. Each licence the creator entered has Edit… beside it in the list | `list_licences`, `create_licence`, `update_licence` |
| Tags, Groups | Chips; typing a name that does not exist creates it, so a group is made at the moment it is needed | `update_asset`, `create_group` |
| File | Kind, format, size, time added and the hash, with a control to copy it; opened by itself when the file was not found | `get_asset` |
| Made from | The assets it was made from, each with what it was used as; one that was deleted for good is shown by name, marked as deleted (FR-1.2) | `list_asset_sources` |
| Used in | The projects that use it and as what, with how many in the heading (FR-1.7) | `list_asset_uses` |
| Export | Saves the file under the asset's name; a model of several files as a ZIP archive (FR-1.10) | `get_asset_content` |
| Remove | Removes at once; the message offers Undo and gives the date of deletion (2.6) | `delete_asset` |

With several assets highlighted the panel keeps the same fields and acts on all of them (`update_assets`, `delete_assets`), each change being one step of undo:

- A field whose values differ shows “several values”; typing over it sets one value on all.
- A tag or a group that only some of them have is shown faded. A click on it gives it to the rest; ✕ takes it from all.
- Name, File, Made from and Used in are shown for one asset only.

The dialog for a new licence asks for an SPDX identifier or, when the licence has none, its name and where its text is; whether commercial use is allowed, forbidden, conditional or not known; whether attribution is required; and any other condition as text. While an identifier is typed the field suggests those of the SPDX licence list. A licence that a module or a download entered has no Edit….

### 2.5 Arranging in groups

The creator wants their own order over projects and assets, such as a series in one group. A group is never set up beforehand: it comes into being when its name is typed.

| What the creator does | Where | Operation |
|---|---|---|
| Puts an asset in a group, or takes it out | The Groups field of the detail panel, or Add to group in the menu of a row (2.3, 2.4) | `update_asset`, `update_assets` |
| Puts a project in a group | Groups in the ⋯ of the project (2.1) | `update_project` |
| Browses by group | The filter of the asset panel (2.3) and of the menu of projects (2.1) | `list_assets`, `list_projects` |
| Renames or deletes a group | ⋯ beside the group in the filter of the asset panel. Deleting says that its projects and assets stay, and is taken back with undo | `update_group`, `delete_group` |

A group can hold projects and assets together, and one item can be in several groups. Tags stay what they are in FR-1.7: words on an asset to search by.

### 2.6 Taking a removal back, and freeing space

The creator removed something by mistake, wants to see what an assistant removed, or needs disk space.

- **Straight after a removal**: the message that reports it offers Undo, one click. It reads, for example, “Removed interview-07. It is deleted for good on 2027-01-05. [Undo]”. Removing never asks ([ADR-0030](../adr/0030-when-an-operation-asks-for-confirmation.md)).
- **Later**: Removed content, the last item of the menu of projects and of the menu of the scope, opens the page below.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ The Long Road ▾                                      ↶ ↷   Pending  ⚙  │
├──────────────────────────────────────────────────────────────────────────┤
│ ← Back   Removed content                                                 │
│ Deleted for good 30 days after removal. [Change]                         │
│ 3 items · 1.2 GB                 [Restore all]  [Delete all for good]    │
│ ┌──────────────────────────────────────────────────────────────────────┐ │
│ │ ☐ Name           What      Removed   Deleted on  Size                │ │
│ │ ☐ Short Tales    Project   12-01     12-31       1.1 GB    [Restore] │ │
│ │ ☐ interview-07   Audio     12-06     01-05       52 MB     [Restore] │ │
│ │ ☐ old-voice      Model     12-07     01-06       260 MB    [Restore] │ │
│ └──────────────────────────────────────────────────────────────────────┘ │
│ (with rows ticked)   2 selected      [Restore]  [Delete for good]        │
└──────────────────────────────────────────────────────────────────────────┘
```

| Element | What it does | Operation |
|---|---|---|
| The sentence at the top | States the period as it is set, or that removed content is kept until deleted by hand; Change leads to the setting (2.8) | `get_settings` |
| The list | Removed projects, characters and assets with the date of removal, the date of deletion and the space they hold. An asset of a removed project is part of its project's row | `list_removed_items` |
| Restore, on a row, for the ticked rows, or for all | Brings the items back at once | `restore_project`, `restore_character`, `restore_asset` |
| Delete for good, for the ticked rows or for all | Asks with the dialog of 07 section 6 when an item is of a kind that needs it, naming those items and any asset that will be kept as global because another project uses it; otherwise runs at once | `purge_removed_items` |

Undo after a removal and Restore on this page do the same thing. The page is at `/removed`.

### 2.7 Taking an edit back

The creator changed something and wants the earlier state.

| Element | What it does | Operation |
|---|---|---|
| ↶ and ↷ in the main menu | Undo and redo the next step of the line of the screen: inside a project, that project's; elsewhere, the line of everything outside projects ([05 Data Model & Storage](../05-data-model.md) section 10). Each names its step in its tooltip, such as “Undo: rename interview-01”, and is disabled when there is none | `get_undo_state`, `undo_action`, `redo_action` |
| Keys | Ctrl+Z undoes; Ctrl+Y and Ctrl+Shift+Z redo. While the caret is in a text field the keys keep the browser's own meaning for that field | the same |
| History, a tab of the lower panel | The actions of the line, newest first, each with what it did, when, and whether it came from the screen or from an assistant (FR-7.3). It is where the creator sees what an assistant changed | `list_actions` |

- Undo covers the edits listed in 05 section 10. Importing and creating are taken back by removing; deleting for good is not taken back.
- When a value was changed again since the step, undo leaves that value and says which one it left.
- The steps are still there after the tool is closed and opened again.

### 2.8 Setting the period

At Settings → The tool the creator switches the deletion of removed content on or off and sets its number of days ([11 Configuration](../11-config.md) section 4; `get_settings`, `update_settings`). Making the period shorter states how many removed items it will delete at the next check. The same page shows a warning when the data folder is on a network drive or inside a folder synchronised to a cloud service (05 section 6).

### 2.9 Where these screens come from

Read on 2026-12-08. Each line names what the source shows, not a rule it states.

| Screen | Source |
|---|---|
| The project's name in the top bar opens a menu that switches, creates and opens projects | [IntelliJ IDEA, new UI](https://www.jetbrains.com/help/idea/new-ui.html): “The widget shows the name of the current project, allows switching between recent projects, creating new projects, and opening existing ones.” [Google Cloud console](https://docs.cloud.google.com/resource-manager/docs/view-update-projects): “At the top of the screen, click the project selection drop-down list.” [Linear](https://linear.app/docs/workspaces): “Click on your workspace name in the top left corner” |
| Dropped files are in the library at once, and are described afterwards | [Eagle](https://en.eagle.cool/support/article/2-add-and-sort-assets): a file dragged to the middle of the window is added, then sorted into folders |
| Several items are changed in the panel that changes one, with a value only some have set apart | [Immich, tags](https://github.com/immich-app/immich/blob/6cc753494e8be06d979211a7b5934a3d164312b6/docs/docs/features/tags.md): tags present on some of the selected photos “will appear darker to differentiate them” and can be added to the rest |
| Removed content is an entry of the side list and a page with restoring, emptying and the period | [Zotero](https://www.zotero.org/support/collections_and_tags): removed items go to “the Trash special collection”. [Google Drive](https://support.google.com/drive/answer/2375102): “Files you move to the Trash are deleted forever after 30 days.” Immich, `i18n/en.json` at the same commit: “Trashed items will be permanently deleted after {days} days” |
| The history of actions is a window opened when wanted, apart from the undo and redo controls | [Audacity](https://manual.audacityteam.org/man/undo_redo_and_history.html): “Undo/Redo steps for an open project can be managed in the History window.” |

Not found: a guideline that speaks of highlighting an item and opening it with a second control. Material Design 3 and the help pages of Adobe Lightroom Classic and Premiere Pro could not be read by the tools used and are not relied on here.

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
| The project that was open last is removed or deleted | The tool opens on the project opened before it, or on the screen with New project when none is left |
| A removed project holds an asset that was removed before it | Restoring the project does not restore that asset; it appears on the page of removed content again by itself |
| A project deleted for good holds assets another project uses | They are kept and become global; the question names them |
| An asset deleted for good was used to make a kept asset | Its file goes; the kept asset still lists it by name, with source and licence, marked as deleted |
| The period is switched off | Rows show no date of deletion, and the sentence at the top says that removed content is kept until deleted by hand |
| A group is named like another | The name is refused under the field |
| Undo is asked for in two tabs at once | The second is refused with `action_not_next`, and its tab reads the state again |
| The backend cannot be reached | The banner of 07 section 5; fields keep what was typed and report the failure beside them |

## 4. Interface / Contract

- Records: `project`, `character`, `licence`, `asset`, `asset_source_link`, `model`, `tag`, `asset_tag`, `group`, `group_project`, `group_asset`, `setting`, `action` in [05](../05-data-model.md) sections 3 and 9 to 11.
- Operations: [06](../06-api.md) section 9.1. Every element of section 2 that reads or changes data names the one it calls; none calls another path, and every operation of that section is named by an element.
- Addresses of 07 section 1: `/` leads to the project opened last, `/assets/{id}` shows one asset, and `/removed` is the page of removed content.
- Components come from Vuetify: the menu and the list for the menus of projects and of the scope, the virtual scroller for the list of assets, the combobox with chips for tags and groups, the queue of snackbars for the messages, the data table for removed content, the empty state for an empty list. No further component library is needed for this feature.
- The suggestions for SPDX identifiers need the SPDX licence list in the interface, since the tool does not fetch it (NFR-4). The candidate is the npm package `spdx-license-list` (CC0-1.0; version 6.12.0 of 2026-07-24), which is not published by the SPDX project; adding it is decided with the code.
- Each text of these screens is a message of Vue I18n, and each code of 06 section 9.1 has one (NFR-9).

## 5. Configuration

- `removal_period_days`, and the fixed values for how often the period is checked and how long an untaken upload is kept: [11](../11-config.md) sections 3 and 4.
- The size of the regions, the project opened last and the order in which projects were opened are preferences kept in the browser (07 section 10).

## 6. Acceptance

- [ ] A project is created, opened from the menu of projects with two clicks, renamed, removed and restored; after switching to another project and back it shows what it showed before (FR-1.1).
- [ ] An audio file and a text file dropped on the asset panel become assets without a form; the source and the licence typed directly afterwards are set on both, and each shows them when opened (FR-1.2, FR-1.10).
- [ ] An asset imported without a licence shows its licence as not known (ADR-0015).
- [ ] The two files of a GPT-SoVITS voice are imported as one model asset with its format (ADR-0027).
- [ ] An asset is exported as a file under its name (FR-1.10).
- [ ] An asset is assigned to a project, to the global scope and to a character; an asset of a character is listed inside a second project without copying (FR-1.5).
- [ ] An asset is marked as never leaving the computer, and the mark shows in the list (FR-1.3; the refusal itself belongs to the features that send content).
- [ ] A search by part of a name and a filter by a tag each list only the matching assets; an asset lists the projects that use it (FR-1.7).
- [ ] A group is created, a project and an asset are put in it, and filtering by it shows only them (FR-1.11).
- [ ] A change of a name, of tags and of a scope is undone and redone, several steps in a row, also after the backend was restarted; a change to several assets is one step (FR-7.8, NFR-6).
- [ ] The history lists an action made through the interface for assistants as such (FR-7.3; the interface itself belongs to its subsystem).
- [ ] A removed asset is restored from the page of removed content; one whose period has ended is gone from the data folder; deleting an imported asset for good ahead of its period asks first (ADR-0030).
- [ ] After the backend is stopped in the middle of an import and started again, no asset lacks its file (ADR-0032).

## Related

[ADR-0006](../adr/0006-project-and-asset-storage.md), [ADR-0015](../adr/0015-licence-recording-and-reporting.md), [ADR-0027](../adr/0027-assets-held-as-folders.md), [ADR-0030](../adr/0030-when-an-operation-asks-for-confirmation.md), [ADR-0031](../adr/0031-how-the-backend-uses-the-database.md), [ADR-0032](../adr/0032-how-files-enter-and-leave-the-data-folder.md); [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md), [11](../11-config.md).
