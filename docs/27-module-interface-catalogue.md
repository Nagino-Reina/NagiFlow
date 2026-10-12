# 27 · Module Interface Catalogue

Updated: 2026-10-12. Status: adopted interface-first design direction and target
contracts. The [bounded D1-C media v1 contract](d1/2026-10-07-module-contracts.md)
is executable; this catalogue is not a complete implemented SDK or a freeze of
all target schemas. [NF-06](06-module-and-extension-system.md) owns installation/lifecycle;
[NF-05](05-api-specification.md) owns public operation envelopes;
[NF-22](22-validation-and-migration.md) owns proof gates.

## Purpose and first principle

Keep production workflows usable as AI technology changes. Define interfaces from
the required behavior, then develop replaceable modules against them. This applies
to domain features, rendering, providers, UI and transports. A new speech engine
should require a new synthesis implementation and capability profile, without
changing timeline edits, asset identity, project storage or MCP clients.

Stable interfaces still evolve deliberately. Versioned extensions accommodate
new needs; a contract must not claim every model has identical parameters or
capabilities. Unsupported capabilities are explicit, never successful placeholders.

## Layers and dependency rule

| Layer | Purpose | Allowed dependency |
|---|---|---|
| Contracts | Serializable types, schemas, operation descriptors and behavioral rules | No Qt, HTTP framework, decoder, tensor library or provider SDK |
| Platform kernel | Shared authority for commands, scopes, revisions, Assets, jobs, events and resources | Contracts and its own storage/runtime implementation |
| Domain feature modules | Editing, narration, canvas/recipes, datasets, character/performance features | Public contracts and granted platform ports |
| Execution adapters | Media backend, AI engine, trainer, scene renderer, device/output integration | Their contract plus isolated technology-specific dependencies |
| UI/transport adapters | Present controls and translate UI/CLI/MCP/optional HTTP requests | Public operations, view models and events |

Feature modules own namespaced schemas, handlers and migrations. Trusted handlers
may run beside the kernel and use its transaction port; the kernel remains the
single writer. Modules cannot open a second workspace writer, bypass grants or
import another feature's private implementation. Missing feature modules preserve
their stored artifacts and dependencies; unsupported editing stays disabled.

Core services do not become a generic plugin framework containing provider code.
Contract packages can be generated for different languages; a Python Protocol or
Rust trait alone is not the wire contract. Start with a small explicit registry
and curated modules. A marketplace and arbitrary runtime-loaded UI code are not
initial prerequisites.

## Shared request and result rules

Every executing contract carries scoped project/workspace identity, immutable
input AssetVersion references, contract/operation version, capability selection,
effective settings and correlation. Finite work additionally carries intent,
attempt and provider-submission mapping; public mutating commands carry principal,
grant, expected revision and idempotency key under NF-05.

Inputs distinguish source time, sequence time and sample position. Use exact
integer ticks with explicit timebase or numerator/denominator values and half-open
ranges; adapters document rounding at foreign boundaries. Output roles are typed
and named, for example `speech`, `mask`, `image`, `checkpoint`, `model_weights` or
`evaluation_report`. A role does not itself imply review or selection.

Results separate success, partial output, validation failure, unsupported feature,
incompatible schema, resource block, revision conflict, cancellation requested and
unknown execution. Retryability and safe reconciliation are explicit. Provider
errors are retained as bounded diagnostics alongside stable NagiFlow error codes.
Progress declares stage, units and whether totals are known. Raw frames, PCM and
tensors use separate bounded media channels, not command JSON or the database.

Family-specific parameter schemas retain useful engine controls. Standard fields
describe common behavior; a namespaced extension carries extra parameters and
declares its reader/writer requirements. Avoid both provider-name enums in the
kernel and an untyped universal `run(payload)` interface.

## Platform ports

| Port | Purpose and permitted interaction |
|---|---|
| CommandRegistration | Register namespace, versioned schema, scopes, revision targets, dry-run semantics and shared handler; conflicts fail registration |
| AssetAccess | Read scoped immutable versions; acquire managed input handles; stage typed outputs; ask the writer to validate/publish them |
| RevisionTransaction | Apply validated metadata edits, receipt and outbox together; no direct SQL connection is exposed to execution workers |
| JobControl | Submit immutable intent, inspect attempts, report progress/output evidence and request reconciliation/cancellation |
| EventAccess | Subscribe/replay scoped sequence-numbered durable events; resynchronize after gaps |
| ResourceAdmission | Request device/CPU/GPU/engine-instance claims; declare non-preemptible work and release verified ownership |
| CredentialAccess | Resolve permitted credential references at execution; never serialize secrets into recipes or project archives |

