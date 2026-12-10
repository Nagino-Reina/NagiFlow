# 15 Module Protocol

> Doc ID: NF-15

This document defines how the backend finds, starts, talks to and stops a module, so that a step of a flow can name a function and any module that provides it can run the step (FR-7.1 in [03 Requirements](03-requirements.md)). It is written for two readers: whoever builds the backend's module manager, and whoever writes a module, including a module kept outside this repository ([ADR-0003](adr/0003-engine-module-execution.md) decision 4).

It rests on ADR-0003, [ADR-0004](adr/0004-backend-language-and-server.md), [ADR-0010](adr/0010-speech-synthesis-engines.md), [ADR-0015](adr/0015-licence-recording-and-reporting.md), [ADR-0017](adr/0017-graphics-memory-sharing.md), [ADR-0021](adr/0021-video-generation-engines-feasibility.md), [ADR-0026](adr/0026-choosing-the-module-for-a-step.md) and [ADR-0027](adr/0027-assets-held-as-folders.md), and on the two trials recorded in the Follow-ups of ADR-0003. It leaves out the ordering of tasks and the memory margin (subsystem 4 of [13 Roadmap & Milestones](13-roadmap.md)), how files move to another host (subsystem 9), and the spelling of readings (subsystem 6).

## 1. Overview

A module is a folder holding the module's code, a declaration file and the definition of its environment. The backend reads the declaration without running anything, builds the environment once, and starts the module as a child process when a task needs it. The process stays running and serves many requests, so that a model is loaded once ([ADR-0003](adr/0003-engine-module-execution.md) decision 2).

```mermaid
sequenceDiagram
    participant B as Backend
    participant M as Module process
    B->>M: start suspended, assign to job object, resume
    B->>M: initialize (protocol version, settings)
    M-->>B: name, version, protocol version
    B->>M: load (memory budget)
    M-->>B: way of running chosen (after warming up)
    loop each subtask
        B->>M: run (function, parameters, output folder)
        M--)B: notifications/progress
        M-->>B: files and their properties
    end
    B->>M: shutdown
    M-->>B: empty result, then the process exits
```

The two sides exchange JSON-RPC 2.0 messages, one per line, over the child's standard input and output. Progress and cancelling use the shapes of the Model Context Protocol (MCP); where this protocol departs from MCP it says so.

## 2. The module folder and its declaration

A module folder holds:

| Item | Purpose |
|---|---|
| `module.json` | The declaration: what the module is, what it needs and what it provides |
| `pyproject.toml` and `uv.lock` | The environment, when uv builds it |
| The module's code | Standard library only on the side that speaks this protocol (ADR-0003 decision 2) |
| A licence file | The licence of the module's code (ADR-0015 decision 2) |

The declaration is a file, not a reply of the running module, because what a module needs has to be "visible before it is run" (FR-7.1), and the storage it needs has to be checked before anything is downloaded (ADR-0021 decision 3). Building an environment for one engine took over three minutes and 5.5 GB (ADR-0003 Follow-ups). Similar tools read static files in the same way: Jupyter's `kernel.json`, the extension manifest of Visual Studio Code, and the `[tool.comfy]` table of a ComfyUI custom node.

The declaration is UTF-8 JSON, checked against the declaration schema that the backend ships with the protocol (JSON Schema 2020-12). Its fields:

| Field | Content | Basis |
|---|---|---|
| `protocol` | The protocol version the module speaks (section 12) | Section 12 |
| `name` | Identifier of the module: lowercase ASCII letters, digits and hyphens; unique among installed modules | — |
| `version` | Version of the module's code | 05 `module.version` |
| `licence` | Licence of the module's code: an SPDX identifier, or a name and the path of its text | ADR-0015 decision 4 |
| `engine` | Name, source address and licence of the engine the module runs | ADR-0015 decision 4 |
| `models` | Models the module obtains itself, each with name, source, licence and size | ADR-0015 decisions 4 and 7; ADR-0021 decision 3 |
| `settings` | The JSON Schema of what the creator sets for the module on each computer, such as the folder of its engine; left out when there is nothing to set | FR-7.4; below |
| `environment` | `{"kind": "uv"}`, or `{"kind": "interpreter"}` where the creator names an existing interpreter when installing the module | ADR-0003 decision 1 |
| `start` | Arguments after the interpreter, such as `["module.py"]` | — |
| `functions` | For each function: its name, the common parameters it supports, the JSON Schema of all its parameters, the model formats it loads, and the JSON Schema of the properties it returns with each file | ADR-0010 decision 3; ADR-0021 decision 7; ADR-0026 decision 1 |
| `modes` | Each way of running the module supports, with its name and the graphics memory and system memory it is expected to use, in MiB | ADR-0017 decision 1 |
| `storage` | Disk space for the environment and for the models of `models`, in MiB | ADR-0021 decision 3 |
| `longest_step` | The longest time, in seconds, between two points at which the module can stop | ADR-0021 decision 5; section 8 |

