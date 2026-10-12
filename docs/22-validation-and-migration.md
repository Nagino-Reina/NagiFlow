# 22 · Validation, Acceptance & Migration

Updated: 2026-10-12. Status: verification design, **not executed results**. This document owns acceptance and proof IDs referenced throughout the baseline.

## 1. Architecture proof gates

| Gate | Experiment and required evidence |
|---|---|
| P01 | Clean Windows desktop and headless package; IPC, one native frame, no developer tools/PATH assumptions; CJK paths, DPI and lifecycle |
| P02 | Same mixed composition in preview/export; timestamp/frame/audio conformance, fonts, colors, alpha and supported effects |
| P03 | Sustained playback/scrub/resize/panel changes; bounded queues/copies, measured audio clock and native frame bridge |
| P04 | Crash UI/core/worker at submission/execution/commit; preserved receipts/assets, idempotent reports and unknown-result reconciliation |
| P05 | Real own-voice, custom image and one trainer route; exact environment/model/adapter, small repeatable sample and honest cancellation/checkpoint |
| P06 | Music separation/conversion/lyrics/mix and cross-workspace dataset reuse; retain unaffected outputs |
| P07 | Both offline Live2D paths; validated rig, mapping/confidence, editable events and fixed render timing/physics |
| P08 | Camera-to-character output and actual OBS capture/audio; delay, dropped frames, background/minimize/device loss |
| P09 | Incremental LLM/TTS/performance output; bounded buffering, interruption and actual first-audio/gesture timing |
| P10 | Single-GPU contention with playback/live/generation/export/training; explicit admission and no fake preemption |
| P11 | Matched external-AI production/revision tasks; context, usage, cache and human-review evidence |
| P12 | Migration of copied legacy data; count/ID/file reconciliation and tested matching-binary/data rollback |
| P13 | Exact shipped source/binaries/modules/codecs/SDKs/fonts/models inventory, hashes, licenses/notices and distribution obligations; no GPL combined implementation represented as solely MIT; borrowed proof runtime is not a qualified release |
| P14 | Interface-first host proof: published per-slice schemas/rules/fixtures precede module implementation; two independent contract doubles substitute through public ports without consumer changes; one real module qualifies separately; unavailable optional modules do not break basic editing or erase stored data; missing required modules have explicit blocked/read-only behavior |

Start P01-P03 with Qt/MLT. A decisive failure triggers bounded Electron/Vue or libopenshot comparison using the same fixtures before broad implementation. No claim that a framework is faster from documentation or an empty window.

## 2. Measurement profile

Proposed targets are not measured results or signed performance promises. Freeze fixture/hardware/software before comparing; disclose threshold changes.

Reference: 10-minute 1080p30 SDR sequence, 100 clips, up to three simultaneous visual layers, six audio tracks/subtitles and 1,000 indexed assets. Explicit proxies are allowed. Separate stress fixtures cover VFR, long audio, CJK/Latin fonts, alpha and known sync markers.

Proposed p95 command acknowledgement: 100 ms excluding expensive media work; warm proxy seek: 300 ms, with cold seek reported separately. Target sustained 30 fps after warm-up and A/V offset within one sequence frame without accumulated drift; report actual drop/underrun rates.

Separate app startup/idle/playback memory from AI models, caches and driver allocations. Existing documents identify a 3070 8 GB target, not a fresh hardware measurement. Camera proof starts with a 30-minute soak and a proposed local capture-to-program-output p95 target of 150 ms; LLM TTFT/first-audio receive independent measured budgets. External broadcast delay is separate.

Crash tests target zero loss of acknowledged metadata and committed Assets, not every unsaved keystroke or all hardware failures. Output hashes check retained bytes; preview/export comparison uses pre-encode frames and appropriate encoded tolerances.

## 3. Editor acceptance

