# F02 Tasks and System Resources

> Doc ID: NF-F02　Traces to: FR-7.2, FR-7.6, FR-7.7 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator start long work and go on with something else, knowing at a glance whether it is advancing, what failed and whether the computer has room for it. It covers every step of [02 User Flows](../02-user-flows.md) that starts a generation, an output or an installation: the step creates a task, and what happens to the task afterwards is the same everywhere.

It has three parts: the status bar of [07 UI/UX Design](../07-uiux.md) section 2, the task overview at `/tasks`, and the scheduler behind them, whose rules are in [04 System Architecture](../04-architecture.md) section 4.

Not part of it: how a step shows the state of its own segments, which each step designs; the modules page ([F03](03-modules.md)); assigning work to another host (FR-7.5) and the quota of a cloud service, which come with the first such host and service ([ADR-0005](../adr/0005-job-scheduling.md) Follow-ups).

## 2. Behavior

Three rules hold for every part:

- The creator never has to open the overview to learn that work is advancing or that something failed: the status bar says so on every screen.
- A task is acted on where it is listed, with one click for what is wanted most often: cancelling a task that runs or waits, trying a failed one again.
- Nothing here interrupts: a failure is shown on its task and counted in the status bar (07 section 5).

### 2.1 Seeing that the computer and the queue are healthy

Serves FR-7.7 and the status-bar half of FR-7.6.

```
│ CPU 23%   GPU 61%   VRAM 5.1/8 GB   Memory 14/32 GB    ⚠ Storage 6 GB left      ▶ 1 running · 3 waiting · ⚠ 1 failed │
```

| Element | Shows | From |
|---|---|---|
| CPU | Usage of all cores, in percent | The `resources` event ([06](../06-api.md) section 6) |
| GPU, VRAM | Share of time the graphics card was busy, and graphics memory used of the total. With several cards, one pair for each. Where the figures cannot be read, the text "GPU not available", with the reason as its tooltip | The same event |
| Memory | System memory used of the total | The same event |
| Storage | Only when the disk of the data folder has less free space than the limit of [11](../11-config.md) section 3: a warning sign and the space left | The same event |
| Running, waiting, failed | How many tasks are in each state; a count of zero is left out, and with no task at all the place reads "No tasks". "Paused" stands first while the queue is paused. The whole element is a link to `/tasks` | `list_tasks`, read again after a `progress` event that reports a change of state |

- The figures change once a second while the page is visible (04 section 4.6).
- A figure is text with its label, never a colour alone; graphics memory above nine tenths of the total is also shown in the warning colour.
- The figures are of the whole computer, not of the tool: other programs' use of the graphics card is part of them, which is what tells the creator why a task waits for room.

### 2.2 Following and arranging tasks

Serves FR-7.6 and the visible half of FR-7.2. The overview is a full page at `/tasks`.

```
Tasks                                              [Pause the queue]  [Clear finished]
────────────────────────────────────────────────────────────────────────────────────────
▶ Generate speech · Chapter 3            The Long Road    ███████░░░ 142/200  about 4 min   ✕
● Generate speech · Chapter 4            The Long Road    waiting                    ⤒ ↑ ↓  ✕
● Install module · gpt-sovits            —                waiting                    ⤒ ↑ ↓  ✕
⚠ Generate speech · Chapter 2            The Long Road    3 of 180 failed            Try again
✓ Section output · Chapter 1             The Long Road    finished 14:02
```

One list holds the tasks of every project, in the order they will be taken: the running tasks, then the waiting ones in their order, then the ended ones with the latest first.

| In a row | Content |
|---|---|
| State | An icon and, for screen readers, its name: running, waiting, finished, failed, cancelled |
| What | The kind of work and what it is about, from the task's `summary` |
| Project | The project's name as a link to it; a dash for work outside a project |
| Progress | Running: a bar with the subtasks done of all and, once two subtasks are done, the time left. Waiting: "waiting", or the reason it cannot start (section 3). Ended: when it ended, and for a failed task how many subtasks failed |
| Actions | Running or waiting: ✕ cancels. Waiting: ⤒ makes it run next, ↑ and ↓ move it one place. Failed or cancelled: "Try again" |

