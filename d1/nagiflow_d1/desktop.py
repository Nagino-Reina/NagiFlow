"""Qt Quick proof surface. All production actions go through the core's pipe."""

from __future__ import annotations

import json
import os
from pathlib import Path
import threading
from uuid import uuid4

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider

from .transport import call
from .preview_client import PreviewClient
from .playback import Playback
from .editor import Editor
from .workspaces import Workspaces


class Frames(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.Image)
        self.image = QImage()

    def requestImage(self, identifier, size, requested_size):
        size.setWidth(self.image.width())
        size.setHeight(self.image.height())
        return self.image


class Controller(QObject):
    changed = Signal()
    completed = Signal(object)
    presented = Signal()
    errorRaised = Signal(str)

    def __init__(self, workspace: Path, project_id: str, frames: Frames):
        super().__init__()
        self.workspace = workspace
        self.project_id = project_id
        self.frames = frames
        self._frame = 0
        self._generation = 0
        self._busy = False
        self.worker = None
        self._status = "Connected to the shared core"
        self.desired = 0
        self.evidence = {}
        describe = call(
            workspace, {"request_id": uuid4().hex, "operation": "workspace.describe"}
        )
        self.workspace_id = describe["result"]["workspace_id"]
        summary = self.command("project.summary")
        if summary["status"] != "ok" or not summary["result"]["composition"]:
            raise ValueError(
                "Desktop proof needs an existing project with a composition"
            )
        self.duration = summary["result"]["composition"]["duration"]
        self.preview = PreviewClient(
            workspace,
            self.workspace_id,
            project_id,
            summary["result"]["revision"],
            quality="proxy",
        )
        self.player = Playback(self.preview, self)
        self.player.frameReady.connect(self.play_frame)
        self.player.failed.connect(self.play_error)
        self.player.finished.connect(lambda _: self.changed.emit())
        self.completed.connect(self.finish)
        self.heartbeat = QTimer(self)
        self.heartbeat.setInterval(6000)
        self.heartbeat.timeout.connect(self.keep_preview_alive)
        self.heartbeat.start()

    def keep_preview_alive(self):
        if not self._busy and not self.player.running:
            try:
                self.preview.command(
                    "preview.heartbeat", {"session_id": self.preview.session_id}
                )
            except (OSError, RuntimeError, ValueError, TimeoutError) as exc:
                self.errorRaised.emit("預覽連線中斷。請重新開啟展示版。" + str(exc))
                self.heartbeat.stop()

    @Property(str, notify=changed)
    def timecode(self):
        seconds, frame = divmod(self._frame, 30)
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02}:{seconds:02}:{frame:02}"

    def refresh_composition(self, summary):
        self.pause()
        self.preview.close()
        self.duration = summary["composition"]["duration"]
        self.preview = PreviewClient(
            self.workspace,
            self.workspace_id,
            self.project_id,
            summary["revision"],
            quality="proxy",
        )
        self.player.client = self.preview
        self.seek(self._frame)

    def command(self, operation, arguments=None, **extra):
        return call(
            self.workspace,
            {
                "request_id": uuid4().hex,
                "operation": operation,
                "workspace_id": self.workspace_id,
                "project_id": self.project_id,
                "arguments": arguments or {},
                **extra,
            },
        )

    @Property(int, notify=changed)
    def frame(self):
        return self._frame

    @Property(int, constant=True)
    def lastFrame(self):
        return self.duration - 1

    @Property(int, notify=changed)
    def generation(self):
        return self._generation

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property(str, notify=changed)
    def status(self):
        return self._status

    @Property(bool, notify=changed)
    def playing(self):
        return self.player.running

    @Slot()
    def play(self):
        if not self._busy:
            self.player.start(self._frame)
            self.changed.emit()

    @Slot()
    def pause(self):
        self.player.stop()
        self.changed.emit()

    def play_frame(self, packet):
        self.desired = packet["frame"]
        self.finish(packet)

    def play_error(self, message):
        self._status = message
        self.errorRaised.emit("無法播放；請確認音訊輸出裝置。" + message)
        self.changed.emit()

    def close(self):
        self.heartbeat.stop()
        self.player.stop()
        if self.worker and self.worker.is_alive():
            self.worker.join(timeout=25)
            if self.worker.is_alive():
                raise RuntimeError("Preview request has not stopped")
        self.preview.close()

    @Slot(int)
    def seek(self, frame):
        if self.player.running:
            self.player.stop()
        self.desired = max(0, min(frame, self.duration - 1))
        if self._busy:
            return  # coalesce slider updates, with at most one pending request
        self._busy = True
        self._status = "Native MLT preview running"
        self.changed.emit()
        self.worker = threading.Thread(
            target=self.work, args=(self.desired,), daemon=True
        )
        self.worker.start()

    def work(self, frame):
        try:
            self.completed.emit(self.preview.frame(frame))
        except Exception as exc:
            self.completed.emit({"frame": frame, "error": str(exc)})

    @Slot(object)
    def finish(self, result):
        self._busy = False
        if "error" in result:
            self._status = result["error"]
            self.errorRaised.emit("預覽失敗。" + result["error"])
            self.changed.emit()
            return
        if result["frame"] != self.desired:
            self.seek(self.desired)
            return
        output = result["output"]
        self.frames.image = QImage(
            result["data"], output["width"], output["height"], QImage.Format_RGBA8888
        ).copy()
        self._frame = result["frame"]
        self._generation += 1
        self._status = f"Frame {self._frame} · verified {output['bytes']:,} bytes · {result['elapsed_ms']:.0f} ms"
        self.evidence = {
            key: value for key, value in result.items() if key not in {"data", "audio"}
        }
        self.changed.emit()
        self.presented.emit()


