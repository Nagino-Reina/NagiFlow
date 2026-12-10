# 06 API Spec

> Doc ID: NF-06

This document sets the rules that every operation of the HTTP API follows, so that each subsystem can add its operations without deciding again how a path is written, how an error is reported or how the interface learns of a change. The HTTP API is the entry point of the browser interface to the backend's operations ([04 System Architecture](04-architecture.md) section 2.1). The rules rest on [ADR-0028](adr/0028-conventions-of-the-http-api.md) and [ADR-0029](adr/0029-types-and-server-data-in-the-interface.md).

Each subsystem adds the operations it designs to section 9 ([13 Roadmap & Milestones](13-roadmap.md)). The tools offered to AI assistants are a second entry point to the same operations and get a section of their own with the interface for assistants.

## 1. Operations and their names

An operation is one thing the backend does for a caller: reading records, changing them, or starting long work. Both entry points call the same operations ([ADR-0007](adr/0007-assistant-interface.md) decision 1).

| Rule | Value |
|---|---|
| Form of a name | A verb followed by a noun, in snake case: `list_projects`, `create_project`, `cancel_task` |
| Verbs of the standard operations | `list`, `get`, `create`, `update`, `delete` |
| Other verbs | The plain verb of what happens, such as `cancel`, `restore`, `purge` |
| Uniqueness | A name is used once in the whole backend |

One name serves every place that refers to the operation:

| Place | How the name appears |
|---|---|
| The backend's code | The name of the function that handles the route |
| The OpenAPI description | The operation's `operationId` |
| The record of changes | `action.operation` ([05 Data Model & Storage](05-data-model.md)) |
| A task | `task.operation`, the operation that created it |
| The generated client | The function's name in camel case, such as `createProject` (section 7) |
| A notice of a change | The `operation` member of the event (section 6) |

A name does not change once an `action` or `task` row holds it. An operation whose meaning changes gets a new name.

## 2. Paths and methods

Every path begins with `/api` and has no version number (ADR-0028 decision 1). A path names a resource with a plural noun in lowercase, words joined by hyphens; an identifier follows the noun.

| Operation | Method and path | Answer |
|---|---|---|
| `list_<nouns>` | `GET /api/<nouns>` | 200 with a list (section 4) |
| `get_<noun>` | `GET /api/<nouns>/{id}` | 200 with the record |
| `create_<noun>` | `POST /api/<nouns>` | 201 with the new record |
| `update_<noun>` | `PATCH /api/<nouns>/{id}` | 200 with the changed record |
| `delete_<noun>` | `DELETE /api/<nouns>/{id}` | 204 with no body. The record is marked as removed and can be restored (section 2.1) |
| Any other, `<verb>_<noun>` | `POST /api/<nouns>/{id}/<verb>` | 200 with the changed record, or 204 |
| One on several records at once, `<verb>_<nouns>` | `PATCH /api/<nouns>` for `update`, otherwise `POST /api/<nouns>/<verb>`; the body names the records in `ids` | 200 with the changed records in `items`, or 204. It is recorded as one action and undone as one step |
| One that starts long work | `POST`, as its kind above | 202 with the task that was created |

- A resource that exists only inside another is nested one level, such as the sentences of a manuscript; a resource with an identifier of its own is addressed at the top level even when it belongs to a project, and the project is given as a query parameter of its list.
- An operation that starts long work creates a task and answers at once ([04](04-architecture.md) section 2.1). The status 202 is the one HTTP defines for a request "accepted for processing, but the processing has not been completed" ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#name-202-accepted)). The interface follows the task through the event stream of section 6.
- A request that arrives through the HTTP API is recorded with the origin `screen` (FR-7.3). Nothing in a request can state another origin.

### 2.1 Which operations ask for confirmation

Removing is kept reversible so that almost nothing the creator or an assistant does can lose work, and a question is asked only where a loss cannot be made good or where content gets a new place to go ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md)).

| Operation | What it does | Declared nature | Asks for confirmation |
|---|---|---|---|
| `delete_<noun>` | Marks the record as removed; its files and records stay | Makes a change | Never |
| `restore_<noun>` | Brings a removed record back | Makes a change | Never |
| `purge_<nouns>` | Deletes removed records and their files for good before their period ends, to free storage | Cannot be undone | Only for the content in the left column of the table below |
| — (done by the backend, not an operation of a caller) | Deletes for good what was removed longer ago than the period: 30 days unless the creator sets another length or switches it off | — | Never; the period is the time to restore |
| One that sends content to a destination the creator has set up: another host, a cloud host, or an assistant through its interface | — | Sends something off the machine | Never. An asset marked as not to leave the machine is refused (FR-1.3) |
| One that adds a destination or changes where it points, or that switches the assistant interface on | — | Makes a change | Always; the question states what kinds of content will be sent there |

| Asks before deleting for good ahead of the period | Does not ask |
|---|---|
| Content that came from outside the tool, such as imported recordings, manuscripts, images and models | A candidate that was never selected or ranked |
| Content edited by hand in the tool | Files derived from an asset, such as waveform peaks and previews |
| A model fine-tuned in the tool | Logs, and the environments and caches of modules |
| A candidate that is selected or ranked, and any output written for delivery | |
| A whole project or character | |

- No operation takes the destination of what it sends from its own inputs; content goes only to destinations kept in the settings.
- The backend checks the items an operation is about to delete against this table; nothing in a request grants the confirmation. When some of the items need it, the operation asks once and names those items.
- A subsystem that adds a kind of content places it in this table when it is designed. An operation does not ask for a reason of its own.
- Projects and assets added no kind of content to the table on 2026-12-08: an imported file is content that came from outside, and a project or a character is asked about as a whole. What the answer of an operation calls `asks` is the backend's finding by this table for one item.
- A record that holds no content of its own, such as a group or a tag, is not marked as removed: its `delete` operation takes effect at once and is reversed with undo ([05](05-data-model.md) section 10).
- The HTTP API is reached only from the tool's own screen, which shows the dialog before it sends the request; a request for deleting for good that arrives through it is the creator's confirmation.
- On the screen the question is the dialog of [07 UI/UX Design](07-uiux.md) section 6, shown before the request is sent. How an assistant's request waits for the creator is designed with the interface for assistants.

