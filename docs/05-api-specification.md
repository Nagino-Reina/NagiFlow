# 05 · Application Contracts, IPC & External Access

Updated: 2026-10-12. Status: target contracts; added operation families are proposals until implemented and verified. Reference rationale: [NF-26](26-reference-guided-design-plan.md).

## Public contract

A versioned application command/query surface is the primary API. UI, CLI, MCP and optional HTTP adapt to the **same handlers, validation, authorization, transactions and results**. External AI directly operates projects; it does not have to use the UI or an internal agent.

This is a design contract, not a list of callable endpoints already implemented. Each advertised operation must have machine-readable input/output schemas, examples, supported versions, permission/cost annotations and a tested handler. Unsupported features report capability errors, not a request to click an unavailable UI.

## Transports

| Adapter | Role |
|---|---|
| Desktop local IPC | Private Windows named pipe; later Unix-domain socket; bounded framed messages and per-instance/version handshake |
| CLI | Structured requests via files/stdin, JSON output, stable exit codes; attaches to or starts the workspace core without a window |
| MCP server | External assistants discover typed tools/resources; local stdio adapter to the same core; no dependency on an internal LLM |
| Optional HTTP | FastAPI adapter for explicitly configured integrations/remote use; same operations and scopes |
| Worker protocol | Authenticated job dispatch/asset transfer and collection; not arbitrary filesystem access |

Internal pipe framing is independent of MCP wire framing. Proposed local frames: 4-byte unsigned length plus UTF-8 message, bounded payload and negotiated schema; stderr/log channel separate. Prove actual Python/Qt/Windows adapter behavior before fixing an implementation. MCP uses its negotiated protocol and documented transport rather than reusing private framing. Local stdio is the first MCP target; remote Streamable HTTP requires explicit secure configuration. [MCP transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports).

Desktop, headless and MCP clients attach to the same per-workspace writer. Starting a second client must not start another DB writer. A disconnected client does not cancel an accepted job.

## Request and response

```json
{
  "protocol_version": 1,
  "request_id": "req_example",
  "operation": "composition.replace_source",
  "workspace_id": "workspace_example",
  "project_id": "project_example",
  "expected_revision": "composition_revision_12",
  "idempotency_key": "action_example",
  "dry_run": true,
  "arguments": {
    "clip_id": "clip_example",
    "asset_version_id": "asset_version_2",
    "timing_policy": "preview_choices"
  }
}
```

Actor identity/scope comes from the authenticated connection, not a trusted request-body claim. Explicit IDs are required even if a matching project is visible. Queries support field projection, filters, pagination and revision/ETag-like identity.

Responses include status, receipt ID, base/result revision, compact changes, dependency impact, structured issues, job/session/plan IDs and artifact handles. Issues expose stable code, severity, target/range, recoverability and allowed next operations. Errors include conflict, forbidden, unsupported capability, missing input, incompatible model, invalid timing, resource unavailable, provider failure and unknown outcome.

Dry-run validates and reports impact without mutation, generation or charges. A plan binds exact inputs/revisions and expires; apply rechecks them. A request may execute directly within an existing authorized scope—dry-run and a new user prompt are not mandatory for every reversible edit. Batch edits are one bounded metadata transaction; expensive generation/export remains a separate job.

Idempotency is scoped by client/workspace/operation and effective request hash. Reusing a key with different arguments fails. Receipts survive retries/reconnections; retrying the same accepted command returns its receipt. Deliberate regeneration uses a new intent/key and creates another candidate.

## Operation registry

Module discovery/lifecycle adds proposed `module.list`, `module.inspect`,
`module.probe`, `module.enable` and `module.disable` operations. Results expose
contract/artifact versions, declared/probed/verified capabilities and availability
reasons. Discovery does not install/execute arbitrary code. Installation/update
are explicit privileged environment actions with bounded scope and drain policy,
not a side effect of opening a project. NF-27 owns these semantics; concrete
schemas are finalized before implementing the relevant delivery slice.

| Family | Representative operations |
|---|---|
| Discovery | system.describe, capabilities.list, operations.describe, schema.get |
| Projects | project.create, project.list, project.summary, project.checkpoint, project.open |
| Assets | asset.import, asset.find, asset.inspect, asset.link, asset.relink, artifact.read |
| Editing | scene.inspect, composition.patch, composition.replace_source, narration.replace, performance.patch, edit.undo |
| Customization | dataset.add_items, dataset.freeze, training.submit, evaluation.submit, profile.publish |
| Production | generation.submit, candidate.list, candidate.review, selection.set |
| Verification | preview.render_range, validation.run, export.submit |
| Jobs | job.inspect, job.wait, job.cancel, job.retry, events.read |
| Streaming | live.start, live.inspect, live.interrupt, live.stop |
| Text editing | transcript.import, transcript.correct, transcript.edit_media |
| Canvas/recipes | canvas.inspect, canvas.patch, recipe.inspect, recipe.instantiate, visual.render |
| Derived media | proxy.prepare, cache.inspect, cache.evict |
| Packaging/exchange | project.package, project.import_package, interchange.inspect, interchange.import, interchange.export |

