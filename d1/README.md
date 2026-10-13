# D1 architecture proof

An isolated Windows experiment, not the product editor or a migration of the
retired Vue/FastAPI prototype. All generated environments, packages, workspaces and
evidence belong under the ignored `.logs/` directory. Never use a live workspace.

## Operable studio demo

Build with `build.ps1` and double-click `Open NagiFlow.vbs` inside the resulting
`NagiFlowD1` directory. The helper launches the GUI without a terminal window,
creates/reopens only its own `Workspace`, starts its core and stops owned work
when the window closes. Diagnostics remain in `studio-launch.log` and
`studio-core.log`. No Python installation is needed for the package. A native
Windows shortcut to the same launcher can be used if VBScript is unavailable.

The original twelve-second ocean lesson includes three illustrations, captions
and measured audio. Operate play/pause, ruler/arrow-key seeks, timeline zoom and
clip selection; edit captions/size, visual opacity or audio gain in the inspector
and apply through revision-checked core commands. Composition undo/redo uses
Ctrl+Z/Ctrl+Shift+Z outside text fields. Supported local imports enter the bin;
insert them at the playhead. Export produces a real MKV job and offers its output
folder. The module workspace exposes real discovery/probe/enable/disable.

This bounded demo does not implement general clip dragging/trimming, MP4 import,
AI generation/training, project switching or the complete UI contribution SDK.
Current imports remain PNG/PPM/WAV/MKV up to 64 MiB. Playback requires a working
48 kHz mono audio output device. Inspect the
[design and measured demo record](../docs/d1/2026-10-07-studio-design.md).

Source entry (choose a new isolated workspace for first inspection):

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'd1'
.\.logs\d1-env\Scripts\python.exe -m nagiflow_d1 demo --workspace .logs/studio/manual/Workspace --native .logs/d1-native/verified/Shotcut
```

## Reproduce

From the repository root, with Python 3.12 and uv available:

```powershell
.\d1\setup.ps1
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check --exclude desktop.py d1
.\.logs\d1-env\Scripts\python.exe d1/prove.py --native .logs/d1-native/verified/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-proof/new-source-run
.\d1\build.ps1 -Output .logs/d1-package/new-build
.\.logs\d1-env\Scripts\python.exe d1/prove.py --exe .logs/d1-package/new-build/NagiFlowD1/NagiFlowD1.exe --native .logs/d1-package/new-build/NagiFlowD1/native/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-proof/new-package-run
```

Choose new output names on every run. Generate a fixture first using
[NF-24](../docs/24-d1-execution-plan.md) if the local September 20 pack is absent.
`setup.ps1` creates a separate environment with hash-locked dependencies and
verifies the native archive SHA-256. It leaves the backend environment unchanged.
`build.ps1` sanitizes the build PATH to exclude unrelated toolchain DLLs, builds
an isolated native worker without bundled PySide6 Qt DLLs, bundles the
unmodified native runtime and preserves its notices. This large proof bundle
has **not** been cleared for public distribution.

`prove.py` starts and stops its own core, drives real CLI and MCP transports,
compares native preview/export frames and PCM audio, and captures Qt offscreen.
It retains `evidence.json`, logs and `qt/window.png`, including on failure.
Its package mode removes developer PATH and runs outside the source directory;
this is a same-host test, not a clean Windows VM or physical audio/DPI test.

## Components and contract

- `core.py`: UI-independent SQLite store, OS file lock, strict request schemas,
  explicit workspace/project scope, revisions and durable idempotency receipts.
- `transport.py`: authenticated local named pipe, bounded JSON control messages
  and OS-owner workspace ACL. No TCP listener and no unpickling of client data.
- `contracts/`: provider-independent composition, versioned media schemas and
  execution/preview ports; timeline ranges are half-open `[start, end)`.
- `modules.py`: curated binding registry with explicit discovery, probe,
  enable/disable and retained bindings for accepted work.
- `assets.py` / `storage.py`: scoped read-only managed inputs, host output
  validation and provider-independent durable file helpers.
- `jobs.py` / `sessions.py`: orchestration through public ports; the core owns
  job state, publication and reconciliation. Adapters receive no database handle.
- `adapters/mlt/`: shared MLT compiler, finite execution and persistent preview;
  `bootstrap.py` alone selects this production candidate. `native.py` and
  `mlt_worker.py` provide its isolated process bridge.
- `desktop.py` / `Main.qml`: Qt frame inspection through those same commands;
  raw RGBA files bypass JSON and are hash-checked before presentation.
- `mcp_adapter.py`: named typed tools forwarding to the same core handlers,
  including module discovery and runtime controls.

CLI roles are `core`, `command`, `desktop`, `mcp`, and `stop`. Use `--help` for
role arguments. Set `PYTHONPATH` to the repository's `d1` directory when running
`python -m nagiflow_d1` from source. The packaged executable needs no Python setup.
Start the core explicitly with `--workspace`, `--import-root` and `--native`;
the desktop requires an existing `--project` with a composition. There is no
automatic core startup or idle shutdown yet.

`command` reads one JSON request from stdin or `--input`. For example:

```json
{"request_id":"discover-1","operation":"workspace.describe"}
```

Use `operations.describe` for the implemented request/argument schemas. Mutations
require `idempotency_key`; project mutations also require `expected_revision`.
Retry the same intent with the same key after a lost response. A changed intent
with that key is rejected. The authenticated transport supplies the principal;
request JSON cannot impersonate an actor. MCP tool names replace dots with
underscores and retain explicit IDs, revisions and keys.

Jobs move `queued -> running -> collecting -> succeeded` or `failed`. Restart
changes interrupted running/collecting work to `unknown`. A completion manifest
must match the original snapshot, job directory and output hash before publishing
success. Missing or conflicting evidence remains unknown; no blind retry occurs.
There are no public cancel/retry operations or Attempt/lease records yet.

### Executable module contracts

Use `module.list` with the explicit `workspace_id` to discover exact bindings.
`module.inspect`, `module.probe`, `module.enable` and `module.disable` take
`arguments.binding` from that result. Listing does not run probes. Declared,
probed and verified capabilities are separate; runtime readiness does not certify
media quality. These owner-scoped controls are process-local and do not mutate
project revision. Disabling stops new admissions; existing receipts and accepted
work retain their pinned module/version/environment. Missing bindings block work
instead of silently substituting another provider.

[Contract schemas and examples](contracts/README.md) and
[the dated D1-C evidence](../docs/d1/2026-10-07-module-contracts.md) describe this
bounded media v1 contract. Regenerate schemas with
`.\.logs\d1-env\Scripts\python.exe d1/contracts/generate.py`.
Two independent test-only adapters exercise the same consumers; only the curated
MLT adapter is bootstrapped. This is not a general third-party SDK or installer.

New D1-C workspaces use marker schema version 2. Version 1 workspaces remain
untouched and require their matching older binary; no automatic migration is
implemented. Earlier binaries reject version 2, preventing them from ignoring
pinned module bindings. The command envelope stays at protocol version 1.

## Current limits

The proof supports bounded managed imports (64 MiB each; MKV/WAV/PNG/PPM), fixed
layers, source trims and audio gain. Imports validate content hashes, not media
decodability; unsupported/corrupt native inputs may fail their job. Persistent
preview uses a bounded three-slot bridge. Short mixed-composition
preview/export conformance passed in source and the isolated-worker package,
including Traditional Chinese captions and a consecutive-clip boundary. Source
and packaged ten-minute reference playback passed locally using an explicit
640x360 proxy for a 1080p composition. See
[the measured evidence](../docs/d1/2026-09-23-reference-playback.md). The final
mixed proof also verifies eleven out-of-order video/audio samples. Reference
warm proxy seek p95 is 625 ms in the final package, above NF-22's
proposed 300 ms target. Physical audio/display/DPI, worker containment on
core death, full failure injection,
scoped automation grants, automatic reconnect and clean-machine packaging
remain D1 work.

See [the handoff](../docs/development-handoff.md) and
[NF-22 acceptance](../docs/22-validation-and-migration.md). Passing this proof
harness does not pass P01-P04 or finish D1.

## Narration persistence proof (schema 3)

Preserve scripts, optional scenes, fixed voice inputs, generated candidates,
reviews and explicit selection history across restart using the schema-3 writer.
Start it only with a new empty fixture workspace:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'd1'
.\.logs\d1-env\Scripts\python.exe -m nagiflow_d1 core --workspace .logs/ai-workspaces/new-narration/Workspace --workspace-schema 3
```

