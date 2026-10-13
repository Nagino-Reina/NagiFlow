# Development handoff

Updated: 2026-10-13. This records implementation evidence and the next task;
it does not replace target specifications or authorize new scope.

## Current objective

NF-28 **Session 3 is complete within its bounded workspace UI acceptance** on
2026-10-12. [The Session 3 record](d1/2026-10-12-ai-workspaces-ui.md) owns exact
commands, visible Windows evidence, retained failures and limits. Edit, Models
and Assets share the existing Qt/MLT studio and Reina Theme. Narration controls
invoke Session 2 public handlers; project/clip origin, selections, scroll and
pending text survive page changes and writer/GUI restart. External revisions
preserve drafts and require explicit resolution. Stale/test-only candidates
retain their identity and cannot become approved replacements.

Models separates pinned model references, fixed voice inputs and execution
modules; unavailable dataset preparation, training, evaluation and publication
entries explain their missing implementation. Shared tasks show actual jobs,
states/errors/artifacts and labeled test evidence; unknown resource/progress/ETA
and total elapsed time stay unknown. Schema 3 has only small additive read-only
job summary/inspection fields. There is no new writer, provider or second frontend.

Actual starting Git state was clean at `49fccad`, with `73038ba` / `69dba37`
preceding it. The snapshot/plan/logs/diff live under
`.logs/ai-workspaces/2026-10-12-session-3-01/`. Final D1 regression: 103 passed;
Ruff check/format (existing desktop exclusion) and affected QML lint passed.
`visible-06/check/result.json` records 16 interaction groups on the visible
Windows platform, including real MLT preview/export and compact controls.
`visible-06/reopen-result.json` verifies restarted writer/GUI data, both drafts,
origin/page and actual QML text/scroll restoration. Normal/compact screenshots for
all three pages are linked in the record. The synthetic fixture is explicitly
`test_only`; production contains no synthetic speech installation.

Work stops at Session 3. Real own-voice generation still requires the qualified
engine/API/model environment and explicitly selected creator reference/transcript
for Session 4. Voice registration is an advanced contract JSON entry; guided
input setup, real training, narration insertion/replacement, full D1 and a new
package are not delivered. Existing review workspaces/packages/shortcuts remain
preserved. No migration, download, training, commit, push or publication occurred.
All proof-owned processes have stopped; fresh synthetic workspaces/evidence remain.

### Session 3 commit planning (2026-10-13)

The user requested grouping the remaining work into commits. The
[Session 3 commit plan](d1/2026-10-13-commit-plan.md) defines two sequential
groups: job/context queries, workspace and inspector drafts plus consumer tests;
then complete QML/desktop integration, visible proof tools and documentation.
Existing history stayed intact. At planning time HEAD was `49fccad` and the
index was empty.

All pre-planning source/document hashes match the Session 3 accepted version.
The isolated first tree passed 102 tests with one optional matching-binary case
skipped because its package was not copied; the final source passed all 103,
including that binary case. Both trees passed Ruff checks/format (the first keeps
the untouched desktop exclusion); affected final QML lint passed. Initial sandbox
path/pipe failures and successful OS-access retries are retained under
`.logs/commit-planning/2026-10-13-session3-plan/`. No visible GUI/native proof was
rerun, and no stage, commit, push, packaging or Session 4 implementation occurred.

### Session 3 local commits (2026-10-13)

The user subsequently authorized executing both planned commits. The workspace
data/draft foundation is `e3ff9f4`; the following desktop integration commit
contains QML, desktop wiring, proof tools, Session 3 evidence and this handoff.
Git history provides the second identity without a self-referential hash here.
The two groups retain the plan's complete-file boundaries.

