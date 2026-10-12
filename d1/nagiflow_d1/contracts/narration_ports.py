"""Finite speech execution ports, separate from MediaBackend and preview sessions."""

from pathlib import Path
from typing import Protocol

from .narration import (
    GenerationCancellation,
    GenerationCollection,
    GenerationInspection,
    GenerationManifest,
    GenerationProbe,
    GenerationRequest,
    GenerationSubmission,
    RevisionRef,
)
from .ports import ExecutionControl


class VoiceAssetAccess(Protocol):
    def resolve(self, version: RevisionRef) -> Path:
        """Return a scoped, hash-verified, read-only staged input path."""
        ...


class SpeechGenerationEngine(Protocol):
    @property
    def manifest(self) -> GenerationManifest: ...

    def probe(self) -> GenerationProbe: ...

    def submit(
        self,
        request: GenerationRequest,
        assets: VoiceAssetAccess,
        output_dir: Path,
        control: ExecutionControl,
    ) -> GenerationSubmission: ...

    def inspect(self, submission: GenerationSubmission) -> GenerationInspection: ...

    def collect(self, submission: GenerationSubmission) -> GenerationCollection: ...

    def reconcile(self, request: GenerationRequest) -> GenerationCollection:
        """Lookup the pre-persisted attempt/fingerprint without another execution."""
        ...


class ScopedSpeechCancellation(Protocol):
    def cancel(self, submission: GenerationSubmission) -> GenerationCancellation: ...
