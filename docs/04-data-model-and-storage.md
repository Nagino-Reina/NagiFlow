# 04 · Data Model & Storage

Updated: 2026-10-07. Status: logical target contracts, not implemented migration DDL. Reference evidence: [NF-26](26-reference-guided-design-plan.md).

## Ownership and durability

One core writes each workspace's SQLite metadata. Use transactional writes, WAL and tested full-synchronous durability for acknowledged metadata; bounded telemetry/cache writes are separate. Workers access commands and asset services, not the DB. Network/cloud-sync folders are not a multi-writer database strategy. [SQLite WAL](https://www.sqlite.org/wal.html).

Large immutable bytes live outside SQLite. Workspace root is separate from installation and source checkout: metadata DB, managed blobs/manifests, optional model storage, disposable cache, per-attempt staging, export/checkpoint folders, backups and bounded logs. Completed archives may be synchronized; live SQLite/staging should use stable local storage.

## Logical entities

| Entity | Required relationships |
|---|---|
| Workspace / Project | Identity, settings, scope, current working revision and named checkpoints |
| Asset | Stable identity, kind, name, origin category, scope/tags |
| AssetVersion | Immutable blob or structured manifest, metadata, producing operation and provenance |
| Blob / BlobLocation | Hash/size/MIME versus managed/external/remote locator and verification state |
| AssetDependency | Output/source version, role, optional source range and timing map |
| ProjectAsset / DatasetItem / Clip | Explicit use of fixed versions, optional ranges and domain metadata |
| ModelBundle / ModelInstallation | Logical family/base/dependencies versus target-specific installation |
| VoiceProfile / ImagePreset / CharacterRevision | Fixed model/reference choices and effective configuration |
| Document / Segment revisions | Source, spoken and display text, stable identity and language/pronunciation |
| Take / CandidateSet | Immutable candidate, request/attempt, input snapshot and artifact versions |
| ReviewDecision / Selection | Historical approval evidence versus currently chosen candidate |
| CompositionRevision / Track / Clip / Effect | Media sequence and immutable renderable snapshots; rational timing |
| SubtitleRevision / Cue | Corrected text, timing, source links and overrides |
| DatasetVersion / TrainingRun / EvaluationRun | Fixed samples/settings/model lineage and comparable test results |
| MotionTrack / CharacterMapping / PerformanceRevision | Source observations, rig-specific mapping and layered timed intent |
| Job / Attempt / JobDependency | Intent/scope versus execution, provider identity, resources and output roles |
| PreviewSession / LiveSession | Ephemeral playback context versus ongoing source/output/session state |
| CommandReceipt / Plan / EventOutbox | Idempotency, actor/scope, revision changes, dry-run preconditions and replay |
| ExportRun / PublicationRecord | Fixed rendered source/config/output and separately verified publication outcome |
| TranscriptRevision / TimedToken | Source AssetVersion, source-time range, text offsets, speaker identity, recognition/alignment evidence and corrections |
| CanvasRevision / CanvasLayer | Fixed raster/mask/control references, transforms, region and generation settings; independent of timeline tracks |
| RecipeRevision / ParameterBinding | Immutable template, exposed typed inputs/options, provider dependency lock and named output roles |
| DerivedMediaManifest | Source version/range, recipe/build/settings hash, timing map, validation and cache/retention class |
| PackageManifest / ExchangeReport | Typed dependency closure, bundled/external/excluded/missing entries, remapping and explicit conversion losses |
| ModuleInstallation / CapabilityRecord | Independent module/contract/environment/model versions, target, trust and declared/probed/verified evidence; active work pins its resolved binding |

This is a logical contract, not migration DDL already implemented. Index project/asset usage, dependency edges, job status and event cursors. Store a payload schema version with structured manifests. Do not flatten subtitles, datasets and models into identical opaque files to claim asset unification.

## Invariants

1. Same bytes may share a Blob without merging different clients' Asset identity or usage rights.
2. Each clip, dataset item and run pins its chosen version. A new generated/trained version does not silently update others.
3. Different stems are distinct Assets; revisions describe changes to the same logical asset.
4. Working copies are mutable through commands; production/export snapshots are immutable.
5. Undo compensates an edit, not deletion of a paid generation/history. Drag previews commit as a logical edit.
6. A successful job has required validated outputs persisted; partial usable outputs remain explicitly partial.
7. Deletion/GC considers all project, dataset, recipe, model, export and active-attempt references.
8. Core state, not an engine's folder name/history, is authoritative.
9. External client commands include explicit IDs, not whichever project/clip happens to be selected on screen.
10. Unknown legacy provenance remains unknown; migration never invents approval or model settings.

## Time and dependency representation

Use rational sequence time and source time bases; audio time uses sample counts. Store half-open ranges and explicit source-to-sequence mappings. Cue/scene/gesture anchors reference stable segment/event IDs with offsets. Save manual overrides and unresolved conflicts. Renderer engine XML is derived from canonical composition.

Dependency invalidation compares effective inputs/settings/renderer/fonts/timing, not file existence. Global-time backgrounds may invalidate later scene pixels when preceding duration changes. Identical text does not swallow an intentional regeneration with a new candidate request.

Timed tokens refer to source time and text offsets, not one current timeline
placement. A reused/trimmed clip projects them through its explicit timing map;
speaker display names are not identity. Corrected text does not manufacture ASR
confidence. Re-alignment creates a revision and preserves manual overrides.

Recipe/canvas dependencies are typed references gathered by each schema's
dependency visitor, including masks, fonts, reference images, models and queued
snapshots. Do not infer dependency closure by recursively treating every string
or filename as an Asset ID. Canvas layers hidden from the gallery remain retained
when a project, checkpoint, recipe or active attempt references their bytes.

Persist typed dependency manifests when structured revisions are published so
retention does not depend on executing a currently installed feature module.
An unknown schema without qualified closure information cannot be certified as
a complete portable package. Module removal does not erase these manifests or
reinterpret inactive feature data.

Structured revisions record schema version, minimum readable/writable features
and provider-independent dependencies. A reader may inspect safe summary metadata
for an incompatible artifact but cannot load/save it through a lossy older model.
Unknown fields are preserved by a qualified reader or cause an explicit refusal.

Derived-media fingerprints include source content/version, source range and time
map, quality/color/alpha/audio profile, effective recipe and tool/build versions.
Cache records include byte size, last use and active pins; eviction never deletes
originals, approved outputs or execution inputs. A proxy is a rendition, not a
new selected source. A retained generated intermediate is an AssetVersion, not
an evictable cache merely because the provider calls it intermediate.

## Import, missing files and publication

Managed import hashes a completed copy before publishing. Registered external media stores verified identity and detects changes/missing files. Freeze/cache exact inputs for a job when an external file might change mid-run. Relink validates content or creates an explicit replacement revision.

Output storage and metadata have a recoverable commit protocol. Orphan staged blobs can be reclaimed after retention; committed but missing content is reported unavailable. Disk-full failure preserves the prior committed state. Preview/waveform/proxy caches can be rebuilt and evicted independently.

## Backup and migration

Create a consistent DB backup plus referenced-content manifest, not a casual copy of an active SQLite file. Archives contain project snapshots, asset versions, optional media and dependency requirements; exclude credentials and machine-only paths. On import, map IDs without overwriting existing projects.

Preserve legacy database/files and ID mapping before any conversion. Old MediaAsset maps to verified Asset/Version, ScriptLine to source/segment revisions. Old take counters do not reveal missing history. Rollback pairs a compatible binary with its data snapshot; it is not just downgrade installation. Detailed proof: [22](22-validation-and-migration.md).
