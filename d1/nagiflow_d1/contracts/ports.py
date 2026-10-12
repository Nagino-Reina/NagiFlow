"""Structural ports implemented by the platform and curated media modules."""

from pathlib import Path
from typing import Protocol

from .media import (
    ArtifactResult,
    AssetReference,
    FrameDescriptor,
    ModuleManifest,
    ProbeReport,
    RenderRequest,
)


class AssetAccess(Protocol):
    def read(self, asset_id: str) -> AssetReference: ...


class OwnedProcess(Protocol):
    def poll(self) -> int | None: ...
    def kill(self) -> None: ...


class ExecutionControl(Protocol):
    @property
    def cancel_requested(self) -> bool: ...

    def track_process(self, process: OwnedProcess) -> None: ...


class PreviewHandle(Protocol):
    def frame(self, position: int) -> FrameDescriptor: ...
    def release(self, token: str) -> dict: ...
    def close(self) -> None: ...


class FiniteExecutor(Protocol):
    def execute(
        self,
        request: RenderRequest,
        assets: AssetAccess,
        output_dir: Path,
        control: ExecutionControl,
    ) -> ArtifactResult: ...


class PreviewBackend(Protocol):
    def open_preview(
        self, request: RenderRequest, assets: AssetAccess, output_dir: Path
    ) -> PreviewHandle: ...


class MediaBackend(FiniteExecutor, PreviewBackend, Protocol):
    @property
    def manifest(self) -> ModuleManifest: ...

    def probe(self) -> ProbeReport: ...
