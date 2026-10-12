"""Strict wire models for the bounded D1 media contract, major version 1."""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from .composition import Composition, StrictModel

MediaOperation = Literal["export.submit", "preview.render_range", "preview.open"]


class FrozenModel(StrictModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, revalidate_instances="always"
    )


class ModuleBinding(FrozenModel):
    module_id: str = Field(min_length=1, max_length=128, pattern=r"^[a-z][a-z0-9_.-]+$")
    module_version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    contract_major: int = Field(ge=1)
    environment_id: str = Field(min_length=1, max_length=256)


class ModuleManifest(FrozenModel):
    binding: ModuleBinding
    family: Literal["media"] = "media"
    operations: tuple[MediaOperation, ...] = Field(min_length=1)
    execution_mode: Literal["managed_process", "test_only"]
    cancellation: Literal["owned_shutdown_only", "unsupported"] = "unsupported"
    checkpoint: Literal[False] = False
    reconciliation: Literal["host_completion_manifest"] = "host_completion_manifest"

    @model_validator(mode="after")
    def unique_operations(self):
        if len(set(self.operations)) != len(self.operations):
            raise ValueError("Duplicate declared operations")
        return self


class ProbeReport(FrozenModel):
    ready: bool
    operations: tuple[MediaOperation, ...] = ()
    reason: str = Field(default="", max_length=1000)


class AssetReference(FrozenModel):
    id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    kind: Literal["video", "image", "audio"]
    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class MediaSnapshot(FrozenModel):
    media_contract_version: Literal[1] = 1
    workspace_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    revision: int = Field(ge=0)
    module_binding: ModuleBinding
    operation: MediaOperation
    arguments: dict
    composition: Composition
    assets: list[AssetReference]

    @model_validator(mode="after")
    def scoped_assets(self):
        if self.module_binding.contract_major != 1:
            raise ValueError("Snapshot requires media contract major 1")
        if self.operation == "export.submit":
            if self.arguments:
                raise ValueError("D1 export has no provider arguments")
        elif self.operation == "preview.open":
            if set(self.arguments) != {"quality"} or self.arguments["quality"] not in {
                "full",
                "proxy",
            }:
                raise ValueError("Unsupported preview settings")
        elif (
            set(self.arguments) != {"start", "end"}
            or not all(type(self.arguments[key]) is int for key in ("start", "end"))
            or not (
                0
                <= self.arguments["start"]
                < self.arguments["end"]
                <= self.composition.duration
                and self.arguments["end"] == self.arguments["start"] + 1
            )
        ):
            raise ValueError("Finite preview requires one half-open frame range")
        indexed = {asset.id: asset for asset in self.assets}
        if len(indexed) != len(self.assets):
            raise ValueError("Duplicate input identities")
        if any(asset.project_id != self.project_id for asset in self.assets):
            raise ValueError("Input belongs to another project")
        for layer in self.composition.layers:
            if (
                layer.asset_id not in indexed
                or indexed[layer.asset_id].kind != layer.kind
            ):
                raise ValueError("Layer lacks a matching scoped input")
        return self


class RenderRequest(FrozenModel):
    media_contract_version: Literal[1] = 1
    workspace_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    revision: int = Field(ge=0)
    correlation_id: str = Field(min_length=1)
    binding: ModuleBinding
    operation: MediaOperation
    composition: Composition
    frame: int | None = Field(default=None, ge=0)
    quality: Literal["full", "proxy"] = "full"

    @model_validator(mode="after")
    def operation_fields(self):
        if self.binding.contract_major != 1:
            raise ValueError("Request requires media contract major 1")
        if self.operation == "preview.render_range":
            if self.frame is None or self.frame >= self.composition.duration:
                raise ValueError("Frame must lie within the half-open composition")
        elif self.frame is not None:
            raise ValueError("Only a finite frame request carries a frame")
        if self.operation != "preview.open" and self.quality != "full":
            raise ValueError("Draft quality applies only to interactive preview")
        return self

    @classmethod
    def from_snapshot(cls, snapshot: MediaSnapshot, correlation_id: str):
        return cls(
            workspace_id=snapshot.workspace_id,
            project_id=snapshot.project_id,
            revision=snapshot.revision,
            correlation_id=correlation_id,
            binding=snapshot.module_binding,
            operation=snapshot.operation,
            composition=snapshot.composition,
            frame=snapshot.arguments.get("start")
            if snapshot.operation == "preview.render_range"
            else None,
            quality=snapshot.arguments.get("quality", "full"),
        )


class ArtifactResult(FrozenModel):
    role: Literal["preview_frame", "export"]
    type: Literal["rgba", "video"]
    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    bytes: int = Field(ge=1)
    width: int | None = Field(default=None, ge=16, le=1920)
    height: int | None = Field(default=None, ge=16, le=1080)
    frame: int | None = Field(default=None, ge=0)
    probe: dict | None = None

    @model_validator(mode="after")
    def role_metadata(self):
        if self.role == "preview_frame":
            if self.type != "rgba" or None in (self.width, self.height, self.frame):
                raise ValueError("Frame output requires RGBA dimensions and position")
            if self.bytes != self.width * self.height * 4 or self.probe is not None:
                raise ValueError("Invalid frame byte size or metadata")
        elif (
            self.type != "video"
            or self.probe is None
            or any(value is not None for value in (self.width, self.height, self.frame))
        ):
            raise ValueError("Export output requires video probe metadata")
        return self


class FrameDescriptor(FrozenModel):
    frame: int = Field(ge=0)
    buffer: str = Field(min_length=1)
    offset: int = Field(ge=0)
    video_bytes: int = Field(ge=1)
    audio_bytes: Literal[3200] = 3200
    width: int = Field(ge=16, le=1920)
    height: int = Field(ge=16, le=1080)
    quality: Literal["full", "proxy"]
    token: str = Field(min_length=1)
    slots_in_use: int = Field(ge=1, le=3)
    elapsed_ms: float = Field(ge=0, allow_inf_nan=False)
    worker_pid: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def buffer_size(self):
        if self.video_bytes != self.width * self.height * 4:
            raise ValueError("RGBA size does not match dimensions")
        if self.offset % (self.video_bytes + self.audio_bytes):
            raise ValueError("Frame offset is not slot aligned")
        if self.offset // (self.video_bytes + self.audio_bytes) >= 3:
            raise ValueError("Frame lies outside the three-slot bridge")
        return self


class ReleaseResult(FrozenModel):
    released: Literal[True] = True
    slots_in_use: int = Field(ge=0, le=3)
