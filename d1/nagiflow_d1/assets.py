"""Read-only scoped input access and host-owned output validation."""

from pathlib import Path

from .contracts.errors import CommandError
from .contracts.media import (
    ArtifactResult,
    AssetReference,
    MediaSnapshot,
    RenderRequest,
)
from .storage import digest_file


class SnapshotAssetAccess:
    def __init__(self, workspace: Path, snapshot: MediaSnapshot):
        self.root = (workspace / "assets").resolve()
        self.inputs = {asset.id: asset for asset in snapshot.assets}
        self.verified: dict[str, AssetReference] = {}

    def read(self, asset_id: str) -> AssetReference:
        if asset_id in self.verified:
            return self.verified[asset_id]
        asset = self.inputs.get(asset_id)
        if asset is None:
            raise CommandError(
                "forbidden_asset", "Asset is outside the accepted inputs"
            )
        source = Path(asset.path).resolve(strict=True)
        if source.parent != self.root or not source.is_file():
            raise CommandError(
                "forbidden_path", "Input is outside managed proof storage"
            )
        if digest_file(source) != asset.sha256:
            raise CommandError("changed_input", "Pinned input bytes changed")
        self.verified[asset_id] = asset.model_copy(update={"path": str(source)})
        return self.verified[asset_id]

    def validate_inputs(self):
        for identity in self.inputs:
            self.read(identity)


def validate_artifact(
    result: ArtifactResult, request: RenderRequest, directory: Path
) -> ArtifactResult:
    result = ArtifactResult.model_validate(result)
    expected = (
        "preview_frame" if request.operation == "preview.render_range" else "export"
    )
    if result.role != expected:
        raise CommandError("invalid_output", "Output role does not match the request")
    path = Path(result.path).resolve(strict=True)
    if path.parent != directory.resolve() or not path.is_file():
        raise CommandError(
            "invalid_output", "Output is outside the assigned staging directory"
        )
    if path.stat().st_size != result.bytes or digest_file(path) != result.sha256:
        raise CommandError(
            "invalid_output", "Output size/hash does not match its manifest"
        )
    composition = request.composition
    if expected == "preview_frame":
        if (result.width, result.height, result.frame) != (
            composition.width,
            composition.height,
            request.frame,
        ):
            raise CommandError(
                "invalid_output", "Frame differs from the accepted request"
            )
    else:
        video = next(
            (
                stream
                for stream in result.probe.get("streams", [])
                if stream.get("codec_type") == "video"
            ),
            None,
        )
        if video is None or (
            int(video.get("nb_read_frames", -1)),
            video.get("width"),
            video.get("height"),
        ) != (composition.duration, composition.width, composition.height):
            raise CommandError(
                "invalid_output", "Export probe differs from the accepted composition"
            )
    return result