- **Time left** is the time the task has run, divided by the share of subtasks done, less the time run; the progress inside the running subtask counts as a fraction of one subtask. It is shown rounded and with "about".
- **A row opens** on a click to show its subtasks that failed, each with the reason the module or the backend gave and a button that copies the reason. A task with one subtask shows the reason in the row itself.
- **Order.** ⤒, ↑ and ↓ call `move_task`. A task the creator moved keeps its place: the scheduler does not run a waiting task placed after it before it (04 section 4.2). Alt+↑ and Alt+↓ move the focused row, the focus stays on it, and the new place is announced.
- **Cancel** stops a waiting task at once and a running one at the next point where its module can stop; what it has finished is kept (04 section 4). It does not ask first, since nothing finished is lost and "Try again" continues from there.
- **Try again** puts the failed and cancelled subtasks of a task back in the queue and leaves its finished ones.
- **Pause the queue** lets the running subtasks finish and starts no further one until "Resume the queue" is pressed. The state is kept across a restart. It is for the moments the creator needs the graphics card for something else.
- **Clear finished** takes the finished and cancelled tasks out of the list. Failed tasks stay until they are tried again or cleared one by one from their row menu. Clearing removes nothing the tasks produced.
- The list is read with `list_tasks` and kept up to date from `progress` events; only the rows the events name are changed.

### 2.3 Where these screens come from

Read on 2026-12-10 by a helper through a tool that summarises pages; each line names what the source shows.

