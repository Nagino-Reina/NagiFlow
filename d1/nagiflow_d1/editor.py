"""Studio view model: public commands and presentation state, no provider imports."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
from uuid import uuid4
import wave
import struct

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl
from PySide6.QtGui import QDesktopServices


class Editor(QObject):
    changed = Signal()
    selectionChanged = Signal()

    def __init__(self, workspace: Path, invoke, refresh_preview, parent=None):
        super().__init__(parent)
        self.workspace = workspace
        self.invoke = invoke
        self.refresh_preview = refresh_preview
        self.summary = {}
        self._modules = []
        self._selected = "caption:0"
        self._asset = ""
        self._draft_text = ""
        self._draft_value = 0.0
        self._message = "範例專案已開啟。選取時間軸片段，即可調整屬性。"
        self._error = False
        self._export = ""
        self._export_state = ""
        self._output = ""
        self.history = []
        self.future = []
        self._waveforms = {}
        self._drafts = {}
        self._context_path = workspace / "studio-editor-context.json"
        try:
            self._layout = json.loads(
                (workspace / "studio-layout.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            self._layout = {}
        catalog = workspace / "studio-presentation.json"
        self.names = (
            json.loads(catalog.read_text(encoding="utf-8")).get("names", {})
            if catalog.exists()
            else {}
        )
        self.reload()
        try:
            context = json.loads(self._context_path.read_text(encoding="utf-8"))
            if context.get("project_id") == self.summary["id"]:
                self._drafts = context.get("drafts", {})
                self._selected = context.get("selected", self._selected)
                self._asset = context.get("asset", "")
        except (OSError, ValueError):
            pass
        self.select(self._selected)
        self.timer = QTimer(self)
        self.timer.setInterval(700)
        self.timer.timeout.connect(self.poll_export)

    def result(self, operation, arguments=None, **context):
        response = self.invoke(operation, arguments, **context)
        if response["status"] != "ok":
            error = response["error"]
            raise RuntimeError(
                f"{error['code']}: {error.get('message', 'Invalid command input')}"
            )
        return response["result"]

    def notice(self, message, error=False):
        self._message, self._error = message, error
        self.changed.emit()

    def reload(self):
        self.summary = self.result("project.summary")
        self._modules = self.result("module.list")["modules"]
        self.changed.emit()

    @Property(str, notify=changed)
    def projectName(self):
        return self.summary.get("name", "")

    @Property("QVariantMap", constant=True)
    def layoutState(self):
        return self._layout

    @Slot(float, float, float)
    def saveLayout(self, left, right, timeline):
        (self.workspace / "studio-layout.json").write_text(
            json.dumps({"left": left, "right": right, "timeline": timeline}),
            encoding="utf-8",
        )

    @Property(int, notify=changed)
    def revision(self):
        return self.summary.get("revision", 0)

    @Property("QVariantMap", notify=changed)
    def composition(self):
        return self.summary.get("composition") or {}

    @Property("QVariantList", notify=changed)
    def assets(self):
        values = []
        for asset in self.summary.get("assets", []):
            path = Path(asset["path"])
            values.append(
                {
                    **asset,
                    "name": self.names.get(asset["id"], "匯入素材 " + asset["id"][-6:]),
                    "url": QUrl.fromLocalFile(str(path)).toString()
                    if asset["kind"] == "image"
                    else "",
                    "format": path.suffix[1:].upper(),
                    "selected": self._asset == asset["id"],
                }
            )
        return values

    def waveform(self, identity):
        if identity in self._waveforms:
            return self._waveforms[identity]
        asset = next((a for a in self.summary["assets"] if a["id"] == identity), None)
        try:
            with wave.open(asset["path"], "rb") as audio:
                if audio.getsampwidth() != 2:
                    return []
                count = min(audio.getnframes(), 48000 * 600)
                channels = audio.getnchannels()
                values = []
                for _ in range(96):
                    data = audio.readframes(max(1, count // 96))
                    samples = struct.unpack("<" + "h" * (len(data) // 2), data)
                    values.append(
                        max((abs(s) for s in samples[::channels]), default=0) / 32768
                    )
                self._waveforms[identity] = values
                return values
        except (OSError, wave.Error, TypeError, KeyError):
            return []

    @Property("QVariantList", notify=changed)
    def tracks(self):
        comp = self.composition
        captions = [
            {
                **caption,
                "key": f"caption:{i}",
                "name": caption["text"],
                "kind": "caption",
                "selected": self._selected == f"caption:{i}",
            }
            for i, caption in enumerate(comp.get("captions", []))
        ]
        visual, audio = [], []
        for i, layer in enumerate(comp.get("layers", [])):
            asset = next(a for a in self.assets if a["id"] == layer["asset_id"])
            clip = {
                **layer,
                "key": f"layer:{i}",
                "name": asset["name"],
                "url": asset["url"],
                "selected": self._selected == f"layer:{i}",
                "waveform": self.waveform(layer["asset_id"])
                if layer["kind"] == "audio"
                else [],
            }
            (audio if layer["kind"] == "audio" else visual).append(clip)
        return [
            {"name": "字幕", "kind": "caption", "clips": captions},
            {"name": "影像", "kind": "image", "clips": visual},
            {"name": "音訊", "kind": "audio", "clips": audio},
        ]

    @Property("QVariantMap", notify=selectionChanged)
    def selection(self):
        try:
            family, index = self._selected.split(":")
            index = int(index)
            item = self.composition["captions" if family == "caption" else "layers"][
                index
            ]
            name = (
                item["text"]
                if family == "caption"
                else self.names.get(item["asset_id"], "匯入素材")
            )
            return {
                **item,
                "key": self._selected,
                "kind": "caption" if family == "caption" else item["kind"],
                "name": name,
            }
        except (ValueError, KeyError, IndexError):
            return {}

    @Property(str, notify=selectionChanged)
    def draftText(self):
        return self._draft_text

    @Property(float, notify=selectionChanged)
    def draftValue(self):
        return self._draft_value

    @Property(str, notify=changed)
    def selectedAsset(self):
        return self._asset

    @Property(str, notify=changed)
    def message(self):
        return self._message

    @Property(bool, notify=changed)
    def error(self):
        return self._error

    @Property(bool, notify=changed)
    def canUndo(self):
        return bool(self.history)

    @Property(bool, notify=changed)
    def canRedo(self):
        return bool(self.future)

    @Property("QVariantList", notify=changed)
    def modules(self):
        return self._modules

    @Property(str, notify=changed)
    def exportState(self):
        return self._export_state

    @Property(str, notify=changed)
    def exportPath(self):
        return self._output

    @Property(bool, notify=changed)
    def exporting(self):
        return self._export_state in {"queued", "running", "collecting"}

    @Slot(str)
    def select(self, key):
        self._selected = key
        selected = self.selection
        if not selected:
            self._selected = (
                "caption:0" if self.composition.get("captions") else "layer:0"
            )
            selected = self.selection
        self._draft_text = selected.get("text", "")
        self._draft_value = float(
            selected.get("size", 26)
            if selected.get("kind") == "caption"
            else selected.get("gain_db", 0)
            if selected.get("kind") == "audio"
            else selected.get("opacity", 1) * 100
        )
        draft = self._drafts.get(self._selected)
        if draft:
            self._draft_text, self._draft_value = draft["text"], draft["value"]
            if draft["composition"] != self.composition:
                self.notice("媒體已改版；本機屬性草稿仍保留。請對照後再套用。", True)
        self.saveContext()
        self.selectionChanged.emit()
        self.changed.emit()

    @Slot(str)
    def selectAsset(self, identity):
        self._asset = identity
        self.saveContext()
        self.changed.emit()

    @Property(bool, notify=changed)
    def hasDraft(self):
        return bool(self._drafts)

    @Slot(str, float)
    def editDraft(self, text, value):
        if text == self._draft_text and value == self._draft_value:
            return
        previous = self._drafts.get(self._selected, {})
        self._drafts[self._selected] = {
            "text": text,
            "value": value,
            "revision": previous.get("revision", self.revision),
            "composition": previous.get("composition", deepcopy(self.composition)),
        }
        self._draft_text, self._draft_value = text, value
        self.saveContext()
        self.changed.emit()

    @Slot()
    def saveContext(self):
        try:
            self._context_path.write_text(
                json.dumps(
                    {
                        "project_id": self.summary["id"],
                        "selected": self._selected,
                        "asset": self._asset,
                        "drafts": self._drafts,
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        except OSError as exc:
            self.notice("屬性草稿無法保存。" + str(exc), True)

    @Slot()
    def discardDraft(self):
        self._drafts.pop(self._selected, None)
        self.reload()
        self.select(self._selected)
        self.refresh_preview(self.summary)
        self.notice("已明確放棄本機屬性草稿，重新載入最新組裝。")

    def commit(self, composition, expected=None):
        self.result(
            "composition.set",
            {"composition": composition},
            expected_revision=self.revision if expected is None else expected,
            idempotency_key=uuid4().hex,
        )
        self._drafts.pop(self._selected, None)
        self.reload()
        self.select(self._selected)
        try:
            self.refresh_preview(self.summary)
            self.notice("變更已儲存。預覽已更新。")
        except (RuntimeError, OSError, ValueError, TimeoutError) as exc:
            self.notice("變更已儲存，但預覽無法更新。" + str(exc), True)

    @Slot(str, float)
    def apply(self, text, value):
        before = deepcopy(self.composition)
        updated = deepcopy(before)
        try:
            family, index = self._selected.split(":")
            item = updated["captions" if family == "caption" else "layers"][int(index)]
            if family == "caption":
                item["text"], item["size"] = text.strip(), int(value)
            elif item["kind"] == "audio":
                item["gain_db"] = float(value)
            else:
                item["opacity"] = float(value) / 100
            self.commit(
                updated,
                self._drafts.get(self._selected, {}).get("revision", self.revision),
            )
            self.history.append(before)
            self.history = self.history[-30:]
            self.future.clear()
            self.changed.emit()
        except (RuntimeError, ValueError, IndexError) as exc:
            self.notice("無法儲存；你的輸入仍保留。" + str(exc), True)

    @Slot()
    def undo(self):
        if not self.history:
            return
        before = deepcopy(self.composition)
        try:
            self.commit(self.history[-1])
            self.history.pop()
            self.future.append(before)
            self.changed.emit()
        except RuntimeError as exc:
            self.notice(str(exc), True)

    @Slot()
    def redo(self):
        if not self.future:
            return
        before = deepcopy(self.composition)
        try:
            self.commit(self.future[-1])
            self.future.pop()
            self.history.append(before)
            self.changed.emit()
        except RuntimeError as exc:
            self.notice(str(exc), True)

    @Slot(QUrl)
    def importFile(self, url):
        source = Path(url.toLocalFile())
        formats = {".png": "image", ".ppm": "image", ".wav": "audio", ".mkv": "video"}
        try:
            kind = formats[source.suffix.lower()]
            if not source.is_file() or source.stat().st_size > 64 * 1024 * 1024:
                raise ValueError("請選擇不超過 64 MiB 的素材。")
            staging = self.workspace / "Import"
            staging.mkdir(exist_ok=True)
            target = staging / (uuid4().hex + source.suffix.lower())
            shutil.copyfile(source, target)
            result = self.result(
                "asset.import",
                {"path": str(target), "kind": kind},
                expected_revision=self.revision,
                idempotency_key=uuid4().hex,
            )
            self.names[result["asset_id"]] = source.stem
            catalog = {"project_id": self.summary["id"], "names": self.names}
            (self.workspace / "studio-presentation.json").write_text(
                json.dumps(catalog, ensure_ascii=False), encoding="utf-8"
            )
            self.reload()
            self.selectAsset(result["asset_id"])
            self.notice("素材已加入素材庫；選取後可加入時間軸。")
        except (KeyError, OSError, RuntimeError, ValueError) as exc:
            self.notice("匯入失敗。" + str(exc), True)

    @Slot(int)
    def insertAsset(self, frame):
        if not self._asset:
            return
        updated = deepcopy(self.composition)
        asset = next(a for a in self.summary["assets"] if a["id"] == self._asset)
        updated["layers"].append(
            {
                "asset_id": self._asset,
                "kind": asset["kind"],
                "start": frame,
                "duration": min(120, updated["duration"] - frame),
            }
        )
        try:
            previous = deepcopy(self.composition)
            self.commit(updated)
            self.history.append(previous)
            self.future.clear()
            self.select("layer:" + str(len(updated["layers"]) - 1))
        except RuntimeError as exc:
            self.notice("無法插入素材。" + str(exc), True)

    @Slot(str, int)
    def moduleAction(self, action, index):
        try:
            binding = self._modules[index]["manifest"]["binding"]
            self.result("module." + action, {"binding": binding})
            self.reload()
            self.notice(
                {
                    "probe": "模組檢查完成。",
                    "enable": "模組已啟用，新工作可以執行。",
                    "disable": "模組已停用；既有工作仍保留原綁定。",
                }[action]
            )
        except (RuntimeError, IndexError, KeyError) as exc:
            self.notice("模組操作失敗。" + str(exc), True)

    @Slot()
    def exportVideo(self):
        if self.exporting:
            return
        try:
            self._export = self.result(
                "export.submit",
                expected_revision=self.revision,
                idempotency_key=uuid4().hex,
            )["job_id"]
            self._output, self._export_state = "", "queued"
            self.timer.start()
            self.notice("影片正在匯出。你可以繼續檢查預覽。")
        except RuntimeError as exc:
            self.notice("匯出無法開始。" + str(exc), True)

    def poll_export(self):
        try:
            job = self.result("job.inspect", {"job_id": self._export})
            self._export_state = job["state"]
            if not self.exporting:
                self.timer.stop()
                if job["state"] == "succeeded":
                    self._output = job["output"]["path"]
                    self.notice("匯出完成。可開啟輸出資料夾。")
                else:
                    self.notice("匯出未完成。" + str(job["error"]), True)
            self.changed.emit()
        except RuntimeError as exc:
            self.timer.stop()
            self._export_state = "unknown"
            self.notice("無法確認匯出狀態。" + str(exc), True)

    @Slot()
    def openExport(self):
        if self._output:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self._output).parent)))