Each operation owns its detailed schema. Expose named typed MCP tools from this registry rather than requiring an LLM to improvise arbitrary JSON to a universal executor. The CLI may provide a generic JSON executor for scripts plus ergonomic named commands.

Descriptors also provide a human label, logical undo grouping, supported target
types and side-effect classification. They are discovery/UI metadata; core
validation and authorization remain authoritative. Availability is derived from
the installed adapter/build and exact feature set, not a hard-coded brand list.

`transcript.correct` changes transcript metadata, `transcript.edit_media` applies
an explicit delete/reorder plan to mapped clips, and `narration.replace` requests
new spoken content. They never substitute for one another. Text media edits,
canvas adoption and interchange imports report affected IDs/ranges, linked-media
and timing impact. Dry-run returns a plan without invoking synthesis/rendering.

Atomic batches contain bounded metadata edits only. Recipe execution, font/model
downloads, generation and package collection run as separate jobs; they cannot
claim atomic rollback with a metadata batch. Batch failure reports whether any
external side effect was already submitted; receipt recovery prevents resubmission.

## Bounded narration v1 operations

[NF-28 Session 1](28-ai-workspaces-execution-plan.md) now supplies executable
[narration schemas and behavioral rules](../d1/contracts/narration-v1.md),
including `script.inspect/put`, `scene.inspect/put`, `voice.profile.register/inspect`,
`generation.submit`, `candidate.list/review`, `selection.set`,
`narration.replace.preview` and `narration.replace`.
The generated [operation catalogue](../d1/contracts/narration-operations.json)
maps exact input/output models, effects, permissions and revision policies.
[Session 2](d1/2026-10-12-narration-persistence.md) implements the script, scene,
voice, generation, candidate, review and selection operations in the explicit
schema-3 core/CLI/MCP. Runtime discovery reports its installed handlers and schemas;
schema-2 cores retain their earlier surface. `narration.replace.preview` and
`narration.replace` remain unimplemented until timeline insertion/replacement in
Session 5; they are absent from runtime discovery and MCP. Generation reports
unavailable when no exact qualified speech installation is installed.

Generation admission checks project/source revisions without advancing editable
project revision; completion updates independent job/candidate history and cannot
select material. Metadata edits advance project revision under durable receipts.
Replacement preview is read-only and pins both occurrence and current logical
selections; apply accepts its stored expiring plan ID and checks all inputs again.
Quality authority comes from authenticated grants, never request-body identity.
Caption-only edits preserve speech; retained candidates and earlier selections
survive local replacement. Protocol 1 is retained; new persistence reserves
workspace schema 3 without changing existing schema 2 review workspaces.

## Long work and media

Submission returns promptly with durable ID/snapshot; the client may disconnect. job.wait uses a bounded wait/cursor and returns only state changes or a compact timeout. Replayable events have monotonically ordered sequence, event ID, workspace/project/job/attempt IDs and receipt links. Delivery may repeat; clients deduplicate.

Cancelling a transport request/wait does not automatically cancel an accepted job. job.cancel and live.stop are explicit, capability-aware actions. After unknown external submission, reconcile provider identity instead of blindly recharging/restarting.

Artifact handles resolve through the asset service with type/size/hash and access scope. Use local readable files or authenticated bounded/range reads, and previews/resources when supported. Do not return entire video, SVG source or per-frame logs in routine command JSON. Raw frames/PCM/tensors bypass control events.

## Co-editing and security

UI and external AI can edit concurrently via optimistic revisions. On conflict return current revision and affected IDs; never use silent last-write-wins. The UI reconciles committed external changes without losing uncommitted local input and displays actor/receipt history. Local undo only compensates valid commands against current state.

Profiles grant project/path/operation scopes and optional spend/resource limits. Preserve an explicit grant across related actions; require additional authorization only for actions outside it, such as external publication, new cloud destinations or destructive purges. No GUI dialog is required to report missing authorization: return a structured actionable result. See [16](16-security-and-threat-model.md).

## Compatibility

Version core operations, schemas, adapter manifests and media plans independently. Additive optional fields differ from breaking semantics. Capability negotiation returns supported operations and data versions before execution. HTTP/CLI/MCP error mapping must not change domain meaning. Validate transport parity and headless behavior in AU01-AU06.

Negotiate readable/writable artifact features separately from wire protocol.
An older client cannot overwrite a canvas/recipe/composition with features it
cannot preserve. Return `incompatible_schema` with required features and safe
summary access; preserve pending local edits. Installing a newer provider does
not automatically upgrade NagiFlow's public schemas.
