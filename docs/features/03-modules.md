# F03 Modules

> Doc ID: NF-F03　Traces to: FR-7.1, FR-7.4, and the engine part of FR-7.11 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator see which engines the tool can use on this computer, make one usable, and learn why one is not: it is where a module is installed and given the paths of this computer before any step of [02 User Flows](../02-user-flows.md) can generate with it. It is the page Settings → Modules, at `/settings/modules`.

Not part of it: the protocol a module speaks and what its folder holds ([15 Module Protocol](../15-module-protocol.md)); the form made from a schema, which [07](../07-uiux.md) section 9 defines; choosing a model inside a step; downloading a model or an asset from its source, which is the rest of FR-7.11 and has its own subsystem in [13 Roadmap & Milestones](../13-roadmap.md).

## 2. Behavior

The rule for every part: a module shows one state and, beside it, the one action that moves it towards being usable.

### 2.1 Seeing what is installed

Serves FR-7.1, "What a module needs is visible before it is run".

```
Modules                                                        [Look for modules again]
───────────────────────────────────────────────────────────────────────────────────────
gpt-sovits  0.3.0      Speech synthesis     ● Loaded · 3.1 GB · idle 2 min        [Stop]
  GPT-SoVITS v2Pro · MIT
some-image  1.0.0      Image generation     ○ Not installed · needs 9.4 GB        [Install]
  Engine name · Apache-2.0
other-tts   0.1.0      Speech synthesis     ⚠ Needs a setting: engine folder      [Settings]
───────────────────────────────────────────────────────────────────────────────────────
⚠ D:\…\modules\broken   The declaration is not valid: 'functions' is missing
```

| In a row | Content |
|---|---|
| Name and version | From the declaration |
| Engine and licences | The engine's name as a link to its source, the licence of the module's code and of the engine ([ADR-0015](../adr/0015-licence-recording-and-reporting.md) decision 4) |
| Functions | What it provides, in the interface's language |
| State and action | The table below |

| State | Meaning | Action beside it |
|---|---|---|
| Not installed | Its environment has not been built | Install; the row shows the disk space the declaration states |
| Installing | Its installation is a task | A link to the task |
| Needs a setting | A required setting has no valid value | Settings; the row names the first one missing |
| Ready | It can be started | — |
| Loaded | Its process holds its models; the row shows the way of running, the graphics memory and how long it has been idle | Stop |
| Working | It is running a subtask | A link to the task |
| Not usable | It failed when it was last started; the row shows the reason | Try again |

- **Folders set aside.** A folder under the module folders whose declaration fails the checks of 15 section 14 is listed under the modules with its path and the reason, so that the author of a module sees why it is missing.
- **Look for modules again** reads the module folders anew, for a module copied in while the tool runs. The backend also reads them at every start.
- The list is read with `list_modules` and `list_module_problems`, and read again after a `changed` event for modules.

### 2.2 Making a module usable

Serves FR-7.4 and the engine part of FR-7.11.

1. **Install** opens a dialog that states what will be fetched from where: the packages of the environment, the disk space the declaration gives for the environment and the models, the free space of the disk, and the licences of the module, its engine and the models it obtains, each with a link to its text. Nothing is fetched before the creator presses Install in that dialog (FR-7.11). With less free space than stated, the dialog says so and Install is disabled.
2. The installation is a task of [F02](02-tasks-and-system-resources.md): it appears in the status bar and the overview, can be cancelled, and continues to be listed if it fails, with the last lines the installer wrote as its reason. Its progress has no measure, since the installer reports none that a program can read (section 2.4); the row shows the line it wrote last.
3. **Settings** opens the form of 07 section 9 for the module's `settings`, with one field more for a module whose environment is an existing interpreter: the path of that interpreter. Saving checks the values; a refused value is shown under its field. A module that is loaded is ended once idle and starts with the new values (15 section 6).
4. A module that is installed and has its settings is Ready; the first task that needs it starts it.

### 2.3 Looking into a module

- **Stop** ends a loaded module's process to free its memory at once. It is offered only while the module is idle; a working module is stopped by cancelling its task.
- **A row opens** on a click to show what the declaration states: the ways of running with the graphics memory and system memory of each, beside the figures measured on this computer where there are any (ADR-0017 decision 1); the models it obtains; and the last lines of the module's log, with a button that copies them.
- **Which module runs a function.** Where several installed modules provide the same function, a line above the list names the function and offers the modules to choose the tool's default from ([ADR-0026](../adr/0026-choosing-the-module-for-a-step.md) decision 4). With one module for a function the line is not shown.

### 2.4 Where this page comes from

Read on 2026-12-10 by a helper through a tool that summarises pages.