Pre-stage checks matched every planned file to the tested hashes. Staged and
committed Git blobs were checked against the working files, with normal Git
line-ending conversion. Source stayed unchanged; only the plan and this handoff
received execution records, whose local links and whitespace were checked.
The already verified first-tree 102-pass/one-skip and final 103-pass results,
Ruff and QML checks remain applicable; no identical suite or visible/native proof
was rerun for this commit-only task. Execution snapshots, diffs and commit
verification records are under `.logs/commit-execution/2026-10-13-session3-01/`.
No push, tag, publication, packaging, model run or workspace migration occurred.
The next implementation slice remains NF-28 Session 4.

### Previous narration persistence objective (2026-10-12)

NF-28 **Session 2 is complete within its persistence/command boundary** on
2026-10-12. [The Session 2 record](d1/2026-10-12-narration-persistence.md)
owns actual commands, evidence, failure injections and limits. New schema-3
workspaces expose narration v1 script/scene/profile/generation/candidate/review/
selection handlers through the single writer, CLI and typed MCP stdio tools.
The explicit `core --workspace-schema 3` entry keeps the schema-2 default and
matching review binary usable; no existing review workspace or live data changed.

Immutable source/profile history, verified fixed model/reference/settings inputs,
read-only staged references, durable receipts and pre-dispatch intent/attempts are
implemented. Unknown work reconciles the same attempt without submission; output
validation and publication deduplicate candidates and preserve explicit selection.
Public project summaries retain bounded revision/selection/review history. Missing
speech installations report unavailable while stored scripts/profiles/candidates
remain readable. Production bootstrap installs no synthetic speech engine.

Observed verification: the complete D1 suite passed, including real CLI/pipe/MCP
parity and schema-3 reopen without a speech installation. The retained schema-2
Reina package created/reopened a new fixture and refused schema 3 without changing
its files. Exact final counts/checks are in the Session 2 record and
`.logs/ai-workspaces/2026-10-12-session-2-183920/`; modified-file snapshots, scoped
diffs and preservation hashes are retained there. No commit, push or publication
occurred during that implementation session.

Work stops at Session 2. Session 3 (workspace UI) is the next bounded stage when
requested. Timeline insertion/compiler/replacement remains Session 5;
`narration.replace.preview` / `narration.replace` are unimplemented and absent from
runtime discovery/MCP. Unsupported sidecar saves are blocked. Non-null
pronunciation-artifact/origin links need their retained artifact handler before
admission. Real own-voice generation still needs the Session 1 qualified engine,
verified model/runtime and explicitly selected creator reference/transcript; no
human voice-quality acceptance or full D1/package qualification is claimed.
All test cores, MCP adapters and matching-package fixture processes were stopped;
new synthetic workspaces/evidence are retained. Existing review instances retain
their original lifecycle. No model download, training, UI or service changes.

### Local commit organization (2026-10-12)

After Session 2, the user authorized the [three-stage commit plan](d1/2026-10-12-commit-plan.md).
The desktop foundation is `69dba37`; the narration v1 contract is `73038ba`.
The following persistence/transport commit groups the schema-3 implementation,
generated availability metadata, tests and this updated handoff. Git history
provides its identity without requiring a self-referential commit hash here.
Execution evidence is retained under `.logs/commit-execution/2026-10-12-01/`.

The reconstructed first two versions passed 36 and 67 tests, respectively, plus
lint, format and schema reproduction checks. Persistence source matches the
Session 2 version with 94 passing tests; only this handoff received an additional
documentation update. Snapshot versions were staged without restoring the current
working files. Existing workspaces and ignored data remain outside these commits.
No push, tag, publication or migration is part of this local commit operation.

### Previous narration contract objective (2026-10-12)

NF-28 **Session 1 is complete within its contract/preflight boundary** on
2026-10-12. The user authorized only that session, preserving all existing
uncommitted work and review workspaces. [The Session 1 record](d1/2026-10-12-narration-contracts.md)
owns actual results and engine prerequisites;
[narration v1](../d1/contracts/narration-v1.md) owns the executable data/operation/
lifecycle/timing rules. No Session 2 persistence or runtime handler was started.

