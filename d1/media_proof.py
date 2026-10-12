"""Mixed-media conformance and the NF-22 sustained reference workload."""

import argparse
from array import array
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
from uuid import uuid4
import wave

from nagiflow_d1.preview_client import PreviewClient
from nagiflow_d1.transport import call


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["mixed", "reference"])
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--seek-only", action="store_true")
    args = parser.parse_args()
    if args.seek_only and args.mode != "reference":
        parser.error("--seek-only applies only to the reference workload")
    output, native, fixture = [
        p.resolve() for p in (args.output, args.native, args.fixture)
    ]
    output.mkdir(parents=True, exist_ok=False)
    inputs = output / "inputs"
    inputs.mkdir()
    for name in (
        "sync-video.mkv",
        "sync-audio.wav",
        "still.ppm",
        "overlay.png",
        "variable-rate.mkv",
    ):
        shutil.copyfile(fixture / name, inputs / name)
    flags = subprocess.CREATE_NO_WINDOW
    reference = args.mode == "reference"
    if reference:
        subprocess.run(
            [
                str(native / "ffmpeg.exe"),
                "-v",
                "error",
                "-stream_loop",
                "-1",
                "-i",
                str(inputs / "sync-video.mkv"),
                "-t",
                "6",
                "-c:v",
                "ffv1",
                str(inputs / "proxy-six-seconds.mkv"),
            ],
            check=True,
            timeout=30,
            creationflags=flags,
        )
        second = array(
            "h",
            [
                int(12000 * math.sin(2 * math.pi * 440 * i / 48000)) if i < 1600 else 0
                for i in range(48000)
            ],
        )
        with wave.open(str(inputs / "ten-minutes.wav"), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(48000)
            for _ in range(600):
                wav.writeframesraw(second.tobytes())
    workspace = output / "工作空間"
    ready = output / "ready.json"
    base = (
        [str(args.exe.resolve())] if args.exe else [sys.executable, "-m", "nagiflow_d1"]
    )
    env = {
        **os.environ,
        "PYTHONPATH": str(Path(__file__).resolve().parent),
        "PYTHONIOENCODING": "utf-8",
        "QT_QPA_PLATFORM": "offscreen",
        "QT_QUICK_BACKEND": "software",
        "QT_QUICK_CONTROLS_STYLE": "Basic",
    }
    if args.exe:
        env.pop("PYTHONPATH", None)
        env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    report = {
        "mode": args.mode,
        "scope": "seek-only" if args.seek_only else "full",
        "status": "running",
    }
    log = (output / "core.log").open("wb")
    core = subprocess.Popen(
        base
        + [
            "core",
            "--workspace",
            str(workspace),
            "--import-root",
            str(inputs),
            "--native",
            str(native),
            "--ready",
            str(ready),
        ],
        env=env,
        cwd=output,
        stdout=log,
        stderr=log,
        creationflags=flags,
    )
    context = {}

    def command(operation, arguments=None, **extra):
        response = call(
            workspace,
            {
                "request_id": uuid4().hex,
                "operation": operation,
                "arguments": arguments or {},
                **context,
                **extra,
            },
        )
        if response["status"] != "ok":
            raise RuntimeError(str(response))
        return response["result"]

    try:
        deadline = time.monotonic() + 20
        while not ready.exists():
            if core.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Core startup failed")
            time.sleep(0.05)
        context["workspace_id"] = command("workspace.describe")["workspace_id"]
        context["project_id"] = command(
            "project.create",
            {"name": "混合媒體 / reference" if reference else "混合媒體 / conformance"},
            idempotency_key=uuid4().hex,
        )["project_id"]
        revision = 0
        assets = {}
        kinds = [
            ("proxy-six-seconds.mkv" if reference else "sync-video.mkv", "video"),
            ("ten-minutes.wav" if reference else "sync-audio.wav", "audio"),
            ("still.ppm", "image"),
            ("overlay.png", "image"),
        ]
        if not reference:
            kinds.append(("variable-rate.mkv", "video"))
        for name, kind in kinds:
            result = command(
                "asset.import",
                {"path": str(inputs / name), "kind": kind},
                expected_revision=revision,
                idempotency_key=uuid4().hex,
            )
            revision = result["revision"]
            assets[name] = result["asset_id"]
        if reference:
            for i in range(996):
                result = command(
                    "asset.import",
                    {"path": str(inputs / "overlay.png"), "kind": "image"},
                    expected_revision=revision,
                    idempotency_key=f"index-{i}",
                )
                revision = result["revision"]
            layers = [
                {
                    "asset_id": assets["proxy-six-seconds.mkv"],
                    "kind": "video",
                    "start": i * 180,
                    "duration": 180,
                }
                for i in range(100)
            ]
            layers += [
                {
                    "asset_id": assets["still.ppm"],
                    "kind": "image",
                    "duration": 18000,
                    "opacity": 0.08,
                },
                {
                    "asset_id": assets["overlay.png"],
                    "kind": "image",
                    "duration": 18000,
                    "opacity": 0.1,
                },
            ]
            layers += [
                {
                    "asset_id": assets["ten-minutes.wav"],
                    "kind": "audio",
                    "duration": 18000,
                    "gain_db": -18.0,
                }
                for _ in range(6)
            ]
            composition = {
                "width": 1920,
                "height": 1080,
                "duration": 18000,
                "layers": layers,
                "captions": [
                    {
                        "text": "NagiFlow 參考負載 · 1080p30",
                        "start": 0,
                        "duration": 18000,
                        "size": 48,
                    }
                ],
            }
        else:
            layers = [
                {
                    "asset_id": assets["sync-video.mkv"],
                    "kind": "video",
                    "duration": 60,
                },
                {
                    "asset_id": assets["sync-video.mkv"],
                    "kind": "video",
                    "start": 60,
                    "source_in": 60,
                    "duration": 60,
                },
                {
                    "asset_id": assets["still.ppm"],
                    "kind": "image",
                    "start": 10,
                    "duration": 30,
                    "opacity": 0.3,
                    "fade_in": 10,
                    "fade_out": 10,
                },
                {
                    "asset_id": assets["overlay.png"],
                    "kind": "image",
                    "start": 40,
                    "duration": 40,
                    "fade_in": 10,
                    "fade_out": 10,
                },
                {
                    "asset_id": assets["variable-rate.mkv"],
                    "kind": "video",
                    "start": 90,
                    "source_in": 15,
                    "duration": 30,
                },
                {
                    "asset_id": assets["sync-audio.wav"],
                    "kind": "audio",
                    "duration": 120,
                    "gain_db": -6.0,
                    "fade_in": 10,
                    "fade_out": 10,
                },
            ]
            composition = {
                "width": 320,
                "height": 180,
                "duration": 120,
                "layers": layers,
                "captions": [
                    {
                        "text": "你好，NagiFlow · 字幕測試",
                        "start": 15,
                        "duration": 75,
                        "size": 20,
                    }
                ],
            }
        revision = command(
            "composition.set",
            {"composition": composition},
            expected_revision=revision,
            idempotency_key=uuid4().hex,
        )["revision"]
        report["composition"] = composition
        report["indexed_assets"] = len(command("project.summary")["assets"])
        client = PreviewClient(
            workspace,
            context["workspace_id"],
            context["project_id"],
            revision,
            quality="proxy" if reference else "full",
        )
        try:
            if reference:
                seeks = []
                for frame in random.Random(17).sample(range(18000), 60):
                    packet = client.frame(frame)
                    seeks.append(packet["elapsed_ms"])
                report["seek"] = {
                    "cold_ms": seeks[0],
                    "warm_p95_ms": sorted(seeks[1:])[55],
                    "samples": len(seeks),
                }
                report["preview"] = packet["output"]
                acknowledgements = []
                for _ in range(60):
                    begin = time.monotonic()
                    command("project.summary")
                    acknowledgements.append((time.monotonic() - begin) * 1000)
                report["command_ack_p95_ms"] = sorted(acknowledgements)[56]
            else:
                job = command(
                    "export.submit",
                    expected_revision=revision,
                    idempotency_key=uuid4().hex,
                )["job_id"]
                deadline = time.monotonic() + 90
                while True:
                    state = command("job.inspect", {"job_id": job})
                    if state["state"] == "succeeded":
                        break
                    if (
                        state["state"] in ("failed", "unknown")
                        or time.monotonic() > deadline
                    ):
                        raise RuntimeError(str(state))
                    time.sleep(0.1)
                video = subprocess.run(
                    [
                        str(native / "ffmpeg.exe"),
                        "-v",
                        "error",
                        "-i",
                        state["output"]["path"],
                        "-an",
                        "-f",
                        "rawvideo",
                        "-pix_fmt",
                        "rgba",
                        "pipe:1",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=30,
                    creationflags=flags,
                ).stdout
                audio = subprocess.run(
                    [
                        str(native / "ffmpeg.exe"),
                        "-v",
                        "error",
                        "-i",
                        state["output"]["path"],
                        "-vn",
                        "-f",
                        "s16le",
                        "-ac",
                        "1",
                        "-ar",
                        "48000",
                        "pipe:1",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=30,
                    creationflags=flags,
                ).stdout
                differences = []
                audio_differences = []
                for frame in range(120):
                    packet = client.frame(frame)
                    expected = video[frame * 230400 : (frame + 1) * 230400]
                    if packet["data"] != expected:
                        differences.append(frame)
                    if packet["audio"] != audio[frame * 3200 : (frame + 1) * 3200]:
                        audio_differences.append(frame)
                    if frame in (0, 14, 20, 50, 59, 60, 61, 75, 85, 100, 115):
                        (output / f"frame-{frame}.rgba").write_bytes(packet["data"])
                report["video_differences"] = differences
                report["audio_differences"] = audio_differences
                report["preview"] = packet["output"]
                assert not differences and not audio_differences, report
                subprocess.run(
                    [
                        str(native / "ffmpeg.exe"),
                        "-v",
                        "error",
                        "-f",
                        "rawvideo",
                        "-pixel_format",
                        "rgba",
                        "-video_size",
                        "320x180",
                        "-i",
                        str(output / "frame-50.rgba"),
                        "-frames:v",
                        "1",
                        str(output / "mixed-frame.png"),
                    ],
                    check=True,
                    timeout=20,
                    creationflags=flags,
                )
        finally:
            client.close()
        if not reference:
            fresh = PreviewClient(
                workspace,
                context["workspace_id"],
                context["project_id"],
                revision,
                quality="full",
            )
            try:
                report["random_seek_video_differences"] = []
                report["random_seek_audio_differences"] = []
                for index in (50, 20, 75, 59, 60, 61, 100, 14, 115, 85, 0):
                    packet = fresh.frame(index)
                    if packet["data"] != (output / f"frame-{index}.rgba").read_bytes():
                        report["random_seek_video_differences"].append(index)
                    if packet["audio"] != audio[index * 3200 : (index + 1) * 3200]:
                        report["random_seek_audio_differences"].append(index)
                assert not report["random_seek_video_differences"], report
                assert not report["random_seek_audio_differences"], report
            finally:
                fresh.close()
        (output / "evidence.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        if not reference:
            ui_frame = subprocess.run(
                base
                + [
                    "desktop",
                    "--workspace",
                    str(workspace),
                    "--project",
                    context["project_id"],
                    "--frame",
                    "50",
                    "--self-test",
                    str(output / "ui-frame-50"),
                ],
                env=env,
                cwd=output,
                capture_output=True,
                timeout=45,
                creationflags=flags,
            )
            (output / "ui-frame-50.log").write_bytes(ui_frame.stdout + ui_frame.stderr)
            if ui_frame.returncode:
                raise RuntimeError("UI frame capture failed; inspect ui-frame-50.log")
            report["ui_frame_50"] = json.loads(
                (output / "ui-frame-50/result.json").read_text(encoding="utf-8")
            )
        if not args.seek_only:
            ui = subprocess.run(
                base
                + [
                    "desktop",
                    "--workspace",
                    str(workspace),
                    "--project",
                    context["project_id"],
                    "--playback-test",
                    str(output / "playback"),
                ],
                env=env,
                cwd=output,
                capture_output=True,
                timeout=650 if reference else 45,
                creationflags=flags,
            )
            (output / "playback.log").write_bytes(ui.stdout + ui.stderr)
            if ui.returncode:
                raise RuntimeError("Playback failed; inspect playback.log")
            report["playback"] = json.loads(
                (output / "playback/result.json").read_text(encoding="utf-8")
            )
        report["status"] = "passed"
    except BaseException as exc:
        report.update(status="failed", error=str(exc))
        raise
    finally:
        if core.poll() is None:
            try:
                call(workspace, {"control": "shutdown"})
                core.wait(timeout=40)
            except (OSError, ValueError, TimeoutError, subprocess.TimeoutExpired):
                core.kill()
                core.wait(timeout=5)
        log.close()
        report["core_exit"] = core.returncode
        (output / "evidence.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(
        json.dumps(
            {"status": report["status"], "evidence": str(output / "evidence.json")}
        )
    )


if __name__ == "__main__":
    main()