| ID | Required evidence |
|---|---|
| E01 | Import/edit/save/reopen/export existing image/audio/video/subtitle media while AI is disconnected |
| E02 | Clip/scene → Assets production → return preserves origin/revision and script/narration/visual/caption relationships without UI-only dependencies |
| E03 | Explicit candidate insertion/replacement, retained earlier versions and timing-impact review |
| E04 | Voice import, representative trial, optional per-project customization, evaluation/profile publication and verified selected training route; conditioning/presets are distinct from trained weights |
| E05 | Custom image model/preset generation, comparison and handoff with effective settings |
| E06 | Missing/unsupported engine/dependency clearly reported; drafts and media retained |
| E07 | Background failure/cancellation does not block editing or overwrite approved work |
| E08 | Same AssetVersion reused in editing, references and explicitly selected dataset with provenance |
| E09 | Edit/Models/Assets switching preserves per-view selection/scroll/pending input; project switching plus Import/Generate preserves origin scope for background work/results |
| E10 | Bottom tasks/resources show truthful stage/progress, supported controls and stale/unknown metrics |
| E11 | Validated original/proxy mappings including VFR, aspect/rotation/color/alpha and sync; bounded eviction/rebuild; final export uses originals; stale/missing proxies never alter source meaning |
| E12 | Correct source-timed transcript independently of media/TTS; cut/reorder mapped clip occurrences with linked/ripple impact, revision checks and undo; ambiguous/unmapped tokens block execution |
| E13 | Canvas layers/masks/regions/controls survive save/reopen/package; fixed recipe bindings produce named candidates; unsupported dependencies remain recoverable; adoption is explicit |
| E14 | Parameterized visual recipe/cue change rerenders affected work and preserves approved narration; fingerprints include code/data/fonts/environment/timing; missing renderer retains scene data |
| E15 | Complete/reference-only package declarations match typed closure/hashes; hidden canvas media retained; interrupted/partial imports preserve originals and pre-existing shared media; unsafe entries rejected and IDs remapped |
| E16 | Qualified OTIO subset round-trips supported fixtures; mixed-rate conversion error is measured; unsupported semantics/loss are reported, not silently removed or labeled lossless |
| E17 | Installed provider route probing; lost submission/repeated event/restart reconciliation; corrupt/wrong-role output rejection; scoped cancellation and truthful unknown state; no global interrupt of shared attached service or mid-job model switch |
| E18 | Reader/writer feature floor negotiation; incompatible artifacts preserve original/pending content; older writers refuse destructive save; copied migrations/rollback retain typed dependencies |
| E19 | Replace/disable/update domain/executor/UI modules over their supported subset using public contracts; no private imports/direct worker DB writer; CLI/MCP parity, pinned active versions/drain and retained unavailable-feature data |

## 4. Teaching-video acceptance

| ID | Required evidence |
|---|---|
| V01 | User-approved teaching sequence/examples; factual issues resolved and demonstrations reproducible |
| V02 | Own-voice likeness, naturalness and consistency accepted on representative text |
| V03 | Full narration review: no unresolved omissions/pronunciation/noise/clipping/abrupt inconsistency |
| V04 | Accepted instructional visuals/typography/motion, compared with agreed target quality |
| V05 | Narration, emphasis, demonstrations and subtitles synchronized at intended semantic points |
| V06 | Different-duration line replacement preserves unaffected narration and updates/flags timing |
| V07 | Visual-only edit preserves approved narration and changes only dependent work |
| V08 | Production restart retains completed candidates/approvals and reconciles unknown work |
| V09 | Complete playable delivery package, matching revisions and no unresolved required missing/stale/unapproved dependencies |
| V10 | Approved channel/visibility upload, recorded URL/version and post-processing picture/audio/subtitle check |
| V11 | Standard pronunciation/timing/visual changes use reusable operations, not newly written repair scripts |
| V12 | Matched cost evidence includes actual available usage, setup/retries/cache and explicit missing data |
| V13 | User accepts quality above LitCTI's barely acceptable floor against the teaching-video target |

