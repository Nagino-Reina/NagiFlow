# 20 · Media Engine & Editing

Updated: 2026-10-12. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Media responsibilities

A native composition runtime handles decoding, multitrack mixing/compositing,
seeking and export through the MediaBackend interface in NF-27. Qt owns
presentation/interaction. MLT is the first implementation candidate, libopenshot
the bounded alternative; FFmpeg/ffprobe provide tooling. The existing D1 MLT
experiment has partial integration evidence in the handoff and NF-24, not full
package qualification or editor acceptance. FilmCraft is an additional bounded
component comparison under D1-R, not an adopted replacement backend.

Canonical NagiFlow CompositionRevision compiles to RenderPlan, then an adapter
emits engine-specific execution data. Define these contracts before backend
implementation; engine XML/JSON is not the authoritative project. Qualified OTIO
interchange is a D4 target with explicit loss reporting, not storage/rendering
replacement.

## Sequence model

Sequences contain ordered layered tracks, source references/ranges, positions, effects/keyframes, audio mix, captions and semantic anchors. Store rational sequence/source time and audio sample counts; use half-open ranges. VFR sources preserve timestamps and may receive a CFR proxy. Frame rounding is explicit at the renderer boundary.

Supported first operations: insert/move/trim/split/duplicate/delete, reorder layers, position/scale/crop/opacity, basic keyframes, gain/fades, title/subtitle editing, markers and undo/redo. Ripple is explicit. A split uses two ranges of one source, not two copied files.

Source in/out maps to explicit insert/overwrite commands and target tracks.
Linked A/V, track locks, mute/hide, snapping and markers have canonical semantics;
preview gestures and external clients use the same edit plan and undo unit.
Dry-run reports linked/ripple impact and locked-track conflicts before mutation.
Unsupported effects cannot disappear silently during compilation/export.

Command-based working edits and immutable production snapshots coexist. Save/autosave persist acknowledged metadata; named checkpoints support return. Do not serialize the whole project for every pointer move.

## Replacement and synchronization

| Case | Required response |
|---|---|
| Same-duration replacement | Preserve placement/effects, change selected source explicitly |
| Different-duration replacement | Preview keep-slot/trim, ripple or reviewed retime alternatives |
| Displayed label/caption change | Keep approved speech; invalidate affected visual/text layout |
| Narration text/profile change | New candidate intent; selecting it updates affected audio/timing |
| Scene moved | Recompute anchors/global-time dependencies and flag unadaptable media |
| Manual synchronization override | Preserve until conflict resolution; never silently discard |

No automatic speech stretching merely to preserve a slot. Semantic anchor = source segment/event ID + offset, with version/override. Timestamp-only ad-hoc patch scripts are not the intended routine workflow.

Local replacement presents an affected-material list connecting the scene's
narration, captions, visual cues, lip-sync/performance and downstream placements.
For example, selecting a replacement sentence lasting six seconds instead of
four identifies caption realignment, dependent lip-sync regeneration and scene/
downstream timing choices. Unchanged narration and independent visuals remain
selected; external footage that cannot adapt is flagged for manual editing.
Users review slot/trim, scene extension and ripple/retime effects before commit,
with previous selections/compositions recoverable. Changes to script, voice/model
profiles or pronunciation rules likewise identify affected candidate inputs;
they do not silently regenerate the entire project.

## Preview and export

RenderPlan freezes source/model/recipe versions, ranges, fonts, effects, transitions, frame rate/dimensions, color/alpha and audio configuration. Preview/export share compiler and engine semantics. Proxies/reduced resolution/pre-rendered expensive effects are explicit draft choices, not silent omission.

Playback audio/device clock drives video timing. Scrubbing requests explicit sequence time and flushes obsolete decoder state. Native media buffers are bounded; raw frames/PCM do not travel through JSON/MCP. UI sees a presentation surface and clock metadata. A CPU-copy path may prove functionality; measure it before promising high throughput or zero copy.

Proposed initial color scope: SDR with documented Rec.709/sRGB conversion, range and alpha behavior. HDR requires explicit support/notice, not silent conversion. Pin fonts/render versions for CJK/Latin layout. Audio resampling/loudness/limiting are explicit recipes with declared sample rate. Final delivery profile follows the approved sample.

Validate canonical pre-encode frames/timestamps and audio; encoded files need suitable tolerances, not universal hash equality. Preview-source playback alone is not proof that multitrack export matches.

## Visual component providers

### Proxies and derived-media contracts

DerivedMediaManifest pins original source/hash, range, time mapping, dimensions,
frame/sample rates, aspect/rotation, color/alpha, processing profile and tool
versions. Explicit proxy selection can lower preview cost without changing
canonical identity. Validate VFR/CFR mapping and sync markers; proxies may be
evicted/rebuilt under byte budgets and protected-use pins. Missing caches are
not missing originals. Final export resolves originals unless an explicitly
accepted draft/export profile says otherwise. Do not substitute a stale proxy
because a file happens to exist. Jobs prepare proxies headlessly; E11 measures
seek/playback benefit separately from timing/render correctness.

Reusable diagram/code/emphasis/typography components accept versioned scene data and semantic anchors. Preserve useful SVG/JS animation through an optional isolated browser renderer; do not rewrite every teaching visual in QML. Engine/node setup must not become per-scene hand-authored repair scripts.

Custom render providers expose deterministic input contracts, known fonts/assets and bounded output. Generated code/HTML is not trusted application code. Output becomes an Asset with source/recipe provenance.

VisualRenderer recipes expose editable scene data and stable semantic cue IDs
resolved against narration revisions, with reviewed offsets/overrides. Pin code,
assets, fonts, environment, seed and timing in render fingerprints; invalidate
only affected scenes/ranges. Manim is the first Python candidate, with browser/SVG
and Motion Canvas alternatives at the same seam. Provider partial-render caches
are not review/selection authority. E14/V07 verify visual-only change preserves
approved narration.

## Qualified interchange

InterchangeAdapter initially targets OTIO clips, gaps, ordered tracks, media
references and markers. Publish the supported subset before implementation.
Inspect unsupported effects/transitions, canvas/recipe/transcript data, offline
media and identity/time conversions. Foreign double-valued times are boundary
data; convert with explicit tolerances/rounding into exact canonical time.
Return a loss report and retain source artifacts; refuse a claimed lossless
round trip when required semantics cannot be represented. Additional adapters
are separate qualified modules, never imported executable project plugins. E16
uses mixed-rate and deliberately unsupported fixtures.

## Export and direct operation

preview.render_range and validation.run return jobs/reports/selected frame handles; export.submit returns a fixed snapshot and durable job. These work headlessly via CLI/MCP. An external AI can revise one scene, render its range, inspect issues and export without opening the timeline.

Export stages collection/validation before success. Report missing/stale/unapproved dependencies; explicitly label drafts. Keep previous exports. Publication is a separate action/record with destination/visibility authorization; local export alone is not a successful YouTube upload.

## Native integration proof

P01-P03 verify packaged frames, seeking, audio clocks, resizing, source formats, color/fonts and preview/export conformance. GPU shared handles, capture and audio routing are platform-specific seams. A native UI is not inherently faster than a web UI; select using measured workload evidence. Media runtime changes preserve canonical project/command formats.
