# NagiFlow studio demonstration design

Date: 2026-10-07. Purpose: replace the rejected frame-inspection presentation
with an operable desktop editing demonstration while preserving public core
commands and interface-first module boundaries. The user explicitly authorized
this bounded UI work; it does not certify the complete D2 editor or D1 gates.

## Design direction and review

NagiFlow is a local multimedia production workbench. Its first demonstration is
a short teaching sequence about ocean motion, not a generic dashboard. Editing
needs simultaneous visibility of assets, composition, selection and time. Use a
quiet charcoal studio, clear track identities and an illustrated lesson as the
visual focus. Avoid hero sections, statistics cards, gratuitous gradients and
implementation labels in the primary flow.

| Token | Value | Purpose |
|---|---|---|
| Studio | `#27252D` | Charcoal coat-inspired background and time ruler |
| Surface | `#322F39` | Working panes, with a restrained violet undertone |
| Raised | `#45404C` | Inputs, hover and selected surfaces |
| Ink | `#F5F2F7` | Shirt-inspired soft-white primary text |
| Muted | `#B9B2C2` | Lilac-grey secondary text |
| Focus | `#F1CEA0` | Hair-inspired cream-gold focus, playhead and primary action |

Visual, caption and audio tracks use muted eye blue, shaded gold and lilac respectively,
always accompanied by text and icons. Microsoft JhengHei UI is the control
typeface, explicitly avoiding serif CJK fallback on the actual Windows desktop;
Segoe UI identifies the Latin wordmark. Use 12/13/15/20 px hierarchy,
tabular timecode and 4 px spacing increments, with 8/12/16 px semantic grouping.
Panel edges use 1 px separators; 4-6 px radii are reserved for interactive
controls and clips. The lesson canvas is the memorable element; chrome stays quiet.

### Nagino Reina palette revision

The user accepted the pane arrangement and requested that the theme reflect
Nagino Reina (Nagino reina / 芷乃零奈), the namesake of NagiFlow. The supplied
`NaginoReinaSitting.png` is the visual reference. The palette is a deliberate
interpretation of its blonde hair, blue eyes, charcoal coat and white clothing
with lilac shadows, rather than a claim of an official character color sheet.
The reference image is neither copied into the repository nor redistributed.

Review before implementation: retain the accepted layout and sans-serif type.
Replace the unrelated cyan/teal emphasis with cream gold, neutralize the navy
chrome into coat charcoal, and reserve eye blue/lilac for typed tracks. Avoid
character wallpaper and decorative portrait cards in the editing workspace.
Primary hover/pressed states remain gold, with dark text; text selections also
use dark text on gold. Status warnings retain a distinct soft rose. Labels and
icons continue to communicate track type independently of color.

`ui/Theme.qml` owns all application colors, including preview surround, timeline
text and waveform; controls consume those presentation tokens. The window palette
also supplies consistent tooltip, dialog and text-selection colors. This revision
changes presentation only and does not alter core/module/data contracts.

```text
Project / saved state                       Edit / Modules    Export
------------------------------------------------------------------
Asset bin             Program preview                    Inspector
search / thumbnails   aspect-correct real media           selection
                      transport / timecode               properties
------------------------------------------------------------------
Sequence / zoom / fit
time ruler / playhead
captions
visual clips
audio / measured waveform
------------------------------------------------------------------
Selection / help                                   Task / availability
```

Review against the brief: a giant preview with a slider repeats the rejected
proof and hides editing context. Replace it with draggable pane boundaries,
readable hierarchy, actual timeline clips and a contextual inspector. Avoid
adding decorative AI buttons: only working actions are enabled, and module
availability is inspected in its own workspace.

## Interaction scope and authority

- One launcher creates/reopens its own demonstration workspace and owns core
  startup/shutdown; never open legacy workspaces or write SQLite from the UI.
- Real play/pause, seek, keyboard steps, timeline zoom, clip selection, caption
  text/size and layer opacity/audio-gain edits use the existing composition port.