## 3. Requests and answers

Bodies are JSON in both directions, except where a file is sent (section 3.2).

### 3.1 Values

| Value | Written as | Basis |
|---|---|---|
| Names of members | Snake case, the same names as the fields of [05](05-data-model.md) | The generated types then match the data model without a mapping |
| Identifier of a record | A string, the UUID in its hyphenated form of 36 characters | 05 section 2 |
| Identifier of an action or a progress event | An integer | 05, `action` and `progress_event` |
| Time of an event | A string in UTC in the format of [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html), ending in `Z` | 05 section 2 |
| Time in media | An integer in flicks | 05 section 2. A JavaScript number holds integers exactly up to 2^53, which is more than 147 days in flicks |
| A value from a fixed set | The lowercase string that 05 lists | — |
| A member with no value | Present with `null` in an answer | A client then reads one shape |

A change sent with `PATCH` holds only the members to change. A member left out keeps its value, and `null` clears a member that may be empty, which is the meaning [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html) gives to a merge patch.

### 3.2 Files

- The content of an asset has a path of its own under the asset's, ending in `/content`, so that the browser can use it as the address of audio, video or an image.
- A file that never changes is answered with `Cache-Control: max-age=31536000, immutable`, as the trial of one sentence used ([04](04-architecture.md) section 8.1).
- A file sent by the browser is the body of one request to `POST /api/uploads`, with the media type `application/octet-stream`: the backend writes it to disk as it arrives and answers with the upload's identifier, size and SHA-256. The operation that creates a record from the file names the upload ([ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md) decisions 1 and 2). A form of several parts was measured and not used, because it writes a large file twice.
- A request for content that adds the query parameter `download` is answered with a `Content-Disposition` header that names the file after the record, so that the browser saves it. An asset held as a folder is answered as a ZIP archive.
- A request for a range of bytes is answered with that range, which Starlette's file response does, so that audio and video can be played from any position.

Assets are the only resource with content as of 2026-12-08.

## 4. Lists

A list operation answers with an object, never a bare array, so that members can be added without changing the shape.

| Member | Content |
|---|---|
| `items` | The records |
| `next_page_token` | Present when more records follow; sent back as the query parameter `page_token` to read on |

- A list that can grow without limit takes the query parameters `page_size` and `page_token`. The names and the rule that the shape allows paging from the start follow Google's guidance, which notes that "it is a backwards-incompatible change to add pagination to an existing method" ([AIP-158](https://google.aip.dev/158)). A list that stays short returns everything and never sends `next_page_token`.
- A filter is a query parameter named after the field it tests, such as `project_id` or `state`.
- The order is a query parameter `order_by` naming a field, with ` desc` after it for descending order ([AIP-132](https://google.aip.dev/132)). Each list states its default order and the fields it can be ordered by.

## 5. Errors

An error is answered with the status code that fits it and a body of the media type `application/problem+json` ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html); ADR-0028 decision 4).

| Member | Content |
|---|---|
| `type` | `about:blank`; the error is identified by `code` |
| `status` | The status code |
| `title` | A short description in English that is the same for every error with this code |
| `detail` | What happened in this case, in English, for whoever reads a log |
| `code` | A stable identifier in snake case, such as `project_not_found`. The interface finds its translated message by it (NFR-9) |
| `errors` | Only for a request that failed validation: a list of objects with `pointer`, a JSON Pointer to the member of the request, and `detail` |
| `module_error` | Only for a failure a module reported: the module's `code` and `message` as it sent them ([15 Module Protocol](15-module-protocol.md) section 9) |

An answer to a request for a project that does not exist:

```json
{
  "type": "about:blank",
  "title": "Project not found",
  "status": 404,
  "detail": "No project 019b0a52-7c1e-7d3a-9f41-2b8e6c0d4a17",
  "code": "project_not_found"
}
```

| Status | Used when | `code` |
|---|---|---|
| 404 | The record or the path does not exist | `<noun>_not_found`; `http_error` for an unknown path |
| 409 | The record exists but its state does not allow the operation, such as cancelling a task that has ended | One per case, named by the operation's subsystem |
| 422 | The request does not match what the operation declares | `invalid_request`, with `errors` |
| 500 | The backend failed | `internal_error`; `module_error` when a module reported the failure |
| 507 | The disk of the data folder has no room for what the request brings | `insufficient_storage` |

- A subsystem adds a code when the interface has to tell the case apart from others; each code is listed with its operation in section 9.
- The interface shows the translated message for `code`. When it has none it shows `title` and `detail`.
- The failure of an item of long work is not an HTTP error: the request that started the work was answered with 202. The item's error is recorded on its subtask and reaches the interface as a progress event ([04](04-architecture.md) section 6).
- Four handlers in the backend produce every error: one for the errors the operations raise, one for the errors of the server framework such as an unknown path, one for requests that fail validation, and one for any exception that nothing else handled, which is logged and answered as `internal_error` without its text.
- A path under `/api` that matches no operation is answered with 404 in this format. Every other path is answered with the interface's page, because the interface routes its own addresses ([07](07-uiux.md) section 1).

## 6. The event stream

The stream lets every open page show progress and changes it did not cause, without asking again and again. The interface holds one stream for everything it shows (ADR-0028 decision 5).

