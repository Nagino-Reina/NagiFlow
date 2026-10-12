"""Single-writer persistence, admission, publication and failure recovery."""

import json
from pathlib import Path

import pytest

from nagiflow_d1.contracts import narration as n
from nagiflow_d1.contracts.errors import CommandError
from nagiflow_d1.core import Store
from nagiflow_d1.narration_store import NarrationStore
from nagiflow_d1.speech import SpeechRegistry
from nagiflow_d1.speech_jobs import SpeechJobs
from nagiflow_d1.storage import canonical, digest_file, durable_json
from narration_fixtures import PulseSpeechEngine, DeferredSpeechEngine, fixture_intent
from test_narration_contracts import reference_file


def registry(root, engine=None):
    engine = engine or PulseSpeechEngine()
    model = root / "synthetic-model.txt"
    if not model.exists():
        model.write_text(
            "Test-only bundle component; no speech model.", encoding="utf-8"
        )

    def validate(settings):
        if settings != fixture_intent().voice.settings:
            raise CommandError(
                "unsupported_settings", "Fixture accepts only exact published settings"
            )

    result = SpeechRegistry(test_mode=True)
    result.register(
        engine,
        validate_settings=validate,
        bundles={n.RevisionRef(id="model_fixture", revision=1): {"fixture": model}},
    )
    return result, engine


class Client:
    def __init__(self, store):
        self.store = store
        self.workspace_id = store.workspace_id
        self.project_id = None
        self.revision = 0
        self.counter = 0

    def body(self, operation, arguments=None, **overrides):
        self.counter += 1
        return {
            "request_id": str(self.counter),
            "operation": operation,
            "workspace_id": self.workspace_id,
            "project_id": self.project_id,
            "expected_revision": self.revision,
            "idempotency_key": "key-" + str(self.counter),
            "arguments": arguments or {},
            **overrides,
        }

    def call(self, operation, arguments=None, **overrides):
        result = self.store.handle(self.body(operation, arguments, **overrides))
        assert result["status"] == "ok", result
        if "result_revision" in result:
            self.revision = result["result_revision"]
        elif "revision" in result["result"]:
            self.revision = result["result"]["revision"]
        return result["result"]


def populate(store, root, engine):
    c = Client(store)
    c.project_id = c.call(
        "project.create", {"name": "Narration fixture"}, expected_revision=None
    )["project_id"]
    reference = reference_file(root)
    asset_id = c.call("asset.import", {"path": str(reference), "kind": "audio"})[
        "asset_id"
    ]
    intent = fixture_intent(engine.manifest.binding, digest_file(reference))
    segment = intent.segment
    script = n.ScriptRevision(
        script=segment.script,
        project_id=c.project_id,
        source_text=segment.source_text,
        segments=(
            n.ScriptSegmentLink(
                segment=segment, source_start=0, source_end=len(segment.source_text)
            ),
        ),
    )
    c.call(
        "script.put",
        {"script": script.model_dump(mode="json"), "expected_script_revision": 0},
    )
    audio = intent.voice.references[0].audio.model_copy(
        update={
            "project_id": c.project_id,
            "asset": n.RevisionRef(id=asset_id, revision=1),
        }
    )
    ref = intent.voice.references[0].model_copy(update={"audio": audio})
    voice = intent.voice.model_copy(
        update={"project_id": c.project_id, "references": (ref,)}
    )
    c.call(
        "voice.profile.register",
        {"voice": voice.model_dump(mode="json"), "expected_profile_revision": 0},
    )
    return c, script, voice


@pytest.fixture
def writer(tmp_path):
    speech, engine = registry(tmp_path)
    store = NarrationStore(tmp_path / "schema3", [tmp_path], speech=speech)
    try:
        c, script, voice = populate(store, tmp_path, engine)
        yield store, c, script, voice, engine
    finally:
        store.close()


def submit(c, script, voice):
    return c.call(
        "generation.submit",
        {
            "segment": script.segments[0].segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
        },
    )["job_id"]


