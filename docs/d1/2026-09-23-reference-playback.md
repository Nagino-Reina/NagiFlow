# D1 sustained playback and packaged subtitle proof

Date: 2026-09-23. These are same-host, offscreen, synthetic-media results. They
do not complete P01-P04 or qualify a distributable editor.
Host: Windows 11 Pro 10.0.26200, Intel Core i7-12700, 47.7 GiB visible RAM;
Python 3.12.13, PySide6 6.11.2, PyInstaller 6.22.3, and Shotcut 26.8.1 with
MLT 7.41.0. Source HEAD at start was `c5f413a` plus uncommitted D1 changes.

## Failure retained and diagnosis

The original source reference run at
`.logs/d1-proof/2026-09-23-reference-01/evidence.json` stopped near frame 5,006
after accumulating playback underruns. The proof process had not crashed. The
reference has a 1920x1080, 30 fps, ten-minute composition: 100 consecutive
video clips, two overlaid images, six audio tracks, a Traditional Chinese
caption, and 1,000 indexed assets. The original MLT XML made every consecutive
clip a separate tractor track. Local frame timing measurements found about
84 ms median at 1080p and 65 ms at 640x360. Combining consecutive,
non-overlapping same-kind clips into one playlist reduced those samples to
about 31 ms and 12 ms respectively. Sampled frame hashes at 0, 1, 30 and 89
matched the old compiler output.

The composition compiler now combines those clips while retaining separate
tracks for overlapping layers. Preview opening has an explicit `full` or
`proxy` quality contract; the reference uses a 640x360 proxy while its source
composition remains 1920x1080. The short mixed composition checks the
adjacent-clip boundary at frames 59, 60 and 61 and compares full-resolution
preview video/audio against export.

The first package built after this change failed the mixed preview/export
comparison only while the Chinese caption was active. Its native worker log
reported `libmltqt6.dll` load failure and the `qtext` filter missing. The
frozen PySide6 UI and MLT's Qt plugin had incompatible Qt DLL resolution in
one process. `build.ps1` now builds a separate `NagiFlowNativeWorker.exe` with
no bundled Qt DLLs, and the frozen core starts that executable for native
preview. The retained failing package is
`.logs/d1-package/2026-09-23-proxy-01/`; the corrected package is
`.logs/d1-package/2026-09-23-isolated-worker-01/`.

## Observed checks

| Run | Evidence | Result |
|---|---|---|
| Source mixed, 4 seconds | `.logs/d1-proof/2026-09-23-mixed-grouped-01/evidence.json` | Preview/export video and PCM audio matched; adjacent-clip boundary sampled. |
| Source reference, 10 minutes | `.logs/d1-proof/2026-09-23-reference-proxy-01/evidence.json` | 18,000 presented frames; 0 dropped; 0 underrun ticks; 300 resize/panel changes; 600 s audio clock; peak working set about 96 MiB. Cold seek 782 ms, warm seek p95 32 ms (60 samples), command acknowledgement p95 16 ms. |
| Isolated-worker package mixed, 4 seconds | `.logs/d1-proof/2026-09-23-package-mixed-isolated-01/evidence.json` | Preview/export video and PCM audio matched, including rendered Traditional Chinese caption; 120 played frames, 0 dropped or underrun ticks. |
| Final source mixed, 4 seconds | `.logs/d1-proof/2026-09-23-source-mixed-final-01/evidence.json` | Continuous preview/export and nine out-of-order video/PCM samples matched. |
| Final package mixed, 4 seconds | `.logs/d1-proof/2026-09-23-package-mixed-final-01/evidence.json` | Same comparisons passed; Qt offscreen window captured frame 50 with subtitle. |
| Final package core proof | `.logs/d1-proof/2026-09-23-package-core-final-01/evidence.json` | CLI/MCP, native preview/export and Qt inspection passed. |
| Final package mixed, 11 seeks | `.logs/d1-proof/2026-09-23-package-mixed-11seek-01/evidence.json` | All 120 sequential video/audio frames and 11 out-of-order samples matched export; four-second playback had no drops or underrun ticks. Includes Qt frame-50 screenshot and an MP4 viewing copy. |
| Final package reference, 10 minutes | `.logs/d1-proof/2026-09-23-package-reference-final-01/evidence.json` | 18,000 frames, zero dropped or underrun ticks, 300 resize/panel changes, 600,000,000 us processed audio; core exit 0. Cold seek 953 ms, warm seek p95 625 ms, command acknowledgement p95 16 ms. |

## Random seek follow-up

The first corrected package passed continuous playback but a new offscreen UI
capture at frame 50 showed the wrong source image. A fresh MLT tractor returned
its first decoded frame for a direct seek; seeking backward in the same tractor
could also retain stale state. Sequential preview/export checks had not covered
this. The failing case is retained under
`.logs/d1-proof/2026-09-23-package-mixed-randomseek-02/`.

The native worker now reopens its XML producer on discontinuous seeks and
decodes a lead-in before returning the requested frame. The lead-in starts at
least 30 frames earlier, or at the start of an active visual fade if earlier.
Identical unfiltered video trims share one source producer to reduce the cost
of reopening a reference composition. The final mixed proof checks eleven
out-of-order frames and their PCM segments against the export, including both
sides of a clip boundary and the audio fade-out. It also captures a real Qt
window at frame 50.
The final test package is
`.logs/d1-package/2026-09-23-random-seek-01/NagiFlowD1/`.

Correctness increases reference proxy seek time. The final source seek-only
run at `.logs/d1-proof/2026-09-23-source-reference-seek-shared-01/evidence.json`
measured cold seek 1,000 ms and warm p95 609 ms over 60 random positions;
command acknowledgement p95 stayed 16 ms. NF-22 proposes 300 ms warm proxy
seek. The final package measured warm p95 625 ms. This performance target is
currently unmet, and the sampled mixed
composition does not prove every possible fade or trim combination. Full P03
acceptance remains open.

The reference playback used `QAudioSink.processedUSecs` on the local Realtek
device with output muted. Its queue limits were three preview frames and three
pending video frames. This measures the desktop playback path under a local
offscreen session; it does not establish audible quality, physical display
presentation or high-DPI behavior. The package is also not a clean Windows
installation test. The reference proxy result does not establish 1080p
continuous preview throughput; export remains at composition resolution.

## Reproduction

Use new ignored output directories and the verified fixture under
`.logs/d1/2026-09-20-02-同步素材`. From the repository root:

```powershell
.\.logs\d1-env\Scripts\python.exe d1/media_proof.py mixed --exe .logs/d1-package/2026-09-23-isolated-worker-01/NagiFlowD1/NagiFlowD1.exe --native .logs/d1-package/2026-09-23-isolated-worker-01/NagiFlowD1/native/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-proof/new-package-mixed
.\.logs\d1-env\Scripts\python.exe d1/media_proof.py reference --exe .logs/d1-package/2026-09-23-isolated-worker-01/NagiFlowD1/NagiFlowD1.exe --native .logs/d1-package/2026-09-23-isolated-worker-01/NagiFlowD1/native/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-proof/new-package-reference
```

The generated evidence is ignored and host-local. Preserve failing runs for
comparison. Further D1 work needs physical display/audio/DPI and clean Windows
checks, followed by UI/core/worker crash and recovery injection.
