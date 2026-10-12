"""Reproducible local D1 evidence; deliberately not clean-machine qualification."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import wave
import statistics
from uuid import uuid4

from mcp import ClientSession, StdioServerParameters, stdio_client
from nagiflow_d1.preview_client import PreviewClient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", required=True, type=Path)
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--playback", action="store_true")
    args = parser.parse_args()
    output, native, fixture = (
        p.resolve() for p in (args.output, args.native, args.fixture)
    )
    output.mkdir(parents=True, exist_ok=False)
    workspace = output / "工作空間"
    env = os.environ.copy()
    env.update(
        PYTHONIOENCODING="utf-8",
        QT_QPA_PLATFORM="offscreen",
        QT_QUICK_BACKEND="software",
        QT_QUICK_CONTROLS_STYLE="Basic",
    )
    if args.exe:
        base = [str(args.exe.resolve())]
        env.pop("PYTHONPATH", None)
        env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    else:
        base = [sys.executable, "-m", "nagiflow_d1"]
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent)
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    evidence = {
        "mode": "relocated-package" if args.exe else "source",
        "qualification": "local offscreen proof only",
    }
    ready = output / "ready.json"
    log = (output / "core.log").open("wb")
    core = subprocess.Popen(
        base
        + [
            "core",
            "--workspace",
            str(workspace),
            "--import-root",
            str(fixture),
            "--native",
            str(native),
            "--ready",
            str(ready),
        ],
        cwd=output,
        env=env,
        stdout=log,
        stderr=log,
        creationflags=flags,
    )

    def cli(operation, arguments=None, **context):
        request = {
            "request_id": uuid4().hex,
            "operation": operation,
            "arguments": arguments or {},
            **context,
        }
        started = time.monotonic()
        result = subprocess.run(
            base + ["command", "--workspace", str(workspace)],
            input=json.dumps(request),
            text=True,
            encoding="utf-8",
            capture_output=True,
            env=env,
            cwd=output,
            timeout=40,
            creationflags=flags,
        )
        if result.returncode:
            raise RuntimeError(f"{operation}: {result.stdout} {result.stderr}")
        response = json.loads(result.stdout)
        assert response["status"] == "ok", response
        evidence.setdefault("cli_timings_ms", []).append(
            {"operation": operation, "elapsed": (time.monotonic() - started) * 1000}
        )
        return response

    try:
        deadline = time.monotonic() + 30
        while not ready.exists():
            if core.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Core did not become ready; inspect core.log")
            time.sleep(0.1)
        ws = cli("workspace.describe")["result"]["workspace_id"]
        expected_modules = cli("module.list", workspace_id=ws)
        binding = expected_modules["result"]["modules"][0]["manifest"]["binding"]
        assert expected_modules["result"]["modules"][0]["ready"]
        assert expected_modules["result"]["modules"][0]["verified"] == []
        evidence["modules"] = expected_modules["result"]
        intent = uuid4().hex
        created = cli(
            "project.create",
            {"name": "同步專案"},
            workspace_id=ws,
            idempotency_key=intent,
        )
        project = created["result"]["project_id"]
        context = {"workspace_id": ws, "project_id": project}
        revision = 0
        layers = []
        for name, kind in [("sync-video.mkv", "video"), ("sync-audio.wav", "audio")]:
            imported = cli(
                "asset.import",
                {"path": str(fixture / name), "kind": kind},
                **context,
                expected_revision=revision,
                idempotency_key=uuid4().hex,
            )["result"]
            revision = imported["revision"]
            layers.append(
                {"asset_id": imported["asset_id"], "kind": kind, "duration": 120}
            )
        composition = {"duration": 120, "width": 320, "height": 180, "layers": layers}
        revision = cli(
            "composition.set",
            {"composition": composition},
            **context,
            expected_revision=revision,
            idempotency_key=uuid4().hex,
        )["result"]["revision"]
        expected_summary = cli("project.summary", **context)

        async def mcp_proof():
            params = StdioServerParameters(
                command=base[0],
                args=base[1:] + ["mcp", "--workspace", str(workspace)],
                env=env,
            )
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    listed = await session.list_tools()
                    tools = [tool.name for tool in listed.tools]
                    summary = await session.call_tool("project_summary", context)
                    retry = await session.call_tool(
                        "project_create",
                        {
                            "workspace_id": ws,
                            "name": "同步專案",
                            "idempotency_key": intent,
                        },
                    )
                    module_list = await session.call_tool(
                        "module_list", {"workspace_id": ws}
                    )
                    module_inspect = await session.call_tool(
                        "module_inspect", {"workspace_id": ws, "binding": binding}
                    )

                    def body(result):
                        data = result.model_dump(by_alias=True)
                        assert not data.get("isError"), data
                        structured = data.get("structuredContent")
                        return (
                            structured
                            if structured
                            else json.loads(data["content"][0]["text"])
                        )

                    assert body(summary) == expected_summary, body(summary)
                    assert body(retry) == created, body(retry)
                    assert body(module_list) == expected_modules, body(module_list)
                    assert (
                        body(module_inspect)["result"]["manifest"]["binding"] == binding
                    )
                    disabled = await session.call_tool(
                        "module_disable", {"workspace_id": ws, "binding": binding}
                    )
                    assert not body(disabled)["result"]["enabled"]
                    rejected = await session.call_tool(
                        "export_submit",
                        {
                            **context,
                            "expected_revision": revision,
                            "idempotency_key": "disabled-module-proof",
                        },
                    )
                    assert body(rejected)["error"]["code"] == "module_disabled"
                    probed = await session.call_tool(
                        "module_probe", {"workspace_id": ws, "binding": binding}
                    )
                    assert body(probed)["result"]["ready"]
                    enabled = await session.call_tool(
                        "module_enable", {"workspace_id": ws, "binding": binding}
                    )
                    assert body(enabled)["result"]["enabled"]
                    return {
                        "tools": tools,
                        "summary_matches_cli": True,
                        "same_intent_same_receipt": True,
                        "modules_match_cli": True,
                        "module_controls_validated": True,
                    }

        evidence["mcp"] = asyncio.run(mcp_proof())

        def wait_job(submitted):
            job_id = submitted["result"]["job_id"]
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                job = cli("job.inspect", {"job_id": job_id}, **context)["result"]
                if job["state"] == "succeeded":
                    return job["output"]
                if job["state"] in {"failed", "unknown", "blocked"}:
                    raise RuntimeError(str(job))
                time.sleep(0.15)
            raise TimeoutError(job_id)

        previews = {}
        for frame in (0, 1, 30):
            previews[frame] = wait_job(
                cli(
                    "preview.render_range",
                    {"start": frame, "end": frame + 1},
                    **context,
                    expected_revision=revision,
                    idempotency_key=uuid4().hex,
                )
            )
        exported = wait_job(
            cli(
                "export.submit",
                **context,
                expected_revision=revision,
                idempotency_key=uuid4().hex,
            )
        )
        decode = subprocess.run(
            [
                str(native / "ffmpeg.exe"),
                "-v",
                "error",
                "-i",
                exported["path"],
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgba",
                "-an",
                "pipe:1",
            ],
            capture_output=True,
            check=True,
            timeout=30,
            creationflags=flags,
        )
        frame_size = 320 * 180 * 4
        assert len(decode.stdout) == 120 * frame_size
        for frame, preview in previews.items():
            data = Path(preview["path"]).read_bytes()
            assert (
                data == decode.stdout[frame * frame_size : (frame + 1) * frame_size]
            ), frame
            assert data[:4] == (
                bytes([255] * 4) if frame in (0, 30) else bytes([0, 0, 0, 255])
            ), data[:4]
        evidence["media"] = {
            "preview_export_frames_identical": list(previews),
            "export": exported,
        }
        audio = subprocess.run(
            [
                str(native / "ffmpeg.exe"),
                "-v",
                "error",
                "-i",
                exported["path"],
                "-vn",
                "-f",
                "s16le",
                "-ac",
                "1",
                "-ar",
                "48000",
                "pipe:1",
            ],
            capture_output=True,
            check=True,
            timeout=30,
            creationflags=flags,
        ).stdout
        with wave.open(str(fixture / "sync-audio.wav"), "rb") as source:
            expected_audio = source.readframes(source.getnframes())
        assert audio == expected_audio, (
            "Export PCM differs from the pinned sync fixture"
        )
        evidence["media"]["audio_pcm_matches_fixture"] = True
        evidence["media"]["audio_samples"] = len(audio) // 2
        client = PreviewClient(workspace, ws, project, revision)
        latencies = []
        try:
            for frame in range(120):
                packet = client.frame(frame)
                assert (
                    packet["data"]
                    == decode.stdout[frame * frame_size : (frame + 1) * frame_size]
                ), frame
                assert (
                    packet["audio"] == expected_audio[frame * 3200 : (frame + 1) * 3200]
                ), frame
                latencies.append(packet["elapsed_ms"])
        finally:
            client.close()
        evidence["persistent_preview"] = {
            "frames_compared": 120,
            "video_audio_identical": True,
            "p95_roundtrip_ms": sorted(latencies)[113],
            "median_roundtrip_ms": statistics.median(latencies),
            "cold_first_ms": latencies[0],
        }
        ui = subprocess.run(
            base
            + [
                "desktop",
                "--workspace",
                str(workspace),
                "--project",
                project,
                "--frame",
                "0",
                "--self-test",
                str(output / "qt"),
            ],
            capture_output=True,
            env=env,
            cwd=output,
            timeout=50,
            creationflags=flags,
        )
        (output / "qt.log").write_bytes(ui.stdout + ui.stderr)
        if ui.returncode:
            raise RuntimeError("Qt self-test failed; inspect qt.log")
        evidence["qt"] = json.loads(
            (output / "qt/result.json").read_text(encoding="utf-8")
        )
        if args.playback:
            playback = subprocess.run(
                base
                + [
                    "desktop",
                    "--workspace",
                    str(workspace),
                    "--project",
                    project,
                    "--playback-test",
                    str(output / "playback"),
                ],
                capture_output=True,
                env=env,
                cwd=output,
                timeout=45,
                creationflags=flags,
            )
            (output / "playback.log").write_bytes(playback.stdout + playback.stderr)
            if playback.returncode:
                raise RuntimeError(
                    "Audio-clock playback proof failed; inspect playback.log"
                )
            evidence["playback"] = json.loads(
                (output / "playback/result.json").read_text(encoding="utf-8")
            )
        evidence["status"] = "passed"
    except BaseException as exc:
        evidence.update(status="failed", error=str(exc))
        raise
    finally:
        if core.poll() is None:
            try:
                subprocess.run(
                    base + ["stop", "--workspace", str(workspace)],
                    env=env,
                    cwd=output,
                    capture_output=True,
                    timeout=40,
                    creationflags=flags,
                )
                core.wait(timeout=40)
            except (OSError, subprocess.TimeoutExpired):
                core.kill()
                core.wait(timeout=10)
        log.close()
        evidence["core_exit"] = core.returncode
        (output / "evidence.json").write_text(
            json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(
        json.dumps(
            {"status": evidence["status"], "evidence": str(output / "evidence.json")}
        )
    )


if __name__ == "__main__":
    main()
