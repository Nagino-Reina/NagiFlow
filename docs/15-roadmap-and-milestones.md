# 15 · Roadmap & Milestones

Updated: 2026-10-07. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Status

This is the adopted direction's delivery plan, not a report that new features are complete. The previous P0/P1 labels described a chat/character prototype and do not certify desktop editing. Candidate frameworks and native integrations must pass proof before a broad rewrite.

| Milestone | Outcome | Required evidence |
|---|---|---|
| D0 Design baseline | Needs-based interface catalogue, per-slice schemas/lifecycle/examples before module implementation | NF-27; consistent owners and positive/negative conformance fixtures; no claim the SDK is implemented |
| D1 Architecture proof | Minimal modular host, substitution fixtures, packaged desktop/headless core, native preview/export and recovery | P01-P04/P14 and AU01/AU02 foundations; change implementation candidate if gates fail |
| D2 Editor/assets | Editing/assets modules: timeline commands, proxy/cache, save/reopen/export, task strip and portable package compatibility | E01/E08-E11/E15/E18/E19; UI and CLI/MCP parity |
| D3 Generation/customization | Canvas/recipe/provider modules; real voice/image path, shared datasets and one voice training/evaluation/profile route | E02-E08/E10/E13/E17/E19, P05 and AU06 |
| D4 Teaching/cost proof | Transcript-linked edits, parameterized teaching scenes/cues, qualified OTIO and representative accepted voice/visual sample | E12/E14/E16/E19, V06-V09/V11-V13 and AU01-AU05 |
| D5 Shared-media workflow | Separation, conversion, lyrics/subtitles, mix and dataset/editor reuse | M01/P06 |
| D6 Live2D assets | Both offline source families produce editable/usable candidates | L01/L02/P07 |
| D7 Live mode | Camera and incremental LLM inputs, resource admission, actual output and optional recording | L03/L04/P08-P10/AU06 |
| D8 Qualification | Agreed feature scope, installer/license inventory/migration/recovery, full teaching film and publication checks | P13, chosen release matrix plus E/V/AU gates and user quality acceptance |

External automation is part of D1-D2, not a plugin postponed until the UI is finished. Each new production capability adds schemas/handlers/direct access/tests at the same milestone. No desktop redesign may remove the external operating channel.

Start representative voice/visual tests during D1-D3 where possible, not after completing all modules. Lesson details do not block persistence/asset/command work.

## Scope boundaries

Usable pre-release milestone: D2-D4. Full stated-scope initial-release candidate: D5-D7 also included, covering M01 and L01-L04. This retains the reviewed recommendation; final first-stable feature matrix still needs explicit confirmation rather than inferring that “architecture accepted” approved every deadline or scope tradeoff.

An earlier teaching-focused stable release is possible only with an explicit disposition for unfinished module targets. It need not be named v2. Advanced 3D authoring, all trainers, every broadcast transport, collaborative multi-user editing and simultaneous cross-platform release are outside initial breadth; extension seams remain.

Mandatory core automation acceptance AU01-AU05 cannot be deferred while claiming the user can ask external AI to produce/edit media directly. AU06 follows each advanced capability at its own milestone.

## Ordering and risk control

Interface-first modularity is the first ordering rule. Define platform services,
canonical data and operations, then each feature/executor/UI boundary before
developing its module. D0/D1 establish shared contracts; later slices refine
family-specific schemas immediately before implementation. Do not postpone all
working slices until a universal plugin framework is finished. Two independent
small doubles prove substitution mechanics; a real module still needs its
capability, media, recovery and quality gates. No mock passes production acceptance.

P01-P03 compare actual packaged Qt/MLT behavior, not empty-window startup. Electron/Vue is the fallback after a measured decisive disadvantage; libopenshot is the composition alternative. Do not build two full UIs or keep adding candidates indefinitely.

NF-26 makes FilmCraft the primary competitor and a bounded D1-R component
comparison. Preserve the existing MLT proof and failing seek cases. Compare
fixed contracts/fixtures, packaging, licenses and required features before any
adoption; do not rewrite the shell or replace core persistence based on a README.

Native packaging/presentation, own-voice/training compatibility, capture/output and LLM/TTS latency dominate unknown effort. No calendar/percentage-savings estimate is credible before these baselines. [22](22-validation-and-migration.md) defines the evidence and proposed measurement targets.

## Current known gaps

As of 2026-09-23, D1 has an isolated Qt/core/MLT experiment with real CLI/MCP
parity, durable receipts, native frame/export checks and recovery tests. See
[NF-24](24-d1-execution-plan.md) and [the current handoff](development-handoff.md).
P01-P04 and full AU01/AU02 remain unpassed. The old prototype source was retired
after NF-25 extracted its useful semantics; the desktop editor is still incomplete.
First lesson/style and actual voice resources must be selected for artistic acceptance.
Exact native engine builds, delivery profile, latency/cost thresholds and final
broadcast destination remain proof/product decisions.
