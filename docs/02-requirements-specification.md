# 02 · Requirements Specification

Updated: 2026-10-12. Status: target specification, including the MIT-preserving reference review in [NF-26](26-reference-guided-design-plan.md); implementation and proof gates remain pending. Candidate libraries and release gates are not claimed as tested.

## Authority and identifiers

Current requirements below use new stable IDs to avoid silently changing the meaning of historical FR/NFR IDs. [23](23-legacy-requirements-disposition.md) preserves every original NF-02 ID, wording and its disposition. E/V/M/L/AU IDs in [22](22-validation-and-migration.md) are acceptance cases, not proof of completion.

Core requirements are initial-product requirements. Module targets remain required product workflows with delivery gates in [15](15-roadmap-and-milestones.md). Optional retained capabilities are listed explicitly rather than inheriting the old VTuber MVP's Must priorities.

## Functional requirements

| ID | Requirement | Owner / evidence |
|---|---|---|
| FR-MOD-1 | Define versioned needs-based interfaces, data/operation schemas, capability declarations and lifecycle/error semantics before implementing each module | NF-06/27; P14/E19 |
| FR-MOD-2 | Independently enable and replace domain features, providers, media backends, visual renderers and live input/output modules through public contracts; no provider-specific dependency in the platform kernel | NF-03/27; P14/E19 |
| FR-MOD-3 | Discover declared/probed/verified capabilities and incompatible or unavailable modules; retain projects, candidates and inactive feature data | NF-05/06/14; E06/E18/E19 |
| FR-MOD-4 | UI contributions and CLI/MCP expose the same module operations; module updates drain or retain pinned active versions without altering in-flight inputs | NF-06/13/14/27; AU02/E17/E19 |
| FR-PROJ-1 | Create/open/switch projects; save/reopen; preserve pending edits and each project's context | NF-18; E01/E09 |
| FR-PROJ-2 | Visible import and generate entrances; link shared media without duplicating identity | NF-13/18; E09 |
| FR-UI-1 | Edit, Models and Assets are primary media-production workspaces sharing project/assets/tasks; switching preserves per-view context and pending input | NF-13; E02/E09/E10 |
| FR-ASSET-1 | Editing, AI references and dataset items use one AssetVersion system | NF-18; E08 |
| FR-ASSET-2 | Multi-input/output provenance, registered/managed storage, missing-file detection and validated relinking | NF-04/18; E08/M01 |
| FR-ASSET-3 | Distinct candidates, review and selection; old approved media remains recoverable | NF-07/18; E03 |
| FR-EDIT-1 | Basic layered image/audio/video/subtitle editing, trim/split/move/duplicate, transforms, gain/fades, simple keyframes and undo | NF-20; E01 |
| FR-EDIT-2 | Versioned composition, explicit time/ripple/retiming rules and preview/export conformance | NF-20; V05-V09 |
| FR-EDIT-3 | Partial narration/visual changes invalidate only affected dependencies; no silent speech stretching | NF-07/20; V06/V07 |
| FR-EDIT-4 | Explicit proxy/preview quality, original-source final export, rebuildable bounded caches and source-to-proxy timing validation | NF-18/20; E11 |
| FR-EDIT-5 | Source in/out, insert/overwrite, explicit ripple, linked A/V, track lock/mute/hide, snapping and markers use shared commands | NF-20; E01/AU02 |
| FR-SCRIPT-1 | Correct imported or adapter-produced timed transcripts; explicitly cut/reorder mapped media through text with impact preview and undo, independently of text correction or TTS replacement | NF-07; E12 |
| FR-SCRIPT-2 | Optional scenes link script, selected narration, visuals and captions; sentence review, synthesis chunks and subtitle cues retain distinct mappings | NF-07/18; E02/E03/V06/V07 |
| FR-GEN-1 | Engine-specific voice/image/animation controls, effective settings and candidate comparison | NF-06/19; E02-E06 |
| FR-GEN-2 | Clip-to-generation context stays pinned; stale source changes produce a recoverable conflict | NF-05/13; E02/E03 |
| FR-GEN-3 | Versioned raster generation canvas with layers/transforms, mask, generation region and typed reference/control inputs; compare candidates before adoption | NF-19; E13 |
| FR-GEN-4 | Reusable versioned recipes expose supported parameter bindings, exact dependencies and named output roles without requiring node editing | NF-06/19; E13/E17 |
| FR-VIS-1 | Parameterized teaching visuals expose editable data and semantic cue timing; render fixed recipes to reusable Assets without regenerating approved speech | NF-20; E14/V07 |
| FR-XCHG-1 | Import/export a qualified OTIO subset with mapped identities, timing-error and unsupported-feature reports; never silently claim a lossless exchange | NF-20; E16 |
| FR-ASSET-4 | Explicit complete/reference-only project packaging, typed dependency inventory, validation before publication, staged import and safe ID remapping | NF-18; E15 |
| FR-TRAIN-1 | Prepare datasets from shared sources, freeze dataset/settings, execute and evaluate one real voice training path | NF-19; E04/E08 |
| FR-TRAIN-2 | Publish fixed model/profile versions; distinguish conditioning/presets/training/merging | NF-19; E04/E05 |
| FR-JOB-1 | Persist intent/attempt/dependencies, validate outputs before success, reconcile unknown outcomes | NF-03/04; E07/V08 |
| FR-JOB-2 | Bottom manager shows training/generation/render/export progress and resources across workspaces | NF-12; E10 |
| FR-JOB-3 | Resource admission for playback/live/AI/training; accurate cancel/checkpoint support | NF-03/11; E07/E10 |
| FR-MUSIC-1 | Import music, separate stems, convert vocal, handle timed lyrics, mix and reuse every intermediate Asset | NF-18/19; M01 |
| FR-LIVE2D-1 | Video motion produces editable performance and media candidates within editing | NF-11; L01 |
| FR-LIVE2D-2 | Script/dialogue context produces breathing/blinking/expression/motion/lip-sync media within editing | NF-11; L02 |
| FR-LIVE2D-3 | Camera motion drives real-time streaming in the additional mode | NF-11; L03 |
| FR-LIVE2D-4 | Incremental LLM script/dialogue drives real-time speech/performance without pre-completing the script | NF-11; L04 |
| FR-AUTO-1 | External AI/CLI can discover and invoke supported core operations without GUI automation or an internal LLM | NF-05/21; AU01 |
| FR-AUTO-2 | UI/CLI/MCP share handlers, validation, revisions and results; exceptions for purely visual UI actions are documented | NF-05/21; AU02 |
| FR-AUTO-3 | Headless project/asset/edit/generate/train/preview/validate/export and job/session controls are supported as capabilities arrive | NF-14/21; AU01/AU06 |
| FR-AUTO-4 | Scoped queries, batch patches, dry-run plans, artifact handles and bounded job waits keep context compact | NF-05/21; AU03/AU04 |
| FR-AUTO-5 | Revision conflicts, idempotent requests, principals/scopes, audit and durable receipts apply to external clients | NF-05/16; AU02/AU05 |
| FR-AUTO-6 | Automation never depends on current UI selection; core changes notify/reconcile active views | NF-13/21; AU02 |
| FR-DELIVERY-1 | Export versioned media/publication package and preserve checks and approval | NF-20/22; V09/V10 |
| FR-COST-1 | Compare matched production/revision tasks using available actual usage; separate setup/retries/cache and human effort | NF-21/22; V11-V13 |

## Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-MOD-1 | Interface-first modularity takes priority over candidate technology choices; replacing an implementation within its supported contract must not require changes to unrelated domain modules or canonical project data (NF-27; P14/E19) |
| NFR-DESK-1 | One install/launch experience; Windows first, later OS adapters; no developer toolchain required for supported base editing/export |
| NFR-RESP-1 | UI/control remain responsive during long jobs; high-rate media bypasses JSON/DB paths; measured workload targets in NF-22 |
| NFR-TIME-1 | Rational frame/source time, sample-based audio and one playback clock prevent cumulative drift |
| NFR-DUR-1 | Acknowledged commands and committed Assets survive tested process crashes; partial/unknown states are truthful |
| NFR-DUR-2 | Backup and migration preserve original data; rollback pairs compatible binaries with data snapshots |
| NFR-LOCAL-1 | Editor works without AI/network; private content is not silently routed to cloud |
| NFR-TRUST-1 | Core enforces client scopes, path boundaries and revision preconditions; secrets stay out of snapshots/logs |
| NFR-TRUST-2 | Untrusted workflow/model/plugin code is not made safe merely by subprocess execution |
| NFR-ACCESS-1 | Traditional Chinese/English, keyboard editing, readable scaling and machine-readable errors |
| NFR-TRACE-1 | Correlation, target/model/engine versions, source lineage and accounting uncertainty are preserved |
| NFR-EXT-1 | Transport/UI-independent core; tested provider contracts and versioned schemas |
| NFR-AUTO-1 | Repeatable headless integration tests ensure external AI never needs a UI-only fallback for an advertised operation |
| NFR-LICENSE-1 | NagiFlow-owned source remains MIT; preserve third-party licenses/notices and qualify exact dependency/module/codec/SDK/model/asset distribution conditions; do not incorporate GPL implementations into a combined program distributed only as MIT (NF-06; P13) |
| NFR-COMPAT-1 | Negotiate minimum reader/writer features for structured artifacts; preserve incompatible data and refuse destructive writes rather than silently stripping unknown content (NF-04/05; E18) |

## Explicitly retained but conditional

Persona/Big Five, multi-character turn direction, relationship memory, guest/public access, screen-context inputs, additional skills/connectors and broad UI plugins remain traceable in NF-23. Privacy and authorization apply whenever these capabilities are enabled. They do not require an editor user to sign in or create a character.

No candidate engine is declared fully supported just because a protocol lists it. Technical proof gates and quality samples are prerequisites for support claims. First lesson/topic, voice acceptance, final output profile and publication settings require user input only before dependent production work, not before asset/core design.