def complete(store, job_id):
    loop = SpeechJobs(store)
    for _ in range(4):
        loop.step(job_id)
    row = store.db.execute("SELECT * FROM speech_job WHERE id=?", (job_id,)).fetchone()
    assert row["state"] == "succeeded", dict(row)
    return store.latest(
        row["project_id"], "candidate", row["candidate_id"], n.TakeCandidate
    )


def select(c, candidate, expected=0):
    return c.call(
        "selection.set",
        {
            "segment": candidate.intent.segment.segment.model_dump(),
            "voice": candidate.intent.voice.profile.model_dump(),
            "candidate_id": candidate.candidate_id,
            "expected_selection_revision": expected,
            "policy": "draft",
        },
    )


def test_persistence_scene_history_and_duplicate_publication(writer):
    store, c, script, voice, engine = writer
    scene = n.SceneRevision(
        scene=n.RevisionRef(id="scene", revision=1),
        project_id=c.project_id,
        segments=(script.segments[0].segment.segment,),
    )
    c.call(
        "scene.put",
        {"scene": scene.model_dump(mode="json"), "expected_scene_revision": 0},
    )
    job = submit(c, script, voice)
    candidate = complete(store, job)
    first = select(c, candidate)
    second = select(c, candidate, 1)
    row = store.db.execute("SELECT * FROM speech_job WHERE id=?", (job,)).fetchone()
    collection = engine.collect(candidate.submission)
    for _ in range(3):
        assert SpeechJobs(store).publish(row, collection) == candidate
    assert (
        store.db.execute(
            "SELECT COUNT(*) FROM narration_record WHERE kind='candidate'"
        ).fetchone()[0]
        == 1
    )
    assert (
        store.db.execute(
            "SELECT COUNT(*) FROM narration_event WHERE kind='succeeded'"
        ).fetchone()[0]
        == 1
    )
    assert (
        n.SelectionRevision.model_validate(second).previous_selection
        == n.SelectionRevision.model_validate(first).selection
    )
    workspace = store.workspace
    store.close()
    reopened = NarrationStore(workspace, [], speech=store.speech)
    try:
        assert (
            reopened.latest(c.project_id, "script", script.script.id, n.ScriptRevision)
            == script
        )
        assert (
            reopened.latest(c.project_id, "scene", scene.scene.id, n.SceneRevision)
            == scene
        )
        assert (
            reopened.exact(c.project_id, "voice", voice.profile, n.VoiceProfileRevision)
            == voice
        )
        assert (
            reopened.latest(
                c.project_id,
                "selection",
                second["selection"]["id"],
                n.SelectionRevision,
            ).model_dump(mode="json")
            == second
        )
        assert (
            reopened.exact(
                c.project_id,
                "selection",
                n.SelectionRevision.model_validate(first).selection,
                n.SelectionRevision,
            ).model_dump(mode="json")
            == first
        )
    finally:
        reopened.close()
        # Fixture teardown owns this replacement handle.
        store.db = reopened.db
        store.lock = reopened.lock


@pytest.mark.parametrize("engine_type", [PulseSpeechEngine, DeferredSpeechEngine])
def test_replaceable_engines_and_frozen_project_inputs(tmp_path, engine_type):
    speech, engine = registry(tmp_path, engine_type())
    store = NarrationStore(tmp_path / "workspace", [tmp_path], speech=speech)
    try:
        c, script, voice = populate(store, tmp_path, engine)
        revision = c.revision
        job = submit(c, script, voice)
        assert c.revision == revision
        c.call(
            "scene.put",
            {
                "scene": {
                    "scene": {"id": "unrelated", "revision": 1},
                    "project_id": c.project_id,
                },
                "expected_scene_revision": 0,
            },
        )
        candidate = complete(store, job)
        select(c, candidate)
        assert candidate.evidence_kind == "test_only"
        assert candidate.intent.project_revision == revision
        assert engine.submissions == 1
    finally:
        store.close()