| Element | Source |
|---|---|
| One list for generations, installations and downloads | Stability Matrix, [`Resources.resx`](https://github.com/LykosAI/StabilityMatrix/blob/main/StabilityMatrix.Avalonia/Languages/Resources.resx): installations of packages and downloads of models share one list of progress |
| Ended tasks stay until cleared; "Clear finished"; a failed task is tried again | The same file (Retry, Clear finished); HandBrake, [`Resources.resx`](https://github.com/HandBrake/HandBrake/blob/master/win/CS/HandBrakeWPF/Properties/Resources.resx) (Clear Completed, Retry Failed); InvokeAI, [`session_queue.py`](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/app/api/routers/session_queue.py) (retrying and pruning items) |
| Copying the reason of a failure | ComfyUI's interface, [`main.json`](https://github.com/Comfy-Org/ComfyUI_frontend/blob/main/src/locales/en/main.json): "Copy error message" on a job |
| Pausing the whole queue | InvokeAI (pausing and resuming the processor), HandBrake (Pause), Stability Matrix (Pause, which finishes the item in hand) |
| Time left from the time run and the share done | AUTOMATIC1111, [`api.py`](https://github.com/AUTOMATIC1111/stable-diffusion-webui/blob/master/modules/api/api.py), `progressapi` |
| Moving with buttons and Alt+↑ and Alt+↓, focus staying on the moved row | [WAI-ARIA Authoring Practices, rearrangeable listbox](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/examples/listbox-rearrangeable/) |
| Figures of the status bar once a second | SwarmUI, [`Settings.cs`](https://github.com/mcmonkeyprojects/SwarmUI/blob/master/src/Core/Settings.cs): the graphics card is queried at most every 1000 ms; ComfyUI-Crystools starts at 0.5 s |

Not found: a comparable tool whose documentation or source shows waiting tasks reordered by dragging; InvokeAI places an item first only when it is added. The task managers of DaVinci Resolve and Kdenlive could not be read in their original pages and are not relied on.

### 2.4 Checks of this design

**Against the needs.** Each element names what it serves:

| Element | Serves |
|---|---|
| Figures of the status bar | FR-7.7: usage "as they change", and whether storage is sufficient |
| Counts of the status bar | FR-7.6; 07 section 5, which sends a background failure to the status bar |
| The list across projects, progress, time left | FR-7.6 acceptance: "Tasks from every project appear in one list with their progress" |
| ⤒, ↑, ↓ | FR-7.6 acceptance: "Changing the order changes which waiting task runs next" |
| ✕ | FR-7.2: "can be cancelled while running or waiting" |
| Try again, the failed subtasks with their reasons | Flow 1 step 5 of 02, where sentences are generated in bulk: one failed sentence must not cost the chapter |
| Pause the queue | NFR-2: on a card of 8 GB the tool shares the card with whatever else the creator runs |
| Clear finished | Keeps the list about what still needs attention |

Dropped as serving none: a filter by project and a search, since the list is short once finished tasks are cleared; a log of every subtask, since a finished subtask is seen in its step.

**Whether a better design meets the same need.**

- *Sorting by dragging* was the candidate of 07 section 12. It was weighed against buttons: what the creator wants is nearly always "run this one next", which ⤒ does in one click; dragging needs a library with no keyboard support of its own, so the buttons would be needed anyway; and no comparable tool was found doing it. The buttons alone are built. Dragging is added if use shows long queues rearranged often.
- *A panel that opens over the work* instead of a full page was weighed, so that the creator would not leave the step. The status bar already answers the common question on every screen, and the step shows the state of its own segments; the overview is for arranging and for failures, which is occasional. The page of 07 section 1 stays.
- *A tab for tasks in the lower panel* would show the same list in a second place. It is left out: one place to arrange tasks, reached from every screen by the status bar.

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| The backend stops while tasks run | At the next start a task that was running waits again; its finished subtasks are kept and the rest continue (04 section 4) |
| A subtask fails | The task goes on with its other subtasks and ends as failed, with the count of failures. After the number of failures in a row set in 11 section 3 it stops, and the remaining subtasks are counted as not run |
| The module of a task is not installed, lacks a required setting or was set aside | The task waits and its row says what is missing, with a link to the modules page. The tasks behind it are not held up |
| The module needs more graphics memory than the card has free with every other module ended | The task fails with the memory it needs and the memory that was free, since other programs may hold the rest (04 section 4.3) |
| A module runs out of memory although it was given room | The subtask is run once more with the other modules ended and the module's figure is raised ([ADR-0017](../adr/0017-graphics-memory-sharing.md) decision 7); a second failure fails the subtask |
| A module's process ends by itself | The subtask fails with what the module last logged; the module is started again for the next subtask, once |
| A cancelled module does not stop in time | Its processes are ended ([15](../15-module-protocol.md) section 8); the row shows cancelled |
| A task waits for another task's result and that task fails or is cancelled | It is cancelled with the reason, and "Try again" on the first offers both |
| The project of a task is removed | Its waiting and running tasks are cancelled; restoring the project does not start them again |
| The graphics card cannot be read | The status bar says so; scheduling goes by the declared figures alone (04 section 4.3) |
| The disk of the data folder is nearly full | The storage warning shows. A task whose output cannot be written fails with `insufficient_storage` |
| The event stream is down | The banner of 07 section 5; on return the list and the counts are read again |
| Two tabs move the same task | Each move is applied in turn; both tabs show the resulting order from the events |

## 4. Interface / Contract

- Records: `task`, `task_dependency`, `subtask`, `progress_event` in [05](../05-data-model.md); the settings `queue_paused` and `idle_module_minutes` in [11](../11-config.md) section 4.
- Operations: `list_tasks`, `get_task`, `list_subtasks`, `cancel_task`, `retry_task`, `move_task`, `clear_tasks`, `get_resources` in [06](../06-api.md) section 9.2; the events `progress` and `resources` of its section 6. Pausing is `update_settings` with `queue_paused`.
- Address of 07 section 1: `/tasks`.
- Libraries of the backend: psutil for CPU, memory and storage, and nvidia-ml-py for the graphics card (ADR-0005 decision 7).
- Components come from Vuetify: the data table, the progress bar, the buttons with icons. No library for dragging is added (section 2.4).
- Each text of these screens is a message of Vue I18n (NFR-9).

## 5. Configuration

The fixed values of the scheduler and of the figures are in [11](../11-config.md) section 3; `queue_paused` and `idle_module_minutes` in its section 4.

## 6. Acceptance

- [ ] A task with several subtasks shows its progress in the overview and in the counts of the status bar while it runs, without the page being reloaded (FR-7.2, FR-7.6).
- [ ] A waiting task is cancelled at once; a running task is cancelled and keeps the subtasks it finished (FR-7.2).
- [ ] After the backend is ended while a task runs and started again, the task continues with the subtasks that were not finished, and none is done twice (FR-7.2, NFR-6).
- [ ] Of two waiting tasks, the one moved first runs first, also when the other task's module is the one loaded (FR-7.6).
- [ ] With no task moved, a waiting task whose module is loaded runs before an earlier one that needs another module, and the earlier one runs once it has waited the limit (FR-7.2).
- [ ] A task with a failing subtask ends as failed, lists the reason, and "Try again" runs only what failed.
- [ ] Tasks of two projects appear in the one list (FR-7.6).
- [ ] The status bar shows CPU, graphics card and memory figures that change, and the storage warning when the free space is under the limit (FR-7.7).
- [ ] With the queue paused no waiting task starts, and the state survives a restart.

## Related

[ADR-0005](../adr/0005-job-scheduling.md), [ADR-0017](../adr/0017-graphics-memory-sharing.md), [ADR-0003](../adr/0003-engine-module-execution.md); [04](../04-architecture.md) section 4, [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md), [11](../11-config.md), [15](../15-module-protocol.md); [F03 Modules](03-modules.md).
