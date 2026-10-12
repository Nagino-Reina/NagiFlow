"""Narration v1 schema, substitution, timing and failure-path conformance."""

import ast
import hashlib
import json
from pathlib import Path
import wave

from jsonschema import Draft202012Validator
from pydantic import ValidationError
import pytest

from nagiflow_d1.contracts import narration as n
from nagiflow_d1.contracts.errors import CommandError
from nagiflow_d1.contracts.narration_validation import (
    candidate_is_stale,
    validate_collection,
    validate_generation_input,
    validate_probe,
    validate_replacement_apply,
    validate_selection,
    validate_submission,
)
from narration_fixtures import (
    DeferredSpeechEngine,
    FixtureAssets,
    FixtureControl,
    PulseSpeechEngine,
    fixture_intent,
    fixture_request,
)

ROOT = Path(__file__).resolve().parents[1]


def reference_file(tmp_path):
    path = tmp_path / "non-private-reference.wav"
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        stream.writeframes(b"\x20\x00" * 2400)
    return path


def consume(engine, tmp_path, *, lose_response=False):
    reference = reference_file(tmp_path)
    intent = fixture_intent(
        engine.manifest.binding, hashlib.sha256(reference.read_bytes()).hexdigest()
    )
    request = fixture_request(intent)
    output_dir = tmp_path / "attempt"
    output_dir.mkdir()
    assets = FixtureAssets(reference)
    validate_generation_input(
        request,
        engine.manifest,
        engine.probe(),
        assets,
        project_revision=2,
        segment=intent.segment.segment,
        voice=intent.voice.profile,
    )
    submission = engine.submit(request, assets, output_dir, FixtureControl())
    if lose_response:
        submission = engine.reconcile(request).submission
        assert engine.submissions == 1
    validate_submission(request, submission)
    for _ in range(3):
        if engine.inspect(submission).state == "succeeded":
            break
    collected = engine.collect(submission)
    output = validate_collection(request, collected, output_dir)
    audio = n.AudioVersion(
        asset=n.RevisionRef(id="speech_fixture", revision=1),
        project_id=intent.project_id,
        sha256=output.sha256,
        sample_rate=output.sample_rate,
        sample_count=output.sample_count,
        channels=output.channels,
    )
    candidate = n.TakeCandidate(
        candidate_id="candidate_fixture",
        intent=intent,
        submission=submission,
        job_id=request.job_id,
        audio=audio,
        evidence_kind="test_only",
    )
    return request, collected, candidate, output_dir


@pytest.mark.parametrize("engine_type", [PulseSpeechEngine, DeferredSpeechEngine])
def test_independent_engines_same_consumer_and_lost_response(engine_type, tmp_path):
    engine = engine_type()
    request, collected, candidate, output_dir = consume(
        engine, tmp_path, lose_response=True
    )
    assert collected.output.sample_count > 0
    assert (
        n.sample_frames(candidate.audio.sample_count, candidate.audio.sample_rate) == 3
    )
    # Losing the submit response invokes lookup, never another execution.
    recovered = engine.reconcile(request)
    assert validate_collection(request, recovered, output_dir) == collected.output
    assert engine.submissions == 1
    assert engine.collect(collected.submission) == collected
    missing = fixture_request(
        request.intent.model_copy(update={"intent_id": "unknown_intent"})
    )
    missing = missing.model_copy(update={"attempt_id": "unknown_attempt"})
    assert engine.reconcile(missing).state == "unknown"
    assert engine.submissions == 1


def test_generated_schemas_and_operation_descriptors_match():
    for model in dict.fromkeys(n.SCHEMA_MODELS):
        schema = json.loads(
            (
                ROOT / "contracts/schemas/narration" / (model.__name__ + ".json")
            ).read_text(encoding="utf-8")
        )
        assert schema == model.model_json_schema()
        Draft202012Validator.check_schema(schema)
    catalogue = json.loads(
        (ROOT / "contracts/narration-operations.json").read_text(encoding="utf-8")
    )
    assert catalogue == n.operation_catalogue().model_dump(mode="json")
    assert {
        entry["operation"] for entry in catalogue if entry["implemented"]
    } == n.PERSISTED_OPERATIONS
    assert all(
        not entry["implemented"]
        for entry in catalogue
        if entry["operation"].startswith("narration.replace")
    )
    assert len({entry["operation"].replace(".", "_") for entry in catalogue}) == len(
        catalogue
    )


