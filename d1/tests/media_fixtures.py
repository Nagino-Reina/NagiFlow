"""Independent test-only media implementations; never production bootstrap."""

import hashlib
from pathlib import Path
import struct
from uuid import uuid4

from nagiflow_d1.contracts.errors import CommandError
from nagiflow_d1.contracts.media import (
    ArtifactResult,
    FrameDescriptor,
    ModuleBinding,
    ModuleManifest,
    ProbeReport,
)


class SolidBackend:
    def __init__(self, version="1.0.0", major=1, ready=True):
        self.manifest = ModuleManifest(
            binding=ModuleBinding(
                module_id="fixture.solid",
                module_version=version,
                contract_major=major,
                environment_id="fixture-only",
            ),
            operations=("preview.render_range", "preview.open"),
            execution_mode="test_only",
        )
        self.ready = ready
        self.probe_calls = 0

    def probe(self):
        self.probe_calls += 1
        return ProbeReport(
            ready=self.ready,
            operations=self.manifest.operations if self.ready else (),
            reason="Test-only solid color, no media-quality evidence",
        )

    def execute(self, request, assets, output_dir, control):
        assert not hasattr(control, "store") and not hasattr(assets, "db")
        for layer in request.composition.layers:
            assets.read(layer.asset_id)
        data = bytes([17, 31, request.frame, 255]) * (
            request.composition.width * request.composition.height
        )
        path = output_dir / "solid.rgba"
        path.write_bytes(data)
        return ArtifactResult(
            role="preview_frame",
            type="rgba",
            path=str(path),
            sha256=hashlib.sha256(data).hexdigest(),
            bytes=len(data),
            width=request.composition.width,
            height=request.composition.height,
            frame=request.frame,
        )

    def open_preview(self, request, assets, output_dir):
        for layer in request.composition.layers:
            assets.read(layer.asset_id)
        return SolidPreview(request, output_dir)


class SolidPreview:
    def __init__(self, request, directory):
        directory.mkdir(parents=True, exist_ok=False)
        self.request = request
        self.path = directory / "slots.bin"
        self.size = request.composition.width * request.composition.height * 4
        self.slot = self.size + 3200
        self.path.write_bytes(bytes(self.slot * 3))
        self.tokens = {}

    def frame(self, position):
        if len(self.tokens) == 3:
            raise CommandError("preview_backpressure", "Release a slot")
        slot = next(index for index in range(3) if index not in self.tokens.values())
        token = uuid4().hex
        self.tokens[token] = slot
        with self.path.open("r+b") as stream:
            stream.seek(slot * self.slot)
            stream.write(
                bytes([17, 31, position, 255]) * (self.size // 4) + bytes(3200)
            )
        return FrameDescriptor(
            frame=position,
            buffer=str(self.path),
            offset=slot * self.slot,
            video_bytes=self.size,
            width=self.request.composition.width,
            height=self.request.composition.height,
            quality=self.request.quality,
            token=token,
            slots_in_use=len(self.tokens),
            elapsed_ms=0.0,
        )

    def release(self, token):
        self.tokens.pop(token, None)
        return {"released": True, "slots_in_use": len(self.tokens)}

    def close(self):
        self.path.unlink(missing_ok=True)


class GradientBackend:
    def __init__(self):
        self.manifest = ModuleManifest(
            binding=ModuleBinding(
                module_id="fixture.gradient",
                module_version="1.0.0",
                contract_major=1,
                environment_id="fixture-only",
            ),
            operations=("preview.render_range", "preview.open"),
            execution_mode="test_only",
        )

    def probe(self):
        return ProbeReport(
            ready=True,
            operations=self.manifest.operations,
            reason="Test-only gradient, no media-quality evidence",
        )

    def execute(self, request, assets, output_dir, control):
        assert not hasattr(control, "store") and not hasattr(assets, "db")
        for identity in {layer.asset_id for layer in request.composition.layers}:
            Path(assets.read(identity).path).read_bytes()
        data = b"".join(
            struct.pack("4B", index % 255, request.frame, 99, 255)
            for index in range(request.composition.width * request.composition.height)
        )
        path = output_dir / "gradient.rgba"
        with path.open("xb") as stream:
            stream.write(data)
        return ArtifactResult(
            role="preview_frame",
            type="rgba",
            path=str(path),
            sha256=hashlib.sha256(data).hexdigest(),
            bytes=path.stat().st_size,
            width=request.composition.width,
            height=request.composition.height,
            frame=request.frame,
        )

    def open_preview(self, request, assets, output_dir):
        for layer in request.composition.layers:
            assets.read(layer.asset_id)
        return GradientPreview(request, output_dir)


class GradientPreview:
    def __init__(self, request, directory):
        directory.mkdir(parents=True, exist_ok=False)
        self.request = request
        self.path = directory / "one-slot.bin"
        self.token = None

    def frame(self, position):
        if self.token is not None:
            raise CommandError("preview_backpressure", "Release the single slot")
        count = self.request.composition.width * self.request.composition.height
        image = bytearray(count * 4)
        for index in range(count):
            struct.pack_into("4B", image, index * 4, index % 255, position, 99, 255)
        self.path.write_bytes(image + bytes(3200))
        self.token = uuid4().hex
        return FrameDescriptor(
            frame=position,
            buffer=str(self.path),
            offset=0,
            video_bytes=len(image),
            width=self.request.composition.width,
            height=self.request.composition.height,
            quality=self.request.quality,
            token=self.token,
            slots_in_use=1,
            elapsed_ms=0.0,
        )

    def release(self, token):
        if token == self.token:
            self.token = None
        return {"released": True, "slots_in_use": int(self.token is not None)}

    def close(self):
        self.path.unlink(missing_ok=True)
