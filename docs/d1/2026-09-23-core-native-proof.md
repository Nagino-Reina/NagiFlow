# D1 shared-core and native-media evidence

Observed: 2026-09-21 through 2026-09-23. Source: local uncommitted `d1/` work on
repository HEAD `c5f413a`. This is a partial architecture proof, not D1 acceptance.
Reproduction: [d1/README](../../d1/README.md).

## Environment and pins

- Windows 11 build 26200, x64; Python 3.12.13.
- Separate `.logs/d1-env`, hash-locked requirements: PySide6 6.11.2,
  PyInstaller 6.22.3, MCP SDK 2.2.0, pytest 9.0.3, Ruff 0.15.15.
- Official Shotcut 26.8.1 portable runtime, reporting MLT 7.41.0.
  Archive SHA-256:
  `b0148856de01b39add4bf4d6a813bfbc554b4663b65e3ca25cb2589f47555a6a`.
  The complete runtime and its notices are preserved; distribution is not approved.
- Fixed fixture: `.logs/d1/2026-09-20-02-同步素材/manifest.json`.
  See [fixture evidence](2026-09-20-preparation.md).

The native runtime is obtained from the [official Shotcut release](https://github.com/mltframework/shotcut/releases/tag/v26.8.1).
MLT runs as a separate executable, using its [documented consumer interface](https://www.mltframework.org/docs/melt/).
Qt and MLT do not load each other's DLLs into the same process.

## Verified behavior

The latest focused run completed **13 tests**, plus Ruff check and format check
over 15 Python files. Tests cover durable idempotency across restart, conflicting
intent keys, revision checks, scope/actor rejection, a second writer, preservation
of legacy data, immutable managed input, actual process death immediately before
and after commit, pinned job snapshots, and receipt reuse after revision changes.

Reconciliation tests publish only a completion manifest matching the original
snapshot, job directory and file hash. Missing evidence, changed output, wrong
snapshot and a path outside the job stay unknown without duplicate work. An
invalid authentication key and malformed JSON do not stop the real pipe server.
The manifest tests are controlled storage-boundary tests, not the full native
worker/core/UI crash matrix.

Real source and packaged end-to-end runs:

| Observation | Result |
|---|---|
| CLI and MCP project summary | Identical structured result |
| Same create intent via CLI then MCP | Same durable receipt; no duplicate project |
| MCP discovery | Nine named tools with argument schemas |
| Native export | 120 frames, 320x180, 30 fps, 4 seconds, FFV1 + PCM |
| Native preview versus decoded export | Byte-identical RGBA at frames 0, 1 and 30 |
| Synchronization markers | Frame 0/30 white; frame 1 black |
| Export audio versus fixture | All 192,000 mono 48 kHz PCM samples identical |
| Qt source and package | Native frame presented and screenshot captured |
| Packaged CJK paths | Executable directory, workspace and media paths exercised |
| Packaged environment | Developer PATH removed; only Windows System32 supplied |
| Core shutdown | Exit 0; explicit stop after clients finish |

Successful local evidence:

- Source: `.logs/d1-proof/2026-09-23-source-02/evidence.json`.
- Package: `.logs/d1-proof/2026-09-23-package-02/evidence.json`.
- Actual copied-package relocation: `.logs/d1-proof/2026-09-23-relocated-03/evidence.json`
  also passed, using `.logs/d1-relocated/搬移驗證-01/NagiFlowD1/` and only
  System32 on the supplied PATH. The owned core exited 0.
- Package: `.logs/d1-package/中文封裝-02/NagiFlowD1/`.
- Executable SHA-256:
  `abd5d5f6ac7ad2a66c462ced71e74bb0db7677600c6883e07c5b06221d96ce5e`.
- Qt screenshots were visually inspected. The final packaged capture has legible
  labels and controls, and the white synchronization frame inside the preview.

Documentation verification resolved 125 local links across 33 Markdown files.
The D1 source-file inventory is retained in
`.logs/d1-proof/2026-09-23-source-manifest.json` (22 files).

Qt used offscreen software rendering at device pixel ratio 1, producing a
1000x680 capture. Source frame acquisition was approximately 422 ms and packaged
acquisition 360 ms in these single samples; these are **not** p95 seek benchmarks.
The earlier CLI timing list includes process startup and must not be presented
as core acknowledgement latency. No 30 fps playback or audio-clock result exists.

## Failures found and fixed

The first package passed headless operations but Qt failed to import QtCore.
PE dependency inspection found a developer-tool ICU DLL bundled under `icuuc.dll`
whose exported symbols did not match Qt's required Windows ICU symbols.
Sanitizing the **build** PATH removed that unintended dependency; the rebuilt
package then passed with a sanitized execution PATH. Failing evidence is retained
under `.logs/d1-proof/2026-09-23-package-01/`.

The Windows offscreen plugin did not enumerate system fonts. The proof now loads
installed Segoe UI/Microsoft JhengHei for offscreen capture and selects Basic
controls in the harness. Fonts are not bundled or redistributed. This does not
prove rendered CJK subtitles or physical display/DPI behavior.

## Gate disposition and next work

| Gate | Current disposition |
|---|---|
| P01 | Partial: same-host frozen Qt/headless/native/IPC proof; clean Windows, physical DPI and automatic lifecycle pending |
| P02 | Partial: video/audio fixture parity; still/alpha/subtitle/fade/color/VFR matrix pending |
| P03 | Open: per-frame processes and files establish presentation only; sustained audio-clock playback and reference workload pending |
| P04 | Partial: receipt crash boundaries and manifest reconciliation; real UI/core/worker injection matrix and containment pending |
| AU01/AU02 | Foundation only: shared handlers and actual CLI/MCP receipts; full grants, capabilities, lifecycle and delivered-operation matrix pending |

Imports currently validate hashes and the proof format/size subset, not decode
validity. Each preview is a retained durable frame job; it is not the final live
preview session, buffer/cache or cleanup design. Jobs lack public cancellation,
retry and Attempt/lease records. On core death a native child may finish without
a manifest; it remains unknown and must not be blindly retried.

Next: establish a persistent bounded playback bridge and audio clock, extend the
same compiler/conformance harness to the required mixed composition, then run
real lifecycle/failure injection and clean-machine qualification. Preserve this
working finite-job path as a baseline; do not declare a broad editor rewrite or
switch candidates solely from the initial packaging failure.

No production workspace was opened, no legacy migration was performed, no commit
or publication was made, and no Claude Code review was claimed.
