# 13 · Desktop Experience & Interaction

Updated: 2026-10-12. Status: target design with a bounded [operable studio demonstration](d1/2026-10-07-studio-design.md); full editor implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Shell and navigation

The first candidate is Qt Quick/PySide6; final visual styling follows the packaging/media proof. Product modes are Media editing and Real-time streaming. Media editing exposes three primary workspaces: Edit, Models and Assets. Animation generation belongs within Assets; real-time streaming remains the separate additional mode.

The workspaces let users move between composition, capability preparation and
material production within one project. They share AssetVersions, scene/segment
relationships and tasks, rather than maintaining separate media stores.

| Workspace | Responsibility | Proposed arrangement |
|---|---|---|
| Edit | Arrange, trim, mix, style captions, apply transitions and export | Preserve the accepted media bin, preview, selection inspector and timeline; selected clips can open contextual generation/regeneration |
| Models | Acquire/check models and execution capabilities; prepare datasets, train, evaluate and manage reusable versions | Model/dataset list at left, setup/training/evaluation in the center, version/dependency/resource details at right |
| Assets | Import, author, transcribe, process, generate, compare and select material | Asset/scene list at left, text table/waveform/canvas centrally, supported model/input/parameter controls at right |

Assets offers secondary entries for Library, Script/Subtitles, Voice, Images,
Video and Character/Animation, with reusable workflow controls where supported.
Ordinary media remains directly accessible from Edit's media bin. Scene planning
is optional and links narration, visuals and captions; [18](18-feature-assets-and-projects.md)
owns those relationships. These arrangements are design guidance, not a claim of
implemented panels.

Shared chrome: current project selector, create/open/recent projects, import and generate actions, save/recovery state, engine availability and bottom tasks/resources. AI production selects voice/image/animation/workflow controls; models/datasets provides preparation, evaluation and publication. Avoid making engine brand names the top-level project organization.

Edit layout: asset bins at left; source/program preview centrally; selection inspector at right; timeline below; persistent task strip at the very bottom. Panels resize/collapse without losing selection. Large lists/timeline ranges virtualize, and waveforms/thumbnails load on demand.

Switching workspaces restores each view's selection, scroll position and pending
input without changing the active project or running job inputs. A clip/scene
entry into Assets retains origin and return context. The shared bottom strip
expands into tasks/resources for downloads, preparation, training, generation,
rendering and export; switching views does not stop these tasks. Models can be
shared across projects, while each project's production references pin versions.

## Visual direction

Use a charcoal working surface with cream-gold actions and muted blue/lilac tracks,
derived from Nagino Reina, the character behind NagiFlow's name. Keep readable CJK/Latin typography,
consistent spacing, thin pane separators and restrained control radii. The
composition is the focal point. Keep project identity and primary import/export
actions above the workspace, contextual properties beside the selection, and
typed tracks below the preview. Track color reinforces labels/icons; it is not
the sole indicator. Keep implementation diagnostics out of primary editing copy.

The [dated studio design](d1/2026-10-07-studio-design.md) owns the demonstration's
tokens, original lesson art, professional references, interaction scope and
observed captures. The shell passes explicit view models to its QML components;
the view models invoke public commands. The demonstration is not a complete UI
contribution SDK. General trimming/dragging, collaboration, generation, training,
streaming, panel collapse and full accessibility qualification remain targets.

## Core interaction rules

The shell is a host for curated feature modules. NF-27 defines command/shortcut,
typed inspector, panel/view-model and event contribution interfaces before their
implementation. Contributions call the shared operation registry; no feature
depends on a button's private handler or another panel's internals. Missing or
incompatible modules show availability reasons and preserve stored feature data.
Arbitrary third-party QML/Python UI loading is not an initial requirement.

