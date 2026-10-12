"""Host conformance checks for narration contracts; no writer or provider binding."""

import hashlib
from pathlib import Path
import wave

from .errors import CommandError
from .narration import (
    AudioVersion,
    CandidateReview,
    GenerationCollection,
    GenerationManifest,
    GenerationProbe,
    GenerationRequest,
    GenerationSubmission,
    NarrationTimeline,
    ReplacementImpact,
    RevisionRef,
    SelectionRevision,
    SpeechArtifact,
    TakeCandidate,
)
from .narration_ports import VoiceAssetAccess


def validate_probe(manifest: GenerationManifest, probe: GenerationProbe):
    manifest = GenerationManifest.model_validate_json(manifest.model_dump_json())
    probe = GenerationProbe.model_validate_json(probe.model_dump_json())
    if (
        not set(probe.parameter_schemas) <= set(manifest.parameter_schemas)
        or (probe.cancellation == "scoped" and manifest.cancellation != "scoped")
        or (
            probe.reconciliation == "attempt_lookup"
            and manifest.reconciliation != "attempt_lookup"
        )
    ):
        raise CommandError("invalid_probe", "Probe exceeds declared capabilities")
    if not probe.ready:
        raise CommandError("capability_unavailable", probe.reason)


def validate_audio_version(path: Path, expected: AudioVersion | SpeechArtifact):
    """Verify a retained PCM16 audio version against actual complete bytes."""
    if not path.is_file() or path.stat().st_size > 67108864:
        raise CommandError("invalid_output", "Missing or oversized WAV")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected.sha256:
        raise CommandError("invalid_output", "Audio content hash mismatch")
    try:
        with wave.open(str(path), "rb") as stream:
            if (
                stream.getcomptype() != "NONE"
                or stream.getsampwidth() != 2
                or stream.getnchannels() != expected.channels
                or stream.getframerate() != expected.sample_rate
                or stream.getnframes() != expected.sample_count
            ):
                raise CommandError("invalid_output", "Decoded audio metadata mismatch")
            decoded_bytes = 0
            while data := stream.readframes(8192):
                decoded_bytes += len(data)
            if decoded_bytes != expected.sample_count * expected.channels * 2:
                raise CommandError("invalid_output", "Truncated audio data")
    except (wave.Error, EOFError, OSError) as exc:
        raise CommandError("invalid_output", "Undecodable PCM16 WAV") from exc


def validate_generation_input(
    request: GenerationRequest,
    manifest: GenerationManifest,
    probe: GenerationProbe,
    assets: VoiceAssetAccess,
    *,
    project_revision: int,
    segment: RevisionRef,
    voice: RevisionRef,
):
    request = GenerationRequest.model_validate_json(request.model_dump_json())
    validate_probe(manifest, probe)
    intent = request.intent
    if intent.voice.binding != manifest.binding:
        raise CommandError("incompatible_module", "Pinned speech binding differs")
    if (
        RevisionRef(
            id=intent.voice.settings.schema_id,
            revision=intent.voice.settings.schema_revision,
        )
        not in probe.parameter_schemas
    ):
        raise CommandError("unsupported_settings", "Parameter schema is unavailable")
    if (
        intent.project_revision != project_revision
        or intent.segment.segment != segment
        or intent.voice.profile != voice
    ):
        raise CommandError(
            "revision_conflict", "Generation source changed before admission"
        )
    for reference in intent.voice.references:
        try:
            path = assets.resolve(reference.audio.asset)
            validate_audio_version(path, reference.audio)
        except (CommandError, OSError, KeyError) as exc:
            raise CommandError(
                "missing_input", "Reference audio is missing or invalid"
            ) from exc


def validate_submission(request: GenerationRequest, submission: GenerationSubmission):
    submission = GenerationSubmission.model_validate_json(submission.model_dump_json())
    if (
        submission.attempt_id != request.attempt_id
        or submission.input_sha256 != request.input_sha256
    ):
        raise CommandError(
            "invalid_output", "Submission does not match accepted attempt"
        )


