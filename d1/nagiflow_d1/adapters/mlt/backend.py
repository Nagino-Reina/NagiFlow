"""Native media execution without access to the workspace database."""

import hashlib
import json
import os
from pathlib import Path
import subprocess

from ...contracts.errors import CommandError
from ...contracts.media import (
    ArtifactResult,
    ModuleBinding,
    ModuleManifest,
    ProbeReport,
)
from ...contracts.ports import AssetAccess, ExecutionControl
from ...contracts.media import RenderRequest
from ...native import export, melt_path, render_frame, runtime_env
from ...storage import canonical, digest_file, durable_json
from .compiler import compile_mlt
from .preview import Session


class MltBackend:
    def __init__(self, runtime: Path):
        self.runtime = runtime.resolve()
        try:
            identity = self.environment_identity()
        except FileNotFoundError:
            identity = (
                "missing-" + hashlib.sha256(str(self.runtime).encode()).hexdigest()
            )
        self.manifest = ModuleManifest(
            binding=ModuleBinding(
                module_id="nagiflow.media.mlt",
                module_version="0.1.1",
                contract_major=1,
                environment_id=identity,
            ),
            operations=("export.submit", "preview.render_range", "preview.open"),
            execution_mode="managed_process",
            cancellation="owned_shutdown_only",
        )

    def environment_identity(self) -> str:
        files = (
            melt_path(self.runtime),
            self.runtime / "libmlt-7.dll",
            self.runtime / "ffprobe.exe",
        )
        return hashlib.sha256(
            canonical({path.name: digest_file(path) for path in files}).encode()
        ).hexdigest()

    def check_binding(self, request: RenderRequest):
        if request.binding != self.manifest.binding:
            raise CommandError(
                "incompatible_module", "Request targets another implementation binding"
            )
        if self.environment_identity() != self.manifest.binding.environment_id:
            raise CommandError("module_unavailable", "Pinned native runtime changed")

    def probe(self) -> ProbeReport:
        try:
            melt_path(self.runtime)
            if not (self.runtime / "ffprobe.exe").is_file():
                raise FileNotFoundError("Media probe executable is missing")
            if self.environment_identity() != self.manifest.binding.environment_id:
                raise ValueError("Pinned native runtime changed")
            return ProbeReport(
                ready=True,
                operations=self.manifest.operations,
                reason="Executable presence only; native quality is unverified",
            )
        except (OSError, ValueError) as exc:
            return ProbeReport(ready=False, reason=str(exc)[:1000])

    def execute(
        self,
        request: RenderRequest,
        assets: AssetAccess,
        output_dir: Path,
        control: ExecutionControl,
    ) -> ArtifactResult:
        if request.operation not in {"export.submit", "preview.render_range"}:
            raise CommandError("unsupported_capability", "Not a finite media operation")
        self.check_binding(request)
        if control.cancel_requested:
            raise CommandError("execution_stopping", "Host is shutting down")
        composition = request.composition
        sources = {
            layer.asset_id: Path(assets.read(layer.asset_id).path)
            for layer in composition.layers
        }
        xml = output_dir / "composition.mlt"
        compile_mlt(composition, sources, xml)
        if request.operation == "preview.render_range":
            data = render_frame(
                self.runtime,
                xml,
                request.frame,
                composition.width,
                composition.height,
                control=control,
            )
            output = output_dir / "frame.rgba"
            with output.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            metadata = dict(
                role="preview_frame",
                type="rgba",
                width=composition.width,
                height=composition.height,
                frame=request.frame,
            )
        else:
            output = output_dir / "export.mkv"
            process = export(self.runtime, xml, output)
            control.track_process(process)
            durable_json(output_dir / "worker.json", {"pid": process.pid})
            try:
                _, stderr = process.communicate(timeout=600)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise
            if process.returncode:
                raise RuntimeError(stderr.decode("utf-8", errors="replace")[-2000:])
            probe = subprocess.run(
                [
                    str(self.runtime / "ffprobe.exe"),
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_entries",
                    "stream=codec_type,nb_read_frames,width,height:format=duration",
                    "-of",
                    "json",
                    str(output),
                ],
                capture_output=True,
                check=True,
                timeout=30,
                env=runtime_env(self.runtime),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            with output.open("r+b") as stream:
                os.fsync(stream.fileno())
            metadata = dict(role="export", type="video", probe=json.loads(probe.stdout))
        return ArtifactResult(
            **metadata,
            path=str(output),
            sha256=digest_file(output),
            bytes=output.stat().st_size,
        )

    def open_preview(
        self, request: RenderRequest, assets: AssetAccess, output_dir: Path
    ):
        if request.operation != "preview.open":
            raise CommandError(
                "unsupported_capability", "Not an interactive preview operation"
            )
        self.check_binding(request)
        return Session(self.runtime, output_dir, request, assets)