def test_receipt_lost_response_restart_and_hash_conflict(writer):
    store, c, script, voice, _ = writer
    body = c.body(
        "generation.submit",
        {
            "segment": script.segments[0].segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
        },
    )

    def lost():
        raise RuntimeError("Injected lost response after commit")

    store.after_commit = lost
    with pytest.raises(RuntimeError):
        store.handle(body)
    store.after_commit = None
    first = store.handle(body)
    assert store.handle({**body, "request_id": "reconnect"}) == first
    assert store.db.execute("SELECT COUNT(*) FROM speech_job").fetchone()[0] == 1
    bad = {**body, "expected_revision": 999}
    assert store.handle(bad)["error"]["code"] == "idempotency_conflict"
    receipt = store.db.execute(
        "SELECT result FROM receipt WHERE operation='generation.submit'"
    ).fetchone()[0]
    assert json.loads(receipt) == first


def test_source_change_late_result_never_overwrites_selection(writer):
    store, c, script, voice, _ = writer
    first = complete(store, submit(c, script, voice))
    selected = select(c, first)
    late_job = submit(c, script, voice)
    segment = script.segments[0].segment
    new_ref = n.RevisionRef(id=script.script.id, revision=2)
    changed = segment.model_copy(
        update={
            "segment": n.RevisionRef(id=segment.segment.id, revision=2),
            "script": new_ref,
            "spoken_text": "Changed speech.",
        }
    )
    new_script = script.model_copy(
        update={
            "script": new_ref,
            "segments": (script.segments[0].model_copy(update={"segment": changed}),),
        }
    )
    c.call(
        "script.put",
        {"script": new_script.model_dump(mode="json"), "expected_script_revision": 1},
    )
    late = complete(store, late_job)
    assert late.intent.segment == segment
    assert (
        store.latest(
            c.project_id, "selection", selected["selection"]["id"], n.SelectionRevision
        ).model_dump(mode="json")
        == selected
    )
    body = c.body(
        "selection.set",
        {
            "segment": changed.segment.model_dump(),
            "voice": voice.profile.model_dump(),
            "candidate_id": late.candidate_id,
            "expected_selection_revision": 1,
            "policy": "draft",
        },
    )
    assert store.handle(body)["error"]["code"] == "revision_conflict"
    page = c.call("candidate.list", {"segment_id": segment.segment.id, "limit": 1})
    assert len(page["candidates"]) == 1 and page["next_cursor"]
    assert (
        len(
            c.call(
                "candidate.list",
                {"segment_id": segment.segment.id, "cursor": page["next_cursor"]},
            )["candidates"]
        )
        == 1
    )


def test_unchanged_segment_original_mapping_and_revision_conflict(writer):
    store, c, script, _, _ = writer
    shifted = script.model_copy(
        update={
            "script": n.RevisionRef(id=script.script.id, revision=2),
            "source_text": "Prefix " + script.source_text,
            "segments": (
                script.segments[0].model_copy(
                    update={
                        "source_start": 7,
                        "source_end": 7 + len(script.source_text),
                    }
                ),
            ),
        }
    )
    c.call(
        "script.put",
        {"script": shifted.model_dump(mode="json"), "expected_script_revision": 1},
    )
    assert (
        store.latest(
            c.project_id,
            "segment",
            script.segments[0].segment.segment.id,
            n.SegmentRevision,
        )
        == script.segments[0].segment
    )
    altered = script.segments[0].segment.model_copy(
        update={"spoken_text": "Fabricated retained revision"}
    )
    bad = shifted.model_copy(
        update={
            "script": n.RevisionRef(id=script.script.id, revision=3),
            "segments": (shifted.segments[0].model_copy(update={"segment": altered}),),
        }
    )
    assert (
        store.handle(
            c.body(
                "script.put",
                {"script": bad.model_dump(mode="json"), "expected_script_revision": 2},
            )
        )["error"]["code"]
        == "revision_conflict"
    )


