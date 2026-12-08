# ADR-0028: Conventions of the HTTP API

- Status: Accepted
- Date: 2026-12-08
- Deciders: project owner

## Context
The browser interface calls the backend's operations through the HTTP API, and the assistant interface is a second entry point to the same operations ([ADR-0007](0007-assistant-interface.md) decision 1). Every subsystem from projects and assets onward adds operations, so four things have to be the same for all of them before the first is designed ([13 Roadmap & Milestones](../13-roadmap.md), subsystem 2): how an operation is named and where its path is, how an error is reported, and how the interface follows long work. [04 System Architecture](../04-architecture.md) section 8 listed them as open.

What is already decided: the backend is one FastAPI application on Uvicorn that also serves the interface's files ([ADR-0004](0004-backend-language-and-server.md)); an operation that makes a change is recorded with its name and origin ([05 Data Model & Storage](../05-data-model.md), `action`); long work becomes a task and returns at once, and progress events are written to a table with an increasing identifier and pushed as Server-Sent Events ([ADR-0005](0005-job-scheduling.md) decision 6); the tool has one user and listens on the local address only (NFR-8, [11 Configuration](../11-config.md)); the interface's messages are translated (NFR-9).

What the sources say, as read on 2026-12-08:

- FastAPI answers an error with a JSON object holding `detail`, and its guide to [handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/) states "You could add a custom exception handler with `@app.exception_handler()`". The guide does not mention RFC 9457.
- FastAPI's guide to [generating clients](https://fastapi.tiangolo.com/advanced/generate-clients/) states that "FastAPI uses the **function name**, the **path**, and the **HTTP method/operation** to generate that operation ID". Its page on [advanced configuration of path operations](https://fastapi.tiangolo.com/advanced/path-operation-advanced-configuration/) shows the function name used alone, with the warning that "you have to make sure each one of your *path operation functions* has a unique name".
- FastAPI serves a built frontend with [`app.frontend()`](https://fastapi.tiangolo.com/tutorial/frontend/), which "checks *path operations* first" and can answer other navigation with `index.html`. Its documentation gives no advice on a version number or a prefix for the paths of an API.
- [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) defines a JSON object for errors, sent as `application/problem+json`, with the members `type`, `status`, `title`, `detail` and `instance`. When `type` is absent "its value is assumed to be "about:blank"". "Problem type definitions MAY extend the problem details object with additional members", and clients "MUST ignore any such extensions that they don't recognize".
- Google's API design guidance states that APIs should "prefer standard methods over custom methods" ([AIP-121](https://google.aip.dev/121)). For a custom method, "`POST` **must** be used if the method has side effects", and its name "**should** be a verb followed by a noun" ([AIP-136](https://google.aip.dev/136)). AIP-136 writes the custom verb after a colon.
- MDN states of [`EventSource`](https://developer.mozilla.org/en-US/docs/Web/API/EventSource) that, when not used over HTTP/2, the number of open connections is limited per browser and domain to "a very low number (6)". The [HTML standard](https://html.spec.whatwg.org/multipage/server-sent-events.html) names "sharing a single EventSource object using a shared worker" as a way to avoid the limit. Uvicorn serves HTTP/1.1.
- InvokeAI mounts every router under [`prefix="/api"`](https://github.com/invoke-ai/InvokeAI/blob/435c886c0a5581cf374e63889991ebf0c3e269b4/invokeai/app/api_app.py) and gives each route an explicit operation ID in snake case, such as [`operation_id="enqueue_batch"`](https://github.com/invoke-ai/InvokeAI/blob/435c886c0a5581cf374e63889991ebf0c3e269b4/invokeai/app/api/routers/session_queue.py). Its browser receives every queue event over [one connection](https://github.com/invoke-ai/InvokeAI/blob/435c886c0a5581cf374e63889991ebf0c3e269b4/invokeai/app/api/sockets.py).
- ComfyUI [prefixes every route with `/api`](https://github.com/comfyanonymous/ComfyUI/blob/43fe2cb065644a654adbefc5d06f60b0cf098b73/server.py) and writes its newer actions as a path segment, such as `/jobs/{job_id}/cancel`. Open WebUI mounts its routers under [`/api/v1/`](https://github.com/open-webui/open-webui/blob/f8e9e6cef585b4bb83029d717ac4bef47ddb2a28/backend/open_webui/main.py).

A trial on 2026-12-08, with FastAPI 0.165.2 in Microsoft Edge 158 on the development computer, checked the parts that had not been run before:

- With the function name as the operation ID, the description of a small application listed each operation under its name.
- Three exception handlers answered a missing record, an invalid request and an unknown path as `application/problem+json`. FastAPI files a declared response model under `application/json`; the description was corrected in one place so that it states the media type the handlers send.
- Eight tabs shared one event stream through a shared worker. Each tab received each event, and an ordinary request still succeeded in the last tab. A private window and an ordinary window of one browser each had a worker and a connection of their own.
- A record created outside the page appeared in the page after the stream carried a notice of the change.

## Options Considered

**Paths and names**

1. **Paths that name resources, with one name per operation** — standard methods read as the reference guidance describes them, a file or a stream has an address the browser can fetch, and the name serves the record of actions and the generated client alike. Each operation needs a path chosen by hand.
2. **One path per operation, such as `POST /api/create_project`**, as [SwarmUI does](https://github.com/mcmonkeyprojects/SwarmUI/blob/53370f8e97e3951dd284535b0701525c135b4273/docs/API.md) — nothing to choose per operation. Reads lose the caching and the plain addresses that `GET` gives, which files that never change rely on ([04](../04-architecture.md) section 8.1).

**Errors**

1. **RFC 9457 with extension members** — a published format (design principle 4 of [01 Vision & Scope](../01-vision.md)), with a place for a code the interface can translate. FastAPI does not produce it, so the handlers are ours.
2. **FastAPI's default object with `detail`** — nothing to write. `detail` is a string in one case and a list in another, and there is no member for a stable code.
3. **A package that adds RFC 9457 to FastAPI** — nothing to write. Three handlers are little to write, and a package would add a dependency to the backend process for them.

**Following long work**

1. **One event stream for the whole interface** — the task overview spans projects (FR-7.6), the identifiers of progress events already increase across all tasks, and the connection limit of HTTP/1.1 is not reached by opening tasks. The stream needs a shared worker so that tabs do not each hold a connection.
2. **One stream per task**, as the trial of one sentence used — simplest for one task. A page that shows several tasks holds several of the six connections, and the task overview would hold one per task.
3. **WebSocket or Socket.IO**, as the similar projects use — one connection in both directions. ADR-0005 decision 6 already chose Server-Sent Events, which reconnect and resume by themselves; nothing here needs the browser to send on the same connection.

## Decision
We chose the first option under each heading, as the project owner approved on 2026-12-08, because together they give each operation one name that every record and tool can share, an error format that is a published standard, and one connection for progress however many tasks and tabs are open.

1. **Prefix.** Every path of the HTTP API begins with `/api`. There is no version number in the path: the interface's files and the backend are installed together, and assistants use their own interface.
2. **Paths.** A path names a resource with a plural noun. Reading uses `GET`, creating `POST`, changing `PATCH` and removing `DELETE`. An operation that is none of these is `POST` to the resource's path followed by a verb, such as `/api/tasks/{id}/cancel`, written with a slash as the similar projects and FastAPI's routing do, not with the colon of AIP-136.
3. **Operation names.** Each operation has one name, a verb followed by a noun in snake case, such as `create_project`. It is the name of the function, the operation ID of the description, the name recorded in `action.operation` and `task.operation`, and the source of the function's name in the generated client. Names are unique across the backend.
4. **Errors.** An error is answered as `application/problem+json` with the status code that fits it. Besides the members of RFC 9457 the object carries `code`, a stable identifier in snake case by which the interface finds its translated message, and, for a request that fails validation, `errors`, a list that points at each field. An error that came from a module also carries the module's own code and message ([15 Module Protocol](../15-module-protocol.md) section 9). `detail` is written in English for whoever reads logs, and is shown only when the interface has no message for the code.
5. **One event stream.** The interface follows all long work through one stream of Server-Sent Events. A progress event carries the identifier of its row, and a browser that reconnects continues after the last identifier it received. The same stream carries a notice when an operation changes data, so that a page shows a change made by an assistant or in another tab.
6. **Shared by tabs.** The tabs of one browser share one connection to the stream through a shared worker.

The details of each decision, including the status codes and the form of the events, are in [06 API Spec](../06-api.md).

## Consequences
- Positive: one name identifies an operation in the code, the description, the records and the client; the interface translates errors by a code that does not change with wording; opening more tasks or tabs opens no more connections.
- Negative / costs: every operation needs a path and a unique name chosen by hand; the error handlers and the correction of the description are ours to keep working across FastAPI upgrades; a shared worker is a further part to build and to debug, and a private window holds a connection of its own; without a version number, a program other than the interface that called the HTTP API would have no notice of a change.
- Follow-ups:
  - What a progress event holds is designed with tasks and scheduling, and what a notice of a change holds with the interface for assistants.
  - Whether a tab that closes without notice leaves anything behind in the shared worker was settled when the worker was written on 2026-12-08: a message port gives no event when its tab closes, so the worker asks each tab at intervals and drops one that stays silent (06 section 6); the rule is covered by a test of the interface. A closed tab that is dropped this way was not produced in a browser, only tabs that announce that they leave.
  - Checked in Edge on 2026-12-08 with the interface as built: eight tabs of one browser session shared one worker and one connection, and after the backend was stopped and started again the worker reconnected and every tab showed the connection as lost and then as returned. Through the development server two faults appeared and were corrected: its proxy kept the browser's side of the stream open when the backend went away, and it held the answer of a new connection back until the first bytes, up to 15 seconds.
  - Confidence is high for the paths, names and error format, and moderate for the shared worker, which was run once with eight tabs. The decision on the stream is revisited if the worker proves unreliable in Edge or Chrome, in which case each tab holds its own connection and the interface states the limit; and the decision on versions is revisited if another program is to call the HTTP API.
