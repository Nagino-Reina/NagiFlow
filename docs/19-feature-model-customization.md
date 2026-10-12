# 19 · AI Production & Model Customization

Updated: 2026-10-12. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Workspaces and ownership

AI production and model customization are first-class editor workspaces with specialized voice/image/animation controls. They share Assets/versions/tasks with ordinary editing. Model selection is distinct from model preparation/training/evaluation/publication.

The Models workspace prepares reusable production capabilities; Assets uses
selected capabilities to produce material. Model/dataset organization can be
global or project-filtered, while each project pins adopted model/profile
versions. [13](13-ui-ux-design.md) owns navigation and panel guidance.

Initial verified paths must include actual own-voice production and custom image generation (existing k0mix is a candidate), plus one existing voice-engine training route. More image training/merging and engine families are supported only when separately integrated and tested. Forge-style generation controls do not imply that Forge is every desired trainer.

## Capability selection

Resolve capability + adapter + service instance + target + ModelBundle + ProfileRevision. Show supported schemas and missing models/dependencies. Settings differ by engine; do not silently ignore unsupported parameters.

Voice: TTS, reference conditioning, conversion and real training are separate. Image: prompt/reference/mask, model/adapters, dimensions, sampler/seed and effective settings according to capability. Animation: motion/intent/render stages and supported rig/profile. Workflows retain exact node/version/model requirements and typed output mapping.

Management distinguishes model weights/bundles, execution engines/services,
external tools/plugins and versioned production presets. Live2D/Blender
integrations expose their supported performance, motion and rendering operations;
they are not all presented as trainable AI models. Dependency and availability
checks explain which required capability is missing without blocking unrelated
base editing.

## Trial before customization

A short representative trial validates voice, visual style and available cost/
resource evidence before committing to training or large batches. Offer existing
models and reference conditioning when supported; parameter presets and actual
weight training remain visibly separate paths. Training is optional for an
individual project, while the required real training integration remains in scope.
After customization, compare fixed samples and explicitly adopt a version before
using it for wider production. A saved preset or a reference sample must never be
reported as newly trained weights.

## Candidate round trip

### Canvas and reusable recipe modules

CanvasRevision owns raster/reference layers, transforms, masks, generation region
and typed conditioning/control inputs. Inputs reference immutable AssetVersions;
the canvas is an editable artifact, independent of a provider graph or gallery.
Initial scope is layered generation preparation, not a complete painting/vector
application. Missing providers preserve the canvas and recipe.

RecipeRevision declares supported parameter schemas/bindings, node/module/model
requirements, exact input roles and named outputs. Ordinary production exposes
prompt, reference, region, seed and supported controls without compulsory node
editing. Freeze resolved canvas/recipe/model/environment versions at submission.
New results remain candidates until explicit adoption. Provider extensions live
under namespaced schemas, not new hard-coded kernel model-family enums.
NF-27 defines the GenerationEngine contract; E13 covers editing and round trip.

Pin project/clip/source revision and return context → select inputs/settings → submit job → validate/publish candidates → compare/review → explicitly add/insert/replace. If origin changed during execution, preserve the candidate and return a conflict. Replacing a different-duration asset uses NF-20 timing policy and dependency preview.

Native engine presets can be saved as versioned profiles, with effective resolved parameters recorded per run. A saved name alone is not reproducibility evidence. Unknown seeds stay unknown.

## Customization lifecycle

1. Select shared audio/image Assets and ranges; retain usage scope.
2. Clean/segment/annotate, with waveform/transcript tools for voice and crop/caption/tag tools for images.
3. Freeze DatasetVersion, preparation recipes and evaluation samples; no automatic enrollment of generated library assets.
4. Select compatible base/model/trainer/environment and actual supported settings.
5. Submit TrainingRun; track stages/resources/checkpoints without blocking editing.
6. Validate candidate model bundle and evaluate fixed samples/prompts.
7. Compare old/new outcomes and publish an explicit profile revision.
8. Production selects the published version; old projects remain pinned.

Train/evaluation outputs, reference samples and reports return to the same Asset library. Checkpoint availability and resume semantics are provider-specific. A cancelled run may retain validated partial checkpoints but is not successful full training.

## Environments and resources

Dataset preparation, training and evaluation are separate contracts. Freeze
preprocessing settings and sample lineage, including crops/segments, so train and
hold-out sets do not accidentally share the same source. ModelBundle records
component roles, compatible versions, sample rates and loader/environment needs.
Deployment weights and optimizer/resume checkpoints are distinct artifact types;
resumption is advertised only for a tested exact combination.

Provider adapters probe the installed API, map submissions to durable attempts,
reconcile lost responses/reconnects and validate typed outputs. Scoped cancellation
is preferred. If unavailable on an attached shared service, report unsupported;
global interrupt requires exclusive owned-instance authority. Requested cancellation
is not proof work stopped. Stateful services pin model selection or hold instance
exclusivity; never switch weights mid-run. E17 exercises these boundaries.

Keep managed per-engine environments separate from core/GUI and from other trainers. Attach existing services without claiming ownership. Pin adapter/environment/model combinations and record health/proof. Optional installs/downloads are visible tasks with destination/size/recovery.

Local/remote/cloud targets share intent/output contracts, not arbitrary identical parameters. Remote locations are resolved by target; cloud transmission is explicit. GPU/VRAM contention obeys core admission, with honest inability to preempt unsupported work.

## External AI path

dataset.add_items/freeze, generation.submit, training.submit, evaluation.submit and profile.publish are public operations. Schemas expose engine-specific options/capabilities without making the assistant operate a Forge/RVC/ComfyUI window. Existing engine APIs/CLI are used by adapters where available; missing engine automation is a declared integration gap, not a UI-only success path.

Publishing a candidate and approving artistic quality are distinct permissions/decisions. A result can remain pending human comparison without blocking its inspection or use in a labeled draft. Tests: E02-E08/E10, P05/P06 and AU06.