A short sample is an early gate, not a substitute for full-film review/publication. Manual YouTube upload is acceptable; automated publishing is not a mandatory integration. User approves curriculum, quality and publishing scope; AI cannot invent those approvals. The earlier reference playback did not reach verified program analysis.

Two exhausted five-hour allowances are a historical quota report, not exact tokens or work duration. Savings and quality pass independently; no fixed savings percentage is established until a valid baseline and threshold are agreed.

## 5. Music, Live2D and automation acceptance

| ID | Required evidence |
|---|---|
| M01 | Import song, separate stems, convert pinned-model vocal, correct timed lyrics, mix/export; inspect/reuse intermediates and redo conversion without unnecessary separation |
| L01 | Video motion → mapped/corrected performance → candidate media; exposed uncertain/unsupported movement |
| L02 | Script/dialogue + accepted audio → editable breathing/blinking/expression/motion/lip sync → candidate media; expression-only edit preserves narration |
| L03 | Camera-driven streaming in separate mode without mandatory LLM; actual output/sync and capture recovery |
| L04 | Incremental LLM-driven speech/performance without mandatory camera; buffering/interrupt/waiting and actual output |
| AU01 | External CLI/MCP client discovers, creates/opens, imports, patches, previews, validates and exports with main desktop UI closed |
| AU02 | Equivalent UI/CLI/MCP commands have the same result/validation; concurrent revisions conflict safely and open views reconcile |
| AU03 | Scoped summaries/paging/diffs/artifact handles avoid forced full-workspace content and screenshots |
| AU04 | Long operation returns durable ID, survives disconnect and can be inspected/waited/cancelled headlessly |
| AU05 | Grants, idempotency, expired/stale plans and scope errors are enforced without one mandatory GUI approval per authorized edit |
| AU06 | Each delivered generation/training/evaluation/profile/live control capability has direct external parity |

L01/L02 use the ordinary candidate-to-editor flow. L03/L04 each verify routing, start/stop/recovery, contention, synchronization, resource release and optional recorded Asset output. A successful MP4 or precomputed script playback is not full real-time acceptance.

For AU01-AU06 use a client that invokes public interfaces, not imports of private service functions. No internal LLM is required to execute the tests. Headless still may need GPU/offscreen render resources or an explicitly selected program-output surface. An unavailable engine reports unsupported capability, never asks automation to click through a provider UI as the advertised path.

## 6. Legacy migration

Preserve original DB/media and copied schema/version before changing them. Map Script/ScriptLine to source/segment revisions, MediaAsset to verified AssetVersion, profiles to logical model/reference dependencies. Do not reconstruct absent history from take counters or assume a generated file was approved.

Validate entity counts, IDs, hashes/reachable files, representative playback, character/voice relationships and missing dependencies. Do not concurrently run old/new writers. Keep old application plus original data for rollback. Existing tests become behavior fixtures; no blanket deletion to make a rewrite pass.

The original 18 docs were saved with SHA-256 in the OneDrive review package before this rewrite. NF-23 preserves every historical NF-02 requirement ID and wording as non-normative history with current disposition. Other historical feature detail remains in the archived documents.

## 7. Verification layers and evidence records

Run unit/domain tests for revisions/timing/dependencies; contract tests for transports/engines; crash/recovery integration tests; deterministic media fixtures; clean-install tests; and user-reviewed quality samples. Scope test runs to changes and real risks; expensive generation/training is not a per-commit default.

Each result records commit/build/contract versions, fixture hashes, target/hardware, engine/model/driver environment, method, observed metrics, failures and artifacts. Proposed targets and observed results occupy different fields. No test was executed as part of this documentation rewrite.

## 8. Documentation verification

Check all local links, stable NF IDs, operation/state/time terminology, every old requirement disposition, new requirement owners and acceptance coverage. Reject active claims that editing requires mandatory Vue/FastAPI/guest login or that external AI must use the UI. Keep explicit candidate/proposed statuses for untested engines/performance. Root code metadata and archived docs may describe old behavior but must not be mistaken for this target baseline.
