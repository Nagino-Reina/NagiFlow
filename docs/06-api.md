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
- A file sent by the browser is a `multipart/form-data` request.

Which resources have content, and whether a large file is uploaded or read from a folder of the computer, is designed with projects and assets.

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
| Events | `progress` and `changed` |
| Keeping the connection open | The server sends a comment line at intervals, as FastAPI's support for Server-Sent Events does |
| Opening | The server sends a comment line as soon as a connection opens. A proxy on the way, such as the development server's, can hold an answer back until its first bytes, and the browser reports the connection as open only when they arrive: without the line the interface showed the connection as lost for up to the interval above after every reconnection |

**`progress`** reports on long work.

- Its `id` is the identifier of its row in `progress_event`.
- Its data names the task and, where there is one, the subtask, with the row's payload. What a payload holds is designed with tasks and scheduling.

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
