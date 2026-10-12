# 10 · Contextual Performance & Affect

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Two input families

Camera/video tracking supplies observations. Script/dialogue supplies semantic intent. Neither inherently requires the older personality/mood subsystem. Both produce timed performance layers through a character's supported mapping; source type and output mode are independent.

An optional affect module preserves the previous stable personality, relationship mood and short-term emotion model (VAD plus discrete label), including inspection and decay. Existing data and behavior should be migrated/tested before claiming equivalence. This optional contextual model does not redefine all Live2D animation as conversational emotion.

## Performance intent

Typed events identify character/profile, source segment/utterance, timing basis, action/parameter, intensity/duration, blend priority, provenance and overrides. Examples include expression, gaze, head gesture and emphasis. Breathing/blinking/idle movement and lip sync are reusable layers.

LLM output must conform to supported intent schemas; no arbitrary executable code or invented rig parameters. Invalid events produce an issue or a declared neutral fallback. The mapping constrains range and handles uncertain/unavailable actions. Manual overrides and source confidence are retained.

Resolve competing layers explicitly: primary tracked/planned motion, expressions, idle, lip sync and manual override have parameter ownership/mixing policies. Do not let several producers write the same parameter without arbitration.

## Offline behavior

Save editable events and actual narration timing in a PerformanceRevision. A different expression does not require regenerating approved voice. Changed voice timing invalidates dependent gestures/lip sync and leaves unaffected assets intact. Stateful physics uses fixed initialization/step/seed and a warm-up policy when rendering ranges.

## Live behavior

Incremental script/dialogue receives utterance IDs and interruption generations. Schedule intent with actual speech/audio timing; token arrival is not the playback clock. Bound queues and stale events; idle performance can continue while the LLM/TTS is waiting. Camera tracking can bypass semantic affect entirely.

Optional LLM affect appraisal has its own usage and latency budget. A deterministic affect fallback only produces fallback intent; it does not make a missing LLM conversation or unavailable TTS appear successful.

## Inspection and automation

UI and external AI inspect source intent, resolved parameter changes, timing and conflicts, then apply revision-checked performance.patch operations. Record model/mapper/rule versions and actual settings. Private relationship mood/memory stays scoped. Quality checks include model limits, visual continuity, speech alignment and intended emotional meaning; technical event generation alone is not human approval.