| Element | Source |
|---|---|
| A state and the actions start, stop, see the log on each engine | SwarmUI, [`backends.js`](https://github.com/mcmonkeyprojects/SwarmUI/blob/master/src/wwwroot/js/genpage/server/backends.js): each backend shows a status and when it was last used, with Restart and View Logs; Stability Matrix, [`Resources.resx`](https://github.com/LykosAI/StabilityMatrix/blob/main/StabilityMatrix.Avalonia/Languages/Resources.resx): Launch, Stop, Update, Console, Logs |
| Memory held and time until release on a loaded model | `ollama ps` lists SIZE, PROCESSOR and UNTIL ([Ollama FAQ](https://docs.ollama.com/faq)) |
| Installation as phases of text rather than a measured bar | Stability Matrix, the same file: "Downloading package", "Installing package requirements" |
| No measured progress of the installer | [uv's command reference](https://docs.astral.sh/uv/reference/cli/): `uv sync --output-format json` gives the result, marked experimental, and no stream of progress; `--no-progress` hides the bars meant for a terminal |
| Licence and source before fetching | FR-7.11; ADR-0015 decision 7 |

### 2.5 Checks of this design

**Against the needs.**

| Element | Serves |
|---|---|
| The list with functions, engine and licences | FR-7.1; FR-1.9, which lists modules among what went into an output |
| The stated disk space and memory | FR-7.1 acceptance; NFR-2, since a module beyond the baseline computer has to be recognisable before it is tried |
| Install with its dialog | FR-7.11 acceptance: the licence is shown before the download starts and nothing is downloaded without the request |
| Settings | FR-7.4: the locations of engines are settings of each computer |
| Stop, the idle time | FR-7.2: the creator can see and free what holds the graphics card |
| Folders set aside, the log | FR-7.1: adding an engine means adding a module, so its author needs the reason a module does not appear or start |
| The default module of a function | ADR-0026 decision 4 |

Dropped as serving none: enabling and disabling a module, since a module that is not wanted is not the default of its function and costs nothing while not loaded; a button to update, since a new version arrives as a folder and is found by reading the folders again; uninstalling, which is deleting the folder.

**Whether a better design meets the same need.**

- *One state with one action* was weighed against a row of buttons for every action, as SwarmUI and Stability Matrix show. A creator who is not the author of the module has one question, whether it can be used, and one next step; the remaining actions are in the opened row.
- *Installing as a task* was weighed against a dialog that stays open until the installation ends. Building one environment took over three minutes ([ADR-0003](../adr/0003-engine-module-execution.md) Follow-ups); as a task it can be left, cancelled and found again in the place the creator already watches.
- *Installing without asking when a step first needs a module* would save a visit to this page, and is refused by FR-7.11: nothing is downloaded without the request. The step instead names the module and links to this page (F02 section 3).

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| The installation fails, or is cancelled | The module stays Not installed; a part-built environment is not used (15 section 3). The task holds the installer's last lines |
| The computer is offline | The installation is tried from what the installer has cached (15 section 3) and fails with the installer's message otherwise |
| A setting names a path that does not exist | The value is refused under its field |
| Two folders declare the same name | Both are set aside, each with the reason (15 section 14) |
| A module's folder disappears while the tool runs | At the next reading the module is shown as missing; its row in the database stays, so that outputs made with it still name it (FR-1.2). A task that needs it waits with that reason |
| A new version of a module is found | It is a new row, which takes over the settings that are still valid (05 `module`); its environment is built by Install |
| The answer of a started module does not match its declaration | The module is Not usable with the reason (15 section 5) |
| Stop is pressed as a task takes the module | The stop is refused with `module_busy`, and the row shows Working |

## 4. Interface / Contract

- Records: `module`, `module_memory`, `function_default`, `licence` in [05](../05-data-model.md).
- Operations: `list_modules`, `get_module`, `update_module`, `install_module`, `stop_module`, `scan_modules`, `list_module_problems`, `get_module_log`, `list_function_defaults`, `set_function_default` in [06](../06-api.md) section 9.2.
- Address of 07 section 1: `/settings/modules`.
- Components come from Vuetify; the settings use the form of 07 section 9.
- Each text of this page is a message of Vue I18n (NFR-9). The names of functions and of states are messages; what a module declares is shown as declared.

## 5. Configuration

`NAGIFLOW_MODULE_FOLDERS` names the folders that are read ([11](../11-config.md) section 2). The values of a module's settings and the path of its interpreter are kept with the module (11 section 1).

## 6. Acceptance

- [ ] A module folder copied under a module folder appears after "Look for modules again" with its functions, engine, licences and the disk space it needs, before anything of it has run (FR-7.1).
- [ ] Install shows the licences and the space first, fetches nothing until confirmed, and runs as a task that can be cancelled (FR-7.11).
- [ ] A module with a required setting cannot be started until the setting is given, and says which one is missing; the value is kept in the database and in no file of the module (FR-7.4).
- [ ] A loaded module shows the memory it holds and is ended by Stop; the graphics memory of the status bar falls.
- [ ] A folder with an invalid declaration is listed with the reason.
- [ ] With two modules for one function, the default chosen here is the module the next task uses (ADR-0026).

## Related

[ADR-0003](../adr/0003-engine-module-execution.md), [ADR-0015](../adr/0015-licence-recording-and-reporting.md), [ADR-0017](../adr/0017-graphics-memory-sharing.md), [ADR-0026](../adr/0026-choosing-the-module-for-a-step.md); [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md) section 9, [11](../11-config.md), [15](../15-module-protocol.md); [F02 Tasks and System Resources](02-tasks-and-system-resources.md).
