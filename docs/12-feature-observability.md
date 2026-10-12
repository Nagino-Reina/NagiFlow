# 12 · Tasks, Resources & Cost Observability

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Persistent bottom manager

A compact strip sits below the timeline and remains available in editing, generation, customization and streaming. It expands without replacing the workspace. Show current-project, global and all-work filters. Switching projects does not change job/result ownership.

Finite work includes imports/preprocessing, training, AI generation, separation/conversion, analysis, rendering and export. Rows expose stage, dependency/queue reason, elapsed time, measured progress/unknown total, execution target, supported cancel/retry/checkpoint controls, issues and collected outputs. Selection and human approval are independent of success.

Progress is step/frame/item based when the engine provides a valid total; otherwise use an indeterminate bar. Estimates and aggregation bases are labeled. Pausing dispatch is not the same as pausing a model's current execution.

## Resource telemetry

Per target/device: CPU utilization, RAM used/total, GPU utilization, VRAM used/total, disk/cache and model-load state where available. Samples carry time and stale/unavailable flags. Host totals are not individual task attribution. Remote/cloud resources are unknown unless exposed.

Sampling is bounded and coalesced; it does not block media playback or produce an unbounded DB event stream. Detailed logs are paged/on demand. Durable status transitions remain replayable.

## Session metrics

Live rows show connection/output state, elapsed time, capture/output FPS, late/dropped frames, buffering, interruption state and available audio/sync/latency metrics. Do not display “percent complete” for an unbounded stream. Internal generation, first-audio and external platform delay are reported separately.

## Accounting

Usage events identify run/attempt, actor/project, provider/model, operation, input/output/cache quantities, reported or estimated source and known price basis. Preserve provider semantics; do not double-count cached tokens or repeated cumulative snapshots. Record retries and failed work.

Separate one-time tool/component setup, recurring production, rendering/GPU time, TTS calls and human review. Missing host per-task usage remains unknown; subscription quota depletion is not exact token accounting. LitCTI's two five-hour allowances cannot establish a percentage saving.

## Direct access

job.inspect, job.wait, events.read, validation results and paged logs expose the same information to CLI/MCP as the UI. Return changes since cursor and compact summaries; do not require repeated screenshots or a background chatbot to relay status.

Audit records include actor/client, operation, scope, request/receipt/revision and job IDs. UI highlights relevant external edits with undo/inspection access. Logs redact credentials and sensitive payloads. Everything remains local unless explicitly exported or telemetry is enabled.
