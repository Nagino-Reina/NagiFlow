# 03 · System Architecture

Updated: 2026-10-07. Status: target architecture; reference-guided decisions are recorded in [NF-26](26-reference-guided-design-plan.md). Existing D1 evidence remains separate from design.

## Architectural decision

Define needs-based public contracts first, then implement a desktop-first modular
application with fault-isolated execution. The platform kernel owns dispatch,
authorization, transactional persistence, AssetVersions, durable jobs and resource
admission. Domain feature modules own their public operations and structured
artifact schemas; implementation adapters own technology-specific translation.
Dependencies point toward contracts, never toward another module's internals.
[NF-27](27-module-interface-catalogue.md) owns the interface catalogue.

Qt/PySide6 + Qt Quick is the first shell candidate, Electron/Vue the measured
fallback. Python is the initial application implementation language. MLT is the
first native composition candidate; libopenshot is the bounded alternative.
FFmpeg supplies media tooling. These candidates implement the interfaces and
require NF-22 proofs; they are not requirements imposed on all future modules.

FilmCraft is a primary reference and a bounded native-engine/component candidate,
not an adopted replacement shell or a drop-in MLT backend. Compare the same
canonical fixtures and command semantics under NF-24 before changing candidates.
NagiFlow-owned source remains MIT; NF-06 owns third-party adoption boundaries.

The main shift is from a mandatory Vue/FastAPI application to a transport-independent core. Useful legacy behavior is recorded in NF-25; any future HTTP gateway adapts the shared dispatcher. A single visible product does not require a single process.

## Runtime structure

```mermaid
flowchart TB
  UI[Desktop editor and streaming console] --> BUS[Application command/query dispatcher]
  CLI[Headless CLI] --> BUS
  MCP[External AI through MCP] --> BUS
  HTTP[Optional authenticated HTTP gateway] --> BUS
  BUS --> CORE[Python domain services]
  CORE --> DB[(SQLite metadata)]
  CORE --> ASSET[Shared Asset/version service]
  CORE --> JOB[Durable jobs/resources]
  JOB --> AI[Isolated AI workers / external engines]
  JOB --> EXPORT[Native media export workers]
  CORE --> PREVIEW[Interactive media runtime]
  CORE --> LIVE[Real-time performance runtime]
  PREVIEW --> SURFACE[Native presentation and audio device]
  LIVE --> OUTPUT[Program output / OBS adapter]
  AI --> STAGING[Validated output staging]
  EXPORT --> STAGING
  STAGING --> ASSET
```

Control commands and durable state events are separate from PCM/video frames/tensors. Raw media uses bounded native buffers/shared memory or a selected streaming transport, not JSON/base64 through the command dispatcher.

## Module ownership

Projects owns working copies and checkpoints; Assets owns immutable content/versions/locations/lineage; Editing owns compositions and commands; Narration owns spoken/display text, takes and reviews; Models/Datasets owns training/evaluation/profile publication; Jobs owns attempts/leases/dependencies; Media owns compile/play/render; Performance/Live owns event layering and sessions; Automation adapts public operations; Integrations adapts external engines.

Asset lineage, media timeline, job dependencies and engine node graphs are separate models. Core modules may share a process; no microservice fleet is required. Core imports neither Qt nor FastAPI. UI contains transient interaction/presentation, not authoritative business state. Adapters cannot write the DB directly.

## Three execution lifecycles

| Kind | Lifetime | Persistence / behavior |
|---|---|---|
| Finite Job/Attempt | Generation, training, analysis, export | Immutable input snapshot; durable status; validated output collection |
| PreviewSession | Active timeline inspection/playback | Rebuildable decoder/cache state; fixed snapshot and playback position |
| LiveSession | Camera/LLM performance until stopped | Session configuration, reliable control, bounded ephemeral streams; optional saved recordings |

UI may reconnect while jobs continue. Headless core owns the same work without a desktop window. Core supervises only owned processes; attached providers are not killed on exit. Lease loss triggers reconciliation, not proof of termination. A core-heartbeat loss invokes a bounded media/live watchdog policy and marks external work unknown.

## Scheduling

Claim CPU/RAM, GPU compute/VRAM, encoder/decode resources, capture devices and engine-instance exclusivity separately. Prioritize interactive playback/live admission and avoid dispatching training that makes them unusable. Existing 3070 8 GB planning context suggests one heavy AI workload initially with measured headroom; this is not a measured guarantee.

GPU kernels and arbitrary trainers are not assumed preemptible. Queue, checkpoint where supported, explicitly stop owned work or choose a verified target/profile. A remote/cloud fallback never happens silently. Different GPUs/targets may execute independently with rate limits.