def test_positive_negative_examples():
    for example in json.loads(
        (ROOT / "contracts/narration-examples.json").read_text(encoding="utf-8")
    ):
        model = getattr(n, example["model"])
        if example["valid"]:
            model.model_validate_json(json.dumps(example["value"]))
            Draft202012Validator(model.model_json_schema()).validate(example["value"])
        else:
            with pytest.raises(ValidationError):
                model.model_validate_json(json.dumps(example["value"]))


def test_missing_reference_and_source_revision_conflict(tmp_path):
    engine = PulseSpeechEngine()
    request = fixture_request()
    with pytest.raises(CommandError, match="source changed"):
        validate_generation_input(
            request,
            engine.manifest,
            engine.probe(),
            FixtureAssets(tmp_path / "missing.wav"),
            project_revision=3,
            segment=request.intent.segment.segment,
            voice=request.intent.voice.profile,
        )
    with pytest.raises(CommandError) as error:
        validate_generation_input(
            request,
            engine.manifest,
            engine.probe(),
            FixtureAssets(tmp_path / "missing.wav"),
            project_revision=2,
            segment=request.intent.segment.segment,
            voice=request.intent.voice.profile,
        )
    assert error.value.code == "missing_input"
    for name in ("segment", "voice"):
        current = dict(
            project_revision=2,
            segment=request.intent.segment.segment,
            voice=request.intent.voice.profile,
        )
        current[name] = current[name].model_copy(update={"revision": 2})
        with pytest.raises(CommandError) as error:
            validate_generation_input(
                request,
                engine.manifest,
                engine.probe(),
                FixtureAssets(tmp_path / "missing.wav"),
                **current,
            )
        assert error.value.code == "revision_conflict"


@pytest.mark.parametrize(
    "damage",
    [
        "role",
        "type",
        "hash",
        "samples",
        "rate",
        "bytes",
        "outside",
        "corrupt",
        "truncated",
        "partial",
        "attempt",
    ],
)
def test_wrong_outputs_never_publish(damage, tmp_path):
    request, collected, _, directory = consume(PulseSpeechEngine(), tmp_path)
    artifact = collected.output
    updates = {
        "role": {"role": "model_weights"},
        "type": {"media_type": "video/mp4"},
        "hash": {"sha256": "0" * 64},
        "samples": {"sample_count": 2399},
        "rate": {"sample_rate": 48000},
        "bytes": {"bytes": 45},
    }
    if damage in updates:
        collected = collected.model_copy(
            update={"output": artifact.model_copy(update=updates[damage])}
        )
    elif damage == "outside":
        path = tmp_path / "outside.wav"
        path.write_bytes(Path(artifact.path).read_bytes())
        collected = collected.model_copy(
            update={"output": artifact.model_copy(update={"path": str(path)})}
        )
    elif damage in {"corrupt", "truncated"}:
        path = Path(artifact.path)
        data = b"invalid wave" * 20 if damage == "corrupt" else path.read_bytes()[:-2]
        path.write_bytes(data)
        collected = collected.model_copy(
            update={
                "output": artifact.model_copy(
                    update={
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "bytes": len(data),
                    }
                )
            }
        )
    elif damage == "partial":
        collected = collected.model_copy(update={"state": "partial", "output": None})
    elif damage == "attempt":
        collected = collected.model_copy(
            update={
                "submission": collected.submission.model_copy(
                    update={"attempt_id": "another_attempt"}
                )
            }
        )
    with pytest.raises(CommandError) as error:
        validate_collection(request, collected, directory)
    assert error.value.code == "invalid_output"