Delivered: script/segment/source mappings, optional scene links, fixed voice/model/
reference/settings revisions, intents/attempts, candidates, separate human review
and logical selection, stable timeline occurrences/captions and expiring replacement
impact. The catalogue's operations remain `implemented: false` pending Session 2.
Schema generation preserves media v1; new persistence reserves schema 3 and
required narration/occurrence features. Current core/schema-2 review data is unchanged.

Observed verification: 31 narration tests and the full 67-test D1 suite passed;
Ruff check and format (existing desktop exclusion) passed. Nine media schemas
retain baseline bytes; 38 narration schemas regenerate consistently, and positive/
negative fixtures plus two independent synthetic speech-port implementations pass.
Evidence/snapshots/logs/scoped diff are in
`.logs/ai-workspaces/2026-10-12-session-1-174902/`. Earlier sandbox/temp/schema-root
failures are retained and the final suite uses a fresh local basetemp with approved
OS access. No QML/native/package/real-generation proof was rerun or claimed.

Read-only preflight found a VoxCPM2 cache and existing GPT-SoVITS/RVC installations,
but no qualified callable own-voice path. Known loopback ports timed out; this
does not establish service absence. D1 has no speech/tensor runtime installed;
VoxCPM requires an isolated qualified environment/API and verified model bundle.
Creator voice sample/transcript has not been explicitly selected. No model was
loaded/downloaded, no private recording opened and no generation/training started.
Test cores belong only to fresh fixture workspaces; review/engine instances were
not started or changed. No commit, push or publication occurred.

### Previous planning objective (2026-10-12)

The user asked whether the three-workspace/own-voice round trip can be completed
within one session, authorizing implementation if suitable or a saved handoff plan
otherwise. Inspection of the current media-only contracts, core schemas and studio
confirmed that generation contracts, durable script/candidate data, provider
integration and synchronization still need separate bounded work. The chosen
outcome is the saved [NF-28 execution plan](28-ai-workspaces-execution-plan.md),
with sequential contract, core, UI, real-generation and synchronization/package
stages. The plan uses Traditional Chinese for the user's saved-plan preference;
implementation docs/code retain English. No implementation stage was started.
The next session starts with NF-28 Session 1 and rechecks the actual tree/evidence.

Plan-document verification: 65 local links across the plan, index and handoff
resolved; the five sequential stage sections, code fences and whitespace checks
passed. The scoped diff/snapshot is retained under
`.logs/docs/2026-10-12-ai-plan-diff.txt` and
`.logs/docs/2026-10-12-ai-plan-before/`. No application tests or model runs were
performed for this documentation-only task.

### Workspace conclusions recorded (2026-10-12)

On 2026-10-12 the user requested recording the discussion's conclusions in the
existing project documents. This is documentation work only. NF-13 now defines
Edit, Models and Assets as the three primary media-production workspaces and
records the own-voice teaching-video workflow. NF-18 owns optional scene links;
NF-07 separates text, synthesis/review units and caption timing; NF-19 records
trial-first optional customization and model/engine/tool distinctions; NF-20
records local replacement impact. NF-02 and the documentation index point to
these requirements; NF-22 extends E02/E04/E09 acceptance expectations without
claiming execution. Existing studio/code/runtime evidence remains unchanged.

The recommended next design slice is one passage of own-voice narration:
generate, compare/select, insert into the timeline, regenerate one sentence and
review synchronization impact. Models should show data preparation, training and
evaluation as the related reusable capability lifecycle. This recommendation
does not authorize implementation or replace existing D1/release proof gates.

Documentation verification on 2026-10-12: local links in the changed documents
resolved, requirement IDs were unique, whitespace checks passed and the scoped
before/after diff was inspected. The retained snapshot/diff is under
`.logs/docs/2026-10-12-workspaces-before/` and
`.logs/docs/2026-10-12-workspaces-diff.txt`. No application tests, generation or
training were run; no code, runtime, commit or publication changed.

### Previous studio implementation objective (2026-10-07)

