# 08 · Character & Voice Assets

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Character is reusable, not mandatory

A CharacterRevision references visual package, parameter map, expression/motion libraries and optional VoiceProfile. Name/aliases, tags and lifecycle remain useful. Persona/Big Five and memory are optional contextual inputs; ordinary narration, image generation and editing do not require a character.

Keep voice identity, model bundle and installed path distinct. A character may select several voice profiles; projects and live sessions pin chosen revisions. Importing a new model or publishing a trained voice does not silently alter existing media.

## Visual package and mapping

Register source art/rig and runtime package separately. A Cubism editor project is not automatically a playable runtime package. Validate required model/texture/physics/expression files, supported parameters, ranges, calibration, render capability and representative poses.

CharacterMappingRevision converts source motion or typed performance intent into actual supported rig parameters. Save coordinate conventions, neutral pose, scaling, clamping, confidence policy and unavailable motions. A face tracker does not guarantee body/hand animation or missing rig movements.

Model repair, artwork generation, rigging, tracking, intent generation and rendering have distinct acceptance. A limited-motion fallback must be labeled and does not satisfy full video-motion or live requirements.

## Voice lifecycle

Import existing voice resources or prepare data; evaluate fixed samples; publish a VoiceProfileRevision with model/reference/settings dependencies. Test actual engine modes; do not promise voice design, cloning, streaming or training based on a name. Training behavior belongs to [19](19-feature-model-customization.md).

Character export bundles a versioned manifest and selected dependencies. Large model weights may remain requirements; private memory is excluded by default. Import validates packages, maps IDs and reports missing installations without overwriting shared assets.

## Performance and external access

Offline clips and live sessions share character/profile/mapping definitions and performance layers. Both camera and script input can drive the character; output selection is independent. External AI queries character capabilities and submits performance/profile operations by IDs, without adjusting UI sliders.

Existing character/personality data is preserved during migration. Optional public/guest visibility belongs to configured shared/live deployments, not the default local editor. Privacy: [09](09-feature-multiuser-memory-and-privacy.md); performance: [10](10-feature-emotion-and-affect.md), [11](11-feature-realtime-and-media-generation.md).
