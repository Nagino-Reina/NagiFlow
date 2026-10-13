"""Exercise the real Qt scene and native core in an isolated demonstration."""

import json
from pathlib import Path
import time

from PySide6.QtCore import QObject, QPoint, QPointF, Qt, QTimer, QUrl
from PySide6.QtTest import QTest


class StudioCheck(QObject):
    def __init__(self, app, window, playback, editor, directory: Path):
        super().__init__(playback)
        self.app, self.window, self.playback, self.editor = (
            app,
            window,
            playback,
            editor,
        )
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=False)
        self.stage = 0
        self.started = time.monotonic()
        self.results = []
        self.initial_assets = len(editor.assets)
        self.timer = QTimer(self)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.tick)

    def start(self):
        self.window.setWidth(1500)
        self.window.setHeight(920)
        self.timer.start()

    def item(self, name):
        pending = [self.window.contentItem()]
        while pending:
            candidate = pending.pop()
            if candidate.objectName() == name and candidate.isVisible():
                return candidate
            pending.extend(candidate.childItems())
        raise AssertionError("Missing visible UI control: " + name)

    def click(self, name, ratio=0.5):
        self.activate()
        self.timer.stop()
        try:
            # Model resets need a rendered layout before pointer coordinates.
            QTest.qWait(60)
            self.window.grabWindow()
            item = self.item(name)
            point = item.mapToScene(QPointF(item.width() * ratio, item.height() / 2))
            QTest.mouseClick(
                self.window,
                Qt.LeftButton,
                Qt.NoModifier,
                QPoint(int(point.x()), int(point.y())),
            )
        finally:
            self.timer.start()

    def activate(self):
        if self.app.platformName() == "windows" and not self.window.isActive():
            self.timer.stop()
            self.window.requestActivate()
            if not QTest.qWaitForWindowActive(self.window, 3000):
                raise RuntimeError("The test window could not become active")
            self.timer.start()

    def key(self, key, modifiers=Qt.NoModifier):
        self.activate()
        QTest.keyClick(self.window, key, modifiers)

    def capture(self, name):
        assert self.window.grabWindow().save(str(self.directory / (name + ".png")))

    def record(self, name):
        self.results.append(name)

    def finish(self, error=None):
        self.timer.stop()
        report = {
            "status": "failed" if error is not None else "passed",
            "checks": self.results,
            "error": error,
            "revision": self.editor.revision,
            "export_path": self.editor.exportPath,
            "platform": self.app.platformName(),
            "preview_status": self.playback.status,
            "window": [self.window.width(), self.window.height()],
        }
        (self.directory / "result.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.app.exit(2 if error is not None else 0)

    def tick(self):
        try:
            if time.monotonic() - self.started > 140:
                raise TimeoutError("Studio interaction proof timed out")
            if self.playback.busy or self.playback.generation == 0:
                return
            if self.stage == 0:
                self.capture("editor")
                self.window.setWidth(1080)
                self.window.setHeight(740)
            elif self.stage == 1:
                self.capture("compact")
                self.window.setWidth(1500)
                self.window.setHeight(920)
                QTest.qWait(40)
                self.click("timeRuler", 0.55)
                self.record("normal_and_compact_layout")
            elif self.stage == 2:
                assert 190 <= self.playback.frame <= 205, (
                    f"Ruler produced frame {self.playback.frame}, desired {self.playback.desired}"
                )
                self.key(Qt.Key_Right)
                self.record("ruler_mouse_seek")
            elif self.stage == 3:
                self.click("playButton")
                self.play_started = time.monotonic()
                self.first_frame = self.playback.frame
                assert self.playback.playing
            elif self.stage == 4:
                if time.monotonic() - self.play_started < 0.9:
                    return
                assert self.playback.frame > self.first_frame
                self.click("playButton")
                assert not self.playback.playing
                self.click("clip_layer_1")
                self.record("keyboard_step_and_audio_clock_play_pause")
            elif self.stage == 5:
                assert self.editor.selection["kind"] == "image"
                self.item("propertySlider").setProperty("value", 65)
                self.before_revision = self.editor.revision
                self.click("applyButton")
            elif self.stage == 6:
                assert self.editor.revision == self.before_revision + 1
                assert self.editor.composition["layers"][1]["opacity"] == 0.65
                self.key(Qt.Key_Z, Qt.ControlModifier)
                self.record("selection_and_revision_checked_opacity_edit")
            elif self.stage == 7:
                assert self.editor.composition["layers"][1]["opacity"] == 1.0
                QTest.keyClick(
                    self.window, Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier
                )
            elif self.stage == 8:
                assert self.editor.composition["layers"][1]["opacity"] == 0.65
                self.click("clip_caption_0")
                self.record("undo_redo_via_shortcuts")
            elif self.stage == 9:
                assert self.editor.selection["kind"] == "caption"
                caption = self.item("captionText")
                caption.setProperty("text", "波浪，讓能量穿越海面。修訂版")
                caption.forceActiveFocus()
                self.key(Qt.Key_Space)
                assert not self.playback.playing
                self.click("applyButton")
            elif self.stage == 10:
                assert "修訂版" in self.editor.composition["captions"][0]["text"]
                self.click("moduleTab")
                self.record("caption_edit_and_typing_shortcut_isolation")
            elif self.stage == 11:
                scroll = self.item("modelsScroll")
                flick = scroll.property("contentItem")
                flick.setProperty(
                    "contentY", max(0, flick.property("contentHeight") - flick.height())
                )
                self.capture("modules")
                self.click("toggleModule")
                assert not self.editor.modules[0]["enabled"]
                self.editor.exportVideo()
                assert self.editor.error and "module_disabled" in self.editor.message
                self.record("module_disable_rejects_new_export")
            elif self.stage == 12:
                self.click("probeModule")
                self.click("toggleModule")
                assert self.editor.modules[0]["enabled"]
                self.click("editTab")
                self.click("exportButton")
            elif self.stage == 13:
                self.click("startExport")
                self.record("module_probe_enable_and_export_popup")
            elif self.stage == 14:
                if self.editor.exporting:
                    return
                assert self.editor.exportState == "succeeded", self.editor.message
                assert Path(self.editor.exportPath).is_file()
                self.capture("export")
                self.record("actual_native_export")
                self.key(Qt.Key_Escape)
                self.click("clip_layer_3")
            elif self.stage == 15:
                assert self.editor.selection["kind"] == "audio"
                self.item("propertySlider").setProperty("value", -18)
                self.click("applyButton")
            elif self.stage == 16:
                assert self.editor.composition["layers"][3]["gain_db"] == -18
                self.record("audio_gain_edit")
                self.capture("final")
                self.editor.importFile(
                    QUrl.fromLocalFile(
                        str(self.editor.workspace / "Import" / "ocean-1.png")
                    )
                )
                assert len(self.editor.assets) == self.initial_assets + 1
                self.click("insertAsset")
            elif self.stage == 17:
                assert len(self.editor.composition["layers"]) == 5
                self.key(Qt.Key_Z, Qt.ControlModifier)
                self.record("managed_import_insert_and_undo")
            elif self.stage == 18:
                assert len(self.editor.composition["layers"]) == 4
                self.idle_started = time.monotonic()
            elif self.stage == 19:
                if time.monotonic() - self.idle_started < 17:
                    return
                self.playback.seek(30)
            elif self.stage == 20:
                assert self.playback.frame == 30 and not self.editor.error, (
                    self.editor.message
                )
                self.record("idle_preview_heartbeat")
                self.finish()
                return
            self.stage += 1
        except BaseException as exc:
            try:
                self.capture("failure")
            except RuntimeError:
                pass
            finally:
                self.finish(f"Stage {self.stage}: {type(exc).__name__}: {exc}")