The user rejected the earlier preview presentation and explicitly authorized a
professional interface/style redesign plus an operable demonstration. The bounded
Qt studio replaces the frame-only QML, passes explicit view models to components,
and retains the public core/module seams established in D1-C. The
[studio record](d1/2026-10-07-studio-design.md) owns tokens, original lesson art,
professional references, implementation scope and observed evidence. Full D1/D2,
P14 and a general UI contribution SDK remain incomplete. The earlier
[D1-C record](d1/2026-10-07-module-contracts.md) retains its dated evidence.

The user subsequently accepted the layout and requested a Nagino Reina-derived
theme. Coat charcoal, cream-gold actions, soft-white text and eye-blue/lilac
tracks now replace the navy/cyan theme. Presentation tokens remain centralized;
core/module/data contracts are unchanged. The studio record owns the palette
interpretation and its dated evidence.

### Previous implementation objective (2026-09-23)

The user authorized retiring the unused Vue/FastAPI source after extracting its
useful information. [NF-25](25-legacy-prototype-extraction.md) records the
legacy behavior, data meaning, source revision and baseline checks. D1 remains
an architecture proof, not a complete editor.

## Repository state

- Current host repository: `D:/PycharmProjects/NagiFlow`.
- Starting HEAD: `c5f413a`; pre-existing modifications to NF-01 through NF-17 and
  `docs/README.md`, with untracked NF-18 through NF-23 and `.claude/`.
  Preserve those changes. No commit was requested.
- The legacy prototype source has been retired from the current tree. Its
  ignored workspace data and local settings remain untouched under the old
  directories. The source remains recoverable from Git `c5f413a`.
- Root guidance now distinguishes existing behavior from the target.
  `AGENT.md` owns shared rules; `AGENTS.md` and `CLAUDE.md` are entry points.
- OneDrive holds historical research; formal target design lives in `docs/`.

## D1 status

In progress; **D1-01 preparation is complete**. D1-02 through D1-05 now have a
working local proof in [d1/](../d1/README.md), but P01-P04 and full AU01/AU02 have
not passed. See [NF-24](24-d1-execution-plan.md),
[fixture evidence](d1/2026-09-20-preparation.md) and
[current runtime evidence](d1/2026-09-23-core-native-proof.md).

Implemented: one SQLite workspace writer, durable idempotency receipts, explicit
scope/revision contracts, authenticated JSON pipe, managed asset copies, pinned
composition jobs, native MLT preview/export, output reconciliation, CLI/MCP and
a Qt frame inspection window. A newer local proof also has bounded persistent
preview and a short audio-clock playback path; see the caveat below.

October 7 adds provider-independent media schemas/ports, host-owned input/output
validation, explicit module discovery/probe/enable/disable, pinned module/version/
environment snapshots, disable/drain and blocked unavailable bindings. Only
curated bootstrap selects MLT. Test-only alternatives exercise unchanged public
consumers and are never production fallbacks. New proof workspaces use marker
schema 2; schema 1 requires its matching earlier binary and is rejected without
modifying its files. There is no automatic migration. Command protocol remains 1.

Installed only in the isolated proof environment: Python 3.12.13, PySide6 6.11.2,
MCP 2.2.0, PyInstaller 6.22.3 and pinned test tools. The SHA-verified Shotcut 26.8.1
runtime provides MLT 7.41.0. Setup/build scripts and reproduction commands are in
`d1/`; generated environments and bundles remain under ignored `.logs/`.

September 23 checks: 15 D1 tests and Ruff check pass. Format check for changed
`composition.py`, `mlt_worker.py`, `sessions.py`, `media_proof.py` and
`test_composition.py` passes; whole-D1 format still flags `desktop.py` and
`jobs.py`. Actual source and packaged CLI/MCP return the same summary and
create receipt; the final package proof is
`.logs/d1-proof/2026-09-23-package-core-final-01/evidence.json`. Its Qt window
is offscreen, on the same host with developer PATH removed, not clean-machine.

