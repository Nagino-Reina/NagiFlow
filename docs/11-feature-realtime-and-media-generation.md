# 11 · Media Generation & Real-time Performance

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Required matrix

| Source family | Asset output inside media editing | Live output outside media editing |
|---|---|---|
| Visual motion | Video Asset → tracking → rig mapping → editable performance → rendered candidate (L01) | Camera → tracking → mapping → ongoing character stream (L03) |
| Script/dialogue context | Script + approved audio → contextual performance → rendered candidate (L02) | Incremental LLM script/dialogue → performance and speech scheduling → ongoing stream (L04) |

Live2D asset generation is a peer of other AI generation in the editing mode. Streaming is the separate mode; it can run with an optional project association and no finite timeline. The four combinations are tested independently. Camera streaming works without LLM input; LLM streaming works without camera tracking. Recording can return assets to editing but is not mandatory for streaming.

## Shared capabilities

Source adapters emit observations/intent. CharacterMapping resolves supported parameters and limits. Performance evaluator combines primary motion, expression, gaze, breathing/blinking, lip sync and overrides. Renderer consumes timed state; output adapter delivers frames/audio or file artifacts. Tracking, rig creation and rendering are different capabilities.

Native Cubism is the first renderer candidate; Web SDK is a possible worker/output alternative. MediaPipe Face Landmarker is a face-tracking candidate, not full-body retargeting. Actual model/SDK/capture compatibility requires proof. [Cubism SDK](https://www.live2d.com/en/sdk/about/), [MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/python).

## Finite generation

Fixed sources/model/settings form a Job/Attempt. Validate outputs into Assets; compare candidates and explicitly add/replace clips. Offline performance uses a stable time base, fixed idle seed and physics initialization/stepping. Chunk rendering warms/reconstructs state instead of arbitrarily resetting physics.

Caption and gesture timing follows accepted audio/semantic anchors. Rendering is deterministic given tested fixed inputs where the engine permits; do not promise that stochastic generation or changing cloud models will reproduce the same bytes.

## Live pipeline

1. Validate input, character, model/voice and output/resource readiness.
2. Camera observations retain capture timestamps and confidence; use bounded latest-frame buffering where appropriate.
3. LLM produces incremental typed script/dialogue; segment into bounded utterances and supported intent.
4. A tested TTS path supplies usable chunks/timing. Full-file synthesis is a labeled higher-latency fallback, not advertised as genuine streaming.
5. Live runtime schedules actual audio and associated motion. Reliable control/timing events are distinct from coalescible tracking updates.
6. Rendering/output continues independently of which editor panel is selected.
7. Stop/reconnect reconciles owned resources and output state; optional recordings commit through the normal asset service.

States: starting, active, degraded, reconnecting, stopping, stopped, failed, unknown. Activation requires actual input/output readiness, not just an open socket. Idle breathing/blinking can persist while generation waits.

Every utterance/event carries session, sequence and interruption-generation identity. Interrupt invalidates old queued speech/motion; late replies from an older generation cannot join the new one. Reconnection does not replay old speech by default. Cancelling a tool call does not automatically stop the stream; live.stop is explicit.

## Clocks and budgets

Capture, provider processing, audio playback and output have measurable timestamps. Use monotonic scheduling; coordinate gestures/lip sync with actual audio, not token arrival. Report capture-to-output, LLM TTFT, first-audio, dropped frames and queue depth separately. A network broadcast's delay is distinct from local rendering latency.

Admission checks GPU/model memory, capture devices and competing training/rendering. A resource lease cannot preempt arbitrary CUDA work. Queue or request a supported checkpoint/stop/alternate target; avoid implicit quality reduction.

## Output route

First proof uses a controlled program-output window and explicit audio routing to OBS. Validate capture when backgrounded/minimized, output frame size, background/alpha policy, audio synchronization and prevention of duplicate monitored/broadcast audio. This is not automatically a transparent virtual camera or built-in broadcaster.

An optional OBS browser-source route needs a separate web renderer and parity/timing proof. Shared textures, virtual camera, direct RTMP/SRT/WebRTC and platform connectors are distinct capabilities and not implied by a generic streaming flag. [OBS browser source](https://obsproject.com/kb/browser-source).

External AI can configure/start/inspect/interrupt/stop sessions directly with granted destination/device scopes. Headless control may launch a required output surface; it must not require navigating the desktop editor. Grant failures return structured results.

## Retained extensions

Optional multi-character casts need bounded turn arbitration to prevent overlap/loops. Persona/memory and platform chat connectors can feed the intent pipeline but are not prerequisites for the two required source paths. 3D scene/model/motion/render adapters reuse the same asset boundary; generic 3D authoring is not implied.

Acceptance L01-L04, technical proofs P07-P10 and automation AU06 are defined in [22](22-validation-and-migration.md).