These are logical ports. Implementation names and schemas are finalized per slice;
there is no requirement to turn every port into a separate process/service.

## Production interface families

| Interface family | Required behavior | Data and separation |
|---|---|---|
| EditingModule | Validate/apply/dry-run canonical edits, project impacted ranges and undo | CompositionRevision, exact time, linked A/V and effect schemas; no native-engine XML as authority |
| NarrationModule | Correct text, project timed tokens to clips, propose explicit media cuts, select reviewed takes and resolve cues | TranscriptRevision, source token IDs, speech/display/source distinctions; ASR, alignment and synthesis remain separate executors |
| MediaBackend | Probe capabilities; validate supported RenderPlan and compile native execution; open/play/seek/close preview; render/export finite work | One canonical composition compiler, frame/audio metadata, supported effects/color/proxy profiles; no Qt surface object in canonical data |
| GenerationEngine | Discover/probe; submit frozen recipe/input roles; inspect/events/collect; reconcile and scoped cancel | Capability-specific synthesis/image/conversion/separation/ASR outputs; provider graph is private execution data |
| DatasetPreparer | Validate and freeze selected samples, preprocessing and train/validation split | Shared source versions, rights/consent references, sample lineage and deterministic preprocessing profile |
| Trainer | Validate compatible dataset/model bundle, execute stages, report resumability and publish candidates | Multi-file ModelBundle; optimizer/resume checkpoint differs from deployable weights |
| Evaluator | Evaluate a fixed candidate on fixed representative/held-out inputs | Report and generated sample Assets; no automatic profile approval |
| VisualRenderer | Validate a versioned scene recipe/data/fonts/cues and render requested ranges | Semantic cue IDs and exact resolved timing; Manim/browser/Motion Canvas are possible implementations |
| CaptureSource | Enumerate/probe/configure/start/stop a device or media stream; report clock/device loss | Timestamped bounded video/audio channel and reliable control |
| MotionExtractor | Convert video/camera evidence to mapped movement with confidence and unsupported coverage | Timestamped motion data; capture and avatar rig ownership remain separate |
| PerformancePlanner | Combine script/dialogue, audio cues and layered overrides into editable performance | Versioned rig/profile mappings and event tracks; no compulsory camera or internal LLM |
| AvatarRenderer | Render fixed or live performance with declared rig/physics/alpha support | Validated rig dependencies, bounded frames; rig creation is a different capability |
| OutputSink | Probe/configure/start/stop program video/audio, optional recording and destination | Routing, synchronization, backpressure and loss reports; no silent external publication |
| InterchangeAdapter | Inspect/read/write qualified timeline format; report unsupported/lossy features | Canonical composition plus identity/time mapping; never replace project storage or execute imported plugins |
| PackageAdapter | Compute typed dependency closure, validate/package/stage import and request controlled commit | Manifest, complete/reference-only mode, hash/remapping/missing/rights report under NF-18 |

Finite, preview and live protocols differ (NF-03). Live sources/sinks declare
buffer bounds, clock domain, overflow/backpressure, reconnect and device-loss
policy; they do not pretend to be finite jobs with a completion percentage.
Each family can have smaller capability contracts where requirements differ.

Generation capabilities specialize into synthesis, ASR, alignment, voice
conversion, separation and image generation/transformation interfaces. A module
can implement several declared contracts, but their inputs, outputs and lifecycle
rules remain distinct; consumers do not require one all-purpose AI engine.

## Executable bounded narration contract

[Narration v1](../d1/contracts/narration-v1.md) is the NF-28 Session 1 slice of
NarrationModule and reference-conditioned speech GenerationEngine. It defines
typed immutable inputs, candidate/review/selection and stable timeline occurrence
records with expiring replacement impact. Its [speech ports](../d1/nagiflow_d1/contracts/narration_ports.py)
separate finite generation from MediaBackend while reusing owned-process control
and scoped read-only assets. Probe/submission/inspection/collection/reconciliation
are explicit; cancellation is a separately declared optional scoped port.
Versioned parameter schemas and exact environment/model/input references prevent
provider-specific settings from becoming kernel authority.

Two independent synthetic test implementations exercise one unchanged consumer;
host checks reject wrong roles, incomplete/corrupt outputs, revision conflicts
and stale selection. They are test-only, without a production adapter or new
database writer. [The dated evidence](d1/2026-10-12-narration-contracts.md) records
actual verification and engine prerequisites. Schema 3 persistence, handler and
real CLI/MCP parity remain Session 2; real own-voice output remains Session 4.
This does not certify the full SDK, P05/P14/E19 or delivered UI contributions.