| Property | Value |
|---|---|
| Path | `GET /api/events`, answered as Server-Sent Events |
| Operation name | `follow_events` |
| Events | `progress`, `changed` and `resources` |
| Keeping the connection open | The server sends a comment line at intervals, as FastAPI's support for Server-Sent Events does |
| Opening | The server sends a comment line as soon as a connection opens. A proxy on the way, such as the development server's, can hold an answer back until its first bytes, and the browser reports the connection as open only when they arrive: without the line the interface showed the connection as lost for up to the interval above after every reconnection |

**`progress`** reports on long work.

- Its `id` is the identifier of its row in `progress_event`.
- Its data names the task and, where there is one, the subtask, with the row's `kind` and payload: `task`, `step` or `log`, as [04](04-architecture.md) section 4.5 lays out.

**`resources`** carries one reading of the computer's figures, in the form `get_resources` answers (section 9.2), once a second while a page follows the stream. It has no `id` and is not sent again after a reconnection.

**`changed`** reports that an operation changed data.

- It has no `id`, so it does not move the position from which a browser resumes.
- Its data holds `operation`, the name of the operation; `resource`, the plural noun of the path of what changed; and `id`, the record's identifier, or `null` when the operation changed several records. An operation that changes records of several resources sends one notice for each.
- A notice is sent for every change, whichever entry point it came through, including the changes a task makes when it writes a result.

**Reconnecting.** The browser reconnects by itself and sends the identifier of the last `progress` event it received as `Last-Event-ID`; the server continues with the rows after it. Notices of changes sent while the connection was down are not sent again, so the interface reads everything it shows again after a reconnection (section 8). A connection opened without `Last-Event-ID` receives the events that follow, and the page reads the state as it is through ordinary requests.

**Shared by tabs.** A shared worker holds the connection and passes each event to every tab of the browser (ADR-0028 decision 6). It also tells the tabs when the connection is lost and when it returns, which the interface shows ([07](07-uiux.md) section 5). A private window has a worker and a connection of its own. Where the browser offers no shared worker, a tab holds a connection itself.

