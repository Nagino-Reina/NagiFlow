"""Curated speech installations and scoped immutable inputs; no writer access."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Callable

from .contracts import narration as n
from .contracts.errors import CommandError
from .contracts.narration_ports import SpeechGenerationEngine
from .contracts.narration_validation import validate_probe
from .storage import digest_file


@dataclass(frozen=True)
class SpeechInstallation:
    engine: SpeechGenerationEngine
    manifest: n.GenerationManifest
    validate_settings: Callable[[n.SynthesisSettings], None]
    bundles: dict[n.RevisionRef, dict]
    components: dict[n.RevisionRef, dict[str, Path]]


class SpeechRegistry:
    """Bootstrap grants exact installations, parameter validators and bundles."""

    def __init__(self, *, test_mode=False):
        self.test_mode = test_mode
        self.records: dict[n.ModuleBinding, SpeechInstallation] = {}

    def register(self, engine, *, validate_settings, bundles):
        manifest = n.GenerationManifest.model_validate_json(
            engine.manifest.model_dump_json()
        )
        if manifest.execution_mode == "test_only" and not self.test_mode:
            raise CommandError(
                "forbidden", "Synthetic engines require explicit test bootstrap"
            )
        if manifest.binding in self.records:
            raise CommandError(
                "duplicate_module", "Speech installation is already registered"
            )
        verified = {}
        for version, components in bundles.items():
            if not components:
                raise CommandError(
                    "missing_input", "ModelBundle requires verified components"
                )
            verified[version] = {
                "model_bundle": version.model_dump(),
                "components": [
                    {
                        "name": name,
                        "sha256": digest_file(Path(path)),
                        "bytes": Path(path).stat().st_size,
                    }
                    for name, path in sorted(components.items())
                ],
                "evidence_kind": "test_only"
                if manifest.execution_mode == "test_only"
                else "engine_output",
            }
        self.records[manifest.binding] = SpeechInstallation(
            engine,
            manifest,
            validate_settings,
            verified,
            {
                version: {name: Path(path) for name, path in components.items()}
                for version, components in bundles.items()
            },
        )

    def resolve(self, binding):
        record = self.records.get(binding)
        if record is None:
            raise CommandError(
                "capability_unavailable",
                "No qualified speech installation for this exact binding",
            )
        return record

    def validate_voice(self, voice):
        record = self.resolve(voice.binding)
        probe = record.engine.probe()
        validate_probe(record.manifest, probe)
        schema = n.RevisionRef(
            id=voice.settings.schema_id, revision=voice.settings.schema_revision
        )
        if schema not in probe.parameter_schemas:
            raise CommandError(
                "unsupported_settings", "Exact parameter schema is unavailable"
            )
        record.validate_settings(voice.settings)
        if voice.model_bundle not in record.bundles:
            raise CommandError(
                "missing_input", "ModelBundle has no verified component manifest"
            )
        for component in record.bundles[voice.model_bundle]["components"]:
            path = record.components[voice.model_bundle][component["name"]]
            if (
                not path.is_file()
                or path.stat().st_size != component["bytes"]
                or digest_file(path) != component["sha256"]
            ):
                raise CommandError(
                    "incompatible_model", "Verified ModelBundle component bytes changed"
                )
        return record, probe


class PinnedVoiceAssets:
    """Only accepted versions, paths and hashes cross the execution boundary."""

    def __init__(self, paths: dict[n.RevisionRef, tuple[Path, str]]):
        self.paths = dict(paths)

    def resolve(self, version):
        if version not in self.paths:
            raise CommandError(
                "forbidden_path", "AssetVersion was not granted to this attempt"
            )
        path, digest = self.paths[version]
        if digest_file(path) != digest:
            raise CommandError("missing_input", "Pinned reference bytes changed")
        return path

    def stage(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        paths = {}
        for version, (_, digest) in self.paths.items():
            source = self.resolve(version)
            destination = directory / (digest + ".wav")
            if not destination.exists():
                with source.open("rb") as stream, destination.open("xb") as target:
                    while block := stream.read(1024 * 1024):
                        target.write(block)
                    target.flush()
                    os.fsync(target.fileno())
                destination.chmod(0o444)
            if digest_file(destination) != digest:
                raise CommandError("missing_input", "Staged reference bytes differ")
            paths[version] = (destination, digest)
        return PinnedVoiceAssets(paths)
