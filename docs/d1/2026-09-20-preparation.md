# D1-01 preparation evidence

Date: 2026-09-20. Contributor: Codex. Result: preparation passed;
**no P01-P04 or AU architecture gate passed**.

## Source and environment

- Starting HEAD: `c5f413a`; this tool and guidance are uncommitted additions to
  the already modified design baseline. No application implementation changed.
- Final generator: `tools/d1_probe.py`, SHA-256
  `5fd01e0062f9a297b2f5d7080846cf9ea56e4432178151ce3ee3d4d2f70f911b`.
- Windows 11 AMD64; 20 logical CPUs reported. GPU/driver/RAM were not measured.
- Existing backend Python 3.12.13; Ruff 0.15.15; FFmpeg/ffprobe 8.1.1 full build
  from the user's existing WinGet installation. No new packages installed.
- PySide6 and MCP distribution metadata absent in the inspected environment;
  MLT Python bindings absent in the earlier module lookup; melt absent from PATH.
  This is availability evidence, not a failed Qt/MLT integration.

## Commands and observations

Historical commands from the repository root, using the now-retired backend
environment. Use NF-24 for current reproduction with `.logs/d1-env`:

```powershell
.\backend\.venv\Scripts\python.exe tools/d1_probe.py environment
.\backend\.venv\Scripts\python.exe tools/d1_probe.py fixtures --output '.logs/d1/2026-09-20-02-同步素材'
.\backend\.venv\Scripts\python.exe -m ruff check tools/d1_probe.py
.\backend\.venv\Scripts\python.exe -m ruff format --check tools/d1_probe.py
```

All returned exit 0. Reproduction needs a new output directory; the tool refuses
existing paths. See [NF-24](../24-d1-execution-plan.md) for a timestamped command.

| Check | Actual observation |
|---|---|
| Decoded constant-rate video | 120 frames, 320x180 source, 30 fps, four seconds |
| Flash frame indices | 0, 30, 60, 90 |
| PCM pulse frame indices | 0, 30, 60, 90; mono 16-bit 48 kHz; 192,000 samples |
| Maximum timestamp quantization error | 0.00033333333333351867 seconds; within 1 ms fixture bound |
| VFR source | 108 frames; positive intervals 0.033, 0.034, 0.066, 0.067 seconds |
| PNG transparency | Decoded 16x16 RGBA; all alpha samples 128 |
| CJK path | Generation/probing succeeded in the shown output directory |
| Subtitle fixture | UTF-8 Traditional Chinese/English; rendering not tested |
| Existing output directory | Exit 2, structured failure; all prior file hashes unchanged |
| Deliberately missing FFmpeg | Exit 2, structured failure; destination not created |
| Ruff | Check and format check passed |

The two negative cases were run against the first pack at
`.logs/d1/2026-09-20-01-同步素材`, before adding the explicit CFR timestamp check.
No overwrite/failure-path implementation changed afterward. Their invocation forms:

```powershell
.\backend\.venv\Scripts\python.exe tools/d1_probe.py fixtures --output '.logs/d1/2026-09-20-01-同步素材'
.\backend\.venv\Scripts\python.exe tools/d1_probe.py --ffmpeg nagiflow-deliberately-missing-ffmpeg fixtures --output '.logs/d1/must-not-exist'
```

A subprocess assertion harness checked exit codes/JSON, compared every existing
file hash before/after, and asserted that `must-not-exist` was not created.

## Retained artifact identity

Final local manifest: `.logs/d1/2026-09-20-02-同步素材/manifest.json`.
Manifest SHA-256: `519bc6bdf2febf90256399e3d4b56225339cacb2bd12b858e9155923c199fef3`.
The manifest contains per-file hashes, stream metadata, commands and tool versions.

| Artifact | SHA-256 |
|---|---|
| sync-audio.wav | `1eb68b2338e92f44a9dae558d3860a2a845e78e623657171fc634cfd4397c669` |
| sync-video.mkv | `c45aaa54337916ec9ba73a664cb06863e0b3bb41189992c453af8f6df286135d` |
| variable-rate.mkv | `050e9316c6c10fdcdedde292597ab322f4b9beca37a29a766061569fb1d49135` |
| overlay.png | `1e604983a24cc8d560c8a8de54e2fdf7f65ea64508bf12943e741b1f7ea7bab2` |

Container metadata can make separate encodes byte-different even with the same
decoded content. These hashes identify this pack; they are not universal expected
hashes for all future runs. Generated artifacts remain ignored; this compact record
and the generator are reviewable source artifacts.

## Limits and next proof

This is a small technical input pack, not NF-22's 10-minute/100-clip workload.
No native composition, font/color conformance, packaged clean-machine startup,
Qt presentation, IPC, MCP parity, durable jobs, crash recovery or artistic quality
was validated. Next: D1-02 Qt/MLT build/presentation proof, using this fixed pack.

The tool checks real decoded data rather than assuming an encoder exit code means
correct media. It does not replace the common application core or implement its API.
