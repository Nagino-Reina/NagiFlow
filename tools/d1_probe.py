"""D1 preparation: inspect dependencies and generate/verify synthetic media.

Standard library only; never imports the app or opens its workspace. This tool
does not implement the product API and cannot pass P01-P04 architecture gates.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

SCHEMA_VERSION = 1
FPS = 30
SECONDS = 4
SAMPLE_RATE = 48_000
SIZE = (320, 180)


def run(args: list[str]) -> bytes:
    result = subprocess.run(
        args,
        capture_output=True,
        timeout=60,
        check=False,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace")[-3000:]
        raise RuntimeError(f"{Path(args[0]).name} exited {result.returncode}: {detail}")
    return result.stdout


def executable(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        raise FileNotFoundError(f"Executable unavailable: {name}")
    return str(Path(found).resolve())


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def environment(ffmpeg: str, ffprobe: str) -> dict:
    packages = {}
    for name in ("PySide6", "mcp", "pytest", "ruff"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    binaries = {}
    for label, name in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe), ("melt", "melt")):
        path = shutil.which(name)
        entry = {"path": path, "status": "not_found" if path is None else "found"}
        if path is not None:
            try:
                entry["version"] = (
                    run([path, "-version"])
                    .decode("utf-8", errors="replace")
                    .splitlines()[0]
                )
                entry["status"] = "version_command_passed"
            except (
                OSError,
                RuntimeError,
                subprocess.TimeoutExpired,
                IndexError,
            ) as exc:
                entry["status"] = "version_command_failed"
                entry["error"] = str(exc)
        binaries[label] = entry
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "d1_environment_discovery",
        "python": {"version": platform.python_version(), "executable": sys.executable},
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "logical_cpus": os.cpu_count(),
        },
        "packages": packages,
        "binaries": binaries,
        "generator_sha256": sha256(Path(__file__)),
        "architecture_gates_passed": [],
        "limitations": [
            "Package metadata and executable discovery are not integration tests.",
            "MLT may exist outside PATH; no claim of machine-wide absence.",
            "No GPU, GUI, packaging, IPC or crash-recovery proof was executed.",
        ],
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def make_audio(path: Path) -> None:
    # One frame of 1 kHz tone every second, silence otherwise. Pack little endian
    # explicitly so fixture generation does not depend on native array byte order.
    samples = [
        int(8192 * math.sin(2 * math.pi * 1000 * i / SAMPLE_RATE))
        if i % SAMPLE_RATE < SAMPLE_RATE // FPS
        else 0
        for i in range(SAMPLE_RATE * SECONDS)
    ]
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, SAMPLE_RATE, len(samples), "NONE", "not compressed"))
        audio.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def audio_markers(path: Path) -> list[int]:
    with wave.open(str(path), "rb") as audio:
        require(
            audio.getparams()[:4] == (1, 2, SAMPLE_RATE, SAMPLE_RATE * SECONDS),
            "Audio channel/width/rate/sample count differs from fixture contract",
        )
        data = audio.readframes(audio.getnframes())
    samples = struct.unpack(f"<{len(data) // 2}h", data)
    per_frame = SAMPLE_RATE // FPS
    return [
        i
        for i in range(FPS * SECONDS)
        if max(abs(x) for x in samples[i * per_frame : (i + 1) * per_frame]) > 4000
    ]


def fixtures(output: Path, ffmpeg_name: str, ffprobe_name: str) -> dict:
    ffmpeg, ffprobe = executable(ffmpeg_name), executable(ffprobe_name)
    evidence = environment(ffmpeg, ffprobe)
    require(
        all(
            evidence["binaries"][name]["status"] == "version_command_passed"
            for name in ("ffmpeg", "ffprobe")
        ),
        "Media tool version check failed",
    )
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    commands: list[list[str]] = []

    def media(*args: str) -> bytes:
        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-n",
            *args,
        ]
        commands.append(command)
        return run(command)

    def probe(path: Path, *args: str) -> dict:
        command = [ffprobe, "-v", "error", *args, "-of", "json", str(path)]
        commands.append(command)
        return json.loads(run(command))

    try:
        audio = output / "sync-audio.wav"
        video = output / "sync-video.mkv"
        vfr = output / "variable-rate.mkv"
        make_audio(audio)
        media(
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s=320x180:r={FPS}:d={SECONDS}",
            "-vf",
            "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='eq(mod(n,30),0)'",
            "-c:v",
            "ffv1",
            "-level",
            "3",
            "-pix_fmt",
            "yuv420p",
            str(video),
        )
        media(
            "-i",
            str(video),
            "-vf",
            "select='not(eq(mod(n,10),1))'",
            "-fps_mode",
            "vfr",
            "-c:v",
            "ffv1",
            "-level",
            "3",
            str(vfr),
        )
        still = output / "still.ppm"
        width, height = SIZE
        still.write_bytes(
            f"P6\n{width} {height}\n255\n".encode("ascii")
            + bytes((32, 128, 224)) * width * height
        )
        # RGBA PAM avoids relying on installed image libraries to create the input.
        pam = output / "overlay-source.pam"
        pam.write_bytes(
            b"P7\nWIDTH 16\nHEIGHT 16\nDEPTH 4\nMAXVAL 255\n"
            b"TUPLTYPE RGB_ALPHA\nENDHDR\n" + bytes((255, 0, 0, 128)) * 256
        )
        overlay = output / "overlay.png"
        media("-i", str(pam), "-frames:v", "1", str(overlay))
        subtitles = output / "captions-字幕.srt"
        subtitles.write_text(
            "1\n00:00:00,000 --> 00:00:02,000\nNagiFlow 同步測試\n\n"
            "2\n00:00:02,000 --> 00:00:04,000\nFrame / 音訊\n",
            encoding="utf-8",
        )
        # Decode actual files. Do not infer correctness just from FFmpeg exit 0.
        pixels = media(
            "-i",
            str(video),
            "-vf",
            "scale=1:1",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "pipe:1",
        )
        require(len(pixels) == FPS * SECONDS, "Decoded frame count differs")
        video_marks = [i for i, value in enumerate(pixels) if value > 200]
        audio_marks = audio_markers(audio)
        expected_marks = list(range(0, FPS * SECONDS, FPS))
        require(video_marks == audio_marks == expected_marks, "A/V marker mismatch")
        cfr_frames = probe(
            video,
            "-select_streams",
            "v:0",
            "-show_entries",
            "frame=best_effort_timestamp_time",
        )["frames"]
        cfr_times = [float(frame["best_effort_timestamp_time"]) for frame in cfr_frames]
        require(len(cfr_times) == FPS * SECONDS, "CFR timestamp count differs")
        max_timestamp_error = max(abs(t - i / FPS) for i, t in enumerate(cfr_times))
        require(
            max_timestamp_error <= 0.001,
            "CFR timestamps drift beyond container precision",
        )
        alpha = media(
            "-i", str(overlay), "-pix_fmt", "rgba", "-f", "rawvideo", "pipe:1"
        )
        require(
            len(alpha) == 16 * 16 * 4 and set(alpha[3::4]) == {128},
            "Transparent overlay alpha differs",
        )
        frame_data = probe(
            vfr,
            "-select_streams",
            "v:0",
            "-show_entries",
            "frame=best_effort_timestamp_time",
        )
        timestamps = [
            float(frame["best_effort_timestamp_time"]) for frame in frame_data["frames"]
        ]
        intervals = [round(b - a, 3) for a, b in zip(timestamps, timestamps[1:])]
        require(
            len(timestamps) == 108
            and min(intervals) > 0
            and max(intervals) - min(intervals) > 0.02,
            "VFR timestamps differ",
        )
        paths = [audio, video, vfr, still, pam, overlay, subtitles]
        artifacts = []
        for path in paths:
            artifact = {
                "path": path.name,
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            }
            if path.suffix not in {".srt"}:
                artifact["probe"] = probe(
                    path,
                    "-show_entries",
                    "stream=codec_name,codec_type,width,height,pix_fmt,"
                    "sample_rate,channels,r_frame_rate,avg_frame_rate:"
                    "format=duration",
                )
            artifacts.append(artifact)
        result = {
            "schema_version": SCHEMA_VERSION,
            "kind": "d1_synthetic_fixture_pack",
            "status": "verified",
            "environment": evidence,
            "fixture": {
                "seconds": SECONDS,
                "fps": FPS,
                "sample_rate": SAMPLE_RATE,
                "dimensions": list(SIZE),
            },
            "checks": {
                "decoded_video_frames": len(pixels),
                "max_cfr_timestamp_error_seconds": max_timestamp_error,
                "video_marker_frames": video_marks,
                "audio_marker_frames": audio_marks,
                "overlay_alpha": 128,
                "vfr_frames": len(timestamps),
                "vfr_intervals_seconds": sorted(set(intervals)),
            },
            "artifacts": artifacts,
            "commands": commands,
            "architecture_gates_passed": [],
            "limitations": [
                "Small fixture only, not the NF-22 workload.",
                "No native composition, font rendering, UI or export conformance tested.",
            ],
        }
        (output / "manifest.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return {
            "status": "verified",
            "manifest": str(output / "manifest.json"),
            "checks": result["checks"],
            "architecture_gates_passed": [],
        }
    except Exception as exc:
        # Retain partial evidence for diagnosis; never label an incomplete pack ready.
        (output / "failure.json").write_text(
            json.dumps(
                {"status": "failed", "error": str(exc), "commands": commands}, indent=2
            )
            + "\n",
            encoding="utf-8",
        )
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("environment", help="Report availability, not integration success")
    create = sub.add_parser(
        "fixtures", help="Generate and decode-check synthetic inputs"
    )
    create.add_argument(
        "--output", type=Path, required=True, help="New output directory only"
    )
    args = parser.parse_args()
    try:
        result = (
            environment(args.ffmpeg, args.ffprobe)
            if args.operation == "environment"
            else fixtures(args.output, args.ffmpeg, args.ffprobe)
        )
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