def validate_collection(
    request: GenerationRequest,
    collection: GenerationCollection,
    output_dir: Path,
) -> SpeechArtifact:
    try:
        collection = GenerationCollection.model_validate_json(
            collection.model_dump_json()
        )
    except ValueError as exc:
        raise CommandError("invalid_output", "Invalid speech collection/role") from exc
    validate_submission(request, collection.submission)
    if collection.state != "complete":
        raise CommandError(
            "unknown_outcome" if collection.state == "unknown" else "invalid_output",
            "Collection is not complete",
        )
    artifact = collection.output
    path = Path(artifact.path).resolve()
    root = output_dir.resolve()
    if not path.is_relative_to(root) or path == root:
        raise CommandError("invalid_output", "Output escapes attempt directory")
    if not path.is_file() or path.stat().st_size != artifact.bytes:
        raise CommandError("invalid_output", "Output size mismatch")
    validate_audio_version(path, artifact)
    return artifact


def candidate_is_stale(
    candidate: TakeCandidate, segment: RevisionRef, voice: RevisionRef
) -> bool:
    return (
        candidate.intent.segment.segment != segment
        or candidate.intent.voice.profile != voice
    )


def validate_selection(
    selection: SelectionRevision,
    candidate: TakeCandidate,
    review: CandidateReview | None,
    *,
    segment: RevisionRef,
    voice: RevisionRef,
):
    selection = SelectionRevision.model_validate_json(selection.model_dump_json())
    if (
        selection.project_id != candidate.intent.project_id
        or selection.candidate_id != candidate.candidate_id
    ):
        raise CommandError("scope_mismatch", "Selection/candidate scope mismatch")
    if (
        selection.segment != segment
        or selection.voice != voice
        or candidate_is_stale(candidate, segment, voice)
    ):
        raise CommandError(
            "revision_conflict", "Stale candidate cannot replace current selection"
        )
    if review is not None:
        review = CandidateReview.model_validate_json(review.model_dump_json())
        if (
            review.candidate_id != candidate.candidate_id
            or review.verdict == "rejected"
        ):
            raise CommandError(
                "review_required", "Review does not permit this selection"
            )
    if selection.policy == "approved" and (
        candidate.evidence_kind != "engine_output"
        or review is None
        or selection.review != review.review
        or review.verdict != "accepted"
        or review.quality_authority != "human"
    ):
        raise CommandError(
            "review_required",
            "Approved selection requires real output and pinned human acceptance",
        )


def validate_replacement_apply(
    plan: ReplacementImpact,
    timeline: NarrationTimeline,
    candidate: TakeCandidate,
    *,
    workspace_id: str,
    project_revision: int,
    now_unix_ms: int,
    current_selection: RevisionRef,
    segment: RevisionRef,
    voice: RevisionRef,
    review: CandidateReview | None = None,
):
    plan = ReplacementImpact.model_validate_json(plan.model_dump_json())
    if (
        plan.workspace_id != workspace_id
        or plan.project_id != timeline.project_id
        or candidate.intent.project_id != plan.project_id
    ):
        raise CommandError("scope_mismatch", "Replacement scope changed")
    if now_unix_ms >= plan.expires_at_unix_ms:
        raise CommandError("expired_plan", "Preview plan expired; preview again")
    occurrence = next(
        (o for o in timeline.occurrences if o.occurrence == plan.occurrence), None
    )
    if (
        plan.project_revision != project_revision
        or plan.timeline != timeline.timeline
        or occurrence is None
        or occurrence.segment.id != segment.id
        or occurrence.selection != plan.previous_selection
        or occurrence.duration_frames != plan.old_duration_frames
        or plan.expected_selection != current_selection
        or plan.segment != segment
        or plan.voice != voice
        or plan.candidate_id != candidate.candidate_id
        or plan.candidate_audio != candidate.audio
        or candidate_is_stale(candidate, segment, voice)
    ):
        raise CommandError(
            "revision_conflict", "Replacement inputs changed; preview again"
        )
    if any(change.action == "conflict" for change in plan.changes):
        raise CommandError(
            "replacement_conflict", "Manual/locked dependency needs resolution"
        )
    validate_selection(
        SelectionRevision(
            selection=RevisionRef(
                id=current_selection.id, revision=current_selection.revision + 1
            ),
            project_id=plan.project_id,
            segment=segment,
            voice=voice,
            candidate_id=plan.candidate_id,
            policy=plan.selection_policy,
            review=plan.review,
            previous_selection=current_selection,
        ),
        candidate,
        review,
        segment=segment,
        voice=voice,
    )