def test_permissions_scope_settings_and_fixture_approval(writer):
    store, c, script, voice, _ = writer
    body = c.body("script.inspect", {"script_id": script.script.id})
    assert store.handle(body, "external")["error"]["code"] == "forbidden"
    store.grants["reader"] = (frozenset({"project.read"}), "automated_check")
    assert store.handle(body, "reader")["status"] == "ok"
    assert (
        store.handle(
            c.body(
                "script.put",
                {
                    "script": script.model_dump(mode="json"),
                    "expected_script_revision": 0,
                },
            ),
            "reader",
        )["error"]["code"]
        == "forbidden"
    )
    assert (
        store.handle({**body, "actor": "human"})["error"]["code"] == "invalid_request"
    )
    assert (
        store.handle({**body, "workspace_id": "other"})["error"]["code"]
        == "wrong_workspace"
    )
    candidate = complete(store, submit(c, script, voice))
    review = c.call(
        "candidate.review",
        {
            "candidate_id": candidate.candidate_id,
            "verdict": "accepted",
            "expected_review_revision": 0,
        },
    )
    approved = c.body(
        "selection.set",
        {
            "segment": candidate.intent.segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
            "candidate_id": candidate.candidate_id,
            "expected_selection_revision": 0,
            "policy": "approved",
            "review": review["review"],
        },
    )
    assert store.handle(approved)["error"]["code"] == "review_required"
    bad_voice = voice.model_copy(
        update={
            "profile": n.RevisionRef(id=voice.profile.id, revision=2),
            "settings": voice.settings.model_copy(update={"seed": 1}),
        }
    )
    assert (
        store.handle(
            c.body(
                "voice.profile.register",
                {
                    "voice": bad_voice.model_dump(mode="json"),
                    "expected_profile_revision": 1,
                },
            )
        )["error"]["code"]
        == "unsupported_settings"
    )


def test_restart_unknown_reconcile_without_resubmission(tmp_path):
    class DurableLostEngine(PulseSpeechEngine):
        def submit(self, request, assets, output_dir, control):
            submission = super().submit(request, assets, output_dir, control)
            durable_json(
                tmp_path / "provider-evidence.json",
                self.collect(submission).model_dump(mode="json"),
            )
            raise TimeoutError("Accepted externally; response lost")

        def reconcile(self, request):
            return n.GenerationCollection.model_validate_json(
                (tmp_path / "provider-evidence.json").read_text()
            )

    speech, engine = registry(tmp_path, DurableLostEngine())
    store = NarrationStore(tmp_path / "workspace", [tmp_path], speech=speech)
    c, script, voice = populate(store, tmp_path, engine)
    job = submit(c, script, voice)
    SpeechJobs(store).step(job)
    assert (
        store.db.execute("SELECT state FROM speech_job WHERE id=?", (job,)).fetchone()[
            0
        ]
        == "unknown"
    )
    store.close()
    fresh_speech, fresh_engine = registry(tmp_path, DurableLostEngine())
    store = NarrationStore(tmp_path / "workspace", [], speech=fresh_speech)
    try:
        candidate = complete(store, job)
        assert candidate.evidence_kind == "test_only"
        assert engine.submissions == 1 and fresh_engine.submissions == 0
    finally:
        store.close()


def test_unknown_without_evidence_is_never_retried(writer):
    store, c, script, voice, engine = writer
    job = submit(c, script, voice)
    store.db.execute("UPDATE speech_job SET state='unknown' WHERE id=?", (job,))
    loop = SpeechJobs(store)
    for _ in range(3):
        loop.step(job)
    assert engine.submissions == 0
    assert c.call("job.inspect", {"job_id": job})["state"] == "unknown"
    assert (
        c.call("candidate.list", {"segment_id": script.segments[0].segment.segment.id})[
            "candidates"
        ]
        == []
    )