October 7 final checks: 34 D1 tests passed; Ruff check passed and scoped format
check passed for 38 files with the untouched `desktop.py` excluded. Nine generated
schemas match their models; positive/negative fixtures and dependency boundaries
passed. Final source and package CLI/MCP verify module list/inspect parity,
disable/probe/enable, rejected new admissions and matching durable receipts.
Both native proofs match 120 persistent video/PCM segments with export. The final
package mixed proof matches sequential output and eleven random seeks with CJK
captions/layers/audio; four-second playback has zero drops/underrun ticks. The
frame-50 capture visibly includes the caption. All final proof cores exited 0.
Compiler ASTs match the pre-edit implementation; locked versions/hashes and
untouched desktop bytes match the snapshot; 159 local links resolve. Details and
reproduction are in [D1-C evidence](d1/2026-10-07-module-contracts.md).

D1-C package tested before the studio redesign:
`.logs/d1-c/2026-10-07/package-03/NagiFlowD1/`; evidence is under
`source-proof-final/`, `package-proof-final/` and `package-mixed-final/` in that
dated run directory. Intermediate packages 01/02 remain for provenance. This is
same-host/offscreen proof, not clean-machine or sustained-performance acceptance;
the September 23 ten-minute workload was not rerun. New schema 2 workspaces must
not be opened by the older schema 1 package. No commit, publication, installation
or live-data migration occurred. Existing uncommitted changes were preserved.

October 7 studio delivery: the professional pane/timeline redesign and original
twelve-second ocean lesson are operable. 36 D1 tests, Ruff check/format for 43
files and warning-free QML lint passed. Source and package offscreen checks passed
twelve interaction groups, including caption/opacity/gain edits, undo/redo,
managed import/insertion, module controls, actual export and idle heartbeat.
Final package 03 repeated all groups in an actual Windows desktop window with
explicit Microsoft JhengHei UI control typography. The mixed source regression
and packaged CLI/MCP/native parity proof passed; all test cores stopped.
MLT images now use qimage after a real cross-still seek failure, and the adapter
version is 0.1.1. This does not pass full D1/D2 or clean-machine acceptance.

Previous user-review package: `.logs/studio/2026-10-07/package-03/NagiFlowD1/`.
The one-action launcher owns its separate `Workspace`; proof workspaces are not
the review project. A fresh review instance was opened through the shipped launcher
after verification; preserve its workspace and do not use it for further tests.
The reviewer closes its GUI to stop its owned core. Captures/results are in `desktop-font-final/check/` and
other dated run directories. [The studio record](d1/2026-10-07-studio-design.md)
contains design sources, exact commands, limitations and retained failures.
Module controls remain process-local; general trimming/dragging and AI/training/
streaming remain pending. No commit, publication or live-data migration occurred.

Current Reina-themed review package:
`.logs/reina-theme/2026-10-07/package-03/NagiFlowD1/`. Its new review workspace
is distinct from the preserved previous review workspace and all test projects.
The OneDrive shortcut targets the themed package. 23 token contrast pairs and
warning-free QML lint passed; the changed Qt harness passes Ruff check/format.
Source diagnostic and final actual Windows package each passed twelve interaction
groups, including native export. Captures/results are in that run's
`desktop-final/check/`; palette/hash/scoped-diff evidence is alongside it.
The harness now uses visible scene controls after layout rendering instead of
clicking transient coordinates following timeline model resets. Intermediate
failures remain retained. Core tests and sustained workload were not rerun for
this theme revision; full D1/D2, clean-machine and accessibility qualification
remain pending. No commit, dependency installation or publication occurred.

The initial 10-minute reference failed near frame 5,006 from sustained
rendering underruns. Grouping consecutive clips into playlists and using an
explicit 640x360 proxy for the 1920x1080 composition let the source and first
isolated-worker package complete all 18,000 frames, with zero drops and
underrun ticks and 300 resize/panel changes. The package also needed a
separate native worker because PySide6's Qt DLLs shadowed MLT's `qtext`
plugin, removing Chinese captions. The short packaged mixed proof then
matched preview/export video and audio.

