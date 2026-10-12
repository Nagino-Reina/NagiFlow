"""Provider-independent own-voice narration v1; no persistence or engine imports."""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Literal

from pydantic import Field, RootModel, model_validator

from .media import FrozenModel, ModuleBinding

Identity = Annotated[str, Field(min_length=1, max_length=128)]
Sha256 = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class RevisionRef(FrozenModel):
    id: Identity
    revision: int = Field(ge=1)


class SampleRange(FrozenModel):
    start: int = Field(ge=0)
    end: int = Field(ge=1)

    @model_validator(mode="after")
    def ordered(self):
        if self.start >= self.end:
            raise ValueError("Sample range must be half-open and nonempty")
        return self


class AudioVersion(FrozenModel):
    asset: RevisionRef
    project_id: Identity
    sha256: Sha256
    sample_rate: int = Field(ge=8000, le=192000)
    sample_count: int = Field(ge=1)
    channels: int = Field(ge=1, le=2)


class ReferenceVoice(FrozenModel):
    role: Literal["reference_voice"] = "reference_voice"
    audio: AudioVersion
    samples: SampleRange
    transcript: str = Field(min_length=1, max_length=10000)
    consent_reference: Identity

    @model_validator(mode="after")
    def within_audio(self):
        if self.samples.end > self.audio.sample_count or not self.transcript.strip():
            raise ValueError("Reference requires valid sample range and transcript")
        return self


class Parameter(FrozenModel):
    name: Identity
    value: bool | int | Annotated[float, Field(allow_inf_nan=False)] | str


class SynthesisSettings(FrozenModel):
    schema_id: Identity
    schema_revision: int = Field(ge=1)
    parameters: tuple[Parameter, ...] = ()
    seed: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def unique_parameters(self):
        names = [p.name for p in self.parameters]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate effective parameter")
        return self


class VoiceProfileRevision(FrozenModel):
    profile: RevisionRef
    project_id: Identity
    mode: Literal["reference_conditioned"] = "reference_conditioned"
    binding: ModuleBinding
    model_bundle: RevisionRef
    references: tuple[ReferenceVoice, ...] = Field(min_length=1, max_length=8)
    settings: SynthesisSettings

    @model_validator(mode="after")
    def scope(self):
        if self.binding.contract_major != 1:
            raise ValueError("Narration requires contract major 1")
        if any(r.audio.project_id != self.project_id for r in self.references):
            raise ValueError("Reference belongs to another project")
        return self


class SegmentRevision(FrozenModel):
    segment: RevisionRef
    script: RevisionRef
    source_start: int = Field(ge=0)
    source_end: int = Field(ge=1)
    source_text: str = Field(min_length=1, max_length=10000)
    spoken_text: str = Field(min_length=1, max_length=10000)
    display_text: str = Field(min_length=1, max_length=10000)
    language: str = Field(min_length=2, max_length=40)
    direction: str = Field(default="", max_length=1000)
    pronunciation_revision: RevisionRef | None = None

    @model_validator(mode="after")
    def source_range(self):
        if self.source_end - self.source_start != len(self.source_text):
            raise ValueError("Source offsets count Unicode code points, not bytes")
        if not self.spoken_text.strip() or not self.display_text.strip():
            raise ValueError("Spoken/display text cannot be blank")
        return self


class ScriptSegmentLink(FrozenModel):
    segment: SegmentRevision
    source_start: int = Field(ge=0)
    source_end: int = Field(ge=1)


class ScriptRevision(FrozenModel):
    script: RevisionRef
    project_id: Identity
    source_text: str = Field(min_length=1, max_length=100000)
    segments: tuple[ScriptSegmentLink, ...] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def source_mapping(self):
        ids = [link.segment.segment.id for link in self.segments]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate segment identity")
        previous_end = 0
        for link in self.segments:
            s = link.segment
            if (
                s.script.id != self.script.id
                or s.script.revision > self.script.revision
                or link.source_start < previous_end
                or link.source_end - link.source_start != len(s.source_text)
                or self.source_text[link.source_start : link.source_end]
                != s.source_text
            ):
                raise ValueError("Segment must map to the current script source range")
            previous_end = link.source_end
        return self


