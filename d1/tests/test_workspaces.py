"""Narration UI consumers use public commands and preserve local context."""

from copy import deepcopy
import json

from PySide6.QtCore import QCoreApplication
import pytest

from nagiflow_d1.editor import Editor
from nagiflow_d1.workspaces import Workspaces
from nagiflow_d1.narration_store import NarrationStore
from test_narration_writer import Client, complete, populate, registry, submit


@pytest.fixture
def workspace_ui(tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    speech, engine = registry(tmp_path)
    store = NarrationStore(tmp_path / "Workspace", [tmp_path], speech=speech)
    client, script, voice = populate(store, tmp_path, engine)
    calls = []

    def invoke(operation, arguments=None, **extra):
        calls.append(operation)
        return store.handle(client.body(operation, arguments, **extra))

    editor = Editor(store.workspace, invoke, lambda _: None)
    model = Workspaces(editor)
    yield store, client, script, voice, editor, model, calls, app
    model.timer.stop()
    store.close()


def test_drafts_origin_scroll_and_reopen(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    model.editText("spoken", "Local uncommitted text")
    model.setScroll("author", 180)
    model.fromClip()
    model.switchPage(1)
    model.switchPage(2)
    assert model.draft["spoken"] == "Local uncommitted text"
    assert model.scrollState["author"] == 180
    reopened = Workspaces(editor)
    try:
        assert reopened.draft == model.draft
        assert reopened.page == 2
        assert reopened.state["origin"] == model.state["origin"]
        assert reopened.project == client.project_id
        reopened.saveScript()
        saved = client.call("script.inspect", {"script_id": script.script.id})
        assert (
            saved["segments"][0]["segment"]["spoken_text"] == "Local uncommitted text"
        )
        assert saved["script"]["revision"] == 2
        assert not reopened.draft["dirty"]
        assert {"script.inspect", "script.put", "voice.profile.inspect"} <= set(calls)
        assert app is not None
    finally:
        reopened.timer.stop()


def test_external_revision_cannot_overwrite_or_auto_rebase(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    model.editText("spoken", "Local draft")
    client.call(
        "scene.put",
        {
            "scene": {
                "scene": {"id": "outside", "revision": 1},
                "project_id": client.project_id,
            },
            "expected_scene_revision": 0,
        },
    )
    model.refresh()
    assert model.conflict and model.draft["spoken"] == "Local draft"
    model.saveScript()
    assert editor.error and "revision_conflict" in editor.message
    assert (
        client.call("script.inspect", {"script_id": script.script.id})["script"][
            "revision"
        ]
        == 1
    )
    model.resolveDraft(True)
    model.saveScript()
    assert not editor.error
    assert (
        client.call("script.inspect", {"script_id": script.script.id})["script"][
            "revision"
        ]
        == 2
    )


def test_candidates_review_draft_selection_and_stale_rejection(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    job = submit(client, script, voice)
    candidate = complete(store, job)
    model.refresh()
    model.selectCandidate(candidate.candidate_id)
    assert model.candidate["evidence_kind"] == "test_only"
    assert model.waveform
    model.reviewCandidate("accepted")
    model.useCandidate("approved")
    assert editor.error
    model.useCandidate("draft")
    assert not editor.error and model.candidate["selected"]
    model.editText("spoken", "Changed speech")
    model.saveScript()
    assert model.candidate["stale"]
    model.selectCandidate(candidate.candidate_id)
    model.useCandidate("draft")
    assert editor.error
    assert (
        model.summary["narration"]["selection_history"][0]["candidate_id"]
        == candidate.candidate_id
    )
    assert {
        "candidate.list",
        "candidate.review",
        "selection.set",
        "job.inspect",
    } <= set(calls)
    assert any(t["id"] == job and t["state"] == "succeeded" for t in model.tasks)


def test_scene_link_preserves_other_segments_and_missing_engine(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    model.linkScene("lesson", True)
    assert model.sceneList[0]["linked"]
    model.linkScene("lesson", False)
    assert not model.sceneList[0]["linked"]
    from nagiflow_d1.speech import SpeechRegistry

    store.speech = SpeechRegistry()
    model.refresh()
    assert not model.voice["probe"]["ready"]
    model.generate()
    assert editor.error and "unavailable" in editor.message
    model.editText("display", "Editable without speech engine")
    model.saveScript()
    assert not editor.error
    model.editProfile(
        json.dumps(
            {
                "voice": voice.model_copy(
                    update={"profile": voice.profile.model_copy(update={"revision": 2})}
                ).model_dump(mode="json"),
                "expected_profile_revision": 1,
            }
        )
    )
    model.registerProfile()
    assert editor.error and model.profileDraft
    assert "voice.profile.register" in calls


def test_empty_workspace_new_script_and_invalid_input(tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    store = NarrationStore(tmp_path / "Empty", [])
    client = Client(store)
    client.project_id = client.call(
        "project.create", {"name": "Empty synthetic fixture"}, expected_revision=None
    )["project_id"]

    def invoke(operation, arguments=None, **extra):
        return store.handle(client.body(operation, arguments, **extra))

    editor = Editor(store.workspace, invoke, lambda _: None)
    model = Workspaces(editor)
    try:
        assert model.segments == [] and model.candidates == [] and model.tasks == []
        model.newScript()
        model.editText("source", "Source")
        model.saveScript()
        assert editor.error and model.draft["source"] == "Source"
        model.editText("spoken", "Spoken")
        model.editText("display", "Caption")
        model.saveScript()
        assert not editor.error and len(model.segments) == 1
        model.newScript()
        model.refresh()
        assert model.selectedSegment == ""
        assert model.draft["source"] == ""
        assert app is not None
    finally:
        model.timer.stop()
        store.close()


def test_review_conflict_preserves_local_note(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    candidate = complete(store, submit(client, script, voice))
    model.refresh()
    model.selectCandidate(candidate.candidate_id)
    model.editReviewNote("Local review note")
    client.call(
        "candidate.review",
        {
            "candidate_id": candidate.candidate_id,
            "verdict": "rejected",
            "expected_review_revision": 0,
        },
    )
    model.refresh()
    model.reviewCandidate("accepted")
    assert editor.error and "revision_conflict" in editor.message
    assert model.reviewNote == "Local review note"
    assert model.candidate["review"]["verdict"] == "rejected"


def test_changed_source_mapping_preserves_sibling_versions(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    document = deepcopy(script.model_dump(mode="json"))
    document["script"]["revision"] = 2
    first = document["segments"][0]
    second = deepcopy(first)
    second["segment"]["segment"] = {"id": "sibling", "revision": 1}
    second["segment"]["script"] = document["script"]
    start = len(document["source_text"]) + 1
    second["source_start"] = second["segment"]["source_start"] = start
    second["source_end"] = second["segment"]["source_end"] = start + len(
        second["segment"]["source_text"]
    )
    document["source_text"] += "\n" + second["segment"]["source_text"]
    document["segments"].append(second)
    client.call("script.put", {"script": document, "expected_script_revision": 1})
    model.refresh()
    model.editText("source", "A longer replacement source 😄")
    model.saveScript()
    assert not editor.error, editor.message
    saved = client.call("script.inspect", {"script_id": script.script.id})
    assert saved["segments"][1]["segment"] == second["segment"]
    assert (
        saved["segments"][1]["source_start"]
        == len("A longer replacement source 😄") + 1
    )


def test_add_sentence_and_editor_draft_restore(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    model.newSegment()
    for field, text in (
        ("source", "Another source"),
        ("spoken", "Another spoken"),
        ("display", "Another caption"),
    ):
        model.editText(field, text)
    model.refresh()
    assert not model.selectedSegment
    model.saveScript()
    assert not editor.error, editor.message
    assert len(model.segments) == 2
    assert model.segments[0] == script.segments[0].segment.model_dump(mode="json")
    editor.editDraft("Uncommitted editor text", 27)
    reopened = Editor(store.workspace, editor.invoke, lambda _: None)
    assert reopened.draftText == "Uncommitted editor text"
    assert reopened.draftValue == 27
    assert reopened.hasDraft
    reopened.timer.stop()


def test_review_notes_survive_candidate_switch_and_failed_refresh(workspace_ui):
    store, client, script, voice, editor, model, calls, app = workspace_ui
    first = complete(store, submit(client, script, voice))
    second = complete(store, submit(client, script, voice))
    model.refresh()
    model.selectCandidate(first.candidate_id)
    model.editReviewNote("First local note")
    model.selectCandidate(second.candidate_id)
    model.editReviewNote("Second local note")
    model.selectCandidate(first.candidate_id)
    assert model.reviewNote == "First local note"
    saved_scripts, saved_voices = model.scripts, model.voices
    invoke = model.result

    def failed(operation, arguments=None, **context):
        if operation == "voice.profile.inspect":
            raise RuntimeError("injected read failure")
        return invoke(operation, arguments, **context)

    model.result = failed
    model.refresh()
    assert editor.error
    assert model.reviewNote == "First local note"
    assert model.scripts == saved_scripts and model.voices == saved_voices
