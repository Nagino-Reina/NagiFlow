# Own-voice narration contract v1

Preserve authored text, voice inputs, candidates and timeline decisions across
replaceable speech engines. This is the bounded NF-28 Session 1 contract;
it supplies schemas, pure conformance checks and test-only implementations.
[Session 2](../../docs/d1/2026-10-12-narration-persistence.md) adds the schema-3
single writer and actual CLI/MCP transport. UI, timeline insertion/replacement and
real TTS remain later stages.
[NF-05](../../docs/05-api-specification.md) owns command authority;
[NF-27](../../docs/27-module-interface-catalogue.md) owns module boundaries.

## Data and identity

| Model | Purpose and invariant |
|---|---|
| `ScriptRevision` / `ScriptSegmentLink` | Order stable segment identities in a current document and map its Unicode code-point ranges; a local edit can retain unrelated segment snapshots |
| `SegmentRevision` | Pin original script/range, source, spoken and initial display text, language, direction and pronunciation revision; ranges are half-open |
| `SceneRevision` | Optional links to exact segments, narration occurrences and captions; no compulsory scene workflow |
| `VoiceProfileRevision` | Pin project, reference-conditioned mode, execution binding, immutable ModelBundle version, selected reference ranges/transcripts/consent and effective settings |
| `GenerationIntent` / `GenerationRequest` | Freeze one segment, voice/model/settings/reference versions, original project revision and optional origin; add host-owned job/attempt/correlation and a canonical input SHA-256 |
| `TakeCandidate` | Retain validated immutable audio version and its intent/attempt/submission/job; host assigns `test_only` or `engine_output`, never the provider |
| `CandidateReview` | Version quality decisions independently; automated issues cannot assert human acceptance |
| `SelectionRevision` | Explicit segment/voice/candidate decision, draft or pinned human-reviewed approval; retain previous selection for restoration |
| `NarrationTimeline` | Pin audio occurrence IDs, sample ranges and caption IDs to a timeline revision; repeated uses of one asset have distinct occurrence IDs |
| `ReplacementImpact` | Host-owned expiring plan pins exact source, candidate audio, timeline, old occurrence selection and current logical selection; enumerates dependent changes and conflicts |

All revision references use stable ID + positive revision. Records are immutable;
the writer creates the next revision and retains old records. Source offsets in
`SegmentRevision` describe its original script version. `ScriptSegmentLink`
describes the current document positions; moving unchanged text does not rewrite
an earlier segment snapshot. The writer verifies the original source mapping
against retained script history and resolves every link within project scope.

This first speech slice requires an explicitly selected reference and transcript.
It does not claim all engines need a transcript, or that reference conditioning
trains weights. ModelBundle identity is resolved to a retained, verified component
manifest. `ModuleBinding.environment_id` resolves a fixed engine environment and
service instance; attached services cannot change weights mid-attempt. Settings
pin a namespaced schema ID/revision and effective scalar parameters. Adapters
validate their exact parameter schema; unsupported values are never ignored.
Unknown seed remains null. Provider graph/configuration is not kernel authority.

## Public operations

[narration-operations.json](narration-operations.json) is generated from the same
typed catalogue as the schemas. Each descriptor supplies input/output model,
effect, permission and project revision policy. The implemented flag identifies Session 2's schema-3 writer handlers. Timeline
replacement entries remain false. Runtime `operations.describe` and MCP expose
only the actual core's handlers; schema-2 cores retain their earlier operations.
A registered handler does not establish an available speech installation.

| Operation | Behavior |
|---|---|
| `script.inspect` / `script.put` | Read current script; atomically author a new document/changed segments with expected script and project revisions |
| `scene.inspect` / `scene.put` | Read or version optional semantic relationships, preserving unrelated links |
| `voice.profile.register` / `voice.profile.inspect` | Register next immutable profile revision; inspect fixed inputs and a read-only capability probe without loading/downloading models implicitly |
| `generation.submit` | Resolve exact segment/profile and accepted binding; persist intent/job/attempt/receipt before external submission; return durable job ID and frozen intent |
| `candidate.list` | Page all candidates for a stable segment ID, including older/stale inputs; return actual provenance and a bounded cursor |
| `candidate.review` | Version a quality decision with expected review/project revisions; authenticated host authority supplies reviewer identity and human/automated provenance |
| `selection.set` | Revision-check the logical segment selection; does not mutate previously compiled timeline occurrences or imply quality approval |
| `narration.replace.preview` | Compute an expiring timing/dependency plan; no synthesis, selection or timeline mutation |
| `narration.replace` | Accept only stored plan ID; revalidate and atomically update selection/timeline/dependencies/history under one writer |

