# 18 · Assets & Projects

Updated: 2026-10-12. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Common library

All media editing, generation and model-customization views operate on the same Assets. Imported music, separated stems, converted vocals, lyrics/subtitles, training excerpts and mixed output can each be previewed, reused and traced. Training/editor/AI are uses, not mutually exclusive asset categories.

The two primary acquisition actions are Import and Generate; linking existing library assets is also supported. Derived processing, manual authoring and export remain accurately identified in provenance rather than all being labeled AI generation.

## Project operations

Create/open/recent/search, edit settings, associate/remove media, save/reopen/checkpoint, archive/recover and package export. Type/preset influences defaults but does not prohibit other media. Opening/switching projects does not reparent background work. Global training or streaming is explicitly global rather than inferred from whichever project is open.

Assets can be organized with collections/tags and searchable metadata. Usage queries show projects/clips/datasets/recipes/outputs referencing a version. Removing a clip/project association does not delete the underlying shared source.

## Scene and segment organization

Scene organization connects a lesson's intended content to its script segments,
selected narration, visual requirements/assets and subtitle revisions. Assets
provides a scene table showing these relationships and their actionable states,
such as script ready, narration selected, visual missing or captions needing sync.
A scene can reference multiple sentences, visuals and subtitle cues; it is not a
single generated file or a mandatory one-row-per-clip representation.

Scene/segment links retain stable identity and exact referenced revisions so
production and composition can inspect which material is missing or stale.
Ordinary imported media can still enter the timeline without a scene or script.
Changing one relationship preserves unrelated selections and completed material.
Text/chunk/cue semantics belong to [07](07-feature-script-management.md);
timing and replacement behavior belong to [20](20-media-engine-and-editing.md).

## Import and storage

Offer managed copy or registered external location with clear behavior. Probe/hash is a job for large files. Publish only validated complete imports. Detect source change/missing files and support verified relinking. Structured text/subtitle/motion manifests and model packages are Assets even when they contain multiple files or domain records.

Freeze exact inputs for execution. Paths are target-resolved locators, not portable identity. Large model bundles can be registered/pinned in place or installed per target; their dependencies are checked.

## Music workflow M01

1. Import source music S.
2. Separate S into distinct vocal V and backing B Assets, retaining separation recipe/model and timing.
3. Convert V with a chosen voice model to candidate C; retain V.
4. Import/transcribe/correct lyrics/subtitles T with independent versions/time links.
5. Mix selected C with B using explicit offsets/trim/gain, producing M.
6. Place any eligible AssetVersion into editing, generation references or an explicitly chosen DatasetItem.

Changing C invalidates dependent mix/synchronization, not the unchanged separation. Partial stem output is labeled incomplete. A failed step preserves completed siblings. Training reuse never happens solely because an Asset entered the library.

## Source relationships and retention

Track multiple inputs/outputs with role/range/timing map and actual operation/settings. Model/reference/renderer versions remain discoverable. Different clients' metadata/rights are not merged just because bytes match.

Cache (peaks/proxies/previews) is rebuildable. Approved outputs, originals, model/dataset snapshots and delivery dependencies have protected retention. Deletion first reports affected uses; destructive purge has distinct authorization and recovery policy.

## Direct access

### Portable project packaging

Packaging computes typed dependency closure over composition, selected takes,
canvas layers/masks/control media, recipes, datasets and render dependencies.
Hidden canvas media remains retained when referenced. `complete` contains every
required included-class dependency with hashes; `reference_only` records external
requirements and missing content explicitly. Model weights, licensed fonts and
executable recipes/modules have distinct inclusion policies; never bundle all
models or redistribute restricted assets by default. If required material cannot
be included, report that the package is incomplete instead of labeling it complete.
Installation-specific IDs, absolute locations and credentials are excluded.

Import validates schema/reader/writer feature floors, member paths, sizes,
compression limits, hashes and dependencies before exposing a project. Reject
path traversal and ambiguous entries. Stage restored content and identity
remapping; commit through the workspace writer. Rollback removes only resources
created by that import, never pre-existing deduplicated media. Partial restoration
is a recoverable warning/incomplete project, not a complete success. Importing a
recipe/project cannot install or execute module, node or model code implicitly.
Missing modules preserve their artifacts and disable unsupported edits. E15/E18
exercise interrupted import, private layer media and unsupported features.

project.create/list/summary/checkpoint and asset.import/find/inspect/link/relink operate identically through UI, CLI and MCP. Import roots must be granted; large imports return job IDs. Results return stable IDs/handles, not require the AI to scrape thumbnails or select the active project.

Portable archives include schema, project snapshots, optional blobs and missing-model requirements. Exclude secrets and machine-only locations; validate paths and map IDs on import. Data model and backup: [04](04-data-model-and-storage.md).