class SceneRevision(FrozenModel):
    scene: RevisionRef
    project_id: Identity
    segments: tuple[RevisionRef, ...] = ()
    occurrences: tuple[RevisionRef, ...] = ()
    captions: tuple[RevisionRef, ...] = ()

    @model_validator(mode="after")
    def unique_links(self):
        for values in (self.segments, self.occurrences, self.captions):
            if len({value.id for value in values}) != len(values):
                raise ValueError("Duplicate scene link")
        return self


class GenerationIntent(FrozenModel):
    narration_contract_version: Literal[1] = 1
    workspace_id: Identity
    project_id: Identity
    project_revision: int = Field(ge=0)
    intent_id: Identity
    segment: SegmentRevision
    voice: VoiceProfileRevision
    origin_occurrence: RevisionRef | None = None

    @model_validator(mode="after")
    def scope(self):
        if self.voice.project_id != self.project_id:
            raise ValueError("Voice belongs to another project")
        return self

    def fingerprint(self) -> str:
        wire = json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return hashlib.sha256(wire.encode("utf-8")).hexdigest()


class GenerationRequest(FrozenModel):
    intent: GenerationIntent
    job_id: Identity
    attempt_id: Identity
    correlation_id: Identity
    input_sha256: Sha256

    @model_validator(mode="after")
    def exact_input(self):
        if self.input_sha256 != self.intent.fingerprint():
            raise ValueError("Input fingerprint does not match frozen intent")
        return self


class GenerationSubmission(FrozenModel):
    attempt_id: Identity
    input_sha256: Sha256
    provider_submission_id: Identity


class SpeechArtifact(FrozenModel):
    role: Literal["speech"] = "speech"
    media_type: Literal["audio/wav"] = "audio/wav"
    path: str = Field(min_length=1)
    sha256: Sha256
    bytes: int = Field(ge=45, le=67108864)
    sample_rate: int = Field(ge=8000, le=192000)
    sample_count: int = Field(ge=1)
    channels: int = Field(ge=1, le=2)
    sample_width: Literal[2] = 2


class GenerationInspection(FrozenModel):
    submission: GenerationSubmission
    state: Literal[
        "queued", "running", "collecting", "succeeded", "failed", "unknown", "cancelled"
    ]
    reason: str = Field(default="", max_length=1000)


class GenerationCollection(FrozenModel):
    submission: GenerationSubmission
    state: Literal["complete", "partial", "failed", "unknown"]
    output: SpeechArtifact | None = None
    reason: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def complete_output(self):
        if (self.state == "complete") != (self.output is not None):
            raise ValueError("Only complete collection supplies a publishable output")
        return self


class GenerationManifest(FrozenModel):
    binding: ModuleBinding
    family: Literal["generation.speech"] = "generation.speech"
    capability: Literal["speech.reference_conditioned"] = "speech.reference_conditioned"
    execution_mode: Literal["isolated_process", "attached_local_service", "test_only"]
    parameter_schemas: tuple[RevisionRef, ...] = Field(min_length=1)
    cancellation: Literal["unsupported", "scoped"] = "unsupported"
    reconciliation: Literal["attempt_lookup", "unsupported"]
    max_segments_per_request: Literal[1] = 1

    @model_validator(mode="after")
    def compatible(self):
        if self.binding.contract_major != 1:
            raise ValueError("Narration requires contract major 1")
        if len(set(self.parameter_schemas)) != len(self.parameter_schemas):
            raise ValueError("Duplicate parameter schema")
        return self