The default remains schema 2. Neither writer migrates or writes the other's
workspace; use each preserved workspace's matching binary. Do not point this
command at existing review or legacy data. `command` and `mcp` attach to that
same writer. `operations.describe` exposes exact narration argument/result
schemas and permissions; named MCP tools use those argument models under an
`arguments` object. `job.inspect` / `job.wait` share speech IDs; `job.wait` returns
a bounded immediate event snapshot after `after_sequence` (up to 100 events),
without long polling. Project summaries expose the most recent 200 narration
revision references, selection history and review decisions, with truncation
explicitly indicated; all earlier versions remain retained in SQLite.

Speech installation is an explicit curated bootstrap dependency. Profiles require
managed PCM16 reference versions and verified ModelBundle components/settings;
without a qualified installation registration/submission reports unavailable.
Existing records remain readable and authored scripts remain editable. The test
harness installs two independent synthetic engines only in a test registry;
production contains no Echo/Silent substitute. No real voice generation or quality
approval is established. The source Qt studio now exposes the bounded three-workspace UI; timeline
insertion/replacement remains a later stage;
unsupported sidecars block plain composition save instead of losing their identity.
See [Session 2 evidence](../docs/d1/2026-10-12-narration-persistence.md).

## Three-workspace source proof (NF-28 Session 3)

Author scripts and optional scenes, inspect fixed voice/model/reference settings,
and review/select labeled candidates within the existing Reina Qt/MLT studio.
Models displays unavailable preparation/training/evaluation entries honestly; the
shared task strip preserves project ownership and unknown measurements. Local
text/profile/review drafts and origin/selection/scroll survive page changes and
restart; external edits require explicit revision resolution.

Use only a new output directory. This visible Windows proof seeds non-private,
explicitly test-only reference/candidate records offline, then reopens them using
the production core without a speech engine. It creates schema 3, never migrates
an existing workspace, and does not rebuild the existing review package.

```powershell
.\.logs\d1-env\Scripts\python.exe d1/workspaces_proof.py --output .logs/ai-workspaces/new-session3 --native .logs/d1-native/verified/Shotcut
.\.logs\d1-env\Scripts\python.exe d1/workspaces_proof.py --output .logs/ai-workspaces/new-session3 --native .logs/d1-native/verified/Shotcut --reopen
```

For manual inspection of that proof-created fixture, append `--reopen --manual`;
closing its GUI stops its owned core. All actual commands/results, screenshots
and limitations are in [the Session 3 record](../docs/d1/2026-10-12-ai-workspaces-ui.md).
Voice registration currently accepts advanced public-contract JSON. Real
own-voice generation, training, narration timeline insertion/replacement and new
package qualification remain outside this slice.