@pytest.mark.parametrize(
    "fault", ["hash", "sample_count", "outside", "submission", "partial", "corrupt"]
)
def test_invalid_output_cannot_publish(writer, tmp_path, fault):
    store, c, script, voice, engine = writer
    job = submit(c, script, voice)
    loop = SpeechJobs(store)
    original = engine.collect

    def collect(submission):
        result = original(submission)
        if fault == "partial":
            return result.model_copy(update={"state": "partial", "output": None})
        if fault == "submission":
            return result.model_copy(
                update={
                    "submission": submission.model_copy(
                        update={"provider_submission_id": "wrong"}
                    )
                }
            )
        artifact = result.output
        if fault == "corrupt":
            Path(artifact.path).write_bytes(b"bad wav" * 100)
            artifact = artifact.model_copy(
                update={
                    "bytes": Path(artifact.path).stat().st_size,
                    "sha256": digest_file(Path(artifact.path)),
                }
            )
        elif fault == "outside":
            artifact = artifact.model_copy(
                update={"path": str(tmp_path / "escape.wav")}
            )
        else:
            artifact = artifact.model_copy(
                update={"sha256": "0" * 64}
                if fault == "hash"
                else {"sample_count": 123}
            )
        return result.model_copy(update={"output": artifact})

    engine.collect = collect
    loop.step(job)
    assert (
        c.call("candidate.list", {"segment_id": script.segments[0].segment.segment.id})[
            "candidates"
        ]
        == []
    )
    assert c.call("job.inspect", {"job_id": job})["state"] == "failed"


def test_schema_floor_and_old_writer_matching_data(tmp_path):
    old_path = tmp_path / "schema2"
    old = Store(old_path, [])
    body = {
        "request_id": "old",
        "workspace_id": old.workspace_id,
        "operation": "project.create",
        "idempotency_key": "old",
        "arguments": {"name": "Preserved old data"},
    }
    receipt = old.handle(body)
    old.close()
    hashes = {p.name: digest_file(p) for p in old_path.iterdir() if p.is_file()}
    with pytest.raises(CommandError, match="matching"):
        NarrationStore(old_path, [])
    assert {p.name: digest_file(p) for p in old_path.iterdir() if p.is_file()} == hashes
    old = Store(old_path, [])
    assert old.handle(body) == receipt
    old.close()
    new_path = tmp_path / "schema3"
    new = NarrationStore(new_path, [])
    new.close()
    hashes = {p.name: digest_file(p) for p in new_path.iterdir() if p.is_file()}
    with pytest.raises(CommandError):
        Store(new_path, [])
    assert {p.name: digest_file(p) for p in new_path.iterdir() if p.is_file()} == hashes
    marker = new_path / "d1-workspace.json"
    value = json.loads(marker.read_text())
    value["required_features"].append("unsupported.feature")
    marker.write_text(canonical(value), encoding="utf-8")
    with pytest.raises(CommandError):
        NarrationStore(new_path, [])


def test_public_history_after_reopen_and_interrupted_publication(writer):
    store, c, script, voice, engine = writer
    first = complete(store, submit(c, script, voice))
    chosen = select(c, first)
    job = submit(c, script, voice)
    saved = store.save

    def fail_publication(project_id, kind, ref, value):
        if kind == "candidate":
            raise RuntimeError("Publication interrupted inside SQLite transaction")
        return saved(project_id, kind, ref, value)

    store.save = fail_publication
    SpeechJobs(store).step(job)
    store.save = saved
    assert c.call("job.inspect", {"job_id": job})["state"] == "unknown"
    assert (
        len(
            c.call(
                "candidate.list", {"segment_id": script.segments[0].segment.segment.id}
            )["candidates"]
        )
        == 1
    )
    workspace = store.workspace
    store.close()
    # Collection evidence is durable; no engine is needed to finish publication.
    reopened = NarrationStore(workspace, [])
    try:
        second = complete(reopened, job)
        assert second.candidate_id != first.candidate_id
        c.store = reopened
        assert c.call("project.summary")["narration"]["selection_history"] == [chosen]
        assert (
            len(
                c.call(
                    "candidate.list",
                    {"segment_id": script.segments[0].segment.segment.id},
                )["candidates"]
            )
            == 2
        )
        assert engine.submissions == 2
        assert (
            c.call("voice.profile.inspect", {"profile": voice.profile.model_dump()})[
                "probe"
            ]["ready"]
            is False
        )
    finally:
        reopened.close()
        store.db = reopened.db
        store.lock = reopened.lock


