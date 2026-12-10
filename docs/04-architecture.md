# 04 System Architecture

> Doc ID: NF-04

This document states the parts of the tool, what each is responsible for, and the rules every subsystem follows, so that subsystems can be designed and built one at a time on one foundation. Each statement rests on an accepted record in [the ADR index](adr/README.md) or on a requirement in [03 Requirements](03-requirements.md). What is not decided yet is listed in [section 8](#8-not-yet-decided), not written as a decision. The tables and fields are in [05 Data Model & Storage](05-data-model.md).

The architecture is written in parts. This version, of 2026-12-04, covers the foundation; each subsystem adds its detail here or in its own document when it is designed.

## 1. Overview

The creator works in a browser. The browser talks to a backend server on the creator's own computer, which holds every project in one database and a data folder of files. Generation and other engine work runs in modules: separate processes that the backend starts, keeps loaded and stops. Encoding and measuring audio and video is done by FFmpeg, run as a separate program. An AI assistant reaches the same backend through an interface of its own, and another host can take work by running the same backend.

```mermaid
flowchart LR
    creator([Creator]) --> browser[Browser interface]
    assistant([AI assistant]) --> backend
    browser --> backend[Backend server]
    backend --> modules[Modules: one process per engine]
    backend --> ffmpeg[FFmpeg and other programs]
    backend --> store[(Database and data folder)]
    backend <-->|optional| host[Backend on another host]
```

```mermaid
flowchart TB
    subgraph local[Creator's computer]
        ui[Browser: Vue application] -- HTTP and Server-Sent Events --> api
        subgraph server[Backend process: FastAPI on Uvicorn]
            api[HTTP API] --> ops[Operations]
            mcp[Assistant interface] --> ops
            ops --> flow[Segments, candidates and selections]
            ops --> sched[Scheduler]
            sched --> mm[Module manager]
        end
        mm -- JSON-RPC over standard input and output --> mod1[Module process]
        mm --> mod2[Module process]
        sched --> ff[FFmpeg process]
        ops --> db[(SQLite database)]
        ops --> files[(Data folder)]
        mod1 -- writes output files --> files
    end
```

The requirements that shape the architecture most, and how it meets them:

| Requirement | How it is met |
|---|---|
| Engines can be replaced without changing the flows (FR-7.1, goal 4) | A step of a flow names a function, such as speech synthesis, never an engine; a module provides the function ([section 3.2](#32-steps-name-a-function-modules-provide-it)) |
| Every Must requirement runs on a graphics card with 8 GB and 32 GB of memory (NFR-2) | Modules declare the memory they need, the scheduler gives each a budget and keeps modules that fit loaded together ([ADR-0017](adr/0017-graphics-memory-sharing.md)) |
| Works without a network and connects outward only on request (NFR-4) | Everything the interface loads is installed with it; the assistant interface listens on the local address only ([section 6](#6-cross-cutting-concerns)) |
| Assets marked as not to leave the machine never leave it (FR-1.3, NFR-5) | The filter sits in the operations that every entry point calls, and in the check before work is sent to another host |
| Everything is still there after a restart (NFR-6) | All state is in the database and the data folder; outputs are never overwritten; tasks continue after a restart ([section 4](#4-scheduling-and-persistence)) |
| An assistant can do what the creator does on screen (FR-7.3) | The HTTP API and the assistant interface call the same operations ([section 2.1](#21-how-an-operation-is-written)) |

## 2. Components

The backend is one process ([ADR-0004](adr/0004-backend-language-and-server.md)). Its parts:

| Part | Responsibility | Basis |
|---|---|---|
| Web server | Serves the built interface files, the HTTP API, progress as Server-Sent Events, and the assistant interface, from one FastAPI application on Uvicorn in single-process mode | ADR-0004, [ADR-0005](adr/0005-job-scheduling.md) decision 6, [ADR-0007](adr/0007-assistant-interface.md) |
| Operations | Every function of the tool as an operation with a declared nature; the confirmation, origin, protected-asset filter and undo records of [section 2.1](#21-how-an-operation-is-written) | ADR-0007, [ADR-0006](adr/0006-project-and-asset-storage.md) decision 6 |
| Store | The database through SQLAlchemy and Alembic, the data folder, file hashes, backup | ADR-0006, [ADR-0024](adr/0024-python-version-of-the-backend.md) |
| Segments | Segments, candidates, selections, review states and dependencies; working out which segments need redoing | [ADR-0025](adr/0025-shared-structure-of-the-flows.md) |
| Scheduler | Tasks and subtasks, their order, memory budgets, cancellation, continuation after a restart, progress events | ADR-0005, ADR-0017 |
| Module manager | Finds module folders, reads their declarations, builds their environments with uv, starts each as a child process in a Windows job object, exchanges messages with it, ends idle ones, as [15 Module Protocol](15-module-protocol.md) defines | [ADR-0003](adr/0003-engine-module-execution.md), ADR-0004 decision 3, ADR-0017 |
| Work done by the tool itself | Manuscript converters and sentence splitting; joining audio and running FFmpeg; subtitles; checks before and after generation; drawing text into images; the automatic techniques of character animation; resource figures; the licence report | [ADR-0009](adr/0009-manuscript-import.md), [ADR-0011](adr/0011-audio-output.md), [ADR-0012](adr/0012-recording-preparation-and-speech-recognition.md), [ADR-0018](adr/0018-timeline-format-preview-and-output.md), [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md), [ADR-0022](adr/0022-character-animation.md), ADR-0005 decision 7, [ADR-0015](adr/0015-licence-recording-and-reporting.md) |

The browser interface is a Vue application built with Vite into static files, with Vuetify components and Vue I18n messages ([ADR-0008](adr/0008-frontend-framework.md)). It plays audio through one shared Web Audio player and draws waveforms from peaks the backend computes ([ADR-0013](adr/0013-waveform-and-playback.md)). The preview of a timeline and the drawing of characters run in the browser ([ADR-0018](adr/0018-timeline-format-preview-and-output.md) decision 6, ADR-0022 decision 4).

Engines never run inside the backend process. Speech synthesis, speech recognition, telling speakers apart, separating voices, voice conversion, image and video generation, training, and rendering a visual written as a web page are modules ([ADR-0010](adr/0010-speech-synthesis-engines.md), ADR-0012, [ADR-0014](adr/0014-speaker-diarization.md), [ADR-0016](adr/0016-image-engines-feasibility.md), [ADR-0020](adr/0020-visuals-made-by-an-assistant.md), [ADR-0021](adr/0021-video-generation-engines-feasibility.md), [ADR-0023](adr/0023-voice-conversion-feasibility.md)).

### 2.1 How an operation is written

Every function the creator or an assistant uses is an operation of the backend. The HTTP API and the assistant interface are two entry points to the same operations (ADR-0007 decision 1). Each subsystem adds its functions as operations that follow these rules:

1. **Declared inputs.** An operation declares its inputs, so that the HTTP API and the assistant interface describe them from one definition.
2. **Declared nature.** An operation declares whether it only reads, makes a change, cannot be undone, or sends something off the machine. One that declares nothing is treated as the least safe case (ADR-0007 decision 2).
3. **Confirmation.** Removing is reversible and never asks; what was removed is deleted for good after a period, 30 days by default. An operation that deletes for good, ahead of that period, content that cannot be had back runs only after the creator confirms it; the backend decides from the records which content that is, and no argument grants the confirmation. Content is sent off the machine only to a destination the creator has set up; setting one up is confirmed, and sending to it is not asked again ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md); ADR-0007 decision 3; [06](06-api.md) section 2.1).
4. **Origin.** The record of every action states the entry point it came through (ADR-0007 decision 5).
5. **Protected assets.** For an asset marked as not to leave the machine, what an operation returns to the assistant interface is its identifier and description only (ADR-0007 decision 6).
6. **Undo.** An editing operation writes a record with what is needed to reverse it (ADR-0006 decision 6). Generation is not undone; its earlier outputs stay as candidates (FR-7.8, FR-1.4).
7. **Long work is a task.** An operation that runs a module, FFmpeg or any other long work creates a task and returns at once; progress is followed separately (ADR-0020 decision 7, ADR-0005).

## 3. Flows and how data moves

### 3.1 The structure every flow shares

The five flows are uses of one structure ([ADR-0025](adr/0025-shared-structure-of-the-flows.md)):

- **Project.** A piece of work. Assets belong to the global scope, a project or a character (FR-1.5).
- **Asset.** Every file the tool holds is an asset, recorded once and never overwritten, with its source, licence and what it was made from (FR-1.2, FR-1.4). Content the creator edits in place — manuscripts, narration scripts, timelines, presets, reading rules — is also an asset of its project, held as rows of the tables of its kind of work rather than as a file.
- **Segment.** What a step works on and checks: a sentence, the visual of a row of a narration script, a subtitle, an image being worked on, a training run, a section to be output.
- **Candidates and selection.** Every result of a step for a segment is a candidate; one is selected, and the others are kept.
- **Review.** A segment carries passed, markers and notes.
- **Dependencies and redoing.** A segment records the segments whose selections it uses. Each candidate records a hash of its inputs; a segment needs redoing when the hash of its inputs as they stand differs from that of its selected candidate. Whether a step redoes it automatically or flags it is decided per step.
- **Output.** Producing a file from edited content as it stands, such as one audio file from a section; the file is a new asset that records the content it came from. Exporting writes one existing asset to a file (FR-1.10).
- **Task and subtasks.** Long work is a task; a subtask produces one candidate for one segment (ADR-0005, ADR-0025 decision 9).

### 3.2 Steps name a function; modules provide it

A step of a flow names a function, such as speech synthesis or speech recognition, with the parameters common to that function. A module declares which function it provides, which of the common parameters it supports and the parameters of its own, with JSON Schema (ADR-0003 decision 2; for speech, ADR-0010 decision 3). The candidate a module produces records the module, the engine and model assets and the settings actually used, with the seed for generated content (FR-1.2). Adding or replacing an engine therefore adds a module: the steps of the flows and the records of existing projects stay as they are (FR-7.1).

Where several modules provide the function, the model the step uses decides: the modules that load its format are the candidates, and a default for the function, set for the tool and overridable per project, decides between several ([ADR-0026](adr/0026-choosing-the-module-for-a-step.md)). The messages and the declaration are defined in [15 Module Protocol](15-module-protocol.md).

### 3.3 Flow 1: audiobook

| # | Step in [02](02-user-flows.md) | Segments | Done by | Result |
|---|---|---|---|---|
| 1 | Intake | — | Operations: create a project, import files as assets (FR-1.10) | Recordings and manuscript files as assets |
| 2 | Prepare the recordings | The data set; each clip | Modules: voice separation, telling speakers apart, speech recognition. The tool: cutting at silence, conversion to Traditional Chinese (ADR-0012, ADR-0014) | Clips with transcripts, corrected by the creator, as a versioned data set (FR-3.6) |
| 3 | Fine-tune the voice model | A training run | Module: fine-tuning (ADR-0010) | The stages saved by the run are its candidates; the selected one is the voice model |
| 4 | Prepare the manuscript | — | The tool: converters and sentence splitting (ADR-0009) | The manuscript as rows of its table, linked to the original |
| 5 | Fix the defaults for the book | — | Editing operations | Defaults held with the manuscript; a trial passage is output as a sample |
| 6 | Generate in bulk | Each sentence | Checks before generation by the tool (ADR-0012 decision 8); module: speech synthesis | One task with a subtask per sentence; each result a candidate |
| 7 | Review and correct | Each sentence | Editing operations; generation again | A changed text, reading or speed changes the inputs of that sentence only, so only it needs redoing |
| 8 | Apply book-wide reading rules | Each sentence | Editing operations on the reading rules | The sentences whose inputs change are listed and redone (FR-3.3) |
| 9 | Confirm a section | The section to be output | Editing operations on pauses and volume; the shared player | Passed on the section |
| 10 | Background music | — | Not designed: FR-5.5 has no stage | — |
| 11 | Output and delivery | The section to be output | Output: joining by the tool, encoding and tags by FFmpeg (ADR-0011) | Each output is a new candidate of the section |
| 12 | Revision | Affected sentences and sections | As steps 7 and 11 | Earlier outputs stay as candidates |

### 3.4 Flow 2: video

| # | Step in [02](02-user-flows.md) | Segments | Done by | Result |
|---|---|---|---|---|
| 1 | Topic and outline | — | Editing operations, by the creator or an assistant | An outline as edited content |
| 2 | Write the narration script | — | Editing operations | Rows with a sentence, a picture description and an expression or motion note (FR-2.2) |
| 3 | Prepare the material | The narration of each row; the visual of each row | Narration as in Flow 1, or an imported recording; visuals as pages rendered by a module (ADR-0020), clips from a video generation module (ADR-0021), or imports | Candidates per segment; music and sound effects as assets |
| 4 | Assemble the video | Each subtitle | Editing operations on the timeline; subtitles by the tool from the script (ADR-0019) | A timeline whose clips refer to assets (ADR-0018); a changed narration sentence shows on the clips and subtitles that depend on it |
| 5 | Output | — | Output: FFmpeg from a filter graph the backend builds (ADR-0018) | The video, subtitle files and chapter list from one state of the timeline (FR-5.3) |

### 3.5 Flow 4: AI images

| # | Step in [02](02-user-flows.md) | Segments | Done by | Result |
|---|---|---|---|---|
| 1 | Pick a preset | — | Editing operations | Presets as edited content holding a model and its settings (ADR-0016 decision 4) |
| 2 | Train a LoRA | A training run | Module: training (ADR-0016) | Saved stages as candidates; the data set version recorded |
| 3 | Write the prompt | — | Editing operations | The prompt as edited content |
| 4 | Constrain composition or pose | The control image | Module: extraction of pose, edges or depth (ADR-0016 decision 5) | Candidates the creator inspects or replaces |
| 5 | Generate a batch and select | The image being worked on | Module: image generation | Each image of a batch is a candidate; one is selected or the candidates are ranked (FR-1.6) |
| 6 | Refine the selected image | The image being worked on | Modules: raising the resolution, image-to-image, repainting; an external editor (FR-4.5) | Each result is a new candidate made from the selected one |
| 7 | Store and output | — | Export (FR-1.10) | The selected image is already an asset with its model, prompt and settings |

### 3.6 Flows 3 and 5

Flow 3 adds a character to Flow 2. Known parts: a character is stored as glTF with the VRM extensions and drawn in the browser; the mouth shapes of each sentence are a segment that depends on the speech of that sentence (ADR-0022 decision 8); a converted recording is a candidate of its sentence like generated speech (ADR-0023 decision 3). How an external asset becomes a character is not defined (FR-6.2), and this document does not design for it.

Flow 5 is provisional (02). Its connection to Blender is designed after the flow has been carried out once (FR-6.3).

## 4. Scheduling and persistence

The rules decided for every kind of long work ([ADR-0005](adr/0005-job-scheduling.md), [ADR-0017](adr/0017-graphics-memory-sharing.md), ADR-0006):

- A task is one row and each of its subtasks is one row. A subtask is finished only after its output file is written.
- On startup a task that was running returns to waiting; its finished subtasks are skipped and the rest continue. A generation interrupted inside a module starts again from its first step with the same seed (ADR-0021 decision 6).
- A waiting task is cancelled at once. A running task is sent a cancellation; if the module does not stop in time, its process tree is ended. Finished subtasks are kept.
- Modules declare the graphics memory and system memory each way of running needs. The scheduler gives each a budget, keeps modules that fit together loaded, ends idle modules when room is needed, and orders waiting tasks to reload models as little as possible within the positions the creator set.
- Progress events are written to a table and pushed to the browser as Server-Sent Events; a browser that reconnects continues from the last event it received.
- Output never overwrites earlier output. Records and files are written so that a record never points at a file that is not complete.

The parts below were designed on 2026-12-10 with the subsystem for tasks and scheduling; the screens are in [F02](features/02-tasks-and-system-resources.md) and [F03](features/03-modules.md). The figures they name are in [11 Configuration](11-config.md) section 3.

### 4.1 What a task is to the scheduler

The scheduler runs any long work the same way, so that a subsystem adds a kind of work without changing it.

- An operation that starts long work creates a task with its subtasks in one transaction and answers at once. The task names its kind of work, the module function it needs where it needs one, the tasks whose results it waits for, and a summary for the list.
- Each kind of work registers one routine with the scheduler, which runs one subtask: it reads the subtask's input, does the work or sends it to a module, and returns the asset that resulted. The scheduler owns everything else: order, starting and ending modules, states, progress, retrying and cancelling.
- The module of a task is chosen when its first subtask is about to run, by the rule of [ADR-0026](adr/0026-choosing-the-module-for-a-step.md), so that a default changed while the task waits is followed.
- Tasks that use a module with graphics memory run one at a time. On the baseline card two engines computing at once would each slow the other, and Ollama, read on 2026-12-10, likewise brings one waiting request at a time to a running model (`processPending` in [`sched.go`](https://github.com/ollama/ollama/blob/main/server/sched.go)). Tasks that use no such module, such as an installation or an output by FFmpeg, run beside them, up to the number in 11.
- A subtask that fails does not stop its task: the others run, and the task ends as failed with the failures listed. After several failures in a row the task stops, since the cause is then the engine and not the input.

### 4.2 Which waiting task runs next

The order has to reload models as little as possible without ever overriding the creator ([ADR-0017](adr/0017-graphics-memory-sharing.md) decisions 5 and 6).

Every task has a place in one order: a new task is placed last, and a task the creator moves is marked as placed by the creator. Among the waiting tasks whose awaited tasks have finished and whose module can be started, the scheduler takes, in this order:

1. The first task in the order, if the creator placed it.
2. Otherwise, of the tasks before the first one the creator placed: the first whose module is loaded; failing that, the first whose module fits beside the loaded ones; failing that, the first.
3. A task that has been passed over under rule 2 for longer than the limit in 11 is taken as if the creator had placed it, so that a steady supply of work for a loaded module cannot hold another task back for good.

The scheduler changes no task's place: the list the creator sees is the order, and rule 2 only chooses within it. None of the comparable tools read reorders waiting work to save reloads; each takes work as it arrives and unloads what is idle when room is needed. The rule above is therefore this project's own and the simplest that meets the two decisions; ADR-0017 holds it revisable if the orders it produces surprise the creator.

### 4.3 Graphics memory and system memory

- **The room there is.** Before a module is loaded the scheduler reads the free graphics memory of the whole card and takes off a margin; what is left is the budget sent with `load` ([15](15-module-protocol.md) section 6). The reading is of the whole card because the memory of one process cannot be read under WDDM ([NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/structnvmlProcessInfo__t.html): "Under WDDM, NVML_VALUE_NOT_AVAILABLE is always reported"), and because other programs' use of the card is then counted without the tool knowing of them.
- **The margin** is the amount ComfyUI keeps back on Windows, 600 MiB, for the same reason it gives: on Windows a card that is nearly full spills into shared memory and slows greatly ([`model_management.py`](https://github.com/comfyanonymous/ComfyUI/blob/master/comfy/model_management.py), `EXTRA_RESERVED_VRAM`). InvokeAI's documentation advises switching that spilling off in the driver for the same reason ([low-VRAM mode](https://v6.invoke.ai/configuration/low-vram-mode/)).
- **Whether a module fits.** A module fits when one of its ways of running needs no more than the budget, by the figure measured on this computer where there is one and the declared figure otherwise ([05](05-data-model.md) `module_memory`).
- **Making room.** When the module of the next task does not fit, idle modules are ended, the one used longest ago first, until it does. After ending a process the scheduler waits for the card's figure to show the memory as free, up to the limit in 11, because the figure lags (Ollama waits in the same way, `waitForVRAMRecovery`).
- **When it still does not fit** with every other module ended, the task fails with what it needs and what was free.
- **Measuring.** While a module runs with no other module loaded, the rise of the card's used memory over the reading before its `load` is kept as its measured figure when it exceeds the one held.
- **Running out all the same.** A subtask answered with `OutOfMemory` is run once more with the other modules ended, and the module's figure is raised to what was free then (ADR-0017 decision 7); Ollama retries a failed load once in the same way.
- **Idle modules** are also ended after the time in the setting `idle_module_minutes`, so that the tool does not hold the card through the hours the creator does something else. SwarmUI frees graphics memory after 10 idle minutes by default and Ollama after 5.
- **System memory** follows the same rules with psutil's figure of available memory and its own margin. Whether it needs them in practice is checked with the first engine that moves model parts into it (ADR-0017 Follow-ups).
- **No readable card.** Where NVML is absent or fails, the budget is the declared total of the largest way of running, modules are loaded one at a time, and the status bar says the figures are not available ([ADR-0005](adr/0005-job-scheduling.md) decision 7).

### 4.4 States, cancelling and restarting

| From | To | When |
|---|---|---|
| — | waiting | The task is created; or the backend starts and finds it running; or the creator tries it again |
| waiting | running | The scheduler takes it (section 4.2) |
| running | finished | Every subtask is finished |
| running | failed | Its subtasks have all ended and at least one failed; or the failures in a row reached the limit |
| waiting, running | cancelled | The creator cancels it; or a task it waits for failed or was cancelled; or its project is removed |

A subtask has the same states. A subtask is marked finished in the transaction that records its asset, after the file is in the data folder, so that a restart never finds a finished subtask without its result and never runs one twice. Cancelling a running task sends the module the cancellation and waits for its answer for the module's `longest_step` and a margin before ending its processes (15 section 8).

While the queue is paused (`queue_paused`), running subtasks finish and no subtask is started.

### 4.5 What a progress event holds

One row of `progress_event` reports one of three things, told apart by `kind`:

| `kind` | Sent when | Payload |
|---|---|---|
| `task` | A task changes state, or one of its subtasks ends | `state`; the numbers of subtasks `done`, `failed` and `total`; `reason` when it waits for something or was cancelled by the tool |
| `step` | A module reports progress inside a subtask, at most as often as the interval in 11 | `ordinal` of the subtask; `progress` and `total`, `section` and `sections` as the module sent them (15 section 7) |
| `log` | A module sends a message, or the installer writes a line | `text` |

The three comparable tools read send the state of the queue and the progress of one step as separate messages in the same way ([ComfyUI](https://docs.comfy.org/development/comfyui-server/comms_messages): `status`, `progress` with `value` and `max`; InvokeAI: `queue_item_status_changed`, `invocation_progress`). The time left is computed by the interface from the task's times and counts, so no event carries it.

Rows of a task are deleted an hour after it ends, and at each start for tasks that ended before: a page that connects later reads the state through `list_tasks`, and only a page that was briefly disconnected needs the rows.

### 4.6 The figures of the computer

- A reading holds the CPU usage, the system memory used and in total, for each graphics card its name, the share of time it was busy and its memory used and in total, and the free space of the disk that holds the data folder, with whether that is under the limit of 11.
- The backend takes a reading once a second while at least one page follows the event stream and none otherwise, and sends it as the event `resources` ([06](06-api.md) section 6). A reading is not kept.
- CPU usage is measured between two readings; psutil's first figure after a start is meaningless by its own documentation and is not sent.

## 5. Integration points

| With | How | Basis |
|---|---|---|
| Modules | A child process per module, kept running, exchanging JSON-RPC 2.0 messages over its standard input and output; outputs written as files and returned as paths; each module in its own environment built by uv | ADR-0003, [15 Module Protocol](15-module-protocol.md) |
| AI assistants | The Model Context Protocol, served by the backend on the local address only, switched off until the creator switches it on, with an `Origin` check and a generated token | ADR-0007 |
| Another host | The other host runs the same backend and starts its own modules; protected assets are checked before anything is sent | ADR-0003 decision 3 |
| FFmpeg | A separate program the creator installs and the tool finds | ADR-0011, ADR-0018 |
| LibreOffice | Optional, to convert doc files to docx | ADR-0009 decision 5 |
| Blender | Connected in stage 5 | FR-6.3 |

## 6. Cross-cutting concerns

- **No outward connection on its own (NFR-4).** The interface uses the fonts of the operating system and ships its icons (ADR-0008 decision 4); the backend listens on `127.0.0.1` only ([11 Configuration](11-config.md)); the backend's documentation pages are served locally or switched off (ADR-0004 decision 2); a visual written as a web page runs sandboxed with no connection outside the tool (ADR-0020 decision 4). Downloads happen only at the creator's request (FR-7.11, ADR-0015 decision 7).
- **Protected assets (FR-1.3, NFR-5).** Filtered in the operations for the assistant interface, and checked before work is sent to another host.
- **Origin of actions (FR-7.3).** Recorded from the entry point, never from what an assistant reports about itself.
- **Licences (NFR-7).** Every module, engine, model and asset records its source and licence; the tool reports the conditions for an output and does not judge them (ADR-0015).
- **Interface language (NFR-9).** Messages are held by Vue I18n; Traditional Chinese first (ADR-0008 decision 3).
- **Single user (NFR-8).** No accounts or permissions; the assistant interface is protected by being local, switched off by default and token-guarded.

- **Failures of long work.** A subtask that fails records the error's code and message as the module or the backend gave them, and a progress event carries them to the browser, so that the creator sees which item failed and why ([05](05-data-model.md) `subtask`).
- **Logs.** The backend writes its log in the data folder's `logs/`, in a few files of limited size, configured once with Python's `logging.config.dictConfig`, which the [logging HOWTO](https://docs.python.org/3.14/howto/logging.html) recommends for applications. What a module writes to standard error goes to a file of its own for each start of the module, because Python's logging does not support several processes writing one file ([logging cookbook](https://docs.python.org/3.14/howto/logging-cookbook.html)); the latest few are kept (05 section 6).

The HTTP API reports an error to the interface in the format of [06 API Spec](06-api.md) section 5, and the interface shows it by the rules of [07 UI/UX Design](07-uiux.md) section 5.

## 7. Repository layout

| Folder | Holds | Basis |
|---|---|---|
| `src/nagiflow/` | The backend Python package, with the built interface files placed inside it when the package is assembled | ADR-0004 decision 4; the `src` layout that `uv init --package` creates |
| `src/nagiflow/interface/` | The built interface files, written by the build of `frontend/` and not committed. The backend serves them when the folder exists | ADR-0004 decision 4 |
| `frontend/` | The Vue application's sources | ADR-0008 |
| `modules/` | One folder per module, each stating its licence and how its environment is built | ADR-0003 decisions 1 and 4 |
| `tests/` | Tests of the backend, with a module made for them | [09 Test Strategy](09-testing.md) |
| `docs/` | Requirements, records and design | — |

The names avoid `backend/` and `web/` at the root, which hold ignored data of an earlier prototype.

## 8. Not yet decided

**Provisional parts of the foundation.**

- The shared structure of section 3.1 fits Flows 1, 2 and 4 on paper. Each subsystem checks it against its links to other subsystems when it designs its data model ([13 Roadmap & Milestones](13-roadmap.md)), and the subsystems that build it exercise it in code. Section 8.1 designs a trial that checks, before those designs, that the technologies of sections 2 to 4 connect.
- The rules for extending the data model ([05](05-data-model.md)) are confirmed only when the first kind of work after audiobooks is added.

**Left to subsystems.** Each is listed with its subsystem, order and the records it rests on in [13 Roadmap & Milestones](13-roadmap.md):

- The ordering algorithm and the memory margin of the scheduler (ADR-0017).
- The columns of the manuscript's table, the spelling of stored readings and the Zhuyin table, the source of reading suggestions (ADR-0009, ADR-0010).
- The inputs that enter the hash of each step (ADR-0025).
- The list of assistant tools and the confirmation flow (ADR-0007).
- How files move to another host (ADR-0003).
- The page that lists the modules, and how the modules found in the module folders are kept in the database and their environments built ([07](07-uiux.md) section 9).

Settled with the conventions of the HTTP API and the shared layout: how the HTTP API names operations, reports an error and lets the interface follow long work ([ADR-0028](adr/0028-conventions-of-the-http-api.md), [06](06-api.md)); how the interface obtains the backend's types and fetches server data ([ADR-0029](adr/0029-types-and-server-data-in-the-interface.md)); and where the creator enters a module's settings (07 section 9).

Settled with projects and assets, in a design proposed on 2026-12-08: the backend calls the database from worker threads, one writer at a time ([ADR-0031](adr/0031-how-the-backend-uses-the-database.md)); a file is uploaded as the body of a request and is in its place before its record is written ([ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md)); removing, deleting for good and undo are recorded as 05 sections 9 and 10 state.

### 8.1 The trial of one sentence

The trial shows, before the designs of subsystems 2 to 6 rely on them, that the technologies chosen in sections 2 to 4 connect: one sentence goes through the first speech synthesis module, GPT-SoVITS ([ADR-0010](adr/0010-speech-synthesis-engines.md) decision 1), and is played in the browser. It writes nothing meant to stay. It keeps its state in memory, with no database tables and no HTTP API, and its server and page are discarded afterwards. The GPT-SoVITS module is kept, since it is a module as [15](15-module-protocol.md) defines one. The design was written on 2026-12-05 and narrowed to a trial the same day, when the project owner asked that each subsystem be designed, from data model to tables, before its code ([13](13-roadmap.md)).

| # | Part | What happens |
|---|---|---|
| 1 | Page | The creator types a sentence and starts generation |
| 2 | Trial server | Starts the module through the module manager, gives it its settings in `initialize`, and sends `load` and `run` (15) |
| 3 | Progress | The module's progress notifications reach the page as Server-Sent Events |
| 4 | File | The returned WAV file is checked against what the module stated, and hashed |
| 5 | Page | The page plays the file through Web Audio (ADR-0013) |

The voice is the pretrained voice of GPT-SoVITS version 2, in the folder layout of the format `gpt-sovits-v2` ([ADR-0027](adr/0027-assets-held-as-folders.md)); the reference recording is synthetic. Automated tests of the module manager keep using the test module of [09](09-testing.md).

What the trial uses, as input to the subsystems that decide:

- **Progress.** The browser starts the work with a POST and then follows it with an `EventSource`, which reconnects by itself and sends back the identifier of the last event it received, so the server can continue from there ([WHATWG: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)). The server uses the Server-Sent Events support built into FastAPI since 0.135.0 ([FastAPI: Server-Sent Events](https://fastapi.tiangolo.com/tutorial/server-sent-events/)). A last event marks the end, after which the page closes the connection. Subsystem 2 sets how the HTTP API follows a task, and subsystem 4 what an event holds.
- **Audio.** The file is sent with `Cache-Control: max-age=31536000, immutable` ([RFC 8246](https://www.rfc-editor.org/rfc/rfc8246.html)), which suits files that never change (ADR-0006 decision 5). The page creates or resumes its audio context in the click that starts generation, since browsers start one created without a user gesture as suspended ([MDN: Autoplay guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay)). Subsystem 6 sets the format of the audio sent for review.
- **Module settings.** The trial gives the module the folder of its engine as the check command does, from a JSON file (15 section 14). Subsystem 2 places the screen where the creator enters them.
- **The page.** Built with the tools of ADR-0008. TypeScript stays on the 6.0 line, because the type checker for Vue files did not yet run on TypeScript 7 ([TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)). During development Vite forwards requests to the server; FastAPI can serve the built files ([FastAPI: Frontend](https://fastapi.tiangolo.com/tutorial/frontend/)).
- **Found while designing, for subsystem 3.** SQLAlchemy describes its asynchronous SQLite driver as "useful for testing and prototyping purposes" ([SQLAlchemy 2.1: aiosqlite](https://docs.sqlalchemy.org/en/21/dialects/sqlite.html#module-sqlalchemy.dialects.sqlite.aiosqlite)), and on 2026-12-05 the driver's package on PyPI listed no support for Python 3.14; calling SQLAlchemy from FastAPI's worker threads avoids both.
- **Found while designing, for subsystem 2.** RFC 9457 is a candidate format for errors of the HTTP API; FastAPI's default is an object with `detail`.

The trial ran on 2026-12-05 on the development computer, in Microsoft Edge 158 with a clean profile:

- **The parts connect.** The sentence went from the page through the module and back as a file the page played. The file matched the sample rate, channels and duration the module stated, and its SHA-256 matched the bytes the page downloaded.
- **Audio.** Edge decoded the 32 kHz 16-bit mono WAV and played it through an audio context running at 48 kHz. The context, created in the click, was running.
- **Progress.** Each fragment of the sentence arrived as one progress event. A request sent again with `Last-Event-ID: 2` received events 3 and 4.
- **Time.** The first request after the server started took 27.3 s from the click to playback, 23.5 s of it loading the model and warming up. Once the model was loaded, a sentence of 5.8 s took 1.8 s. The first load with the system's file cache cold took 52 s.
- **The same seed.** The same text with the same seed gave identical files as the first request of two processes. The second request in one process gave a different file. The cause was not looked into; it matters for FR-1.2, which subsystem 6 designs.
- **Found in the code of subsystem 1.** The module side of the protocol sent an engine's prints to the null device in the system's code page, so GPT-SoVITS failed on Windows when it printed Chinese. The null device is now opened as UTF-8. The check command also showed that the GPT-SoVITS module did not answer missing parameters with `-32602`; it does now.