The command envelope retains protocol 1, explicit workspace/project and request
IDs, integer expected project revision and durable idempotency key for metadata
and job effects. Query effects require read scope; plans additionally check the
expected project revision. Mutations advance project revision; generation
submission checks it but does not advance editable project revision. The writer
returns the shared receipt/base/result revision/error envelope from NF-05.
Generation completion advances job/candidate event history independently.
No request-body actor or quality-authority claim establishes a grant.

Session 2 exposes named CLI/MCP tools for its implemented catalogue entries,
using the same writer handlers and typed results. MCP names replace dots with underscores;
the catalogue has no collisions. Production `job.inspect`/`job.wait` use the
same durable IDs. `job.cancel` is available only for the accepted binding's
verified scoped capability. No pause/resume/training/retry success is implied.
Insertion remains a composition edit using selected audio + occurrence/caption
records; Session 5 connects it to the media compiler.

## Revision and publication rules

- Before submission, check project, segment and voice revisions, staged references,
  exact binding/model and parameter schema. The host resolves authoritative
  snapshots; callers cannot supply arbitrary provider paths or fabricated inputs.
- Intent/attempt IDs and fingerprint are persisted before dispatch. A lost response
  is `unknown` until `reconcile(request)` looks up that same attempt/fingerprint.
  Lease expiry, process loss and missing evidence do not prove execution stopped.
  Do not resubmit unknown work. A deliberate new generation gets a new intent/key.
- Collection validates attempt/input identity, complete `speech` role, WAV type,
  owned directory containment, byte size, hash, PCM16 decode, channels, actual
  sample rate/count and complete payload. Partial/corrupt/wrong-role output cannot
  become a candidate. The host stages/copies stable files before publication.
- Completion always attaches to the original segment/profile revision. Unrelated
  project edits alone do not make speech stale; changed segment/voice revisions do.
  Preserve late candidates, and reject using them to replace current selection.
  Never automatically select on completion. Deduplicate publication by accepted
  attempt/output identity within the writer transaction.
- Initial display text seeds captions. Later caption text/layout edits create
  caption/timeline revisions independently, preserving selected speech and making
  no TTS request. Spoken/source/profile/pronunciation edits create new speech inputs.
- Draft selection can use explicitly labelled fixture/unchecked material.
  Approved selection requires actual engine output and an exact accepted human
  review. Audition, automatic checks, selection and approval remain separate.
- Selection and timeline replacement are separate. A timeline can retain an older
  selection while the logical segment choice changes. Replacement plans bind both
  `previous_selection` (occurrence) and `expected_selection` (logical current);
  applying creates a next selection and timeline, with earlier versions retained.

## Timeline and timing

Store narration occurrence/caption IDs in canonical sidecar records beside the
composition revision, committed atomically. The sidecar is authoritative identity,
not a map keyed by changing list indices. The host compiles those occurrences into
existing media composition v1 layers/captions for Qt/MLT; indices are transient
compiler positions. Imported media without narration still follows media v1.
Moving/reordering an occurrence preserves its ID and versions its placement;
duplication gets a new ID. Captions pin their exact occurrence and segment. Scene
links and semantic dependencies resolve by these IDs and exact revisions.

PCM sample ranges are `[start, end)`. At fixed 30/1 fps, cover speech with
`ceil(sample_count * 30 / sample_rate)` frames using integer arithmetic. The
positive rounding error is less than one frame; no audio samples are stretched
or relabelled. Original audio keeps its measured rate/count. A future 48 kHz mono
playback derivative has its own source/recipe/version and cannot replace original
metadata. No duration estimate from text can pass output validation.