class GenerationProbe(FrozenModel):
    ready: bool
    reference_conditioned: bool
    parameter_schemas: tuple[RevisionRef, ...] = ()
    cancellation: Literal["unsupported", "scoped"] = "unsupported"
    reconciliation: Literal["attempt_lookup", "unsupported"] = "unsupported"
    reason: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def readiness(self):
        if self.ready and (
            not self.reference_conditioned or not self.parameter_schemas
        ):
            raise ValueError(
                "Ready speech probe requires reference and parameter support"
            )
        if not self.ready and not self.reason:
            raise ValueError("Unavailable probe requires a reason")
        return self


class GenerationCancellation(FrozenModel):
    submission: GenerationSubmission
    status: Literal["requested", "confirmed_stopped", "unsupported", "unknown"]


class TakeCandidate(FrozenModel):
    candidate_id: Identity
    intent: GenerationIntent
    submission: GenerationSubmission
    job_id: Identity
    audio: AudioVersion
    evidence_kind: Literal["test_only", "engine_output"]

    @model_validator(mode="after")
    def provenance(self):
        if self.audio.project_id != self.intent.project_id:
            raise ValueError("Output belongs to another project")
        if self.submission.input_sha256 != self.intent.fingerprint():
            raise ValueError("Candidate provenance does not match intent")
        return self


class CandidateReview(FrozenModel):
    review: RevisionRef
    candidate_id: Identity
    verdict: Literal["pending", "accepted", "rejected", "issues"]
    issues: tuple[str, ...] = Field(default=(), max_length=100)
    quality_authority: Literal["human", "automated_check"]

    @model_validator(mode="after")
    def human_acceptance(self):
        if self.verdict == "accepted" and self.quality_authority != "human":
            raise ValueError("Automatic checks cannot assert human quality acceptance")
        return self


class SelectionRevision(FrozenModel):
    selection: RevisionRef
    project_id: Identity
    segment: RevisionRef
    voice: RevisionRef
    candidate_id: Identity
    previous_selection: RevisionRef | None = None
    policy: Literal["draft", "approved"]
    review: RevisionRef | None = None

    @model_validator(mode="after")
    def review_requirement(self):
        if self.policy == "approved" and self.review is None:
            raise ValueError("Approved selection must pin a human review")
        return self


class NarrationOccurrence(FrozenModel):
    occurrence: RevisionRef
    segment: RevisionRef
    selection: RevisionRef
    audio: AudioVersion
    samples: SampleRange
    start_frame: int = Field(ge=0)
    duration_frames: int = Field(ge=1)
    scene: RevisionRef | None = None

    @model_validator(mode="after")
    def within_audio(self):
        if self.samples.end > self.audio.sample_count:
            raise ValueError("Occurrence sample range exceeds audio")
        return self


class CaptionOccurrence(FrozenModel):
    caption: RevisionRef
    segment: RevisionRef
    narration_occurrence: RevisionRef
    text: str = Field(min_length=1, max_length=1000)
    start_frame: int = Field(ge=0)
    duration_frames: int = Field(ge=1)
    manual_override: bool = False


class NarrationTimeline(FrozenModel):
    timeline: RevisionRef
    project_id: Identity
    fps_num: Literal[30] = 30
    fps_den: Literal[1] = 1
    duration_frames: int = Field(ge=1, le=18000)
    occurrences: tuple[NarrationOccurrence, ...]
    captions: tuple[CaptionOccurrence, ...] = ()

    @model_validator(mode="after")
    def links(self):
        clips = {o.occurrence.id: o for o in self.occurrences}
        if len(clips) != len(self.occurrences):
            raise ValueError("Duplicate occurrence ID")
        if len({c.caption.id for c in self.captions}) != len(self.captions):
            raise ValueError("Duplicate caption ID")
        for o in self.occurrences:
            if (
                o.audio.project_id != self.project_id
                or o.start_frame + o.duration_frames > self.duration_frames
            ):
                raise ValueError("Occurrence scope/range mismatch")
        for c in self.captions:
            o = clips.get(c.narration_occurrence.id)
            if (
                o is None
                or o.occurrence != c.narration_occurrence
                or o.segment != c.segment
            ):
                raise ValueError(
                    "Caption must pin an exact narration occurrence/segment"
                )
            if c.start_frame + c.duration_frames > self.duration_frames:
                raise ValueError("Caption exceeds timeline")
        return self