The worker has to find out by itself that a tab is gone, because a message port gives no event when its other side closes: the `close` event was removed from the HTML specification on 2026-10-02 ([whatwg/html pull request 13016](https://github.com/whatwg/html/pull/13016)). A tab tells the worker when its page is hidden for good (`pagehide`), and the worker asks every tab at intervals whether it is still there and drops one that does not answer. The interval is given in [11 Configuration](11-config.md) section 3.

## 7. Types of the interface

The interface's types and the functions that call the HTTP API are generated from the backend's OpenAPI description, so that a call with the wrong inputs fails the type check (ADR-0029 decisions 1 to 3).

| Step | What happens |
|---|---|
| 1 | A script of the backend writes the description to a file by calling the application's own method for it, without starting a server |
| 2 | `@hey-api/openapi-ts` reads the file and writes the types and one function per operation into a folder of `frontend/` |
| 3 | The description and the generated files are committed with the change that caused them |

- Both steps are run whenever an operation is added or its inputs or answer change. A test generates them again and fails when the result differs from the committed files ([09 Test Strategy](09-testing.md)).
- The description states the error body of section 5 as the `default` answer of every operation under `application/problem+json`, so that the generated functions carry its type. FastAPI files a declared model under `application/json`, so the backend corrects this in the one place where it builds the description. With a `default` answer declared, FastAPI leaves its own description of a validation error out.
- The generated functions are set to throw the error body when a request fails (`throwOnError`), because Pinia Colada takes a query or mutation as failed when its function throws (section 8). Left at the generator's default, a function returns the error beside the data and nothing would be shown as failed.
- Generated files are not edited by hand.

## 8. Reading and changing data in the interface

Every screen reads server data through a query and changes it through a mutation of Pinia Colada, so that loading, failure and refreshing behave the same everywhere (ADR-0029 decisions 4 to 6).

| Rule | Value |
|---|---|
| Key of a query | Begins with the resource's plural noun as in the path, then the identifier or the filters: the list of projects under `projects`, one project under `projects` and its identifier |
| A query | Calls the generated function of one operation that reads |
| A mutation | Calls the generated function of one operation that changes, and on success invalidates the keys of what it changed |
| A `changed` event | Invalidates the queries whose key begins with the event's `resource` |
| A `progress` event | Is written into the cached data of the task it belongs to |
| After the stream reconnects | Every query is invalidated |
| An error | Reaches the screen as the object of section 5; the screen shows it by the rules of [07](07-uiux.md) section 5 |

Invalidating marks every matching query as out of date and fetches again only those a screen is showing. Pinia stores hold only what belongs to the interface itself, such as what is selected; server data is not copied into them.

**During development** the Vite server forwards requests under `/api` to the backend, so that the page and the HTTP API share one origin as they do when the backend serves the built files (ADR-0004 decision 2). The event stream passed through this forwarding in both trials (04 section 8.1; ADR-0028).

## 9. Operations

Each subsystem lists its operations here when it is designed: name, method and path, inputs, answer, error codes, and whether the operation makes a change, cannot be undone or sends something off the computer (ADR-0007 decision 2). An operation that deletes for good also states which content of section 2.1 it can touch.

| Operation | Method and path | Purpose | Added by |
|---|---|---|---|
| `follow_events` | `GET /api/events` | The event stream of section 6 | The conventions |
| `get_about` | `GET /api/about` | The tool's `name` and `version`, for the interface to show which backend it talks to. Reads only; no error codes of its own | The conventions |

### 9.1 Projects and assets

Designed on 2026-12-08; the records are in [05](05-data-model.md), the screens in the [feature specification](features/01-projects-and-assets.md). In the tables below, "Changes" means the operation makes a change that undo covers, "Changes, no undo" one that undo does not cover (05 section 10), and "Cannot be undone" one that deletes for good. An operation with an identifier in its path answers 404 with `<noun>_not_found` when the record does not exist; that code is not repeated in the tables.

A record is answered with the fields of its table in 05 and these members besides:

| Record | Added members |
|---|---|
| A project | `group_ids`; `deletes_at`, the time it will be deleted for good, null unless it is removed and the period is on |
| A character | `deletes_at` |
| An asset | `tags`, the names of its tags; `group_ids`; `format`, for a model; `licence`, the licence record in full; `missing`, true when its file was not found; `deletes_at`. `path` is left out: content is read at the asset's address |

A removed record is answered by its `get` operation and refused by every operation that changes it except `restore`, with 409 and `<noun>_removed`.

**Projects**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_projects` | `GET /api/projects` | Query: `q`, part of a name; `group_id`; `order_by` of `name` or `created_at` (default `created_at desc`) | The projects that are not removed. Not paged | Reads |
| `get_project` | `GET /api/projects/{id}` | — | The project | Reads |
| `create_project` | `POST /api/projects` | `name`; optional `group_ids` | 201 with the project | Changes, no undo |
| `update_project` | `PATCH /api/projects/{id}` | Any of `name`, `group_ids` | The project | Changes |
| `delete_project` | `DELETE /api/projects/{id}` | — | 204 | Changes |
| `restore_project` | `POST /api/projects/{id}/restore` | — | The project. 409 `project_not_removed` when it is not removed | Changes |

**Characters**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_characters` | `GET /api/characters` | Query: `q`; `order_by` of `name` or `created_at` (default `name`) | The characters that are not removed. Not paged | Reads |
| `get_character` | `GET /api/characters/{id}` | — | The character | Reads |
| `create_character` | `POST /api/characters` | `name` | 201 with the character | Changes, no undo |
| `update_character` | `PATCH /api/characters/{id}` | `name` | The character | Changes |
| `delete_character` | `DELETE /api/characters/{id}` | — | 204 | Changes |
| `restore_character` | `POST /api/characters/{id}/restore` | — | The character. 409 `character_not_removed` | Changes |

**Uploads**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `create_upload` | `POST /api/uploads` | The file as the body (section 3.2) | 201 with `id`, `size`, `sha256`. 507 `insufficient_storage` when the stated size exceeds the free space of the data folder's disk | Changes, no undo |
| `delete_upload` | `DELETE /api/uploads/{id}` | — | 204. Deletes the file at once; used when an import is given up | Changes, no undo |

An upload is not content of the tool until an asset takes it, so creating and deleting one writes no `action` row and sends no notice.

**Assets**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_assets` | `GET /api/assets` | Query: `scope`, with `project_id` or `character_id` where the scope needs it; `kind`; `tag`, which may be given several times, for assets that carry all of them; `group_id`; `q`, part of a name; `order_by` of `created_at` or `name` (default `created_at desc`); `page_size`, `page_token` | A page of the assets that are not removed and whose project or character is not removed (section 4) | Reads |
| `get_asset` | `GET /api/assets/{id}` | — | The asset | Reads |
| `get_asset_content` | `GET /api/assets/{id}/content` | Query: `download` (section 3.2) | The file. 404 `asset_content_missing` when the asset is held as records, was deleted for good, or its file was not found | Reads |
| `list_asset_sources` | `GET /api/assets/{id}/sources` | — | What the asset was made from: for each row of `asset_source_link` its `role` and the source asset, with `purged` true for one that was deleted for good | Reads |
| `list_asset_uses` | `GET /api/assets/{id}/uses` | — | Where the asset is used (05, `tag and asset_tag`): each item has `project`, null for a use outside a project, and `as`, one of `source`, `candidate`, `selected` or the name a kind of work gives | Reads |
| `create_asset` | `POST /api/assets` | `name`, `kind`, `scope` with `project_id` or `character_id`; one of `upload`, an object with `id` and `file_name`, for an asset held as a file, or `format` with `files`, a list of objects with `name` and `upload_id`, for a model held as a folder; optional `description`, `source`, `licence_id`, `protected`, `tags`, `group_ids` | 201 with the asset. 404 `upload_not_found`; 422 `model_files_mismatch` when `files` are not the files the format lists | Changes, no undo |
| `update_asset` | `PATCH /api/assets/{id}` | Any of `name`, `description`, `source`, `licence_id`, `protected`, `scope` with `project_id` or `character_id`, `tags`, `group_ids`. `tags` and `group_ids` replace the whole set | The asset | Changes |
| `update_assets` | `PATCH /api/assets` | `ids`, and any of `source`, `licence_id`, `protected`, `scope` with its identifier, `add_tags`, `remove_tags`, `add_group_ids`, `remove_group_ids` | The assets in `items` | Changes |
| `delete_asset` | `DELETE /api/assets/{id}` | — | 204 | Changes |
| `delete_assets` | `POST /api/assets/delete` | `ids` | 204 | Changes |
| `restore_asset` | `POST /api/assets/{id}/restore` | — | The asset. 409 `asset_not_removed` | Changes |
| `list_model_formats` | `GET /api/model-formats` | — | The model formats of [15 Module Protocol](15-module-protocol.md) section 11: `name`, `function`, and `files` with the name and description of each | Reads |

- `kind` and `held_as` are set when an asset is created and do not change, and no operation changes an asset's file.
- The extension of an asset held as a file is taken from `file_name`.
- Changing `scope` moves no file (05 section 6).
- The mark `protected` does not limit the HTTP API, which serves the creator's own screen; it limits the interface for assistants and the sending of work to another host (FR-1.3).

**Tags, groups and licences**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_tags` | `GET /api/tags` | Query: `q`, the start of a name | The tags with `name` and `asset_count`, by name. Not paged | Reads |
| `list_groups` | `GET /api/groups` | — | The groups with `project_count` and `asset_count`, by name. Not paged | Reads |
| `create_group` | `POST /api/groups` | `name` | 201 with the group. 409 `group_name_taken` | Changes |
| `update_group` | `PATCH /api/groups/{id}` | `name` | The group. 409 `group_name_taken` | Changes |
| `delete_group` | `DELETE /api/groups/{id}` | — | 204. The group and its memberships are deleted at once (section 2.1) | Changes |
| `list_licences` | `GET /api/licences` | Query: `q`, part of an identifier or a name | The licence records. Not paged | Reads |
| `create_licence` | `POST /api/licences` | The fields of `licence` in 05 except `entered_by`, which is `creator` | 201 with the licence | Changes, no undo |
| `update_licence` | `PATCH /api/licences/{id}` | Any of those fields | The licence. 409 `licence_not_editable` for a record a module or a download entered | Changes |

A tag has no operations of its own beyond the list: it is created and deleted by the `tags` of the assets (05). Membership of a group is changed through `group_ids` of the project or asset.

**Removed content**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_removed_items` | `GET /api/removed-items` | — | `items`, each with `resource`, `id`, `name`, `kind` for an asset, `removed_at`, `deletes_at`, `size` in bytes (for a project or a character, the sum of its assets) and `asks`, true when deleting it for good ahead of its period needs the confirmation of section 2.1; and `total_size`. An asset of a removed project is not listed by itself | Reads |
| `purge_removed_items` | `POST /api/removed-items/purge` | `items`, a list of objects with `resource` and `id`; or `all` set to true | 200 with `kept_as_global`, the assets that were kept and became global because something outside their project or character uses them (ADR-0032 decision 7). 409 `item_not_removed` when an item is in use | Cannot be undone |

The backend's own deletion at the end of the period is not an operation. It writes an `action` row with the origin `backend` and sends the same notices.

**Undo and redo**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `get_undo_state` | `GET /api/undo-state` | Query: `project_id`; left out for the line outside projects | `undo` and `redo`: the action each would apply, or null | Reads |
| `list_actions` | `GET /api/actions` | Query: `project_id`, or `outside_projects` set to true; `page_size`, `page_token` | A page of actions, newest first, each with `id`, `operation`, `origin`, `summary`, `undone`, `can_undo`, `created_at` | Reads |
| `undo_action` | `POST /api/actions/{id}/undo` | — | The action, with `skipped`, the members that were left as they are because they changed since (05 section 10). 409 `action_not_next` when the action is not the one `get_undo_state` names, so that a page showing an older state cannot undo something else | Changes, no undo |
| `redo_action` | `POST /api/actions/{id}/redo` | — | As `undo_action` | Changes, no undo |

`get_undo_state` is one record chosen by a query parameter, not a record with an identifier; its query key in the interface begins with `actions`, so that every change refreshes it.

**Settings**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `get_settings` | `GET /api/settings` | — | Every setting of [11 Configuration](11-config.md) section 4 with its value, and `warnings` about the data folder (05 section 6) | Reads |
| `update_settings` | `PATCH /api/settings` | Any of the settings | The settings | Changes, no undo |

**Notices.** Each operation that changes data sends a `changed` notice for every resource it changed (section 6): one that changes the tags or groups of assets also sends `tags` or `groups`, since their counts change; removing, restoring and deleting for good also send `removed-items`; and every operation that writes an `action` row sends `actions`.

**Codes added**, each with a message in the interface:

| Status | Codes |
|---|---|
| 404 | `project_not_found`, `character_not_found`, `asset_not_found`, `asset_content_missing`, `upload_not_found`, `group_not_found`, `licence_not_found`, `action_not_found` |
| 409 | `project_removed`, `character_removed`, `asset_removed`, `project_not_removed`, `character_not_removed`, `asset_not_removed`, `item_not_removed`, `group_name_taken`, `licence_not_editable`, `action_not_next` |
| 422 | `model_files_mismatch` |
| 507 | `insufficient_storage` |

### 9.2 Tasks, system resources and modules

Designed on 2026-12-10; the records are in [05](05-data-model.md), the rules of the scheduler in [04](04-architecture.md) section 4, the screens in [F02](features/02-tasks-and-system-resources.md) and [F03](features/03-modules.md). "Nature" is as in section 9.1. None of these operations is covered by undo: a task is taken back by cancelling it, and what a module holds on this computer is set again.

A task is answered with the fields of its table and these members besides: `project_name`; `module_name`, once a module was chosen; `done`, `failed` and `total`, the numbers of its subtasks; `waits_for`, the reason a waiting task cannot start, or null: `module_not_installed`, `module_needs_setting`, `module_not_usable`, `module_missing`, `other_task`, `queue_paused`.

**Tasks**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_tasks` | `GET /api/tasks` | Query: `project_id`; `state`, repeatable; `page_size`, `page_token` | A page of tasks that were not cleared: the running, then the waiting in their order, then the ended with the latest first | Reads |
| `get_task` | `GET /api/tasks/{id}` | — | The task. 404 `task_not_found` | Reads |
| `list_subtasks` | `GET /api/tasks/{id}/subtasks` | Query: `state`, repeatable; `page_size`, `page_token` | A page of subtasks by `ordinal`, each with its state, `segment_id`, `asset_id`, `error` and times | Reads |
| `cancel_task` | `POST /api/tasks/{id}/cancel` | — | The task. A waiting task is cancelled in the answer; a running one is answered while it stops, and its `progress` event reports the end. 409 `task_ended` | Changes, no undo |
| `retry_task` | `POST /api/tasks/{id}/retry` | — | The task, waiting again with its failed and cancelled subtasks waiting and its finished ones kept. 409 `task_not_ended` for a waiting or running task; 409 `task_nothing_to_retry` for a finished one | Changes, no undo |
| `move_task` | `POST /api/tasks/{id}/move` | `to`: `first`, `up` or `down` | The task with its new `position`, marked as placed by the creator. `first` places it before every waiting task; `up` and `down` exchange it with the waiting task next to it and change nothing at an end. 409 `task_not_waiting` | Changes, no undo |
| `clear_tasks` | `POST /api/tasks/clear` | `ids`, or `ended` set to true for every finished and cancelled task | `cleared`, the number of tasks taken out of the list. Failed tasks are cleared only by `ids`. Nothing a task produced is removed. 409 `task_not_ended` when an identifier names a waiting or running task | Changes, no undo |

Pausing and resuming the queue is `update_settings` with `queue_paused`.

**System resources**

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `get_resources` | `GET /api/resources` | — | One reading (04 section 4.6): `cpu_percent`; `memory` with `used` and `total` in MiB; `graphics_cards`, each with `name`, `busy_percent` and `memory` with `used` and `total` in MiB, or null with `graphics_unavailable`, the reason, when the cards cannot be read; `storage` with `free` in MiB and `low` | Reads |

The interface shows the readings of the `resources` event (section 6); this operation serves a caller without the stream, such as an assistant.

**Modules**

A module is answered with the fields of its table and these members besides: `state`, one of `not_installed`, `installing`, `needs_setting`, `ready`, `loaded`, `working`, `not_usable`, `missing`; `reason` for `needs_setting`, `not_usable` and `missing`; `task_id` while installing or working; the declared `engine`, `licences`, `functions` with their names, `modes`, `models`, `storage` and the schema of `settings`; `measured`, the rows of `module_memory`; and while loaded, `mode`, `graphics_memory` and `idle_since`.

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_modules` | `GET /api/modules` | — | The newest version of every module, by name | Reads |
| `get_module` | `GET /api/modules/{id}` | — | The module. 404 `module_not_found` | Reads |
| `update_module` | `PATCH /api/modules/{id}` | `settings`; `interpreter_path` | The module. 422 with `errors` naming the refused settings (section 5) | Changes, no undo |
| `install_module` | `POST /api/modules/{id}/install` | `offline`, optional | 201 with the task that builds the environment. 409 `module_installing` when one is waiting or running; 507 `insufficient_storage` when the disk has less room than the declaration states | Changes, no undo; fetches from outside the computer |
| `stop_module` | `POST /api/modules/{id}/stop` | — | The module, no longer loaded. 409 `module_busy` while it works; 409 `module_not_loaded` | Changes, no undo |
| `scan_modules` | `POST /api/modules/scan` | — | `found`, the number of modules, and `set_aside`, the number of folders with a problem | Changes, no undo |
| `list_module_problems` | `GET /api/module-problems` | — | The folders set aside at the last reading, each with `folder` and `reason` | Reads |
| `get_module_log` | `GET /api/modules/{id}/log` | Query: `lines`, at most 500, 100 when left out | `lines`, the last lines the module wrote to its log | Reads |
| `list_function_defaults` | `GET /api/function-defaults` | Query: `project_id`, optional | For every function that some installed module provides: `function`, `modules` that provide it, the tool's `default` and, with `project_id`, the project's | Reads |
| `set_function_default` | `POST /api/function-defaults` | `function`; `module_name`, or null to clear it; `project_id` for a project's default | The function's entry as `list_function_defaults` gives it. 422 when the module does not provide the function | Changes, no undo |

`install_module` is the one operation here that fetches from outside the computer; the interface shows the licences and the size before calling it (FR-7.11), and an assistant's call waits for the creator's confirmation by the rule of [ADR-0007](adr/0007-assistant-interface.md) decision 3.

**Notices.** A change to a task is reported by its `progress` events and sends no `changed` notice. `update_module`, `stop_module`, `scan_modules`, the end of an installation and every change of a module's state send `changed` for `modules`; `set_function_default` sends it for `function-defaults`.

**Codes added**, each with a message in the interface:

| Status | Codes |
|---|---|
| 404 | `task_not_found`, `module_not_found` |
| 409 | `task_ended`, `task_not_ended`, `task_not_waiting`, `task_nothing_to_retry`, `module_installing`, `module_busy`, `module_not_loaded` |

### 9.3 Manuscript

Designed on 2026-12-10; the records are in [05](05-data-model.md) section 12, the screen in [F04](features/04-manuscript.md). Every operation that changes a manuscript is one action of its project and is covered by undo (05 section 10), except where the table says otherwise.

A sentence is answered with the fields of `manuscript_sentence` and these members besides: `number`, its number in the manuscript; `flags`; `changed`, true when `imported_text` is set; and the members of section 9.4. A part is answered with its fields and `sentence_count`.

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_manuscripts` | `GET /api/projects/{id}/manuscripts` | — | The manuscripts of the project, each with its asset's `name`, its settings and its numbers of parts and sentences | Reads |
| `get_manuscript` | `GET /api/manuscripts/{id}` | — | The manuscript with its sources in order. 404 `manuscript_not_found` | Reads |
| `inspect_manuscript_files` | `POST /api/manuscripts/inspect` | `asset_ids` | For each file what an import would find: `converter`, `characters`, `headings` as a list of level and text, `tracked_changes`, and `problem` with a code when the file cannot be imported: `file_unreadable`, `file_protected`, `file_has_no_text`, `file_too_large`, `csv_invalid` | Reads |
| `import_manuscript` | `POST /api/projects/{id}/manuscripts` | `name`; `files`, in order, each with `asset_id` and `choices`; or `manuscript_id` in place of `name` to add the files to a manuscript | The manuscript with `created`, the numbers of chapters, sections and sentences made. Nothing is kept when a file fails: 422 `manuscript_import_failed` with the file and the place | Changes, undo |
| `update_manuscript` | `PATCH /api/manuscripts/{id}` | `name`, `text_voice_id`, `title_voice_id`, `reading_notation` | The manuscript | Changes, undo |
| `list_manuscript_parts` | `GET /api/manuscripts/{id}/parts` | — | Every part in order, as a flat list with `parent_id`, and for each the numbers of section 9.4 | Reads |
| `update_manuscript_part` | `PATCH /api/manuscript-parts/{id}` | `title` | The part | Changes, undo |
| `split_manuscript_part` | `POST /api/manuscript-parts/split` | `sentence_id`, the first sentence of the new part; `level`, `chapter` or `section`; `title`, or `heading` set to true to make the sentence its heading | The new part | Changes, undo |
| `merge_manuscript_parts` | `POST /api/manuscript-parts/{id}/merge` | — | The part before it, which now holds the sentences and sections of both. 409 `manuscript_part_is_first` | Changes, undo |
| `list_manuscript_sentences` | `GET /api/manuscripts/{id}/sentences` | Query: `part_id`; `filter`, repeatable, one of `flagged`, `changed` and those of section 9.4; `page_size`, `page_token` | A page of sentences in order. With `part_id` and no `page_size`, every sentence of the part | Reads |
| `get_manuscript_sentence` | `GET /api/manuscript-sentences/{id}` | — | The sentence. 404 `manuscript_sentence_not_found` | Reads |
| `create_manuscript_sentence` | `POST /api/manuscript-sentences` | `after_id`, `text`, `starts_paragraph` | The sentence | Changes, undo |
| `update_manuscript_sentence` | `PATCH /api/manuscript-sentences` | `ids`; `revision` when one sentence's `text` is set; any of `text`, `starts_paragraph`, `kind`, and of section 9.4 `spoken_text`, `voice_id`, `speed`, `pause_after`, `gain_db`; `restore` set to true to return to the imported text | The sentences. 409 `manuscript_sentence_changed` with the current sentence when `revision` is not its revision | Changes, undo |
| `split_manuscript_sentence` | `POST /api/manuscript-sentences/{id}/split` | `at`, the number of characters in the first of the two; `revision` | The two sentences. The first keeps the identifier, the flags before `at` and the imported text; neither has a selected take | Changes, undo |
| `merge_manuscript_sentences` | `POST /api/manuscript-sentences/{id}/merge` | — | The sentence before it, holding the text of both. 409 `manuscript_sentence_is_first` for the first of a part | Changes, undo |
| `delete_manuscript_sentences` | `POST /api/manuscript-sentences/delete` | `ids` | `deleted` | Changes, undo |
| `add_manuscript_flag` | `POST /api/manuscript-sentences/{id}/flags` | `start` and `length`, optional; `note` | The sentence | Changes, undo |
| `remove_manuscript_flag` | `DELETE /api/manuscript-flags/{id}` | — | The sentence | Changes, undo |
| `export_manuscript` | `POST /api/manuscripts/{id}/export` | — | The asset of the CSV file written (F04 section 4), which the interface then downloads (section 3.2) | Changes, no undo: the file is an asset that is removed like any other |

**Notices.** Every change sends `changed` for `manuscript` with the manuscript's identifier, and with the identifiers of the parts whose sentences changed, so that a tab showing another part reads nothing again.

### 9.4 Speech generation and review

Designed on 2026-12-10; the screen is in [F05](features/05-speech-generation-and-review.md). The operations on candidates, selections, reviews and marks take a segment and are the same for every kind of work; they are listed here because speech is the first to use them.

A sentence carries, besides the members of section 9.3: `state`, one of `none`, `working`, `current`, `stale`, `failed` (F05 section 2.1), where `failed` means that the selected take failed a check or the last generation failed, with `problem` giving the reason; `passed`; `selected`, the selected candidate with its asset, duration and checks, or null; `candidate_count`; `marks`; `readings`, the readings in force with the source of each, `rule` or `sentence`; `voice_name`; `advice`, the reasons of F05 section 2.6. A part carries `passed_count` and `stale_count` beside `sentence_count`. The filters added to `list_manuscript_sentences` are `no_take`, `stale`, `failed`, `marked` with `mark_kind_id` optional, `not_passed` and `advised`.

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_speech_voices` | `GET /api/manuscripts/{id}/voices` | — | The voices, each with `sentence_count`, the sentences that use it, and `problem` when it cannot generate: `voice_model_missing`, `voice_reference_missing`, `voice_reference_length`, `no_module_for_model`, or a reason of section 9.2's `waits_for` | Reads |
| `create_speech_voice` | `POST /api/manuscripts/{id}/voices` | The fields of `speech_voice`; `copy_of` to start from another | The voice. The first voice of a manuscript becomes both of its defaults | Changes, undo |
| `update_speech_voice` | `PATCH /api/speech-voices/{id}` | The fields | The voice | Changes, undo |
| `delete_speech_voice` | `DELETE /api/speech-voices/{id}` | — | Nothing. 409 `speech_voice_in_use` while a sentence or a default names it | Changes, undo |
| `describe_speech_parameters` | `GET /api/speech-voices/parameters` | Query: `model_asset_id` or `module_name` | The module that would generate, the common parameters it supports and the schema of its own ([15](15-module-protocol.md) section 11) | Reads |
| `generate_speech` | `POST /api/manuscripts/{id}/generate` | One of `sentence_ids`, `part_id`, or neither for the manuscript; `scope`: `needed`, the sentences without a take or stale, or `again`, one more take of each; `voice_id`, to try a voice | 202 with the task (section 9.2) and `sentences`, how many it covers. 409 `nothing_to_generate`; 409 `speech_cannot_generate` with the voice's `problem` | Starts long work |
| `list_reading_rules` | `GET /api/manuscripts/{id}/reading-rules` | — | The rules, each with `sentence_count`, the sentences that contain its phrase, and `stale_count` of those | Reads |
| `preview_reading_rule` | `POST /api/manuscripts/{id}/reading-rules/preview` | `phrase` | `sentence_count`, the first sentences that contain it, and the rules that already cover part of it | Reads |
| `create_reading_rule`, `update_reading_rule`, `delete_reading_rule` | `POST /api/manuscripts/{id}/reading-rules`; `PATCH` and `DELETE /api/reading-rules/{id}` | The fields of `reading_rule` | The rule. 422 `invalid_reading` | Changes, undo |
| `suggest_readings` | `GET /api/readings` | Query: `text` | For each character of the text with more than one reading: its readings in order, in the stored spelling and in Zhuyin | Reads |
| `set_sentence_readings` | `PUT /api/manuscript-sentences/{id}/readings` | `readings`, each with `position` and `reading`, in either notation; the list replaces the sentence's own | The sentence. 422 `invalid_reading` | Changes, undo |
| `list_candidates` | `GET /api/segments/{id}/candidates` | — | The candidates of the segment, oldest first, each with its asset, `duration`, `checks`, `settings` as generated, `current`, whether it was made from the inputs as they stand, and `rank`, its position in the selection or null | Reads |
| `select_candidate` | `POST /api/segments/{id}/select` | `asset_id`; `rank`, 1 when left out; or `asset_id` with `rank` null to take it out of the ranking | The selection of the segment | Changes, undo |
| `set_review` | `POST /api/segments/review` | `segment_ids`, `passed` | The reviews | Changes, undo |
| `list_mark_kinds`, `create_mark_kind`, `update_mark_kind`, `delete_mark_kind` | `GET` and `POST /api/projects/{id}/mark-kinds`; `PATCH` and `DELETE /api/mark-kinds/{id}` | `name`, `colour` | The kind. Deleting a kind keeps its marks as notes | Changes, undo |
| `add_segment_mark` | `POST /api/segments/marks` | `segment_ids`; `kind_id` or `text` or both; `start` and `end` for a stretch, with one segment | The marks | Changes, undo |
| `update_segment_mark`, `remove_segment_mark` | `PATCH` and `DELETE /api/segment-marks/{id}` | `kind_id`, `text`, `start`, `end` | The mark | Changes, undo |
| `get_audio_peaks` | `GET /api/assets/{id}/peaks` | — | `points_per_second`, `duration` in flicks and `peaks`, the lowest and highest value of each point as integers from −128 to 127. Computed and kept on the first request for an audio asset that has none | Reads |

The audio itself is read with `get_asset_content` (section 9.1), which answers ranges and marks the content as unchanging.

**Notices.** The end of each subtask of `generate_speech` reaches the interface as a `progress` event that names the sentence's segment, on which the interface reads that sentence again. The other changes send `changed` for `manuscript` as in section 9.3; a change of a voice or a rule names no part, and the interface reads the part it shows again.

### 9.5 Joining and audio output

Designed on 2026-12-10; the screen is in [F06](features/06-joining-and-audio-output.md). Confirming a part is `set_review` on the part's segment, and the outputs of a part are read with `list_candidates` (section 9.4). The pauses, the format and the tags are set with `update_manuscript`, which takes the output fields of `manuscript` (05 section 12).

| Operation | Method and path | Inputs | Answer | Nature |
|---|---|---|---|---|
| `list_output_parts` | `GET /api/manuscripts/{id}/output-parts` | — | The parts that are output as one file each, in order: `sequence`, `title` with the chapter's, `segment_id`, `sentence_count`, `passed_count`, `missing_count`, the sentences without a selected take, `duration` of the joined audio in flicks, `confirmed`, `output_state`, one of `none`, `working`, `current`, `stale`, `failed`, and `output`, the selected output with its asset and `loudness`. Besides: `book`, the same for the whole book as one file, and `ffmpeg`, the path found or null | Reads |
| `output_audio` | `POST /api/manuscripts/{id}/output` | One of `part_ids`; `needed` set to true for every part whose output is missing or stale; `book` set to true for the whole book as one file; `sentence_ids` for a sample | 202 with the task and `parts`, how many it covers. 409 `nothing_to_output`; 409 `output_sentences_missing` naming the parts; 409 `ffmpeg_not_found` | Starts long work |
| `download_outputs` | `GET /api/manuscripts/{id}/outputs` | Query: `part_id`, repeatable; every part when left out | A ZIP archive of the selected output of each part, written without compression as it is sent. 409 `nothing_to_download` | Reads |

**Notices.** The end of each part's subtask is a `progress` event naming the part's segment. A change of a pause, a volume, a tag or a take changes `output_state` without a notice of its own: the interface reads `list_output_parts` again on the `changed` notice of `manuscript`.

**Codes added** by sections 9.3 to 9.5: besides those below, 409 `nothing_to_output`, `output_sentences_missing`, `ffmpeg_not_found`, `nothing_to_download`.

| Status | Codes |
|---|---|
| 404 | `manuscript_not_found`, `manuscript_part_not_found`, `manuscript_sentence_not_found`, `speech_voice_not_found`, `reading_rule_not_found`, `segment_not_found`, `candidate_not_found`, `mark_kind_not_found` |
| 409 | `manuscript_sentence_changed`, `manuscript_sentence_is_first`, `manuscript_part_is_first`, `speech_voice_in_use`, `nothing_to_generate`, `speech_cannot_generate` |
| 422 | `manuscript_import_failed`, `invalid_reading` |