Editing adds a transcript view with distinct correction/media-cut/speech actions.
Generation adds a layered canvas, mask/region controls and recipe parameter
inspector. Teaching scenes expose data/semantic cue controls; preview identifies
source/program/candidate context and proxy quality. All changes use the same
revision-checked operations available to headless clients, including adoption,
timing-impact review and undo.

| Situation | Behavior |
|---|---|
| Switch workspace | Preserve per-view context and pending input; jobs and results retain their original project/global scope |
| Switch project | Commit or explicitly resolve pending edits; failed save preserves the current content; restore per-project context |
| Import | Native file selection/drop or direct command; managed-copy vs registered-location behavior; visible errors/progress |
| Generate from clip | Pin origin project/clip/version and return context; candidate output never replaces automatically |
| Select candidate | Explicit add-to-library, insert or replace; inspect timing impact and conflicts |
| Dataset selection | Choose shared assets/versions/ranges; library membership alone does not enroll training data |
| Undo | Undo logical metadata edits; paid runs/history remain, and concurrent edits must pass revision checks |
| Close window | Indicate ongoing jobs/session; continue with visible background state or stop according to policy |
| Missing engine/media | Preserve draft, report missing capability/source, support configuration/relink without fake success |

Spoken, displayed and source text are distinguishable. Waveform/A-B/adjacent-context listening supports voice review. Image generation uses familiar engine-specific settings and candidate comparison. Data preparation/training have dedicated controls, not just generic settings.

Candidate comparison follows the medium: adjacent-context A/B listening and
waveforms for voice, side-by-side/detail inspection for images, and looping/sync
inspection for video/animation. Generation completion, audition, selection and
quality approval remain distinct. Actions explicitly add to the library, insert
into the timeline or replace the origin with timing-impact review.

## Teaching-video production flow

This workflow connects the three workspaces for a knowledge lesson using the
creator's own voice without requiring every project to follow a wizard.

1. Create a project; define topic, audience, delivery settings and rough scenes.
2. Import voice/reference/existing material and check required models, engines
   and tools.
3. Trial a representative short passage and visual. If needed, prepare data,
   train/fine-tune, compare results and select a model/profile version.
4. Author or transcribe the script; correct spoken/displayed text and segment
   relationships.
5. Generate and compare narration/visual candidates, select material and assemble
   a watchable rough cut before producing all final material.
6. Refine pacing, mixing, captions and effects in Edit; return to Assets for local
   regeneration and reviewed synchronization changes.
7. Check missing/stale material, synchronization and rendered output, then export.

Training is an optional branch for an individual production, not a prerequisite
for using an existing model or reference-conditioned voice. Supporting real
training remains a product requirement in [19](19-feature-model-customization.md).

## External AI and co-editing

External clients operate the core by IDs. The UI's current selection, open panel or focus is not a precondition. When commands commit, views reconcile via revisioned events. If a user is dragging or editing text, preserve that uncommitted local input and surface a conflict/rebase choice; do not overwrite it with an external update.

Show actor/receipt and changes where useful, with history/undo. Do not require a modal “AI action approval” for every operation already within the client's grant. Missing permission returns a structured result that both UI and external host can handle.

A purely visual action (panel resize, scroll, theme) need not have a media-production API. A production action (replace clip, generate, train, render, validate, select) must. No hidden UI-only wizard logic.

## Streaming mode

Choose camera or LLM script/dialogue input, character/voice/profile, output destination and monitoring. Both source paths are supported independently. Provide start/stop, interrupt, connection state, resource conflict and recording controls. Preview is monitoring, not the sole runtime owner; switching to editing must not throttle the active stream.

## Accessibility and localization

Traditional Chinese/English; keyboard-accessible commands and focus, clear selection, configurable shortcuts, readable DPI scaling and CJK/Latin text. Timeline ruler/time units and task progress have text descriptions. Localize UI descriptions; return stable machine-readable error codes from the core.

Earlier wireframes remain conceptual and are not updated by this documentation change. Final panel geometry/style is not a prerequisite for command/schema design.