The backend's copy of the schema is `src/nagiflow/modules/declaration.schema.json`. The parts of the fields above:

| Part | Form |
|---|---|
| A licence, in `licence`, `engine` and `models` | `{"spdx": "MIT"}`, or `{"name": …, "path": …}` with the path of the licence text inside the module folder |
| `engine` | `name`, `source`, `licence`; left out when the module's own code does the work |
| `models` | Each with `name`, `source`, `licence` and `size` in MiB; may be left out |
| `settings` | An object schema whose `properties` are the settings, with `required` for those without which the module cannot start; a path is a string with `"format": "directory"` or `"format": "file"` |
| Each entry of `functions` | `name`; `common_parameters`, the common parameters of section 11 it supports; `parameters`, the JSON Schema of all its parameters, listing each supported common parameter under `properties`; `model_formats`; `file_properties`, the JSON Schema of the properties returned with each file |
| Each entry of `modes` | `name`, `graphics_memory`, `system_memory` |
| `storage` | `environment` and `models` |

A parameter schema may carry the JSON Schema keyword `examples`. Each example has to match the schema, and the check of section 14 runs the first.

No similar tool read on 2026-12-04 declares memory or disk needs in its static file: Cog has a switch for a graphics card, ComfyUI lists accelerators, Xinference estimates memory on request, and Jupyter, Visual Studio Code, InvokeAI, Stability Matrix and Ollama declare neither. The figures in `modes` and `storage` are therefore this project's own: the module's author estimates them, and the backend keeps the figures it measures in the database without changing the file (ADR-0017 decision 1).

The backend records the licences of `licence`, `engine` and `models` as rows of `licence` with `entered_by` set to `module`, so that the report of an output can list them (FR-1.9; [05](05-data-model.md)).

A path the creator sets on one computer, such as an existing interpreter or the folder of an engine, is kept in the database, not in the declaration, so that a module folder can be copied to another computer and no file shipped with the tool holds the path of a particular computer (FR-7.4).