- Apply edits with the current revision and durable intent; refresh preview only
  after successful commit. Preserve draft/error on conflict. Undo/redo represents
  bounded composition edits, not paid work or a full collaboration history.
- Import supported images/audio/video into the bin through the existing managed
  import command. Insertion is bounded to the demonstrated composition contract.
- Export submits an actual durable job; show state and offer its resulting folder.
  Close warns while an export is active; owned processes stop through core policy.
- Modules list/probe/enable/disable use the same core commands as CLI/MCP.
  Readiness and tested quality are distinct. No production AI module is simulated.
- Screen-reader names, visible focus, Space/arrow/Home/End shortcuts, responsive
  panes and a minimum usable desktop size are required. Do not intercept typing
  shortcuts inside an editor. Persist visual layout separately from project data.

## Sources and verification

Primary guidance: [Windows content spacing and hierarchy](https://learn.microsoft.com/en-us/windows/apps/design/basics/content-basics),
[Premiere workspace organization](https://helpx.adobe.com/premiere/desktop/get-started/tour-the-workspace/what-are-workspaces.html),
[Qt 6.11 SplitView](https://doc.qt.io/qt-6.11/qml-qtquick-controls-splitview.html),
and [Qt accessibility](https://doc.qt.io/qt-6.11/qml-qtquick-accessible.html).
These establish panel/control patterns; the palette, lesson art and bounded
demo scope are NagiFlow design decisions. The `frontend-design` skill informed
the two-pass design/review process.

Verification must exercise real Qt input, edits/revision/undo, module controls,
native export, packaging and a fresh demonstration workspace. Capture and inspect
the final desktop at normal and compact sizes. Record observed results after
implementation; screenshots alone do not certify interaction or clean-machine
installation.

## Observed delivery

Observed on 2026-10-07 using the existing isolated Python 3.12.13, PySide6 6.11.2,
MLT 7.41.0 and PyInstaller 6.22.3 environment. No runtime or font download was
required. New code and original lesson art belong to NagiFlow; installed Windows
fonts are used in place and not bundled.

- 36 D1 tests passed, including preserved core/module/recovery behavior, scoped
  preview heartbeat and a studio edit conflict that preserves external content.
  Ruff check and format check passed for all 43 Python files. Qt's `qmllint`
  passed without warnings for Main.qml and every new UI component.
- Source and packaged offscreen checks exercised actual Qt scene inputs and
  public IPC commands: normal/compact layout, ruler seek, keyboard stepping,
  audio-clock play/pause, selected opacity edit, revision increment, undo/redo,
  caption edit, typing shortcut isolation, module disable/probe/enable, rejected
  disabled export, real native export, audio-gain edit, managed import/insertion/
  undo, and an idle period longer than the original preview timeout.
- Final package 03 repeated the same checks in an actual Windows desktop window
  after correcting native CJK serif fallback. `desktop-font-final/check/result.json`
  records twelve successful interaction groups; its editor/module/compact/export
  captures show real rendered output. This covers the current desktop only, not
  clean-machine installation or the complete P01/DPI matrix.
- The mixed source regression matches all 120 sequential frames/audio segments
  and eleven random seeks with export. Actual packaged CLI/MCP parity and native
  preview/export checks also passed. Proof cores stopped normally. Sustained
  ten-minute playback/seek targets were not rerun or improved by this UI slice.

The demonstration found an avformat still-image discontinuous-seek access
violation. The curated MLT adapter now selects its documented
[qimage still-image producer](https://www.mltframework.org/plugins/ProducerQimage/)
for images; the module version became 0.1.1 rather than silently reusing the old
binding. Earlier failed cases remain in the local logs. The first desktop test
also exposed a test-harness focus issue; the corrected harness activates its
window before sending synthetic shortcuts. It does not alter personal settings.

## Run and inspect

Current local package: `.logs/reina-theme/2026-10-07/package-03/NagiFlowD1/`.
The earlier `.logs/studio/2026-10-07/package-03/NagiFlowD1/` and its review
workspace remain preserved as the pre-Reina delivery.
Double-click its `Open NagiFlow.vbs` or the generated `NagiFlow 展示版.lnk`.
A shortcut in the user's OneDrive project folder targets the same package.
The launcher uses its own `Workspace`, which is distinct from all proof-check
workspaces and preserved legacy data. Close this window before reopening the same
demonstration; automatic single-instance activation is not implemented.

The twelve-second lesson lets the reviewer inspect the complete current path:
play, click a caption/image/audio clip, change a property, apply, undo and export.
Exports remain in the managed job directory; the completion control opens that
folder. Layout proportions are presentation state in `studio-layout.json`.
Module enable/disable is process-local; no persistent installation profile is
advertised. The imported asset display-name catalogue is presentation metadata;
asset IDs, media snapshots, revisions and jobs remain core-owned.

Reproduction from the repository root, with new output names:

```powershell
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q -p no:cacheprovider --basetemp=.logs/studio/2026-10-07/pytest-final
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check d1
.\d1\build.ps1 -Output .logs/studio/2026-10-07/package-03 -Work .logs/studio/2026-10-07/build-03
.\.logs\studio\2026-10-07\package-03\NagiFlowD1\NagiFlowD1.exe demo --workspace .logs/studio/2026-10-07/desktop-font-final/Workspace --self-test .logs/studio/2026-10-07/desktop-font-final/check
```

The last command opens and automatically operates/closes the test window. For
offscreen checks, set `QT_QPA_PLATFORM=offscreen` and `QT_QUICK_BACKEND=software`.
The final package, captures, manifests, baseline snapshot, this slice's own diff
and verification hashes remain under ignored `.logs/studio/2026-10-07/`.
Packages 01/02 retain intermediate typography/test provenance. No commit, push,
publication or live-data migration occurred. Existing uncommitted work was
preserved. General timeline manipulation and the remaining product modes still
require their own implementations and qualification.

## Observed Nagino Reina theme delivery

Observed on 2026-10-07. Presentation colors now live exclusively in the QML theme,
including timeline labels, waveform and preview surround. Primary hover/pressed
and keyboard-focus states, text selection and the inherited control palette
follow the same character-derived colors. The accepted layout and production
core/media contracts remain unchanged.

- 23 configured text/control contrast pairs passed: normal text at least 4.5:1,
  focus/playhead against working surfaces and tracks at least 3:1. These checks
  cover the configured tokens, not every disabled state, imported image or an
  entire accessibility certification.
- Warning-free QML lint passed for the window and all UI components. Ruff check
  and formatting passed for the changed Qt verification harness.
- The corrected source diagnostic and final rebuilt Windows package each passed
  all twelve existing interaction groups, including actual native MKV export,
  caption edits, undo/redo, module operations and the idle heartbeat. Normal,
  compact, module and export captures were inspected. Final desktop evidence is
  `.logs/reina-theme/2026-10-07/desktop-final/check/result.json`.
- Package QML matches the source bytes; the runtime manifest is unchanged.
  Palette ratios, hashes, this revision's scoped diff and intermediate logs live
  under `.logs/reina-theme/2026-10-07/`. Existing core tests and long performance
  proofs were not rerun for this presentation revision.

Initial interaction checks clicked incorrect coordinates after timeline model
resets. The diagnostic showed coordinates becoming correct after the rendered
layout settled. The harness now searches the visible scene and pauses its timer
while awaiting/rendering layout before pointer input; it also checks that a
caption is selected before typing. An intermediate probe encountered a deleted
Qt window; the final harness reports failures even if failure capture cannot run.
Failed cases remain retained and do not count as passed validation.

The final package has a new independent review `Workspace`; the previous review
workspace is preserved. The user's existing OneDrive demonstration shortcut now
targets this package. No dependency/font installation, character image
redistribution, core migration, commit or publication occurred. Existing editor
format/feature limits and same-host qualification limits still apply.