A direct UI seek revealed a second issue: a fresh or backward MLT seek could
show a stale video frame although sequential preview/export matched. The
worker now reopens the tractor for discontinuous seeks and decodes from a
lead-in or active visual fade start. The final source and packaged mixed
proofs compare all 120 sequential frames/audio segments and eleven out-of-order
video/PCM samples with export; all matched. A packaged Qt window captured
frame 50 with its Chinese caption at
`.logs/d1-proof/2026-09-23-package-mixed-11seek-01/ui-frame-50/window.png`.
The matching source evidence is
`.logs/d1-proof/2026-09-23-source-mixed-11seek-01/evidence.json`.
The final 4-second MP4 demo is in the same proof directory. Details and
retained failures are in [the measured evidence](d1/2026-09-23-reference-playback.md).

The correctness fix makes reference proxy random seeks slower: final source
seek-only p95 is 609 ms across 60 positions, above NF-22's proposed 300 ms;
cold seek is 1,000 ms and command acknowledgement p95 16 ms. The final
package measured warm p95 625 ms. Its 10-minute reference playback passed:
18,000 frames, no drops or underrun ticks, 300 resize/panel changes and a
600-second processed audio clock; see
`.logs/d1-proof/2026-09-23-package-reference-final-01/evidence.json`.
Full P01-P04 remain unpassed.

Legacy retirement checks: 52 old backend tests and the old Vue type-check/build
passed before removal. The 169 tracked prototype files and generated environments
were removed; eight ignored data/settings files stayed byte-identical. After
removal, 13 D1 tests, Ruff check and the D1 source end-to-end proof passed at
`.logs/d1-proof/2026-09-23-after-retirement-01/evidence.json`. Documentation
verification resolved 130 local links across 35 Markdown files. NF-25 holds the
extracted behavior and rollback provenance. No commit or data migration occurred.

## Next handoff

Latest contributor: Codex. No Claude Code task has been dispatched or claimed.

The next bounded AI-workspace task is **NF-28 Session 2**, starting from the
[completed Session 1 record](d1/2026-10-12-narration-contracts.md) and typed catalogue.
Implement only new schema-3 workspace persistence, single-writer handlers, pinned
jobs/candidates/selection history, failure/restart/idempotency validation and real
CLI/MCP transport parity. Preserve all schema-2 review packages/workspaces and
matching binaries. The engine preflight gap does not block provider-independent
core work; real own-voice acceptance remains Session 4 with its explicit inputs.
Do not jump to UI/model installation/training or treat doubles as production.

### Earlier D1 and studio follow-up

The user-facing studio demonstration is the immediate review surface. Inspect
the actual desktop and collect feedback on hierarchy, editing flow and controls
before broadening UI scope. Do not equate its working timeline selection and
property edits with full dragging/trimming, AI, training or streaming acceptance.
The bounded **D1-C media contract/registry/fixture foundation** is implemented;
full NF-27 families, UI contributions, installer/persistent profiles and P14/E19
qualification are future work. Continue **D1-04 proxy seek performance and broader
random-seek conformance** through these ports. The ten-minute proxy playback failure was addressed locally,
but warm seek p95 is still over NF-22's proposed target and only the mixed
short composition has byte-for-byte random-seek comparison. Then complete
D1-05 real worker/core/UI failure injection and P01 clean-machine/lifecycle/DPI.
Keep preserved legacy data untouched. Do not start a broad D2 UI
rewrite or claim D1 acceptance from the current partial evidence.

Known limits: hash-only import validation, no public cancel/retry or Attempt/lease
model, explicit core start/stop,
owner-only grants, and no native-child containment after abrupt core death.
Valid manifests reconcile; incomplete work remains unknown without automatic retry.

