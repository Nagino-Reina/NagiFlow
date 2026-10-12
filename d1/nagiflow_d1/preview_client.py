"""Shared session client; frame bytes travel through bounded mapped slots."""

import mmap
from pathlib import Path
import time
from uuid import uuid4

from .transport import call


class PreviewClient:
    def __init__(
        self,
        workspace: Path,
        workspace_id: str,
        project_id: str,
        revision: int,
        quality: str = "full",
    ):
        self.workspace = workspace
        self.context = {"workspace_id": workspace_id, "project_id": project_id}
        opened = self.command(
            "preview.open",
            {"quality": quality},
            expected_revision=revision,
            idempotency_key=uuid4().hex,
        )
        self.session_id = opened["session_id"]
        self.duration = opened["duration"]
        self.quality = quality

    def command(self, operation, arguments=None, **extra):
        response = call(
            self.workspace,
            {
                "request_id": uuid4().hex,
                "operation": operation,
                "arguments": arguments or {},
                **self.context,
                **extra,
            },
        )
        if response["status"] != "ok":
            raise RuntimeError(str(response["error"]))
        return response["result"]

    def frame(self, frame: int):
        start = time.monotonic()
        descriptor = self.command(
            "preview.frame", {"session_id": self.session_id, "frame": frame}
        )
        try:
            with (
                Path(descriptor["buffer"]).open("rb") as file,
                mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as shared,
            ):
                offset, size = descriptor["offset"], descriptor["video_bytes"]
                video = shared[offset : offset + size]
                audio = shared[
                    offset + size : offset + size + descriptor["audio_bytes"]
                ]
        finally:
            self.command(
                "preview.release",
                {"session_id": self.session_id, "token": descriptor["token"]},
            )
        return {
            "frame": frame,
            "data": video,
            "audio": audio,
            "output": {
                "width": descriptor["width"],
                "height": descriptor["height"],
                "bytes": size,
                "quality": descriptor["quality"],
            },
            "elapsed_ms": (time.monotonic() - start) * 1000,
        }

    def close(self):
        self.command("preview.close", {"session_id": self.session_id})
