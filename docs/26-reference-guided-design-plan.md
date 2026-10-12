# 26 · Reference-Guided Design Plan

Reviewed: 2026-10-07. Purpose: translate comparable implementations into
NagiFlow's feature scope and architecture while preserving MIT-owned source and
interface-first modularity. This is source/document research, not a runtime,
performance, security or commercial-distribution certification.

## Decision

Define needs-based interfaces first under [NF-27](27-module-interface-catalogue.md),
then implement and qualify modules. FilmCraft is the primary editing competitor
and a bounded native component candidate. It is not adopted as a replacement for
NagiFlow. Reuse an independently suitable permissive component or connect an
external service at a contract boundary; do not inherit a whole competitor's UI,
database, queue and project semantics merely to gain one feature.

## Evidence scope

The [source registry](reference-sources/2026-10-07.json) pins repository revisions,
retrieved paths and SHA-256 values. Retrieval does not mean every line was audited.
The findings below come from targeted inspection of relevant definitions and
control paths; official product documentation supplies behavioral references.
No third-party code was installed/executed and no measured comparison was made.
Mutable product documentation records what was inspected on the review date.

Licenses below classify candidate source reuse. Models, datasets, SDKs, fonts,
codecs, trademarks and exact dependency builds require separate qualification
under NF-06/P13. Commercial use and keeping NagiFlow-owned code MIT are distinct
questions; permissive source does not make every shipped component MIT.

## Reference roles

| Reference | Source license / role | Selected value |
|---|---|---|
| FilmCraft | MIT OR Apache-2.0; primary editor/component candidate | Common command layer, source-time transcripts, precise time, native editing UX |
| InvokeAI | Apache-2.0; generation workbench/component candidate | Layered canvas, recipes, project packaging, compatibility and import recovery |
| Manim Community | MIT; first Python teaching-renderer candidate | Parameterized scenes, reusable render segments and source-driven visuals |
| Motion Canvas | MIT; secondary renderer/design reference | Named editable time events tied to narration |
| OpenTimelineIO | Apache-2.0; interchange candidate | Timeline exchange, adapters and time/range mappings |
| GPT-SoVITS | MIT; optional voice execution/training candidate | Separate preprocessing/training stages and compound model bundles |
| sd-scripts | Apache-2.0; later image-training candidate | Dataset configuration, preprocessing and training/resume controls |
| MLT / libopenshot | LGPL/build-dependent; conditional media backends | Composition, native preview/export and cache seams |
| Shotcut / Kdenlive | GPL; design references | Source/proxy separation, timeline controls and project validation |
| ComfyUI | GPL; independently configured service integration | Workflow execution, capability discovery and scoped job controls |
| OBS Studio | GPL; independent output integration/design reference | Separate capture, processing, sources and output responsibilities |
| Resolve / Premiere / After Effects / Descript | Closed products; behavioral/API references | Familiar editing, typed extension controls and transcript-driven editing |

Blender and Remotion remain secondary references from earlier screening. No new
source-level review of those projects is claimed here. ArtCraft's umbrella product
terms do not replace FilmCraft's own source license and do not qualify ArtCraft
as a MIT foundation.

