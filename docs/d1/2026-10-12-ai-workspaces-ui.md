# NF-28 Session 3: three studio workspaces

Purpose: author and inspect narration within the existing Qt/MLT studio while
preserving editing context and local drafts. The bounded Session 3 acceptance
passed on 2026-10-12 using new schema-3 synthetic workspaces and visible Windows
windows. Real own-voice generation, training, narration insertion/replacement,
packaging and full D1 qualification remain outside this result.

## Baseline and preservation

The actual starting tree was clean at `49fccad`, preceded by `73038ba` and
`69dba37`. AGENTS/AGENT/README, the handoff, NF-28, the Session 2 record, narration
v1 and NF-05/13/18/19/20/24/27 were read. Tracked file bytes and SHA-256 values,
Git status, unstaged/staged diffs and the bounded Traditional Chinese plan were
saved before editing under `.logs/ai-workspaces/2026-10-12-session-3-01/`.
`before/`, `before-hashes.json`, `plan.md`, `preservation.json` and
`session-diff.patch` locate preservation evidence. Existing uncommitted source
work was absent; ignored review workspaces, packages and shortcuts were preserved.
There was no migration, model download, training, commit, push or publication.

## Delivered behavior

- [Main.qml](../../d1/nagiflow_d1/Main.qml) hosts Edit, Models and Assets in one
  persistent StackLayout. Existing preview, inspector, timeline and centralized
  Reina [Theme](../../d1/nagiflow_d1/ui/Theme.qml) remain in use.
- [Workspaces](../../d1/nagiflow_d1/workspaces.py) invokes the existing public
  script, scene, voice, generation, candidate, review and selection handlers.
  Assets exposes separate source/spoken/display text, direction, multiple stable
  sentences, optional exact scene links, fixed voice/model/reference/settings,
  candidate pagination, actual PCM16 peaks and measured sample duration.
  Review and logical selection remain separate; selection does not insert audio.
- Models distinguishes pinned model references, reference-conditioned voice
  presets and execution modules. Probe/enable/disable retains its public seam.
  Dataset preparation/freeze, training, evaluation and model publication/adoption
  show unavailable reasons and disabled entries. Voice registration has an
  advanced public-contract JSON input; it validates via `voice.profile.register`
  and preserves rejected input. It cannot install an engine or fabricate a bundle.
- UI context is separate from authored project data. `studio-workspaces.json`
  stores project-scoped page, stable script/segment/voice/candidate selection,
  scroll positions, origin snapshot, text/profile/review drafts and their base
  revisions. `studio-editor-context.json` preserves editor selection and pending
  inspector text/value. Page switching does not reconstruct the panels or reparent
  jobs. A clip origin is a pinned composition/selection snapshot for UI return,
  not a fabricated narration occurrence or cross-workspace list-index identity.
- External revisions preserve local input. Script save uses the draft's frozen
  project/script revisions; conflicts expose current source/spoken/display text
  and require explicit retain-and-rebase or discard. Removed sources cannot be
  silently rebased. Editor drafts likewise retain their base revision and report
  conflicts; explicit reload/discard is available. Per-candidate review notes
  survive selection changes and retain their revision guard.
- The shared task strip reads actual project job IDs and `job.inspect`. Small
  additive schema-3 query fields expose retained job identity, fixed segment/voice
  and execution evidence kind; no new writer or worker database access exists.
  Speech test jobs retain `test_only` labels. Stage/state, errors and artifact
  entry points are actual values. Total elapsed time, resources, progress and ETA
  remain unknown; the explicitly labeled current-observation duration uses a
  monotonic clock and is not reported as job execution time.
- Missing speech engines preserve authored data and disable generation. Empty
  lists explain how to proceed. Source/voice revision changes mark old candidates
  stale and block current selection; old choices remain retained. Test-only audio
  can be reviewed and selected as an explicitly labeled draft but cannot receive
  approved selection. Scene links to earlier segment revisions are marked old.

## Verification observed on 2026-10-12

Use the existing `.logs/d1-env` Python 3.12.13, PySide6 6.11.2 and verified native
MLT runtime. No dependency or model runtime changed. Commands below were run from
the repository root; all evidence paths are relative to the session directory.

