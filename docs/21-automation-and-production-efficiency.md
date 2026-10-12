# 21 · External AI Automation & Production Efficiency

Updated: 2026-10-07. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Mandatory product interface

External assistants—including coding agents running outside NagiFlow—must operate directly through documented tools/commands. They do not have to use screenshots, mouse/keyboard automation, an embedded chatbot or a visible main window. This is part of the initial core architecture and release acceptance, not an optional future enhancement.

Human UI and external automation share application operations, validation, resources, history and undo semantics. All supported production operations must be directly accessible at the milestone that introduces them. Purely visual actions such as moving a panel are exceptions; replacing a clip or generating a sample is not.

## First integrations

1. **CLI:** ergonomic commands plus JSON input files/stdin/output and stable nonzero failures; suitable for coding agents and ordinary scripts.
2. **MCP server:** a local stdio adapter with discoverable typed tools, schemas and artifact/resource access; routes into the core.
3. **Optional HTTP API:** same dispatcher for explicitly configured remote/integration access, using FastAPI if useful.

MCP supplies tool schemas and structured results; NagiFlow still owns domain permissions and behavior. The adapter must not implement another editor. [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).

MCP/CLI are protocol interfaces, not a guarantee that every external host already has a configured connection. Ship setup instructions and a compatibility fixture/client; a host lacking MCP can use the CLI. No dependency on a particular vendor account or model.

## Agent workflow

Module namespaces expose their operations/capabilities through the shared registry
under NF-27. Clients negotiate interface/artifact features and inspect declared,
probed and verified readiness instead of assuming a provider name implies support.
Transcript edits, canvas/recipe parameters and teaching scene/cue operations use
compact typed requests and the same handlers as their panels. Provider node JSON
is not mandatory context for routine work. Missing modules return actionable
availability issues and retain drafts; CLI/MCP never fall back to scraping UI.

| Step | Operation | Compact result |
|---|---|---|
| Discover | capabilities.list / operations.describe / schema.get | Supported operations, versions, permissions and actual engine readiness |
| Orient | project.summary / asset.find | Project/checkpoint/style/voice IDs, selected assets and unresolved issues |
| Inspect | scene.inspect / asset.inspect | Requested scene/ranges and necessary dependency context, not full workspace |
| Plan | composition.patch with dry_run | Bound plan, impact, conflicts, required work and estimate confidence |
| Apply | revision-checked command or batch | Receipt, changed IDs/revision and jobs |
| Generate | generation.submit / training.submit | Fixed request and durable job ID |
| Review | candidate.list / artifact.read / validation.run | Waveform/preview handles and issues; human quality may remain pending |
| Deliver | selection.set / export.submit | Explicit source choice and fixed export |
| Monitor | job.wait / events.read | Only changes after cursor or bounded timeout summary |

Dry-run is available but not required before every already-authorized reversible operation. A stored grant can cover a complete project task. Permission or spending boundaries produce a structured requirement, never an unavoidable GUI modal. Public publication and destructive purge remain separately scoped.

## Headless example

The following is a target interaction, not an installed CLI claim:
```text
nagiflow command --workspace <path> --input inspect-project.json --json
nagiflow command --workspace <path> --input patch-scene.json --json
nagiflow command --workspace <path> --input preview-range.json --json
nagiflow command --workspace <path> --input inspect-job.json --json
```

The files contain the NF-05 envelope with explicit project/scene/asset IDs. Quoted paths and JSON files avoid shell-escaping large text. The adapter attaches to or starts the authorized core, never a second writer. A long render returns a job ID promptly and continues if the host disconnects.

MCP exposes individually named tools mapped to the same registry, with input/output schemas and concise examples. Read-only descriptions and cost annotations help discovery but do not replace enforcement. Record negotiated MCP version; private core IPC framing is not MCP framing.

## Co-editing

UI drag/text buffers are transient; external commands commit against expected revisions. A stale external patch returns a conflict and latest affected summary, not silent overwrite. A commit refreshes open views and records actor/receipt. Retries use scoped idempotency; apply plans recheck state. Undo is a command and must not erase unrelated concurrent work.

No operation may use “currently selected clip” as its only addressing mechanism. A desktop selection may help construct IDs, but headless callers supply them explicitly.

## Context and cost controls

Paged/projected queries return only relevant fields, stable IDs and artifact handles. Avoid embedding full videos, SVGs, every frame or unbounded logs. Provide brief issues, selected frames, waveform/audio excerpts and optional full source access. Bounded waits/events replace repeated screenshot/status polling.

Reusable pronunciation, layout, scene and motion recipes run deterministically where applicable. Time arithmetic, dependency checks, file management, preview/validation and encoding do not require an LLM call. AI remains useful for teaching explanations, script choices and new visuals rather than rebuilding boilerplate.

Cache fingerprints include effective text, voice/model/reference, scene/font/style/renderer, timing and seed. A deliberately regenerated candidate is not swallowed by cache reuse. Global-time backgrounds may invalidate later pixels; do not promise reuse solely because a scene's text is unchanged.

## Acceptance and accounting

AU01: external client completes the ordinary edit/export workflow with main UI closed.
AU02: UI/external concurrent edits use identical semantics, conflict protection and history.
AU03: compact scope and artifact handling avoid mandatory full-workspace context.
AU04: long work survives disconnect and is trackable/cancellable without a window.
AU05: grants/idempotency/stale plans are enforced without repeated per-edit approval.
AU06: each delivered generation/training/live capability has direct parity.

Measure actual task usage where available: input/output/cache, retries, setup, accepted result and human review. Subscription quotas are not token counts. Compare pronunciation, different-duration narration and visual-only edits under equivalent quality/complexity. Record setup separately. A cheaper LitCTI-level result still fails the required quality target; GUI technology does not prove token savings.

## Feature completion rule

A production feature is incomplete if it works only through a UI button. Completion includes handler, versioned schemas, CLI/MCP mapping, capability discovery, progress/artifact results and headless integration evidence. Engine limitations are explicit unsupported capabilities until a direct adapter is built.