@pytest.mark.parametrize("target", ["model", "reference"])
def test_changed_input_bytes_block_admission(writer, tmp_path, target):
    store, c, script, voice, engine = writer
    if target == "model":
        (tmp_path / "synthetic-model.txt").write_text(
            "Changed component", encoding="utf-8"
        )
    else:
        path = store.voice_assets(voice).resolve(voice.references[0].audio.asset)
        path.write_bytes(b"Changed managed reference")
    result = store.handle(
        c.body(
            "generation.submit",
            {
                "segment": script.segments[0].segment.segment.model_dump(),
                "voice": voice.profile.model_dump(),
            },
        )
    )
    assert result["status"] == "error"
    assert result["error"]["code"] in {"incompatible_model", "invalid_output"}
    assert store.db.execute("SELECT COUNT(*) FROM speech_job").fetchone()[0] == 0
    assert engine.submissions == 0


def test_profile_change_and_removed_segment_preserve_candidates(writer):
    store, c, script, voice, _ = writer
    job = submit(c, script, voice)
    revised = voice.model_copy(
        update={"profile": n.RevisionRef(id=voice.profile.id, revision=2)}
    )
    c.call(
        "voice.profile.register",
        {"voice": revised.model_dump(mode="json"), "expected_profile_revision": 1},
    )
    candidate = complete(store, job)
    assert candidate.intent.voice == voice
    result = store.handle(
        c.body(
            "selection.set",
            {
                "segment": script.segments[0].segment.segment.model_dump(),
                "voice": revised.profile.model_dump(),
                "candidate_id": candidate.candidate_id,
                "expected_selection_revision": 0,
                "policy": "draft",
            },
        )
    )
    assert result["error"]["code"] == "revision_conflict"
    segment = script.segments[0].segment
    new_ref = n.RevisionRef(id=script.script.id, revision=2)
    different = segment.model_copy(
        update={
            "segment": n.RevisionRef(id="new_segment", revision=1),
            "script": new_ref,
        }
    )
    removed = script.model_copy(
        update={
            "script": new_ref,
            "segments": (script.segments[0].model_copy(update={"segment": different}),),
        }
    )
    c.call(
        "script.put",
        {"script": removed.model_dump(mode="json"), "expected_script_revision": 1},
    )
    result = store.handle(
        c.body(
            "generation.submit",
            {
                "segment": segment.segment.model_dump(),
                "voice": revised.profile.model_dump(),
            },
        )
    )
    assert result["error"]["code"] == "revision_conflict"
    assert (
        len(c.call("candidate.list", {"segment_id": segment.segment.id})["candidates"])
        == 1
    )


def test_review_authority_and_cross_project_resolution(writer):
    store, c, script, voice, _ = writer
    candidate = complete(store, submit(c, script, voice))
    store.grants["automated"] = (frozenset({"quality.review"}), "automated_check")
    body = c.body(
        "candidate.review",
        {
            "candidate_id": candidate.candidate_id,
            "verdict": "accepted",
            "expected_review_revision": 0,
        },
    )
    assert store.handle(body, "automated")["error"]["code"] == "invalid_request"
    c.call(
        "candidate.review",
        {
            "candidate_id": candidate.candidate_id,
            "verdict": "rejected",
            "expected_review_revision": 0,
        },
    )
    result = store.handle(
        c.body(
            "selection.set",
            {
                "segment": candidate.intent.segment.segment.model_dump(),
                "voice": voice.profile.model_dump(),
                "candidate_id": candidate.candidate_id,
                "expected_selection_revision": 0,
                "policy": "draft",
            },
        )
    )
    assert result["error"]["code"] == "review_required"
    other = store.handle(
        {
            "request_id": "other",
            "operation": "project.create",
            "workspace_id": store.workspace_id,
            "idempotency_key": "other",
            "arguments": {"name": "Other project"},
        }
    )["result"]["project_id"]
    inspect = c.body(
        "voice.profile.inspect",
        {"profile": voice.profile.model_dump()},
        project_id=other,
    )
    assert store.handle(inspect)["error"]["code"] == "missing_input"