The values of `settings` are such paths and other values of one computer. The declaration states which settings exist, as the `user_config` of an MCP Bundle does ("passed to the MCP server at runtime", [MCPB manifest](https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md)); the values belong to one computer, as a Visual Studio Code setting of the scope `machine` does ("an installation path which shouldn't be shared across machines", [contribution points](https://code.visualstudio.com/api/references/contribution-points#contributes.configuration)). The creator enters them in the interface, and the backend keeps them with the module in the database, checks them against the schema and sends them in `initialize` (section 6). A module whose required settings have no valid value is not started, and the step shows what is missing.

## 3. Environment and start

**Environment.** For `{"kind": "uv"}` the backend runs `uv sync --locked` in the module folder, which fails rather than changing the lock file ("Assert that the `uv.lock` will remain unchanged", uv 0.11.17 help). The environment is the folder's `.venv`, the place uv uses for a project ("a `.venv` directory next to the `pyproject.toml`", [uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/)). The Python version comes from the module's `pyproject.toml`. Building happens when the creator installs or updates a module; with `--offline` it uses only what uv has cached (NFR-4). `UV_PROJECT_ENVIRONMENT` is not used, because an absolute path shared by several projects makes them overwrite one environment ([uv project configuration](https://docs.astral.sh/uv/concepts/projects/config/)).

A build that fails can leave `.venv` with an interpreter and without the packages: uv 0.13.12 created the environment before it found, on 2026-12-04, that a lock file was out of date. The backend therefore records that a build succeeded, and does not take an interpreter in `.venv` as proof.

**Start.** The backend starts the environment's `python.exe` with the arguments of `start`, directly and not through `uv run`, which would check the environment first and leave uv as the process the backend holds. In order:

1. Create a job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, through `ctypes`, whose handle only the backend holds and that is not inherited.
2. Start the process with `CREATE_SUSPENDED` and `CREATE_NO_WINDOW`, with standard input, output and error redirected, and the environment variable `PYTHONIOENCODING=utf-8` so that the module's log on standard error is UTF-8.
3. Assign the process to the job object, then resume its thread.

Starting suspended is required. The `python.exe` of a uv-built environment is a launcher that starts the base interpreter as a child process at once; in the trial of 2026-12-04, a process assigned to the job one second after it started left the module and everything it started outside the job. Started suspended, every process of the tree was in the job, and all of them ended within two seconds of the job's last handle being closed, also when the backend's process was ended outright (ADR-0003 Follow-ups). A process created by a process in a job belongs to the job by default ("any child processes it creates using CreateProcess are also associated with the job", [Microsoft Learn: Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)).

`CREATE_NO_WINDOW` gives the module a console of its own, so that Ctrl+C in the backend's console is not sent to it; this was not tried.

## 4. Transport

| Rule | Basis |
|---|---|
| Each message is one JSON-RPC 2.0 request, notification or response on one line, ending in a line feed (`\n`). Batches are not used. | MCP stdio transport: "Messages are delimited by newlines, and MUST NOT contain embedded newlines." |
| Lines are UTF-8 bytes, written and read as bytes, without a byte order mark. | Python 3.9 to 3.14 give pipes "the system locale encoding (i.e. the ANSI codepage)" ([sys](https://docs.python.org/3.14/library/sys.html)); UTF-8 becomes the default only in 3.15 ([PEP 686](https://peps.python.org/pep-0686/)) |
| JSON is written without indentation and with `allow_nan=False`; a string's line feeds are escaped by the encoder. | Python `json` |
| A line is at most 1 MiB. Content larger than that, such as audio, travels as a file whose path is in the message. | The reader's limit (section 4.1) |
| A request's `id` is an integer, unique among the requests in progress. | MCP basic protocol |
| Standard output carries messages only; standard error carries the module's log, which the backend keeps and does not read as errors. | MCP stdio transport |
| A module exits when standard input reaches its end. | MCP stdio transport: "Servers SHOULD exit promptly when their standard input is closed or reads return end-of-file." |

### 4.1 Reading on the backend's side

The backend reads standard output with `asyncio` and a line limit of 1 MiB. In the trial, a line longer than the limit raised `ValueError` in `readline`, that line was lost, and the next line was read correctly; the backend therefore treats a long line as a broken module: the request in progress fails and the module is ended. Lines up to 3 MB were carried when the limit was raised (ADR-0003 Follow-ups).

### 4.2 What a module does before anything else

Before importing its engine, a module:

1. Takes private copies of standard input and output with `os.dup` and makes them not inheritable with `os.set_inheritable(fd, False)`.
2. Points file descriptors 0 and 1 at the null device with `os.dup2`, and replaces `sys.stdin` and `sys.stdout` with the null device.
3. Reads messages from the private copy of standard input, and writes each message to the private copy of standard output and flushes it.

Each step answers a fault seen in a trial (ADR-0003 Follow-ups):

- With standard input left on the pipe, an engine's imports stopped in a worker thread for as long as the main thread waited for the next message.
- An engine's own prints would otherwise mix with the messages. After step 2, bytes written through `WriteFile` to the standard output handle, through the C runtime's `printf` and through `os.write(1, …)` did not reach the backend.
- An inheritable copy let a grandchild started with every handle inherited keep the backend from reading the end of the output. On Python 3.10.20 the copies were not inheritable without step 1, while the Python documentation states that a copy of a standard stream is inheritable on Windows ([os.dup](https://docs.python.org/3.14/library/os.html#os.dup)); step 1 removes the difference.

The module reads messages on a thread of its own, so that it can answer `ping` and receive a cancellation while it runs a request.

The backend ships a file that does all of the above for a module: `nagiflow_module.py`, in `src/nagiflow/modules/runtime/`, standard library only, for Python 3.9 and later. The backend puts that folder first on `PYTHONPATH` when it starts a module, so a module imports the file without a copy of its own. A module subclasses its `Module`, imports its engine inside `load`, and calls `serve()`. The file gives the module the values of `settings` from `initialize` before `load`, answers `ping`, `Busy` and lines that are not JSON, passes a cancellation to the request in progress, and turns `MemoryError` into `OutOfMemory` and any other exception into `EngineFailed`; any other error the module raises as a `ModuleError` with its code. A module may also speak the protocol without the file. The file was run on Python 3.10.20; Python 3.9 was not tried.

## 5. Life of a module process

| Phase | What happens |
|---|---|
| Start | Section 3. The backend sends `initialize` at once. |
| Initialize | The backend sends the protocol version and the values of `settings`. The module answers with its name, version and protocol version. A mismatch with the declaration ends the module and marks it as not usable, with the reason. |
| Load | The backend sends the memory budget. The module chooses the fastest of its `modes` that fits (ADR-0017 decision 2), loads its engine and models, runs one short generation of its own to warm up, and answers. |
| Serve | `run` requests, one at a time. |
| End | The backend sends `shutdown`; the module answers and exits. If the process has not ended within a time limit set by the backend, or the backend has to free memory at once, the backend closes the job's handle, which ends the whole tree (ADR-0004 decision 3; ADR-0017 decision 4). |

**Warming up.** In the first trial, the first request after loading took 40.3 seconds against 1.4 to 1.8 seconds for later ones, and its audio differed from later takes with the same seed by up to 137 of 32767 per sample (ADR-0003 Follow-ups). The module therefore warms up inside `load`, and the protocol has no field for it. Output under the same seed was identical within one process; across processes it was not tested, so generating again (FR-1.2) promises the same settings, not the same bytes.

**One request at a time.** A module handles one request at a time; another request that arrives meanwhile, other than `ping`, is answered with `Busy` (section 9). `ping` and `notifications/cancelled` are handled while a request runs. The budget of ADR-0017 is given to the module as a whole, and on the baseline card one engine at a time is what fits (NFR-2).

## 6. Methods and notifications

| Method | Direction | Parameters | Result |
|---|---|---|---|
| `initialize` | Backend → module | `protocolVersion`; `settings`, valid against the declaration's schema, an empty object when it has none | `protocolVersion`, `name`, `version` |
| `load` | Backend → module | `budget`: `graphicsMemory` and `systemMemory` in MiB | `mode`: the name of the way of running chosen; `seconds`: time taken |
| `run` | Backend → module | `function`; `parameters`, valid against the function's schema; `outputFolder`; `_meta.progressToken` | `files`: each with `path` relative to `outputFolder` and `properties` valid against the function's schema; `settings`: the parameters as actually used, including the seed (FR-1.2) |
| `ping` | Backend → module | none | empty object |
| `shutdown` | Backend → module | none | empty object; the module then exits |
| `notifications/progress` | Module → backend | Section 7 | — |
| `notifications/cancelled` | Backend → module | `requestId`; `reason`, optional | — |

`initialize` follows the handshake of MCP's 2025-11-25 revision and of the Language Server Protocol. MCP's current revision, 2026-07-28, has removed it ("There is no negotiation handshake", [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)) and also `ping`; a module process that lives through many requests is closer to the earlier form, so this protocol keeps both.

Settings travel in `initialize`, as `initializationOptions` do in the Language Server Protocol ([3.17](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/)), and not in environment variables as in Jupyter's `kernel.json`: they are JSON checked against the declaration's schema, and they reach the module before `load`, where it imports its engine (section 4.2). A module that needs an environment variable for its engine sets it from a setting. When the creator changes a setting, a module that is running is ended once it is idle, and the next task starts it with the new values.

Paths are absolute, as Windows writes them, except `files[].path`. Input files, such as a reference recording, are read and never changed. The backend creates `outputFolder` empty for each request and moves the files into the data folder after checking them (section 10).

## 7. Progress

A `run` request carries `_meta.progressToken`, and the module sends `notifications/progress` with:

| Field | Content |
|---|---|
| `progressToken` | As given in the request |
| `progress`, `total` | Steps done and steps in all, of the current section; `total` may be absent |
| `section`, `sections` | For work done in sections, such as a long clip: the current section, counted from 1, and the number of sections (ADR-0021 decision 4) |
| `message` | Optional text for the log |

As in MCP, `progress` increases with each notification of a section ("The progress value MUST increase with each notification, even if the total is unknown"), and notifications stop once the response is sent ([MCP progress](https://modelcontextprotocol.io/specification/2026-07-28/basic/utilities/progress)). Progress is optional for a request that takes a second or two.

## 8. Cancelling

The backend sends `notifications/cancelled` with the request's `id`. The module asks its engine to stop at the next point where it can, and then **always answers the request**:

- with the error `Cancelled` (section 9) once it has stopped, having written no file it would return; or
- with its normal result, if the request finished before the module could act on the cancellation. The backend keeps that output as a candidate, since finished subtasks are kept ([04](04-architecture.md) section 4).

After either answer the module is ready for the next request; in the first trial a cancelled request was answered 1.03 seconds later and the next request succeeded (ADR-0003 Follow-ups).

This departs from MCP, whose current revision says a server "MUST NOT send any further messages" for a cancelled request ([MCP stdio transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)). It follows JSON-RPC 2.0, under which "the Server MUST reply with a Response" to every request ([specification](https://www.jsonrpc.org/specification)), and two protocols that answer cancelled requests: the Language Server Protocol ("A request that got canceled still needs to return from the server and send a response back", [3.17](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/)) and the Debug Adapter Protocol ([specification](https://microsoft.github.io/debug-adapter-protocol/specification)). The answer tells the backend that the module's memory is free for the next task without waiting for a time limit.

**Time limit.** If no answer arrives within the declaration's `longest_step` plus a margin set by the backend, the backend closes the job's handle (ADR-0005 decision 3; ADR-0021 decision 5). A generation stopped this way starts again from its first step with the same seed (ADR-0021 decision 6).

## 9. Errors

Errors use the JSON-RPC error object (`code`, `message`, optional `data`). The predefined JSON-RPC codes keep their meaning: `-32700` parse error, `-32600` invalid request, `-32601` method not found, `-32602` invalid parameters, `-32603` internal error. In the first trial, a line that was not JSON, an unknown method and missing parameters each received the matching error, and the module kept serving.

This protocol's own codes lie outside the range JSON-RPC reserves (-32768 to -32000), as MCP advises for codes it does not define:

| Code | Name | Meaning | What the backend does |
|---|---|---|---|
| 1 | `Cancelled` | The request was cancelled and the module stopped | Marks the subtask cancelled |
| 2 | `OutOfMemory` | The engine ran out of graphics or system memory | Runs the task again with the other modules ended and raises the module's figure (ADR-0017 decision 7) |
| 3 | `UnsupportedProtocolVersion` | `initialize` asked for a version the module does not speak; `data` lists `supported` and `requested`, as in MCP | Marks the module not usable |
| 4 | `NotLoaded` | `run` before `load` | Sends `load` |
| 5 | `Busy` | A request other than `ping` while another request is in progress | Treats it as a fault of the backend and logs it |
| 6 | `UnsupportedModel` | The model's format is not one the module loads | Shows it on the step (ADR-0026 decision 7) |
| 7 | `EngineFailed` | Any other failure of the engine; `data.detail` carries the engine's message | Marks the subtask failed and shows the message |

## 10. Output

The module writes its files into `outputFolder` and returns their names and properties, such as the sample rate of audio or the frame rate, frame count, resolution and presence of sound of a clip (ADR-0021 decision 7). The backend reads each file to confirm what the module stated, computes its hash, moves it into the data folder and only then records the asset, so that no record points at a file that is not complete ([04](04-architecture.md) section 4). The stated properties are kept in `generation.returned` ([05](05-data-model.md)).

## 11. Functions

A function is named by a lowercase identifier with underscores. Its common parameters are listed here; each module declares which of them it supports and adds parameters of its own in its declaration (ADR-0010 decision 3; [04](04-architecture.md) section 3.2). Functions are added to this section by the subsystem that first needs them.

A model format is named by the engine and the version of its weights, in lowercase ASCII with hyphens, such as `gpt-sovits-v2`. Two modules that load the same files use the same name (ADR-0026 decision 1). Each format is listed under its function when the first module that loads it is written. A model of several files is one asset held as a folder; its format lists the files by name, and a module loads them by those names ([ADR-0027](adr/0027-assets-held-as-folders.md)).

A module checks the limits its engine sets on an input, such as the length of a reference recording, before it starts the engine, and answers a value outside them with `-32602` and the limit in `data`, so that the creator sees the reason instead of the engine's own message.

### 11.1 `speech_synthesis`

| Parameter | Content |
|---|---|
| `text` | The text to speak, as sent to the engine; any conversion the engine needs is the module's (ADR-0010 decision 5) |
| `language` | BCP 47 tag, such as `zh-TW`, `ja` or `en` |
| `model` | Path of the voice model, a file or a folder as its format defines, whose format the module declares (ADR-0026, ADR-0027) |
| `reference` | The reference recording: `path` of the recording; `text`, its transcript, which an engine may do without; `language` of the transcript, a BCP 47 tag |
| `speed` | Factor, 1.0 for unchanged |
| `seed` | Integer; the module returns the seed it used |
| `readings` | Readings of individual characters: a list of objects with `position`, counted in characters of `text` from 0, and `reading` in the spelling of [F05](features/05-speech-generation-and-review.md) section 4, such as `hao3`. The module converts the position and the spelling to what its engine takes |

Each file returned is a WAV file; `properties` holds `sampleRate`, `channels` and `duration` in flicks ([05](05-data-model.md) section 2).

GPT-SoVITS takes the transcript as optional (`prompt_text` in its [api_v2.py](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/api_v2.py)) and requires a reference recording of 3 to 10 seconds, which its own code enforces when it reads the recording.

| Model format | Held as | Files |
|---|---|---|
| `gpt-sovits-v2` | A folder | `gpt.ckpt`: the weights of the GPT stage; `sovits.pth`: the weights of the SoVITS stage, of GPT-SoVITS version 2. The shared models the engine loads with every voice (a Chinese RoBERTa and a Chinese HuBERT) belong to the engine, not to the voice |

## 12. Version of the protocol

The version is a date, `YYYY-MM-DD`: the date of the last change that a module or backend written for the earlier version cannot follow. A change both can follow keeps the version. This is MCP's rule ([MCP versioning](https://modelcontextprotocol.io/specification/versioning)). The protocol described here is version `2026-12-05`. It replaced `2026-12-04`, which nothing outside this repository used, when the declaration gained `settings`, `initialize` carried them, and `reference` became an object: a backend written for the earlier version rejects a declaration with a field it does not know.

The backend lists the versions it speaks. A declaration whose `protocol` is not among them is shown as not usable before anything is built, as Visual Studio Code does with an extension's `engines` field; `initialize` checks the running module again. The Language Server Protocol has no version at all and relies on optional capabilities; Jupyter's message protocol carries a version of its own, independent of the programs that use it.

## 13. Which module runs a step

[ADR-0026](adr/0026-choosing-the-module-for-a-step.md) decides it: the model's format selects the modules that can run the step; where several can, the project's default for the function decides, otherwise the tool's. The defaults and the formats of model assets are stored as [05](05-data-model.md) lays out.

## 14. Checking a module

- **When the backend finds a module**, it checks the declaration against its schema and the protocol version; that `name` is not declared by another folder, in which case every folder declaring it is set aside; that each function is one of section 11, with common parameters among those listed there and present in its parameter schema; and that each schema and each example is valid. A module that fails is listed with the reason and is not offered.
- **Before a module is used for production work**, its author runs `python -m nagiflow.modules.check <folder>` with the backend installed (`--offline` builds from uv's cache only; `--parameters` names a JSON file of parameters when the schema has no example; `--settings` names a JSON file with the values of `settings`). It builds the environment, starts the module as section 3 describes, and sends each method, an unknown protocol version, an unknown method, a line that is not JSON, `run` before `load`, parameters that do not validate, a run and a cancellation, comparing every answer with this document. It uses the backend's own code, so that starting the module, the job object and the transport are those of production work; a script of its own would need a JSON Schema library and a second copy of that code.