def run(
    workspace: Path,
    project_id: str,
    frame: int,
    self_test: Path | None = None,
    playback_test: Path | None = None,
    studio_test: Path | None = None,
    workspace_test: Path | None = None,
) -> int:
    os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"
    app = QGuiApplication.instance() or QGuiApplication([])
    # Windows' offscreen plugin does not enumerate the system font database.
    # Load installed OS fonts for the unattended proof; never redistribute them.
    if os.name == "nt" and QGuiApplication.platformName() == "offscreen":
        fonts = Path(os.environ["SystemRoot"]) / "Fonts"
        for name in ("segoeui.ttf", "msjh.ttc"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))
    app.setFont(QFont("Microsoft JhengHei UI", 10))
    engine = QQmlApplicationEngine()
    frames = Frames()
    controller = Controller(workspace, project_id, frames)
    editor = Editor(
        workspace, controller.command, controller.refresh_composition, controller
    )
    controller.errorRaised.connect(lambda message: editor.notice(message, True))
    workspaces = Workspaces(editor, controller)
    app.aboutToQuit.connect(workspaces.persist)
    app.aboutToQuit.connect(controller.close)
    engine.addImageProvider("frames", frames)
    engine.setInitialProperties(
        {"controller": controller, "editor": editor, "workspaces": workspaces}
    )
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml"))))
    if not engine.rootObjects():
        raise RuntimeError("Qt Quick proof window failed to load")
    window = engine.rootObjects()[0]
    if workspace_test:
        from .workspaces_check import WorkspacesCheck

        checker = WorkspacesCheck(
            app, window, controller, editor, workspaces, workspace_test
        )
        checker.start()
    if studio_test:
        from .studio_check import StudioCheck

        checker = StudioCheck(app, window, controller, editor, studio_test)
        checker.start()
    if self_test:
        self_test.mkdir(parents=True, exist_ok=False)

        def capture():
            image = window.grabWindow()
            result = {
                **controller.evidence,
                "window_width": image.width(),
                "window_height": image.height(),
                "qml_image_width": frames.image.width(),
                "qml_image_height": frames.image.height(),
                "platform": QGuiApplication.platformName(),
                "device_pixel_ratio": window.devicePixelRatio(),
            }
            if image.isNull() or not image.save(str(self_test / "window.png")):
                app.exit(2)
                return
            (self_test / "result.json").write_text(
                json.dumps(result, indent=2), encoding="utf-8"
            )
            app.exit(0)

        controller.presented.connect(lambda: QTimer.singleShot(400, capture))
        QTimer.singleShot(40_000, lambda: app.exit(2))
    if playback_test:
        playback_test.mkdir(parents=True, exist_ok=False)
        changes = {"resize_panel_changes": 0}
        stress = QTimer(controller)
        stress.setInterval(2000)

        def exercise_window():
            import win32api
            import win32process

            changes["resize_panel_changes"] += 1
            alternate = changes["resize_panel_changes"] % 2 == 1
            window.setWidth(850 if alternate else 1000)
            window.setHeight(620 if alternate else 680)
            window.setProperty("detailsVisible", alternate)
            memory = win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())
            progress = {
                "frame": controller.frame,
                **controller.player.stats,
                **changes,
                "working_set_bytes": memory["WorkingSetSize"],
                "peak_working_set_bytes": memory["PeakWorkingSetSize"],
            }
            (playback_test / "progress.json").write_text(
                json.dumps(progress), encoding="utf-8"
            )

        stress.timeout.connect(exercise_window)
        stress.start()

        def playback_done(result):
            stress.stop()
            result.update(changes)
            result.update(
                window_width=window.width(),
                window_height=window.height(),
                device_pixel_ratio=window.devicePixelRatio(),
                preview_quality=controller.preview.quality,
                preview_width=frames.image.width(),
                preview_height=frames.image.height(),
            )
            (playback_test / "result.json").write_text(
                json.dumps(result, indent=2), encoding="utf-8"
            )
            window.grabWindow().save(str(playback_test / "window.png"))
            app.exit(
                0
                if result["max_clock_offset_frames"] <= 1
                and not result["producer_error"]
                else 2
            )

        controller.player.finished.connect(playback_done)
        controller.player.failed.connect(lambda _: app.exit(2))
        QTimer.singleShot(100, lambda: controller.player.start(0, muted=True))
        QTimer.singleShot((controller.duration // 30 + 30) * 1000, lambda: app.exit(2))
    else:
        QTimer.singleShot(0, lambda: controller.seek(frame))
    return app.exec()