def test_late_result_is_retained_without_overwriting_selection(tmp_path):
    _, _, candidate, _ = consume(PulseSpeechEngine(), tmp_path)
    segment = candidate.intent.segment.segment
    voice = candidate.intent.voice.profile
    selected = n.SelectionRevision(
        selection=n.RevisionRef(id="selection_fixture", revision=1),
        project_id=candidate.intent.project_id,
        segment=segment,
        voice=voice,
        candidate_id=candidate.candidate_id,
        policy="draft",
    )
    validate_selection(selected, candidate, None, segment=segment, voice=voice)
    original = selected.model_dump_json()
    changed = segment.model_copy(update={"revision": 2})
    assert candidate_is_stale(candidate, changed, voice)
    with pytest.raises(CommandError) as error:
        validate_selection(selected, candidate, None, segment=changed, voice=voice)
    assert error.value.code == "revision_conflict"
    assert selected.model_dump_json() == original
    assert candidate.intent.segment.segment.revision == 1
    review = n.CandidateReview(
        review=n.RevisionRef(id="review_fixture", revision=1),
        candidate_id=candidate.candidate_id,
        verdict="accepted",
        quality_authority="human",
    )
    approved = selected.model_copy(
        update={"policy": "approved", "review": review.review}
    )
    with pytest.raises(CommandError) as error:
        validate_selection(approved, candidate, review, segment=segment, voice=voice)
    assert error.value.code == "review_required"
    real = candidate.model_copy(update={"evidence_kind": "engine_output"})
    validate_selection(approved, real, review, segment=segment, voice=voice)
    assert (
        candidate.evidence_kind == "test_only"
    )  # Validation branch exercise, no real engine claim.


def fixture_timeline(candidate):
    occurrence = n.NarrationOccurrence(
        occurrence=n.RevisionRef(id="clip_fixture", revision=1),
        segment=candidate.intent.segment.segment,
        selection=n.RevisionRef(id="selection_old", revision=1),
        audio=candidate.audio,
        samples=n.SampleRange(start=0, end=candidate.audio.sample_count),
        start_frame=0,
        duration_frames=2,
    )
    caption = n.CaptionOccurrence(
        caption=n.RevisionRef(id="caption_fixture", revision=1),
        segment=occurrence.segment,
        narration_occurrence=occurrence.occurrence,
        text="2026 ocean.",
        start_frame=0,
        duration_frames=2,
    )
    return n.NarrationTimeline(
        timeline=n.RevisionRef(id="timeline_fixture", revision=1),
        project_id=candidate.intent.project_id,
        duration_frames=60,
        occurrences=(occurrence,),
        captions=(caption,),
    )


def fixture_plan(candidate, timeline):
    occurrence = timeline.occurrences[0]
    return n.ReplacementImpact(
        plan_id="plan_fixture",
        workspace_id=candidate.intent.workspace_id,
        project_id=candidate.intent.project_id,
        project_revision=3,
        timeline=timeline.timeline,
        occurrence=occurrence.occurrence,
        previous_selection=occurrence.selection,
        expected_selection=occurrence.selection,
        candidate_id=candidate.candidate_id,
        candidate_audio=candidate.audio,
        segment=candidate.intent.segment.segment,
        voice=candidate.intent.voice.profile,
        expires_at_unix_ms=2000,
        timing_policy="ripple",
        old_duration_frames=2,
        new_duration_frames=3,
        duration_delta_frames=1,
        changes=(
            n.ImpactChange(
                target=occurrence.occurrence, kind="narration", action="replace"
            ),
            n.ImpactChange(
                target=timeline.captions[0].caption,
                kind="caption",
                action="resize",
                delta_frames=1,
            ),
            n.ImpactChange(
                target=n.RevisionRef(id="independent_visual", revision=1),
                kind="visual_cue",
                action="preserve",
            ),
            n.ImpactChange(
                target=n.RevisionRef(id="lip_fixture", revision=1),
                kind="lip_sync",
                action="needs_update",
            ),
        ),
    )