State machine: waiting-input/dependency → queued → preparing → running → collecting → succeeded/failed; blocked, cancel-requested, cancelled and unknown are distinct. Preview and live do not fake finite-job percentages. Human review and timeline selection are separate from completion.

## Durability

Commands update working revisions transactionally with receipts. Outputs use attempt staging → type/hash validation → durable storage → transactional Asset/dependency/result publication → event outbox. Metadata acknowledgement follows commit; files and DB are reconciled rather than pretending to share one atomic transaction. Replayable events carry sequence/receipt/project IDs. Repeated reports are idempotent.

## Transport and extension

Local IPC is the primary desktop/core connection. CLI and MCP call the same dispatcher; neither needs screenshots or simulated input. NF-05 owns framing/contracts, NF-21 owns external AI ergonomics. FastAPI is optional HTTP transport for explicitly configured remote/tool integration. Remote workers submit/collect jobs through authenticated connections and fixed manifests, never shared SQLite files.

## Decisions replacing the previous design

| ADR | Decision |
|---|---|
| ADR-2026-01 | Desktop-first; Qt first candidate, Electron fallback after equivalent proof |
| ADR-2026-02 | Python domain core independent of HTTP/UI; no compulsory guest login for local editing |
| ADR-2026-03 | Shared Asset/version/dependency ownership across editing, generation and customization |
| ADR-2026-04 | Native media runtime and one composition compiler for preview/export |
| ADR-2026-05 | Durable jobs, preview sessions and real-time sessions have different lifecycles |
| ADR-2026-06 | External AI direct access is mandatory: CLI + MCP, typed commands, no GUI dependency |
| ADR-2026-07 | Isolated engine environments; resource admission and explicit process ownership |
| ADR-2026-08 | Versioned commands/recipes and selective context support cost reduction; savings require measurement |
| ADR-2026-09 | Interface-first modularity governs domain features, technology adapters, UI contributions and transports; NF-27 contracts precede module implementations |

Old ADR numbers describe the previous implementation and remain in the archived baseline; they are not silently reinterpreted. Changes to candidate libraries preserve contracts unless a reviewed proof establishes a reason to revise them.

## Source boundaries

Proposed packages: desktop UI; Python core; contracts; native media/live runtimes; engine/transport/render adapters; tests; packaging. Extract incrementally—no directory-wide move before a working slice. Optional browser/SVG render components can survive independently of the main GUI.

### Reference-guided service boundaries

These boundaries give new editing views shared state without importing another
application's database, UI or scheduler into the core. Package names remain
implementation choices; the current `d1/` proof is not reorganized by this plan.

| Owner | Added responsibility | Boundary |
|---|---|---|
| Editing/Narration | Source-timed transcript projection, linked edits and semantic cues | Text, timeline and CLI/MCP invoke the same revision-checked edit handlers |
| Assets | Canvas/recipe structured revisions, typed dependency closure, derived-media identity | Provider names/paths are locators; retained canvas bytes are not disposable intermediates |
| Media | Capability-checked compiler, proxy resolver and bounded cache coordination | One canonical plan feeds preview/export; cache availability does not change project meaning |
| Models/Integrations | Installation inventory, effective recipe bindings and provider submission mapping | Heavy libraries stay in isolated environments; service IDs never become NagiFlow asset/job IDs |
| Jobs | Durable intent/attempt and collection across provider disconnect/restart | Provider queue/event history is evidence, not authoritative recovery state |
| Automation | Operation registry, compatibility and feature parity | Operation descriptors supply schemas, labels, permissions and results; UI state does not authorize execution |

Reuse permissive components at these seams, or call independently configured
engines through an adapter. Do not import InvokeAI services wholesale merely
because they are Python: their database, dependency injection and graph contracts
must first be isolated. Do not build a second React editor alongside the Qt shell.

Keep four graphs separate: media composition, asset dependencies, job dependencies
and provider workflows. Canvas state is an editable artifact referencing fixed
AssetVersions; a generation recipe maps it to a provider graph. A provider graph
cannot mutate the project or decide review/selection.

Reference evidence reinforces existing one-writer, receipt and recovery rules:
FilmCraft session jobs and ComfyUI queue history cannot replace NF-04 Job/Attempt.
InvokeAI's startup cancellation policy is not evidence that an attached external
process stopped. Preserve `unknown` and reconcile under the NagiFlow contract.

[Qt graphics](https://doc.qt.io/qt-6/qtquick-visualcanvas-scenegraph.html) and [MLT](https://mltframework.org/) establish integration possibilities, not NagiFlow performance. Full platform comparison remains in the September architecture review. See [22](22-validation-and-migration.md) for validation and fallback rules.