class ImpactChange(FrozenModel):
    target: RevisionRef
    kind: Literal[
        "narration",
        "caption",
        "scene",
        "visual_cue",
        "downstream",
        "lip_sync",
        "animation",
    ]
    action: Literal[
        "replace", "shift", "resize", "needs_update", "conflict", "preserve"
    ]
    delta_frames: int = 0
    manual_override: bool = False

    @model_validator(mode="after")
    def preserve_override(self):
        if self.manual_override and self.action not in {"preserve", "conflict"}:
            raise ValueError(
                "Manual override requires preservation or explicit conflict"
            )
        if self.kind in {"lip_sync", "animation"} and self.action not in {
            "needs_update",
            "preserve",
            "conflict",
        }:
            raise ValueError("Unimplemented motion dependencies cannot claim repair")
        return self


class ReplacementImpact(FrozenModel):
    plan_id: Identity
    workspace_id: Identity
    project_id: Identity
    project_revision: int = Field(ge=0)
    timeline: RevisionRef
    occurrence: RevisionRef
    previous_selection: RevisionRef
    expected_selection: RevisionRef
    candidate_id: Identity
    segment: RevisionRef
    voice: RevisionRef
    candidate_audio: AudioVersion
    expires_at_unix_ms: int = Field(ge=1)
    timing_policy: Literal["keep_slot", "resize", "ripple"]
    old_duration_frames: int = Field(ge=1)
    new_duration_frames: int = Field(ge=1)
    duration_delta_frames: int
    speech_overflow: Literal["none", "trim"] = "none"
    selection_policy: Literal["draft", "approved"] = "draft"
    review: RevisionRef | None = None
    changes: tuple[ImpactChange, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def timing(self):
        if self.selection_policy == "approved" and self.review is None:
            raise ValueError("Approved replacement must pin a review")
        if self.candidate_audio.project_id != self.project_id:
            raise ValueError("Replacement candidate belongs to another project")
        if self.new_duration_frames != sample_frames(
            self.candidate_audio.sample_count, self.candidate_audio.sample_rate
        ):
            raise ValueError("Replacement duration must come from measured samples")
        if (
            self.duration_delta_frames
            != self.new_duration_frames - self.old_duration_frames
        ):
            raise ValueError("Replacement duration delta mismatch")
        needs_trim = (
            self.timing_policy == "keep_slot" and self.duration_delta_frames > 0
        )
        if (self.speech_overflow == "trim") != needs_trim:
            raise ValueError("Keep-slot overflow requires explicit speech trim")
        if len({c.target.id for c in self.changes}) != len(self.changes):
            raise ValueError("Duplicate impact target")
        if not any(
            c.target == self.occurrence
            and c.kind == "narration"
            and c.action == "replace"
            for c in self.changes
        ):
            raise ValueError("Impact must include the replaced narration occurrence")
        return self


def sample_frames(sample_count: int, sample_rate: int) -> int:
    """Cover all samples at 30 fps; ceiling introduces less than one frame error."""
    if (
        type(sample_count) is not int
        or type(sample_rate) is not int
        or sample_count < 1
        or sample_rate < 1
    ):
        raise ValueError("Positive integer sample count/rate required")
    return (sample_count * 30 + sample_rate - 1) // sample_rate


class InspectScript(FrozenModel):
    script_id: Identity


class PutScript(FrozenModel):
    script: ScriptRevision
    expected_script_revision: int = Field(ge=0)

    @model_validator(mode="after")
    def next_revision(self):
        if self.script.script.revision != self.expected_script_revision + 1:
            raise ValueError("Script write must create the next revision")
        return self


class InspectVoice(FrozenModel):
    profile: RevisionRef


class RegisterVoice(FrozenModel):
    voice: VoiceProfileRevision
    expected_profile_revision: int = Field(ge=0)

    @model_validator(mode="after")
    def next_revision(self):
        if self.voice.profile.revision != self.expected_profile_revision + 1:
            raise ValueError("Voice registration must create the next revision")
        return self


class SubmitGeneration(FrozenModel):
    segment: RevisionRef
    voice: RevisionRef
    origin_occurrence: RevisionRef | None = None


class ListCandidates(FrozenModel):
    segment_id: Identity
    cursor: Identity | None = None
    limit: int = Field(default=20, ge=1, le=100)


class ReviewCandidate(FrozenModel):
    candidate_id: Identity
    verdict: Literal["pending", "accepted", "rejected", "issues"]
    issues: tuple[str, ...] = Field(default=(), max_length=100)
    expected_review_revision: int = Field(ge=0)


class SetSelection(FrozenModel):
    segment: RevisionRef
    voice: RevisionRef
    candidate_id: Identity
    expected_selection_revision: int = Field(ge=0)
    policy: Literal["draft", "approved"]
    review: RevisionRef | None = None

    @model_validator(mode="after")
    def review_requirement(self):
        if self.policy == "approved" and self.review is None:
            raise ValueError("Approved selection must pin a review")
        return self


class PreviewReplacement(FrozenModel):
    timeline: RevisionRef
    occurrence: RevisionRef
    candidate_id: Identity
    segment: RevisionRef
    voice: RevisionRef
    previous_selection: RevisionRef
    expected_selection: RevisionRef
    timing_policy: Literal["keep_slot", "resize", "ripple"]
    speech_overflow: Literal["none", "trim"] = "none"
    selection_policy: Literal["draft", "approved"] = "draft"
    review: RevisionRef | None = None

    @model_validator(mode="after")
    def review_requirement(self):
        if self.selection_policy == "approved" and self.review is None:
            raise ValueError("Approved replacement must pin a review")
        return self


class ApplyReplacement(FrozenModel):
    plan_id: Identity


class SceneIdentity(FrozenModel):
    scene_id: Identity


class PutScene(FrozenModel):
    scene: SceneRevision
    expected_scene_revision: int = Field(ge=0)

    @model_validator(mode="after")
    def next_revision(self):
        if self.scene.scene.revision != self.expected_scene_revision + 1:
            raise ValueError("Scene write must create the next revision")
        return self


class CandidatePage(FrozenModel):
    candidates: tuple[TakeCandidate, ...]
    next_cursor: Identity | None = None


class VoiceInspection(FrozenModel):
    voice: VoiceProfileRevision
    probe: GenerationProbe


class GenerationAccepted(FrozenModel):
    job_id: Identity
    intent: GenerationIntent


class ReplacementApplied(FrozenModel):
    plan_id: Identity
    timeline: NarrationTimeline
    selection: SelectionRevision
    previous_timeline: RevisionRef


class OperationDescriptor(FrozenModel):
    operation: Identity
    input_model: Identity
    output_model: Identity
    effect: Literal["query", "metadata", "job", "plan"]
    permission: Literal[
        "project.read", "project.edit", "generation.submit", "quality.review"
    ]
    project_revision: Literal["read", "check", "advance"]
    implemented: bool = False


# Session 2 registers these schemas with the single writer, CLI and named MCP tools.
OPERATIONS = (
    ("script.inspect", InspectScript, ScriptRevision, "query", "project.read", "read"),
    ("script.put", PutScript, ScriptRevision, "metadata", "project.edit", "advance"),
    ("scene.inspect", SceneIdentity, SceneRevision, "query", "project.read", "read"),
    ("scene.put", PutScene, SceneRevision, "metadata", "project.edit", "advance"),
    (
        "voice.profile.register",
        RegisterVoice,
        VoiceProfileRevision,
        "metadata",
        "project.edit",
        "advance",
    ),
    (
        "voice.profile.inspect",
        InspectVoice,
        VoiceInspection,
        "query",
        "project.read",
        "read",
    ),
    (
        "generation.submit",
        SubmitGeneration,
        GenerationAccepted,
        "job",
        "generation.submit",
        "check",
    ),
    ("candidate.list", ListCandidates, CandidatePage, "query", "project.read", "read"),
    (
        "candidate.review",
        ReviewCandidate,
        CandidateReview,
        "metadata",
        "quality.review",
        "advance",
    ),
    (
        "selection.set",
        SetSelection,
        SelectionRevision,
        "metadata",
        "project.edit",
        "advance",
    ),
    (
        "narration.replace.preview",
        PreviewReplacement,
        ReplacementImpact,
        "plan",
        "project.read",
        "check",
    ),
    (
        "narration.replace",
        ApplyReplacement,
        ReplacementApplied,
        "metadata",
        "project.edit",
        "advance",
    ),
)


class NarrationCommand(FrozenModel):
    protocol_version: Literal[1] = 1
    narration_contract_version: Literal[1] = 1
    request_id: Identity
    operation: Literal[
        "script.inspect",
        "script.put",
        "scene.inspect",
        "scene.put",
        "voice.profile.register",
        "voice.profile.inspect",
        "generation.submit",
        "candidate.list",
        "candidate.review",
        "selection.set",
        "narration.replace.preview",
        "narration.replace",
    ]
    workspace_id: Identity
    project_id: Identity
    expected_revision: int | None = Field(default=None, ge=0)
    idempotency_key: Identity | None = None
    arguments: (
        InspectScript
        | PutScript
        | SceneIdentity
        | PutScene
        | InspectVoice
        | RegisterVoice
        | SubmitGeneration
        | ListCandidates
        | ReviewCandidate
        | SetSelection
        | PreviewReplacement
        | ApplyReplacement
    )

    @model_validator(mode="after")
    def operation_fields(self):
        _, argument_type, _, effect, _, revision = next(
            row for row in OPERATIONS if row[0] == self.operation
        )
        if not isinstance(self.arguments, argument_type):
            raise ValueError("Arguments do not match operation")
        if revision != "read" and self.expected_revision is None:
            raise ValueError("Operation requires expected project revision")
        if effect in {"metadata", "job"} and self.idempotency_key is None:
            raise ValueError("Mutation/submission requires durable idempotency key")
        record = (
            getattr(self.arguments, "script", None)
            or getattr(self.arguments, "voice", None)
            or getattr(self.arguments, "scene", None)
        )
        if hasattr(record, "project_id") and record.project_id != self.project_id:
            raise ValueError("Record belongs to another project")
        return self


class NarrationOperationCatalogue(RootModel[tuple[OperationDescriptor, ...]]):
    pass


PERSISTED_OPERATIONS = frozenset(
    row[0] for row in OPERATIONS if not row[0].startswith("narration.replace")
)


def operation_catalogue() -> NarrationOperationCatalogue:
    return NarrationOperationCatalogue(
        tuple(
            OperationDescriptor(
                operation=name,
                input_model=inputs.__name__,
                output_model=outputs.__name__,
                effect=effect,
                permission=permission,
                project_revision=revision,
                implemented=name in PERSISTED_OPERATIONS,
            )
            for name, inputs, outputs, effect, permission, revision in OPERATIONS
        )
    )


SCHEMA_MODELS = (
    RevisionRef,
    AudioVersion,
    ScriptRevision,
    SegmentRevision,
    SceneRevision,
    VoiceProfileRevision,
    GenerationIntent,
    GenerationRequest,
    GenerationSubmission,
    SpeechArtifact,
    GenerationInspection,
    GenerationCollection,
    GenerationManifest,
    GenerationProbe,
    GenerationCancellation,
    TakeCandidate,
    CandidateReview,
    SelectionRevision,
    NarrationTimeline,
    ReplacementImpact,
    NarrationCommand,
    NarrationOperationCatalogue,
    *dict.fromkeys(model for row in OPERATIONS for model in row[1:3]),
)