Adoption policy follows the actual license texts, including
[Apache redistribution terms](https://www.apache.org/licenses/LICENSE-2.0),
[MLT build/module licensing](https://www.mltframework.org/features/) and the
[GNU combined/separate-program guidance](https://www.gnu.org/licenses/gpl-faq.en.html#MereAggregation).
An external-process boundary does not by itself settle distribution obligations.

## Findings and adopted consequences

### FilmCraft: commands, transcript projection and time

The sampled [engine Session](https://github.com/storytold/filmcraft/blob/771b614ad4c3fbefda5d668ce4384504b8c13f6d/crates/engine/src/lib.rs)
and [commands](https://github.com/storytold/filmcraft/blob/771b614ad4c3fbefda5d668ce4384504b8c13f6d/crates/engine/src/commands.rs)
separate editing commands from UI and expose history/revision behavior. Adopt
shared operation descriptors for UI/CLI/MCP. Its sampled session/export job list
is process-local; do not substitute it for NagiFlow's durable Job/Attempt,
authorization, idempotency receipts or reconciliation.

[Transcript words](https://github.com/storytold/filmcraft/blob/771b614ad4c3fbefda5d668ce4384504b8c13f6d/crates/project/src/transcript.rs)
use media time, allowing projection through trimmed/moved/reused clips. Adopt
source-timed tokens and explicit text-to-media edit plans, separately from text
correction and speech regeneration. Its
[integer time implementation](https://github.com/storytold/filmcraft/blob/771b614ad4c3fbefda5d668ce4384504b8c13f6d/crates/time/src/lib.rs)
supports exact common rates; its conversion/invalid-input behavior is not a
universal timing specification. Keep NagiFlow's exact time and explicit rounding.
Owners: NF-05/07/20/27; E12. Native reuse still needs D1-R evidence.

### InvokeAI: canvas, packaging and compatible writes

The documented
[Canvas v1](https://github.com/invoke-ai/InvokeAI/blob/0ff4a63f0b0aa1ad9a162a17d0c7e62eaece2112/docs/src/content/docs/development/Front%20End/canvas-projects.mdx)
and [Workbench project v2](https://github.com/invoke-ai/InvokeAI/blob/0ff4a63f0b0aa1ad9a162a17d0c7e62eaece2112/docs/src/content/docs/development/Front%20End/project-files.mdx)
are different formats. Project v2 describes canvas/project persistence, typed
image/video packaging, reader capability floors, staged restoration, identity
remapping and recovery copies. InvokeAI is more than gallery/board management.

Adopt editable raster/mask/control layers, fixed recipe inputs, typed dependency
closure and compatibility floors. Private canvas media must not be deleted merely
because it is absent from a gallery. Import warnings/partial restoration must
remain explicit; packaging is not proof every required dependency was restored.
Do not import its React UI/DB/service container wholesale.

The sampled
[SQLite queue](https://github.com/invoke-ai/InvokeAI/blob/0ff4a63f0b0aa1ad9a162a17d0c7e62eaece2112/invokeai/app/services/session_queue/session_queue_sqlite.py)
is durable, but startup marks certain unfinished sessions cancelled. NagiFlow must
retain unknown external work until reconciled. Owners: NF-04/18/19; E13/E15/E18.

### Manim and Motion Canvas: teaching recipes and semantic timing

Manim's [scene writer](https://github.com/ManimCommunity/manim/blob/23ae68f4dd5817d49760b338e14b92757a2369b5/manim/scene/scene_file_writer.py)
and [hashing](https://github.com/ManimCommunity/manim/blob/23ae68f4dd5817d49760b338e14b92757a2369b5/manim/utils/hashing.py)
provide useful render-segment/cache references. Adopt data-driven diagram/code/
emphasis recipes with explicit assets/fonts/environment/seed/timing fingerprints.
Caches are derived work, not approved Assets. Arbitrary Python scenes remain
executable code, even in a subprocess.

Motion Canvas documents [time events](https://motioncanvas.io/docs/time-events/);
its [editable events](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/core/src/scenes/timeEvents/EditableTimeEvents.ts)
show adjustable named timing. Adopt stable semantic cue IDs and reviewed timing
overrides instead of repeatedly writing fixed waits. Keep exact canonical timing
and versioned mappings rather than copying JavaScript seconds as storage. Manim
is the first candidate; existing SVG/browser rendering remains usable. No second
complete animation editor is required. Owners: NF-07/20/27; E14/V07.

### OTIO: useful interchange with explicit limits

[OTIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/tree/fc5c58e16f6832972cdb5c656dd8a6d87a4e5b02)
is an editorial exchange library, not a renderer or media package. Its
[RationalTime representation](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/fc5c58e16f6832972cdb5c656dd8a6d87a4e5b02/src/opentime/rationalTime.h)
uses double-valued fields. Adopt a qualified track/clip/gap/reference/marker
subset and documented conversion tolerances; do not use it as NagiFlow's exact
internal time or whole-project schema. Report unsupported effects, masks,
recipes/transcripts and rounding; retain originals. Owner: NF-20; E16.

### Shotcut, Kdenlive and media backends: derived media and native seams

Shotcut's [proxy manager](https://github.com/mltframework/shotcut/blob/895ee392b6e0381353fbdc48b6889da9d3ad5c27/src/proxymanager.cpp)
and Kdenlive's [proxy task](https://github.com/KDE/kdenlive/blob/40caf7e22b10c5c40e87dc8b4c89b6cf9215f6b8/src/jobs/proxytask.cpp)
show separate originals/proxies and background preparation. The
[official proxy guide](https://docs.kdenlive.org/en/project_and_asset_management/project_settings/proxy_settings.html)
describes preview proxies with original-source rendering. Adopt explicit quality,
validated time mapping, cache budgets and final-source resolution. File existence
alone is inadequate validation. GPL implementation code is not selected for copying.

MLT's [profile](https://github.com/mltframework/mlt/blob/77ae5f8f8cb4e2f502c5dc868d6c7cf7b45bfc54/src/framework/mlt_profile.h)
and libopenshot's [timeline](https://github.com/OpenShot/libopenshot/blob/983c847ce7d0b7bfa4014d90bf86aa961a825f86/src/Timeline.h)
are native adapter candidates. Canonical composition/compiler interfaces precede
backend selection. Existing D1 MLT experiments are partial evidence, not package
qualification. Owners: NF-20/24/27; E11/P01-P03/P13.

### ComfyUI: recipe execution needs NagiFlow durability

The sampled [server](https://github.com/Comfy-Org/ComfyUI/blob/b26625f23a888367b92153b28d93e159e83e677b/server.py)
includes discovery, prompt/history/events and job-scoped cancellation routes;
[execution](https://github.com/Comfy-Org/ComfyUI/blob/b26625f23a888367b92153b28d93e159e83e677b/execution.py)
keeps an in-memory queue/history. Installed versions differ: probe routes before
use, map provider IDs to attempts and reconcile reconnects. A cancel request is
not proof of termination. If scoped cancellation is unavailable on a shared
attached service, report unsupported; global interrupt is permitted only for an
explicitly owned exclusive instance. Keep frozen recipes and typed output roles,
with no requirement for node editing. Owners: NF-06/19/27; E17.

### Voice and image trainers: stage-specific contracts

GPT-SoVITS separates [API inference](https://github.com/RVC-Boss/GPT-SoVITS/blob/a3035089c65ca63eb7777a4b0dafd198ebe36cda/api_v2.py),
preprocessing and [training](https://github.com/RVC-Boss/GPT-SoVITS/blob/a3035089c65ca63eb7777a4b0dafd198ebe36cda/GPT_SoVITS/s1_train.py).
Adopt multi-file model bundles, explicit stage/sample-rate/preprocessing compatibility
and pinned service state. Do not change models underneath an active request.
It is an optional candidate, not proof of own-voice quality or a mandated engine.

sd-scripts' [dataset configuration](https://github.com/kohya-ss/sd-scripts/blob/690ea7f96c23182352ec63def76d431c6120bd2f/docs/config_README-en.md)
and [training entry point](https://github.com/kohya-ss/sd-scripts/blob/690ea7f96c23182352ec63def76d431c6120bd2f/train_network.py)
support frozen configuration and preprocessing references. Separate dataset
preparation, trainer, evaluator and publication contracts; retain sample lineage
to detect hold-out leakage. Resume/optimizer checkpoints differ from deployable
weights. Image training is an extension after the required first voice path,
not a silent replacement of that requirement. Owner: NF-19/27; E04/P05.

### OBS and professional editors: UI and output responsibilities

OBS's [module interface](https://github.com/obsproject/obs-studio/blob/c5bcbca63fc32f8341c08e1f921b2b81ec46be00/libobs/obs-module.h)
and [source interface](https://github.com/obsproject/obs-studio/blob/c5bcbca63fc32f8341c08e1f921b2b81ec46be00/libobs/obs-source.h)
reinforce capture/processing/output separation. Use independently configured
output integration, not libobs inside the MIT kernel. OBS support does not prove
Live2D rendering or rig creation. Owners: NF-11/27; L03/L04.

[Resolve editing](https://www.blackmagicdesign.com/products/davinciresolve/edit),
[Premiere UXP](https://developer.adobe.com/premiere-pro/uxp/),
[After Effects extensibility](https://developer.adobe.com/after-effects/) and
[Descript](https://www.descript.com/features) are behavioral/API references:
source in/out, insert/overwrite, linked A/V, clear workspaces, typed controls and
text-to-media editing. Adopt shared commands and schema-driven inspectors; do not
copy proprietary code/assets or promise a full grading/DAW/compositing suite.
Text correction, media edits and regenerated speech remain different actions.
Owners: NF-05/07/13/20; E01/E12/AU02.

## Delivery consequences

NF-02 records added requirements; owning specs define their behavior. NF-15 orders
interface/proof work before modules: D0/D1 shared contracts and substitution,
D2 editing/proxy/package compatibility, D3 canvas/recipes/provider/training,
D4 transcript editing/teaching scenes/qualified OTIO, then retained music and
Live2D/live targets. NF-22 adds E11-E19/P13-P14 without weakening existing gates.

Do not estimate savings from feature lists or assume an external editor solves
NagiFlow's training/live/automation needs. Compare bounded real modules using
the same fixtures and contracts before adoption. Quality and repeated-production
cost remain separately measured user acceptance.