| Check | Actual result / evidence |
|---|---|
| `python -m pytest d1/tests -q --tb=short --basetemp <session>/pytest-full-final-02` | Exit 0; 103 passed, `full-final-02.txt` |
| Focused workspace/editor checks during implementation | Exit 0; 9 passed before the additional review-note case, `ui-04.txt`; final workspace cases are also in the complete suite |
| `ruff check d1` | Exit 0, `lint-final.txt` |
| `ruff format --check --exclude desktop.py d1` | Exit 0, `format-final.txt`; pre-existing desktop exclusion only, new files included |
| `ruff format --check d1` | Exit 0, all 57 Python files including the changed desktop file; `format-all-final.txt` |
| `PySide6/qmllint.exe -I d1/nagiflow_d1 Main.qml <affected ui QML files>` | Exit 0, no warnings, `qml-final.txt` |
| `python d1/workspaces_proof.py --output <session>/visible-06 --native .logs/d1-native/verified/Shotcut` | Exit 0, visible `windows` platform; 16 interaction groups, `visible-06/check/result.json` |
| Same command with `--output <session>/visible-06 --reopen` | Exit 0, restarted writer and actual visible GUI; saved script/selection, both drafts, origin/page and actual QML scroll/text restored; `visible-06/reopen-result.json` |
| Final diff, local documentation links and preservation | `documentation-checks.json`, `preservation.json`, `session-diff.patch` |

The complete suite includes existing real CLI/authenticated pipe/MCP transport,
recovery and matching-binary regression cases, plus narration UI consumers. Those
existing compatibility tests create their own fresh temporary old-schema fixtures;
all Session 3 UI proof workspaces use schema 3. Existing review workspaces are
never a test input. New tests cover empty data, no engine, save/reopen, script
source mapping and sibling preservation, new sentences, review/selection,
test-only approval rejection, stale candidates, external revisions and retained
review notes/cache after a read failure. Core dependency-boundary checks remain
passing; UI imports Qt, core does not import Qt or speech-model packages.

The visible proof exercises real ruler/keyboard seeks, audio-clock play/pause,
opacity/caption/gain changes, undo/redo, module disable blocking export, probe and
enable, actual native MKV export and idle preview heartbeat. It then operates all
three pages, links a scene, reviews/selects a labeled synthetic candidate, saves
and explicitly resolves an injected external script conflict, checks stale/test
guards and preserves pending editor text. Compact candidate selection is also
clicked after scrolling to its controls. The final harness excludes timeline
insertion/replacement. Earlier runs inherited the existing ordinary-image insert/
undo regression on their fresh fixtures; no narration insertion or persistent
change to an existing workspace occurred.

### Captures

Qt logical sizes are 1500×920 and 1080×740 on this Windows host at DPR 1.25;
pixel captures are larger. Scrollable compact controls were inspected and exercised.

| View | Normal | Compact / additional state |
|---|---|---|
| Edit | [editor](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/editor.png) | [compact](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/compact.png) |
| Assets | [normal](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/assets-normal.png) | [compact](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/assets-compact.png), [scrolled actions](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/assets-compact-actions.png) |
| Models | [normal](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/models-normal.png) | [compact](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/models-compact.png), [module controls](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/modules.png) |
| Conflict/tasks/reopen | [external conflict](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/external-conflict.png), [tasks](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/shared-tasks.png) | [stale](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/check/stale-candidate.png), [reopened](../../.logs/ai-workspaces/2026-10-12-session-3-01/visible-06/reopened-window.png) |

The ocean art/music and short PCM reference/candidates are non-private synthetic
fixtures. The explicit `synthetic-fixture.json` marker, test-only model component
and candidate provenance remain beside the workspace. Production GUI/core opens
the seeded records without any installed synthetic speech engine; it reports that
exact binding unavailable. These captures are not real voice inference or human
voice-quality approval. Waveform bars reflect decoded fixture samples, not an
estimated narration length.

## Retained failures and limits

The initial sandbox test hit Windows strict-path permission errors; final tests
used approved local OS access with unique repository-local basetemps. `visible-01`
records the harness's missing import-root directory; `visible-02/03` retain Qt
typing-helper/signature and ASCII-case expectation failures. `visible-04` retains
a Windows foreground activation failure. `visible-05` passed the intermediate
visible proof and reopen; `visible-06` owns final captures and acceptance. The
computer-use tool selected and activated the unique fresh test window; Qt scene
tests performed the actual actions. Offscreen tests do not substitute for this
visible proof. Earlier failures were retained, not relabeled successful.

Voice preset registration currently requires explicit contract JSON; no guided
engine-specific input builder, qualified speech provider or model/dataset manager
is supplied. Candidate audition opens the operating system's WAV player; actual
audition, A/B and voice quality were not accepted in this session. The history
summary remains bounded with a truncation warning;
older records remain retained and addressable through public IDs. Multiple
concurrent GUI windows, project switching, sustained performance, clean-machine
installation and package qualification were not tested. The current review
package and shortcut still run their preserved matching version.

All proof-owned cores, GUI and test/MCP processes were stopped; synthetic
workspaces and outputs are retained. Work stops at Session 3. Only after further
authorization should Session 4 qualify the actual engine/API/model environment
and explicitly selected creator reference/transcript. No real own-voice completion
is claimed. Session 5's narration occurrence/compiler/insertion/replacement remains
unimplemented and its operations stay absent from runtime discovery.