| Policy | Required impact |
|---|---|
| `keep_slot` | Keep placement and slot duration; longer speech requires explicit `speech_overflow: trim`; shorter speech leaves the remaining slot empty |
| `resize` | Set occurrence duration to measured rounded speech duration; leave downstream placement fixed, report overlap/bounds conflicts; linked scene can extend only when included in the reviewed plan |
| `ripple` | Set speech duration and shift explicitly included downstream occurrences/cues by the delta; independent tracks/visuals stay unchanged unless included |

Same-duration replacement preserves placement/effects. Host impact calculation
enumerates captions, scene, visual cues, downstream placements and unimplemented
lip-sync/animation as applicable. It preserves unrelated targets and manual
overrides; unresolved overrides/locks/overlaps block apply. Motion dependencies
are `needs_update`, never repaired by this contract. Generic speech retiming is
unsupported in v1. Apply checks expiry, project/timeline/source/selection and
candidate audio identity again; current review is rechecked for approved use.
Undo is a revision-checked restoration of retained selection/timeline records,
not deletion of candidates or completed runs. Impact calculation and atomic
application remain Session 5 work, not completed writer behavior.

Explicit keep-slot trim retains the complete candidate and creates a non-destructive
occurrence sample range, capped with `floor(slot_frames * sample_rate / 30)`.
Frame rounding never substitutes for actual sample metadata or speech stretching.

## Workspace and lifecycle boundary

Reserve workspace marker **schema 3**, with required features `narration.v1` and
`timeline.occurrences.v1`, for the schema-3 writer/data. Keep wire protocol 1,
media contract/composition 1 and narration contract 1 independent. The schema-2
default writer preserves its existing behavior and rejects marker 3 before touching
the DB/lock. The explicit narration writer only writes schema 3; schema 2 review
projects retain their matching binary. No automatic migration or two-writer access
is permitted.
Feature loss blocks destructive save; unsupported data and original copies stay
preserved. Session 2 records actual schema-3 persistence/reopen and matching-package
proof on new fixtures. Plain
composition save is blocked when unsupported narration sidecars are retained.
Occurrence/caption and pronunciation references require their owning artifact
handler; missing retained artifacts cannot be fabricated in narration commands.

`SpeechGenerationEngine` has probe, submit, inspect, collect and reconcile ports.
It is separate from `MediaBackend`; the shared `ExecutionControl` may track owned
processes, while `VoiceAssetAccess` resolves only scoped read-only staged versions.
Workers receive no store/SQLite handle. Finite execution, preview and live
sessions keep distinct lifecycles. A binding declares unavailable reconciliation
honestly; unknown work then remains unknown. Inspect states do not themselves
publish output. Cancellation is an optional separate port: `requested` is not
`confirmed_stopped`. No global interrupt/kill of an attached service is allowed.

V1 submits one review segment, which may contain a short passage rather than one
sentence. Engine-internal chunks, authored segments and displayed subtitle cues
remain different concepts; this slice does not claim grouped multi-segment output
mapping, ASR or word alignment. Future grouped generation must declare its scope
and exact review-unit mappings before adoption, preserving neighboring selections.

## Reproduction and limits

Run `python d1/contracts/generate.py` in the isolated `.logs/d1-env` Python 3.12
environment. [narration-examples.json](narration-examples.json) contains positive
and negative wire fixtures; narration schemas live under `schemas/narration/`,
separate from preserved media schemas. Generated JSON Schema validates shape; strict Python
models and host checks enforce cross-record semantics, roles, hashes and timing.
Use both layers rather than assuming shape validation proves behavior.

`d1/tests/narration_fixtures.py` implements independent immediate square-wave and
deferred ramp-wave engines. One consumer exercises their public ports, lookup
after lost responses and repeated collection without provider branches. These
are explicit non-private synthetic fixtures, excluded from production bootstrap
and human/real-generation acceptance. The contract tests use new temporary
directories only. The Session 2 writer/transport tests additionally prove durable receipts,
publication deduplication and restart lookup on new synthetic workspaces. They
do not prove real-service crash recovery, own-voice likeness or full P05/P14/E19
completion.
