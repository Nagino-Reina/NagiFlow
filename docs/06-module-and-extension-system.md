# 06 · Modules & Extension System

Updated: 2026-10-07. Status: adopted architecture direction and design specification; implementation and proof gates remain pending. The user broadly accepted the desktop proposal and explicitly required direct external-AI operation without GUI automation. Candidate libraries and release gates are not claimed as tested.

## Scope

Interface-first modularity governs the whole product, including domain feature
modules, UI contributions and transports, not only engine adapters. Define each
family's schema and behavioral contract before developing its implementation.
[NF-27](27-module-interface-catalogue.md) owns the catalogue, platform ports,
dependency rule and substitution evidence. A candidate project validates a seam
or supplies an implementation; its API cannot become the platform's authority.

Extension points serve media production and external automation. First-class types are engine adapters, media/render adapters, workers, output/capture adapters, connectors and data-driven workflow recipes. Core-owned UI panels ship with the product. Arbitrary UI plugins/marketplaces and full agent-skill ecosystems remain retained extension directions, not prerequisites for the editor.

External AI access is a core product capability through CLI/MCP, not an optional third-party UI automation plugin. Application operations are registered once and exposed through transport adapters; extensions may add typed operations under a namespace.

## Manifest and lifecycle

A manifest declares identity/version, host/contract compatibility, capabilities
and supported model metadata, execution mode, target resources, parameter schema,
required inputs and named output roles, health/installation checks,
cancellation/checkpoint support, permissions and dependencies. Model metadata is
namespaced adapter data, not a closed kernel enum. Resolve required versus optional
dependencies and compatible versions; reject dependency cycles/conflicting
registrations before enabling. Disabling a required dependency reports affected
modules and follows drain policy rather than silently leaving them operational.

Lifecycle: inspect manifest → verify compatibility/dependencies/trust → install in selected environment → enable/configure → probe → record tested capabilities → execute → disable/drain. Discovering a manifest must not execute arbitrary code. Disabling an adapter with active jobs requires explicit drain/cancel behavior.

Declared, probed and verified support differ. No blanket statement that a named TTS engine supports streaming/training/voice cloning without testing the installed combination. Store actual engine/model/adapter/environment versions.

## Execution modes

Attached service: communicate through its supported API; do not own or kill it.
Managed service/process: start an explicit executable with bounded arguments and owned process identity.
Remote/cloud: authenticated capability/asset contract, provider job IDs and explicit data destination.
Trusted in-process helper: small deterministic utilities only; no heavy model or unsafe decoder integration in the GUI/core by default.

Trusted first-party domain modules may register handlers beside the kernel using
its scoped transaction/service ports. This is distinct from loading arbitrary
provider code into the core. Cross-module access uses public contracts; workers
never receive a direct workspace SQL writer.

A process boundary contains faults but is not a sandbox. Trusted native modules, Python packages and model loaders may execute code; public claims of constrained permissions require actual enforcement. Secrets are references, not manifest literals.

## Families and contracts

Speech synthesis, ASR, alignment, voice conversion, source separation, mixing, image generation/transformation, model training/evaluation, motion extraction, performance planning, avatar rendering and streaming are separate capabilities.

Each declares inputs, valid versions, effective settings, output schema, progress semantics and validation. A model picker is not training; RVC audio conversion is not TTS; a Cubism renderer is not rig creation. Shared AssetVersions connect results without assuming model interchangeability.

Workflow recipes expose routine controls and map engine outputs to typed asset roles. Save workflow/node/model requirements. Missing nodes preserve drafts; installing third-party nodes is an environment action, not an implicit consequence of importing a project.

## Skills, connectors and UI contributions

Retain optional skills for tools an internal agent may invoke; they do not replace external CLI/MCP access. Connectors adapt platform chat, capture or publication with scoped credentials. Framework hooks may observe declared events but cannot bypass command validation or directly mutate the DB.

UI contributions need stable host interfaces and trusted packaging; they must not create an operation accessible only through a button. New production features ship with public schemas, handler and CLI/MCP coverage at the same milestone.

## Adapter validation

At minimum: discovery/health, compatibility resolution, input translation, source path isolation, success/partial output validation, error/cancel mapping, repeated reports, uncertain submission and correct output provenance. Use contract fixtures plus one small real sample; do not run costly full training/video jobs on every code change. Details: [19](19-feature-model-customization.md), [22](22-validation-and-migration.md).

## MIT-preserving adoption

NagiFlow-owned code remains MIT. MIT/Apache-2.0 source is a candidate for bounded
reuse with required copyright/license/notice preservation, not a license for its
models, datasets, fonts, brands or every dependency. Verify the exact incorporated
files and shipped build. FilmCraft, InvokeAI, Manim, Motion Canvas, OTIO,
GPT-SoVITS and sd-scripts are candidates recorded in NF-26.

MLT/libopenshot/FFmpeg require build-, module- and linkage-specific qualification
of applicable LGPL/GPL conditions before distribution. Their license label alone
does not qualify the borrowed D1 runtime. Kdenlive, Shotcut, ComfyUI, OBS and
Blender supply design references or independently configured integration targets;
do not copy/link GPL implementations into a combined application offered only as
MIT. A subprocess is not an automatic licensing exemption. Source-available or
closed products provide behavioral references under their actual terms. P13 owns
the distribution inventory and evidence; no commercial distribution is certified
by this plan.