def test_metadata_rollback_and_exclusive_writer(writer):
    store, c, script, _, _ = writer
    with pytest.raises(CommandError) as error:
        NarrationStore(store.workspace, [])
    assert error.value.code == "workspace_busy"
    scene = {"scene": {"id": "rollback", "revision": 1}, "project_id": c.project_id}
    body = c.body("scene.put", {"scene": scene, "expected_scene_revision": 0})

    def fail():
        raise RuntimeError("Crash before command commit")

    store.before_commit = fail
    with pytest.raises(RuntimeError):
        store.handle(body)
    store.before_commit = None
    assert (
        store.db.execute(
            "SELECT COUNT(*) FROM narration_record WHERE kind='scene'"
        ).fetchone()[0]
        == 0
    )
    assert (
        store.db.execute(
            "SELECT COUNT(*) FROM receipt WHERE operation='scene.put'"
        ).fetchone()[0]
        == 0
    )
    assert store.handle(body)["status"] == "ok"
    assert store.handle(body)["status"] == "ok"
    assert (
        store.db.execute(
            "SELECT COUNT(*) FROM narration_record WHERE kind='scene'"
        ).fetchone()[0]
        == 1
    )


def test_receipt_reopen_and_conflicting_duplicate_output(writer):
    store, c, script, voice, engine = writer
    body = c.body(
        "generation.submit",
        {
            "segment": script.segments[0].segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
        },
    )
    accepted = store.handle(body)
    candidate = complete(store, accepted["result"]["job_id"])
    row = store.db.execute(
        "SELECT * FROM speech_job WHERE id=?", (candidate.job_id,)
    ).fetchone()
    collection = engine.collect(candidate.submission)
    output = Path(collection.output.path)
    bytes_ = output.read_bytes()
    output.write_bytes(bytes_[:-2] + b"\x00\x00")
    different = collection.model_copy(
        update={
            "output": collection.output.model_copy(
                update={"sha256": digest_file(output)}
            )
        }
    )
    with pytest.raises(CommandError) as error:
        SpeechJobs(store).publish(row, different)
    assert error.value.code == "invalid_output"
    assert (
        store.latest(c.project_id, "candidate", candidate.candidate_id, n.TakeCandidate)
        == candidate
    )
    workspace = store.workspace
    store.close()
    reopened = NarrationStore(workspace, [])
    try:
        assert reopened.handle({**body, "request_id": "after-restart"}) == accepted
        assert reopened.handle([])["error"]["code"] == "invalid_request"
        assert (
            reopened.db.execute(
                "SELECT COUNT(*) FROM narration_record WHERE kind='candidate'"
            ).fetchone()[0]
            == 1
        )
    finally:
        reopened.close()
        store.db = reopened.db
        store.lock = reopened.lock


def test_production_registry_refuses_synthetic_bootstrap(tmp_path):
    speech = SpeechRegistry()
    with pytest.raises(CommandError) as error:
        speech.register(
            PulseSpeechEngine(), validate_settings=lambda _: None, bundles={}
        )
    assert error.value.code == "forbidden"


def test_staged_inputs_and_unsupported_sidecars_are_preserved(writer):
    store, c, script, voice, engine = writer
    original = engine.submit
    seen = []

    def submit_staged(request, assets, folder, control):
        path = assets.resolve(request.intent.voice.references[0].audio.asset)
        assert path.is_relative_to(folder / "inputs")
        assert path.stat().st_mode & 0o222 == 0
        seen.append(path)
        return original(request, assets, folder, control)

    engine.submit = submit_staged
    complete(store, submit(c, script, voice))
    assert len(seen) == 1
    payload = {"opaque_future_occurrences": ["preserve-me"]}
    store.save(
        c.project_id, "timeline", n.RevisionRef(id="timeline", revision=1), payload
    )
    asset = voice.references[0].audio.asset.id
    result = store.handle(
        c.body(
            "composition.set",
            {
                "composition": {
                    "duration": 3,
                    "layers": [{"asset_id": asset, "kind": "audio", "duration": 3}],
                }
            },
        )
    )
    assert result["error"]["code"] == "incompatible_schema"
    assert store.db.execute(
        "SELECT payload FROM narration_record WHERE kind='timeline'"
    ).fetchone()[0] == canonical(payload)
