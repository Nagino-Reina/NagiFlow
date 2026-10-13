"""Visible Qt scene acceptance for NF-28 Session 3, using synthetic data only."""

from copy import deepcopy
import json
import time

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from .studio_check import StudioCheck


class WorkspacesCheck(StudioCheck):
    def __init__(self, app, window, playback, editor, workspaces, directory):
        super().__init__(app, window, playback, editor, directory)
        self.model = workspaces
        self.workspace_phase = False

    def finish(self, error=None):
        if not error and not self.workspace_phase:
            self.workspace_phase = True
            self.stage = 0
            self.started = time.monotonic()
            return
        self.model.persist()
        (self.directory / "context.json").write_text(
            json.dumps(self.model.state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        super().finish(error)

    def text(self, name, value):
        self.click(name)
        self.key(Qt.Key_A, Qt.ControlModifier)
        self.timer.stop()
        try:
            for character in value:
                QTest.keyClick(
                    self.window,
                    Qt.Key(ord(character.upper())),
                    Qt.ShiftModifier if character.isupper() else Qt.NoModifier,
                )
        finally:
            self.timer.start()

    def bottom(self, name):
        flick = self.item(name).property("contentItem")
        flick.setProperty(
            "contentY", max(0, flick.property("contentHeight") - flick.height())
        )
        QTest.qWait(80)

    def tick(self):
        if not self.workspace_phase:
            if self.stage == 16 and not self.playback.busy:
                assert self.editor.composition["layers"][3]["gain_db"] == -18
                self.record("audio_gain_edit")
                self.capture("final")
                self.idle_started = time.monotonic()
                self.stage = 19
                return
            return super().tick()
        try:
            if time.monotonic() - self.started > 100:
                raise TimeoutError("Workspace interaction proof timed out")
            if self.playback.busy:
                return
            if self.stage == 0:
                self.click("clip_caption_0")
                self.text("captionText", "uncommitted editor caption fixture")
                self.click("fromClip")
            elif self.stage == 1:
                assert self.model.page == 2
                assert "波浪" in self.model.origin
                assert self.editor.draftText == "uncommitted editor caption fixture"
                self.model.refresh()
                self.current = next(c for c in self.model.candidates if not c["stale"])
                self.stale = next(c for c in self.model.candidates if c["stale"])
                self.click("candidate_" + self.current["candidate_id"])
            elif self.stage == 2:
                assert self.model.candidate["evidence_kind"] == "test_only"
                assert self.model.waveform
                assert not self.item("generateSpeech").property("enabled")
                self.capture("assets-normal")
                self.window.setWidth(1080)
                self.window.setHeight(740)
            elif self.stage == 3:
                self.capture("assets-compact")
                self.bottom("authorScroll")
                self.bottom("candidatesScroll")
                self.capture("assets-compact-actions")
                self.click("draftSelection")
                assert self.model.candidate["selected"] and not self.editor.error
                self.window.setWidth(1500)
                self.window.setHeight(920)
                self.click("linkNewScene")
                assert self.model.sceneList[0]["linked"]
                self.click("candidate_" + self.current["candidate_id"])
                self.bottom("candidatesScroll")
            elif self.stage == 4:
                self.click("acceptCandidate")
                assert not self.editor.error
                assert not self.item("approvedSelection").property("enabled")
                self.click("draftSelection")
                assert self.model.candidate["selected"] and not self.editor.error
                self.record("scene_link_review_and_test_only_draft_selection")
                self.click("moduleTab")
            elif self.stage == 5:
                self.item("modelsScroll").property("contentItem").setProperty(
                    "contentY", 0
                )
                QTest.qWait(80)
                self.capture("models-normal")
                assert not self.item("trainingEntry").property("enabled")
                assert not self.model.voice["probe"]["ready"]
                self.window.setWidth(1080)
                self.window.setHeight(740)
            elif self.stage == 6:
                self.capture("models-compact")
                self.window.setWidth(1500)
                self.window.setHeight(920)
                self.click("assetsTab")
                self.text("spokenText", "local narration draft fixture")
                self.click("moduleTab")
                self.click("assetsTab")
            elif self.stage == 7:
                assert (
                    self.item("spokenText").property("text")
                    == "local narration draft fixture"
                )
                assert self.model.draft["dirty"]
                document = deepcopy(self.model.script)
                document["script"]["revision"] += 1
                segment = document["segments"][0]["segment"]
                segment["segment"]["revision"] += 1
                segment["script"] = document["script"]
                segment["spoken_text"] = "Externally changed narration fixture"
                self.editor.result(
                    "script.put",
                    {
                        "script": document,
                        "expected_script_revision": document["script"]["revision"] - 1,
                    },
                    expected_revision=self.model.summary["revision"],
                    idempotency_key="visible-external-script",
                )
                self.model.refresh()
                assert (
                    self.item("spokenText").property("text")
                    == "local narration draft fixture"
                )
                self.bottom("authorScroll")
                self.capture("external-conflict")
            elif self.stage == 8:
                self.click("saveScript")
                assert self.editor.error and "revision_conflict" in self.editor.message
                self.click("keepDraft")
                self.click("saveScript")
                assert not self.editor.error and not self.model.draft["dirty"]
                self.record(
                    "external_update_preserves_draft_and_explicit_revision_resolution"
                )
                self.item("candidatesScroll").property("contentItem").setProperty(
                    "contentY", 0
                )
                self.click("candidate_" + self.stale["candidate_id"])
                self.bottom("candidatesScroll")
            elif self.stage == 9:
                assert self.model.candidate["stale"]
                assert not self.item("draftSelection").property("enabled")
                self.capture("stale-candidate")
                self.record(
                    "stale_candidates_remain_readable_and_cannot_replace_selection"
                )
                self.click("tasksToggle")
            elif self.stage == 10:
                self.model.refresh()
                assert any(
                    t["state"] == "succeeded" and t.get("output")
                    for t in self.model.tasks
                )
                assert all(
                    t["progress"] == "未知" and t["eta"] == "未知"
                    for t in self.model.tasks
                )
                self.capture("shared-tasks")
                self.click("tasksToggle")
                self.click("returnEdit")
            elif self.stage == 11:
                assert self.editor.draftText == "uncommitted editor caption fixture"
                assert (
                    self.item("captionText").property("text") == self.editor.draftText
                )
                self.record(
                    "clip_origin_and_editor_pending_text_survive_three_workspaces"
                )
                self.click("assetsTab")
                scroll = self.item("authorScroll").property("contentItem")
                scroll.setProperty("contentY", 0)
                self.text("spokenText", "retained uncommitted narration after reopen")
                self.model.setScroll("author", 120)
                self.model.switchPage(2)
                self.record("normal_and_compact_three_workspace_layouts")
                self.capture("reopen-context-before")
                self.finish()
                return
            self.stage += 1
        except BaseException as exc:
            try:
                self.capture("failure")
            finally:
                self.finish(
                    f"Workspace stage {self.stage}: {type(exc).__name__}: {exc}"
                )
