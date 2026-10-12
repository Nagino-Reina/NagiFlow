"""Provider-independent bounded preview orchestration."""

from dataclasses import dataclass
from pathlib import Path
import time

from .assets import SnapshotAssetAccess
from .contracts.composition import preview_dimensions
from .contracts.errors import CommandError
from .contracts.media import (
    FrameDescriptor,
    MediaSnapshot,
    RenderRequest,
    ReleaseResult,
)
from .contracts.ports import PreviewHandle
from .modules import ModuleRegistry


@dataclass
class ActivePreview:
    handle: PreviewHandle
    request: RenderRequest
    directory: Path
    last_access: float


class Sessions:
    def __init__(self, workspace: Path, modules: ModuleRegistry):
        self.workspace = workspace
        self.modules = modules
        self.active: dict[str, ActivePreview] = {}

    def frame(self, row, position):
        identifier = row["id"]
        if identifier not in self.active:
            if len(self.active) >= 2:
                raise CommandError(
                    "preview_capacity", "Close an active preview before opening another"
                )
            snapshot = MediaSnapshot.model_validate_json(row["snapshot"])
            request = RenderRequest.from_snapshot(snapshot, identifier)
            if not 0 <= position < request.composition.duration:
                raise CommandError(
                    "invalid_frame", "Frame is outside the pinned composition"
                )
            module = self.modules.resolve_pinned(
                snapshot.module_binding, "preview.open"
            )
            inputs = SnapshotAssetAccess(self.workspace, snapshot)
            inputs.validate_inputs()
            directory = self.workspace / "preview" / identifier
            handle = module.open_preview(
                request.model_copy(deep=True), inputs, directory
            )
            self.active[identifier] = ActivePreview(
                handle, request, directory, time.monotonic()
            )
        session = self.active[identifier]
        if not 0 <= position < session.request.composition.duration:
            raise CommandError(
                "invalid_frame", "Frame is outside the pinned composition"
            )
        descriptor = FrameDescriptor.model_validate(session.handle.frame(position))
        width, height = preview_dimensions(
            session.request.composition, session.request.quality
        )
        if (
            descriptor.frame,
            descriptor.width,
            descriptor.height,
            descriptor.quality,
        ) != (position, width, height, session.request.quality):
            raise CommandError(
                "invalid_output", "Preview descriptor differs from its request"
            )
        buffer = Path(descriptor.buffer).resolve(strict=True)
        maximum = (width * height * 4 + 3200) * 3
        if (
            buffer.parent != session.directory.resolve()
            or not buffer.is_file()
            or not (
                descriptor.offset + descriptor.video_bytes + descriptor.audio_bytes
                <= buffer.stat().st_size
                <= maximum
            )
        ):
            raise CommandError(
                "invalid_output", "Preview buffer violates the granted bounded bridge"
            )
        session.last_access = time.monotonic()
        return descriptor.model_dump(exclude_none=True)

    def release(self, identifier, token):
        if identifier not in self.active:
            return {"released": True, "slots_in_use": 0}
        session = self.active[identifier]
        session.last_access = time.monotonic()
        try:
            return ReleaseResult.model_validate(
                session.handle.release(token)
            ).model_dump()
        except ValueError as exc:
            raise CommandError(
                "invalid_output", "Invalid preview release report"
            ) from exc

    def heartbeat(self, identifier):
        if identifier in self.active:
            self.active[identifier].last_access = time.monotonic()
        return {"alive": True, "idle_timeout_seconds": 15}

    def close(self, identifier):
        session = self.active.pop(identifier, None)
        if session:
            session.handle.close()
        return {"closed": True}

    def stop(self):
        for identifier in list(self.active):
            self.close(identifier)

    def expire_idle(self):
        expired = [
            identifier
            for identifier, session in self.active.items()
            if time.monotonic() - session.last_access > 15
        ]
        for identifier in expired:
            self.close(identifier)
        return expired