Previous September 23 tested package: `.logs/d1-package/2026-09-23-random-seek-01/NagiFlowD1/`.
Its short core and mixed-media evidence are
`.logs/d1-proof/2026-09-23-package-core-final-01/evidence.json` and
`.logs/d1-proof/2026-09-23-package-mixed-11seek-01/evidence.json`.
Its sustained reference evidence is
`.logs/d1-proof/2026-09-23-package-reference-final-01/evidence.json`.
An actual copy to `.logs/d1-relocated/搬移驗證-01/NagiFlowD1/` also passed;
see `.logs/d1-proof/2026-09-23-relocated-03/evidence.json`. All proof cores stopped.
The relocation result predates the final package; repeat it before any P01
claim. Documentation links added this turn target existing local files.
Build PATH is sanitized because the first package accidentally included an
incompatible developer-tool ICU DLL. Keep the failing evidence when comparing.
Do not use the earlier `中文封裝-01` package as the working baseline.

## Reference and modularity planning handoff (2026-10-07)

NF-26 records fixed-revision source findings and MIT-preserving reference roles;
NF-27 defines platform ports, feature/execution/UI families, capability/version
rules, lifecycle/drain and incremental contract-first delivery. NF-01/02/03/06
and shared guidance make modularity the first principle. Owning specs add
transcript-linked edits, raster canvas/recipes, proxies, portable packages,
teaching cues, qualified OTIO, provider recovery and compatibility floors.
NF-15/24 order contracts before module development; NF-22 adds P13/P14 and
E11-E19 without removing or passing prior gates. FilmCraft is a primary reference
and bounded comparison candidate, not an adopted replacement.

Evidence is pinned in `docs/reference-sources/2026-10-07.json`. Research inputs,
pre-edit documentation snapshots, this slice's own diff and verification report
remain under ignored `.logs/reference-study/2026-10-07/`. Retrieved source files
are a targeted sample, not a full audit. Documentation verification checks local
links, unique requirements/gate references, cited paths and retrieved hashes.
No application code, user media, runtime environment or previous proof result was
changed; application tests/performance/quality were not rerun. No commit,
installation, migration or publication occurred. Existing uncommitted work was
preserved. Detailed machine-check results are recorded in `verification.json`.

## Previous preparation handoff (2026-09-20)

- Rewrote root README; added shared AGENT plus Codex/Claude entry files.
- Added NF-24 and this handoff; linked them from the docs index.
- Added `tools/d1_probe.py` using only the standard library and existing FFmpeg.
  It does not import application code, use user media or change dependencies.
- Generated a 4-second 320x180 fixture in a CJK path. Actual decoded checks:
  120 video frames; audio/video markers at 0/30/60/90; maximum video timestamp
  quantization error 0.334 ms; 108 VFR frames; PNG alpha 128.
- Missing executable and existing-output tests returned structured failures
  (exit 2); no existing file changed and missing-tool output was not created.
- Ruff check and format check passed for the new tool. Application code was not
  changed; the full backend/frontend suites, agent startup, native UI, packaging,
  model integration and P01-P04 were not tested in this slice.
- Final documentation check resolved 114 local file links across 31 Markdown
  files; the Claude shared-guide import and all final fixture/source hashes matched.
- Added only a tool bytecode-cache ignore rule; generated media stays under the
  already ignored `.logs/` directory. No commit, installation or migration occurred.

Reproduction commands live in NF-24. The final local fixture manifest is
`.logs/d1/2026-09-20-02-同步素材/manifest.json`; it is intentionally not committed.
The earlier `2026-09-20-01-同步素材` pack retains the negative-test evidence context.
Matroska container hashes can differ between runs; compare decoded properties
and pin the chosen manifest instead of expecting universal byte identity.

## Previous document assessment

24 formal Markdown files read; 87 local file links resolved; all 119 historical
requirement IDs have dispositions; all 18 archived hashes matched. These are
documentation checks, not runtime acceptance. Lesson/style/voice selection and
final stable-release breadth do not block technical fixtures or core work.