## UI and automation interfaces

Operation descriptors expose display labels, parameter/output schemas, revision
targets and availability reasons. The UI host contributes commands/shortcuts,
typed inspector controls and curated panels through versioned view models and
events. Authoritative actions call public operations; a panel cannot directly
write project state or create a feature accessible only through its button.

CLI/MCP discover operations and capability metadata from the same registry. They
can inspect unsupported/missing features with the desktop closed. Local visual
actions such as rearranging docks remain UI-only. Provider-specific controls can
appear from declared schemas without teaching the kernel a provider's model names.

## Capability and compatibility record

A module manifest distinguishes module identity/version, contract family/version,
operation/artifact schema versions, environment/runtime identity and model bundle
identity. These versions evolve independently. It declares target platforms,
input/output roles, settings schemas, resource/permission claims, cancellation,
reconciliation and optional checkpoint behavior. Declared, probed and verified
capabilities have separate records tied to the installed combination.

Readers and writers negotiate feature requirements, not only an application
version. Unknown fields cannot be discarded on save. Preserve opaque extension
data only when its declared round-trip rules permit it; otherwise retain the
original and refuse incompatible writes. Migrations are module-owned and executed
through the writer with backup/rollback under NF-04/NF-14.

The catalogue is descriptive; example identifiers below are proposals, not a
schema emitted by current D1 code:

```json
{
  "module_id": "example.speech.local",
  "module_version": "1.0.0",
  "contracts": [{"family": "speech.synthesize", "major": 1}],
  "execution_mode": "managed_process",
  "output_roles": [{"name": "speech", "type": "audio"}],
  "capabilities": {"streaming": false, "training": false},
  "cancellation": "request_and_reconcile",
  "settings_schema_ref": "example.speech.local/settings/1",
  "credential_refs": []
}
```

## Lifecycle and substitution

Inspect without executing code → resolve trust/compatibility/dependencies → install
explicitly → probe → enable → admit work → execute/collect → drain/disable.
Disable blocks new admission and follows declared policy for queued/active work.
Jobs pin module/environment/model versions. Updating creates a new resolved
version for new work; retain an active old version or drain it before removal.
Uninstall cannot silently remove referenced models, retained artifacts or active
runtime files. Missing execution is `unknown` until reconciled, not automatically
cancelled. Attached shared services are not killed or globally interrupted.

Replace an implementation only over its supported capability subset. An image
model change may legitimately require new settings and produce different images;
substitution promises stable ownership/behavior, not identical artistic output.
No backend must emulate a feature it cannot support. Unsupported effects block
final export or require an explicitly accepted draft disposition.

## Contract-first delivery and evidence

Before implementing a family in a delivery slice, publish its schemas, behavioral
rules, positive/negative examples and conformance fixtures. Prove two independent
small contract implementations/doubles can be selected without modifying consumers;
then integrate one real module and qualify its actual capability subset. Doubles
prove substitution mechanics only, never production quality or performance.

P14/E19 cover no private imports, no second writer, unavailable/incompatible
modules, schema preservation, UI/CLI/MCP parity, pinned upgrades/drain and recovery.
Executors additionally exercise invalid inputs, wrong-role/corrupt outputs,
lost submission responses, repeated events, scoped cancellation and unknown work.
Real modules still pass applicable P/E/V/M/L/AU gates.

D0/D1 establish shared seams first. D2 onward define each new family before its
module implementation. This is incremental contract-first development, not a
requirement to design every future SDK or implement every candidate backend before
shipping the first usable editing slice.

## Bounded narration persistence

[NF-28 Session 2 evidence](d1/2026-10-12-narration-persistence.md) records the
schema-3 single-writer implementation and actual CLI/MCP parity. The narration
feature owns immutable authored/profile/review/selection records; the speech
registry owns curated exact installations, setting validators and verified bundle
components. Workers receive scoped read-only staged references and execution
control, never SQLite. Host-owned intent/attempt publication precedes dispatch;
unknown work invokes lookup and cannot submit again. Valid completion publishes a
candidate independently of editable project revision and never selects it.

Production bootstrap leaves speech unavailable until a qualified adapter is
installed explicitly. Synthetic adapters require a test registry and retain
`test_only` evidence. No general installation API, real inference, training,
scoped cancellation or timeline replacement is established by this writer proof.