def test_replacement_expiry_conflict_and_stable_occurrences(tmp_path):
    _, _, candidate, _ = consume(PulseSpeechEngine(), tmp_path)
    timeline = fixture_timeline(candidate)
    plan = fixture_plan(candidate, timeline)
    args = dict(
        workspace_id=candidate.intent.workspace_id,
        project_revision=3,
        now_unix_ms=1000,
        current_selection=timeline.occurrences[0].selection,
        segment=candidate.intent.segment.segment,
        voice=candidate.intent.voice.profile,
    )
    validate_replacement_apply(plan, timeline, candidate, **args)
    logical_selection = args["current_selection"].model_copy(update={"revision": 2})
    reselected = plan.model_copy(update={"expected_selection": logical_selection})
    validate_replacement_apply(
        reselected,
        timeline,
        candidate,
        **{**args, "current_selection": logical_selection},
    )
    other_segment = timeline.occurrences[0].model_copy(
        update={
            "segment": n.RevisionRef(id="unrelated_segment", revision=1),
        }
    )
    with pytest.raises(CommandError) as error:
        validate_replacement_apply(
            plan,
            timeline.model_copy(update={"occurrences": (other_segment,)}),
            candidate,
            **args,
        )
    assert error.value.code == "revision_conflict"
    for key, value, code in [
        ("now_unix_ms", 2000, "expired_plan"),
        ("project_revision", 4, "revision_conflict"),
        (
            "segment",
            n.RevisionRef(id="segment_fixture", revision=2),
            "revision_conflict",
        ),
        (
            "current_selection",
            n.RevisionRef(id="selection_new", revision=1),
            "revision_conflict",
        ),
    ]:
        with pytest.raises(CommandError) as error:
            validate_replacement_apply(
                plan, timeline, candidate, **{**args, key: value}
            )
        assert error.value.code == code
    conflict = plan.model_copy(
        update={
            "changes": (
                *plan.changes,
                n.ImpactChange(
                    target=n.RevisionRef(id="override", revision=1),
                    kind="caption",
                    action="conflict",
                    manual_override=True,
                ),
            )
        }
    )
    with pytest.raises(CommandError) as error:
        validate_replacement_apply(conflict, timeline, candidate, **args)
    assert error.value.code == "replacement_conflict"
    second = timeline.occurrences[0].model_copy(
        update={
            "occurrence": n.RevisionRef(id="clip_reuse", revision=1),
            "start_frame": 30,
        }
    )
    reordered = timeline.model_copy(
        update={
            "timeline": timeline.timeline.model_copy(update={"revision": 2}),
            "occurrences": (second, timeline.occurrences[0]),
        }
    )
    n.NarrationTimeline.model_validate_json(reordered.model_dump_json())
    assert reordered.captions[0].narration_occurrence.id == "clip_fixture"
    with pytest.raises(CommandError) as error:
        validate_replacement_apply(plan, reordered, candidate, **args)
    assert error.value.code == "revision_conflict"


@pytest.mark.parametrize(
    "samples,rate,frames",
    [(48000, 48000, 30), (48001, 48000, 31), (1, 48000, 1), (44101, 44100, 31)],
)
def test_sample_to_frame_rounding(samples, rate, frames):
    assert n.sample_frames(samples, rate) == frames
    assert 0 <= frames * rate - samples * 30 < rate


def test_local_script_edit_keeps_unaffected_segment_revision():
    intent = fixture_intent()
    unchanged = intent.segment
    source = "Changed sentence. " + unchanged.source_text
    script_ref = n.RevisionRef(id=unchanged.script.id, revision=2)
    edited = n.SegmentRevision(
        segment=n.RevisionRef(id="segment_edited", revision=2),
        script=script_ref,
        source_start=0,
        source_end=17,
        source_text="Changed sentence.",
        spoken_text="Changed sentence.",
        display_text="Changed sentence.",
        language="en",
    )
    script = n.ScriptRevision(
        script=script_ref,
        project_id=intent.project_id,
        source_text=source,
        segments=(
            n.ScriptSegmentLink(segment=edited, source_start=0, source_end=17),
            n.ScriptSegmentLink(
                segment=unchanged, source_start=18, source_end=len(source)
            ),
        ),
    )
    assert script.segments[1].segment == unchanged
    assert script.segments[1].segment.script.revision == 1
    assert script.segments[1].source_start != unchanged.source_start


