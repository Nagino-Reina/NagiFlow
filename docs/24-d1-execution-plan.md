# 24 · D1 Execution Plan

Updated: 2026-10-07. Status: architecture proof in progress. This narrows
[NF-15 D1](15-roadmap-and-milestones.md) into executable steps;
[NF-22](22-validation-and-migration.md) continues to own acceptance.
No individual preparation step passes D1.

The implemented local experiment is in [d1/](../d1/README.md). It provides a
durable shared command core, real CLI/MCP transport parity, native frame/export
checks and a Qt inspection surface. D1-02 through D1-05 have partial evidence;
none of P01-P04 is fully passed. Current results and remaining work are recorded
in [the handoff](development-handoff.md).
The latest sustained-playback and random-seek measurements are in
[the September 23 evidence](d1/2026-09-23-reference-playback.md).

## Outcome and boundaries

Prove a packaged Windows desktop and headless core with local IPC, native
preview/export, recoverable work and UI/CLI/MCP parity foundations.
Qt/PySide6 and MLT remain candidates. Use synthetic/copied data; no broad Vue
port, training, live-data migration or advanced editing/live implementation.

## Ordered work packages

The October 7 reference review adds a contract-first step before further module
development. Existing experiments remain partial evidence; these additions are
not retroactively passed by their tests.

| Step | Deliverable | Evidence |
|---|---|---|
| D1-C | Executable bounded media v1 ports, schemas, positive/negative examples, minimal registry and two independent doubles; existing MLT behind the same ports | [October 7 evidence](d1/2026-10-07-module-contracts.md): P14/E19 foundations only; complete SDK and real-media P01-P04 remain unpassed |
| D1-S | User-authorized studio redesign and operable demonstration: explicit QML view models, real preview, bounded composition edits, modules and export | [Studio design/evidence](d1/2026-10-07-studio-design.md); this bounded user-review surface does not pass full D1/D2 or the UI contribution SDK |
| D1-01 | Environment preflight and small synthetic fixture pack | Versioned report, hashes, decoded properties and known A/V markers |
| D1-02 | Pinned Qt/MLT shell with actual native frame | Packaging/presentation portion of P01 on clean Windows; CJK path/DPI/lifecycle |
| D1-03 | Minimal common contracts and one workspace writer | Explicit principal/IDs, revisions, durable receipts/idempotency; common UI/CLI/MCP handlers |
| D1-04 | Fixed composition through preview/export | P02/P03 comparisons, then NF-22 reference workload and measured seek/playback |
| D1-05 | Injected failures and reconnect | P04 committed data survives, reports deduplicate, unknown work reconciles |

D1-03 starts with discover, create/open proof project, managed import, fixed
composition, render/export and inspect. Freeze request/response/error schemas
and revision scope before handlers. Specify Job/Attempt transitions, publication,
retry, shutdown and client grant bootstrap using concrete examples.

Full P01 also needs the headless/IPC work in D1-03. D1-02 alone does not pass P01.

The first composition needs still/video layers, subtitles, gain/fades and sync
markers. General timeline interaction belongs to D2. Service-function tests do
not establish transport parity; an FFmpeg file does not establish MLT conformance.

## D1-01 fixture contract

Generate non-private inputs without model downloads or network calls: a short
lossless 30 fps video with one-frame flashes at integer seconds, matching 48 kHz
audio pulses, a still, transparent overlay, UTF-8 Traditional Chinese/English
subtitles and a VFR source.

Record generator/build, exact commands, SHA-256, sizes, durations, rates and
decoded marker checks. Hashes pin a pack, not byte equivalence across encoder
versions. CJK subtitle text does not prove rendered font correctness.

Use a new ignored output directory per run; refuse overwriting. Keep compact
evidence in docs, not bulky media or secrets. Missing tools return structured
failure; installed dependencies alone never pass architecture gates.

### Reproduce the implemented preparation tool

From the repository root, after `d1/setup.ps1` creates its Python 3.12 environment:

```powershell
.\.logs\d1-env\Scripts\python.exe tools/d1_probe.py environment
$taskD1Output = '.logs/d1/' + (Get-Date -Format 'yyyyMMdd-HHmmss')
.\.logs\d1-env\Scripts\python.exe tools/d1_probe.py fixtures --output $taskD1Output
.\.logs\d1-env\Scripts\python.exe -m ruff check tools/d1_probe.py
.\.logs\d1-env\Scripts\python.exe -m ruff format --check tools/d1_probe.py
```

The tool uses the standard library and existing FFmpeg/ffprobe. Explicit binary
paths may precede the subcommand: `--ffmpeg <path> --ffprobe <path> fixtures ...`.
It returns JSON; generation/verification failure exits 2. Discovery intentionally
returns availability information even when optional candidates are absent.
An incomplete run retains `failure.json` and partial files for inspection; choose
a new directory when retrying. The verified pack has `manifest.json` with hashes,
versions, exact commands and decoded checks. See [the first evidence record](d1/2026-09-20-preparation.md).

## Decision rules

Use NF-22's proposed measurements as initial targets and record observed results
separately. Freeze fixtures/build/hardware before comparison. Missing dependencies
mean setup is pending. Reproducible packaging, effect or presentation failures may
trigger bounded fallback evaluation; preserve the failing case first.

D1 requires P01-P04/P14 and delivered AU01/AU02 foundations. Native rendering,
clean installation, responsiveness and crash durability cannot be inferred from
fixture generation or unit tests.

## Collaboration and evidence

### Bounded reference comparison (D1-R)

FilmCraft is a primary reference, not a decided replacement. D1-R1 inspects the
exact component license/dependencies, public seam and canonical mapping. Only if
that seam is viable does D1-R2 compare the same mixed/VFR/CJK/alpha/audio/seek
fixtures and package behavior with the existing MLT proof. D1-R3 checks command,
revision, asset/job/recovery ownership stays behind NagiFlow contracts. Record
unsupported features and measured results before selecting an implementation.
No full alternate UI or core rewrite is part of this comparison. The October 7
source review supplies evidence for R1 questions, not a passed R1/R2/R3 result.

Update [the handoff](development-handoff.md) with outcome/checks/next task.
Coordinate common contract edits. Record source revision and working changes,
hardware/runtime/build, command, fixture identity, result and limitations.
