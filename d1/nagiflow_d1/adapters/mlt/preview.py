"""MLT preview handle; no workspace database or UI dependency."""

from __future__ import annotations

import json
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
from uuid import uuid4

from ...contracts.composition import preview_dimensions
from ...contracts.media import FrameDescriptor, RenderRequest
from ...contracts.ports import AssetAccess
from .compiler import compile_mlt
from ...contracts.errors import CommandError
from ...native import runtime_env, contain

SLOTS = 3


class Session:
    def __init__(
        self, runtime: Path, folder: Path, request: RenderRequest, assets: AssetAccess
    ):
        self.composition = request.composition
        self.quality = request.quality
        self.width, self.height = preview_dimensions(self.composition, self.quality)
        sources = {
            layer.asset_id: Path(assets.read(layer.asset_id).path)
            for layer in self.composition.layers
        }
        folder.mkdir(parents=True, exist_ok=False)
        self.folder = folder
        self.buffer = folder / "frames.bin"
        self.frame_bytes = self.width * self.height * 4
        self.slot_bytes = self.frame_bytes + 3200
        with self.buffer.open("xb") as stream:
            stream.truncate(self.slot_bytes * SLOTS)
        xml = folder / "composition.mlt"
        compile_mlt(
            self.composition,
            sources,
            xml,
            preview_size=(self.width, self.height),
        )
        if getattr(sys, "frozen", False):
            worker = (
                Path(sys.executable).resolve().parent
                / "native-worker"
                / "NagiFlowNativeWorker.exe"
            )
            if not worker.is_file():
                raise RuntimeError("Packaged native preview worker is missing")
            base = [str(worker)]
        else:
            base = [sys.executable, "-m", "nagiflow_d1", "native-worker"]
        env = runtime_env(runtime)
        env["PYTHONIOENCODING"] = "utf-8"
        env["MLT_DATA"] = str(runtime / "share/mlt")
        if getattr(sys, "frozen", False):
            env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        else:
            env["PYTHONPATH"] = str(Path(__file__).resolve().parents[3])
        self.log = (folder / "worker.log").open("wb")
        self.process = subprocess.Popen(
            base
            + [
                "--native",
                str(runtime),
                "--xml",
                str(xml),
                "--buffer",
                str(self.buffer),
            ],
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.log,
            text=True,
            encoding="utf-8",
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        contain(self.process)
        self.responses = queue.Queue(maxsize=2)
        self.reader = threading.Thread(target=self.read_responses, daemon=True)
        self.reader.start()
        self.tokens = {}
        self.last_access = time.monotonic()
        try:
            ready = self.receive()
            if not ready.get("ready") or (ready.get("width"), ready.get("height")) != (
                self.width,
                self.height,
            ):
                raise RuntimeError("Native session did not initialize")
        except BaseException:
            self.close()
            raise

    def read_responses(self):
        try:
            for line in self.process.stdout:
                self.responses.put(json.loads(line), timeout=2)
        except (ValueError, queue.Full):
            pass
        finally:
            try:
                self.responses.put({"error": "Native worker ended"}, timeout=2)
            except queue.Full:
                pass

    def receive(self):
        try:
            result = self.responses.get(timeout=20)
        except queue.Empty:
            self.process.kill()
            raise TimeoutError("Native session timed out") from None
        if "error" in result:
            raise RuntimeError(result["error"])
        return result

    def frame(self, position: int):
        if not 0 <= position < self.composition.duration:
            raise CommandError(
                "invalid_frame", "Frame is outside the pinned composition"
            )
        if len(self.tokens) == SLOTS:
            raise CommandError(
                "preview_backpressure",
                "Release a frame token before requesting another",
            )
        slot = next(n for n in range(SLOTS) if n not in self.tokens.values())
        started = time.monotonic()
        warmup_from = max(0, position - 30)
        for layer in self.composition.layers:
            if (
                layer.kind != "audio"
                and (layer.fade_in or layer.fade_out)
                and layer.start <= position < layer.start + layer.duration
            ):
                warmup_from = min(warmup_from, layer.start)
        self.process.stdin.write(
            json.dumps({"frame": position, "slot": slot, "warmup_from": warmup_from})
            + "\n"
        )
        self.process.stdin.flush()
        result = self.receive()
        if (
            result.get("frame") != position
            or result.get("video_bytes") != self.frame_bytes
            or result.get("audio_bytes") != 3200
        ):
            raise RuntimeError("Native frame response violated the bridge contract")
        token = uuid4().hex
        self.tokens[token] = slot
        self.last_access = time.monotonic()
        return FrameDescriptor.model_validate(
            {
                "frame": position,
                "buffer": str(self.buffer),
                "offset": slot * self.slot_bytes,
                "video_bytes": self.frame_bytes,
                "audio_bytes": 3200,
                "width": self.width,
                "height": self.height,
                "quality": self.quality,
                "token": token,
                "slots_in_use": len(self.tokens),
                "elapsed_ms": (time.monotonic() - started) * 1000,
                "worker_pid": self.process.pid,
            }
        )

    def release(self, token: str):
        self.tokens.pop(token, None)
        self.last_access = time.monotonic()
        return {"released": True, "slots_in_use": len(self.tokens)}

    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.write('{"close":true}\n')
                self.process.stdin.flush()
                self.process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                self.process.kill()
                self.process.wait(timeout=5)
        self.process.stdin.close()
        self.process.stdout.close()
        self.log.close()
        try:
            self.buffer.unlink(missing_ok=True)
        except PermissionError:
            pass  # A still-mapped client owns its handle; never truncate live bytes.