@pytest.mark.parametrize(
    "policy,overflow,valid",
    [
        ("keep_slot", "none", False),
        ("keep_slot", "trim", True),
        ("resize", "none", True),
        ("ripple", "none", True),
        ("ripple", "trim", False),
    ],
)
def test_replacement_timing_choices(policy, overflow, valid, tmp_path):
    _, _, candidate, _ = consume(PulseSpeechEngine(), tmp_path)
    plan = fixture_plan(candidate, fixture_timeline(candidate)).model_dump(mode="json")
    plan.update(timing_policy=policy, speech_overflow=overflow)
    if valid:
        n.ReplacementImpact.model_validate_json(json.dumps(plan))
    else:
        with pytest.raises(ValidationError):
            n.ReplacementImpact.model_validate_json(json.dumps(plan))


def test_profile_schema_revision_and_binding_block_before_submit(tmp_path):
    engine = PulseSpeechEngine()
    intent = fixture_intent()
    for voice, code in [
        (
            intent.voice.model_copy(
                update={
                    "settings": intent.voice.settings.model_copy(
                        update={"schema_revision": 2}
                    )
                }
            ),
            "unsupported_settings",
        ),
        (
            intent.voice.model_copy(
                update={"binding": DeferredSpeechEngine().manifest.binding}
            ),
            "incompatible_module",
        ),
    ]:
        request = fixture_request(intent.model_copy(update={"voice": voice}))
        with pytest.raises(CommandError) as error:
            validate_generation_input(
                request,
                engine.manifest,
                engine.probe(),
                FixtureAssets(tmp_path / "missing"),
                project_revision=2,
                segment=intent.segment.segment,
                voice=intent.voice.profile,
            )
        assert error.value.code == code
    assert engine.submissions == 0


def test_capability_and_dependency_boundaries():
    engine = PulseSpeechEngine()
    exceeded = engine.probe().model_copy(update={"cancellation": "scoped"})
    with pytest.raises(CommandError) as error:
        validate_probe(engine.manifest, exceeded)
    assert error.value.code == "invalid_probe"
    unavailable = n.GenerationProbe(
        ready=False, reference_conditioned=False, reason="missing model/runtime"
    )
    with pytest.raises(CommandError) as error:
        validate_probe(engine.manifest, unavailable)
    assert error.value.code == "capability_unavailable"
    assert not hasattr(engine, "cancel")
    for path in (ROOT / "nagiflow_d1/contracts").glob("narration*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports = [node.module or ""]
            else:
                continue
            assert not any(
                name.split(".")[0]
                in {
                    "PySide6",
                    "fastapi",
                    "torch",
                    "voxcpm",
                    "sqlite3",
                    "core",
                    "adapters",
                }
                for name in imports
            )


def test_schema_2_writer_refuses_reserved_schema_3_before_touching_data(tmp_path):
    from nagiflow_d1.core import Store

    workspace = tmp_path / "future-workspace"
    workspace.mkdir()
    marker = workspace / "d1-workspace.json"
    marker.write_text(
        json.dumps(
            {
                "schema_version": 3,
                "workspace_id": "future_fixture",
                "required_features": ["narration.v1", "timeline.occurrences.v1"],
            }
        ),
        encoding="utf-8",
    )
    (workspace / "d1.sqlite").write_bytes(
        b"Preserved opaque fixture; must not be opened"
    )
    before = {p.name: p.read_bytes() for p in workspace.iterdir()}
    with pytest.raises(CommandError) as error:
        Store(workspace, [])
    assert error.value.code == "unsupported_schema"
    assert {p.name: p.read_bytes() for p in workspace.iterdir()} == before
