"""A Qt audition utility for pinned, offline voice experiments."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voice_audition_store import AnnotationStore, AuditionBundle, KINDS, clock

from PySide6.QtCore import (
    QLockFile,
    QPointF,
    QSignalBlocker,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QShortcut,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)


def action_icon(name, ink="#F5F2F7"):
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(2)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(ink), 1.6))
    painter.setBrush(QColor(ink))
    if name == "play":
        painter.drawPolygon(QPolygonF([QPointF(8, 5), QPointF(19, 12), QPointF(8, 19)]))
    elif name == "pause":
        painter.drawRect(7, 5, 3, 14)
        painter.drawRect(14, 5, 3, 14)
    elif name in ("back", "forward"):
        for offset in (0, 9):
            points = [(4 + offset, 6), (12 + offset, 12), (4 + offset, 18)]
            if name == "back":
                points = [(24 - x, y) for x, y in points]
            painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    elif name == "mark":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(6, 4, 6, 21)
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(6, 4),
                    QPointF(19, 4),
                    QPointF(16, 9),
                    QPointF(19, 14),
                    QPointF(6, 14),
                ]
            )
        )
    elif name == "delete":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(4, 6, 20, 6)
        painter.drawLine(9, 3, 15, 3)
        painter.drawPolygon(
            QPolygonF([QPointF(6, 6), QPointF(7, 21), QPointF(17, 21), QPointF(18, 6)])
        )
        painter.drawLine(10, 10, 10, 17)
        painter.drawLine(14, 10, 14, 17)
    painter.end()
    return QIcon(pixmap)


def icon_button(button, name, hint, ink="#F5F2F7"):
    button.setText("")
    button.setIcon(action_icon(name, ink))
    button.setIconSize(QSize(22, 22))
    button.setFixedSize(48, 42)
    button.setToolTip(hint)
    button.setAccessibleName(hint)


class ClickComboBox(QComboBox):
    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


class Waveform(QWidget):
    seekRequested = Signal(int)
    markerSelected = Signal(str)
    markerPreviewed = Signal(int)
    markerMoved = Signal(str, int)

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(100)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("點擊波形定位；拖曳底部標記點調整位置")
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.peaks, self.units, self.markers = [], [], []
        self.duration, self.position = 1, 0
        self.selected_marker = None
        self.drag_id = None
        self.drag_time = 0
        self.drag_origin = 0
        self.drag_moved = False

    def time_at(self, x):
        return round(max(0, min(1, x / max(1, self.width()))) * self.duration)

    def marker_at(self, point):
        if point.y() < self.height() - 34:
            return None
        candidates = [
            (abs(marker["time_ms"] / self.duration * self.width() - point.x()), marker)
            for marker in self.markers
        ]
        distance, marker = min(candidates, key=lambda pair: pair[0], default=(10, None))
        return marker if distance <= 9 else None

    def cancel_drag(self):
        self.drag_id = None
        self.drag_moved = False
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#211F26"))
        width, middle = self.width(), self.height() / 2
        painter.setPen(QPen(QColor("#D3CADF"), 1))
        for index, peak in enumerate(self.peaks):
            x = (index + 0.5) / len(self.peaks) * width
            amplitude = peak * (middle - 18)
            painter.drawLine(
                QPointF(x, middle - amplitude), QPointF(x, middle + amplitude)
            )
        painter.setPen(QColor("#B9B2C2"))
        label_end = -1
        for number, unit in enumerate(self.units, 1):
            x = round(unit["start_seconds"] * 1000 / self.duration * width)
            painter.drawLine(x, 0, x, self.height())
            label = str(number)
            if x + 5 > label_end:
                painter.drawText(x + 5, 18, label)
                label_end = x + 5 + painter.fontMetrics().horizontalAdvance(label) + 6
        for marker in self.markers:
            time = self.drag_time if marker["id"] == self.drag_id else marker["time_ms"]
            x = min(width - 1, round(time / self.duration * width))
            ink = QColor(
                "#F1CEA0" if marker["id"] == self.selected_marker else "#EDB1AB"
            )
            painter.setPen(QPen(ink, 1))
            painter.drawLine(x, self.height() - 34, x, self.height() - 18)
            painter.setBrush(ink)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(x, self.height() - 25),
                        QPointF(x + 7, self.height() - 18),
                        QPointF(x, self.height() - 11),
                        QPointF(x - 7, self.height() - 18),
                    ]
                )
            )
        painter.setPen(QPen(QColor("#F1CEA0"), 2))
        x = round(self.position / self.duration * width)
        painter.drawLine(x, 0, x, self.height())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus()
            marker = self.marker_at(event.position())
            if marker:
                self.drag_id = marker["id"]
                self.drag_time = marker["time_ms"]
                self.drag_origin = event.position().x()
                self.drag_moved = False
                self.markerSelected.emit(marker["id"])
                if self.drag_id:
                    self.setCursor(Qt.CursorShape.SizeHorCursor)
                event.accept()
            else:
                self.seekRequested.emit(self.time_at(event.position().x()))

    def mouseMoveEvent(self, event):
        if self.drag_id:
            self.drag_moved = (
                self.drag_moved or abs(event.position().x() - self.drag_origin) >= 3
            )
            if self.drag_moved:
                self.drag_time = self.time_at(event.position().x())
                self.markerPreviewed.emit(self.drag_time)
                self.update()
            event.accept()
        else:
            marker = self.marker_at(event.position())
            self.setCursor(
                Qt.CursorShape.SizeHorCursor if marker else Qt.CursorShape.CrossCursor
            )
            self.setToolTip(
                "拖曳調整標記位置 · " + clock(marker["time_ms"])
                if marker
                else "點擊定位；拖曳底部菱形標記點"
            )

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drag_id:
            identity, position, moved = self.drag_id, self.drag_time, self.drag_moved
            self.cancel_drag()
            if moved:
                self.markerMoved.emit(identity, position)
            event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.drag_id:
            identity = self.drag_id
            self.cancel_drag()
            self.markerSelected.emit(identity)
            event.accept()
        else:
            super().keyPressEvent(event)


class AuditionWindow(QMainWindow):
    def __init__(self, bundle, store):
        super().__init__()
        self.bundle, self.store = bundle, store
        self.unit_names = {
            unit["id"]: f"第 {index} 句"
            for index, unit in enumerate(bundle.manifest["segments"], 1)
        }
        self.current_name = bundle.takes[0]["name"]
        self.selected_marker = None
        self.pending_position = 0
        self.ready = False
        self.loading_fields = False
        self.note_dirty = False
        self.last_error = ""
        self.setWindowTitle("NagiFlow · 語音試聽與標記")
        self.resize(1170, 800)
        self.setMinimumSize(920, 740)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.7)
        self.player.setAudioOutput(self.audio)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(350)
        self.save_timer.timeout.connect(self.save_note)
        self.build_ui()
        self.player.positionChanged.connect(self.position_changed)
        self.player.mediaStatusChanged.connect(self.media_status)
        self.player.playbackStateChanged.connect(self.playback_state)
        self.player.errorOccurred.connect(
            lambda error, message: self.fail("音訊載入失敗：" + message)
        )
        self.waveform.seekRequested.connect(self.seek)
        self.waveform.markerSelected.connect(self.select_wave_marker)
        self.waveform.markerPreviewed.connect(self.preview_marker)
        self.waveform.markerMoved.connect(self.move_marker)
        self.shortcuts = []
        for sequence, action in (
            ("Space", self.toggle_play),
            ("M", self.mark),
            ("Left", lambda: self.seek(self.player.position() - 3000)),
            ("Right", lambda: self.seek(self.player.position() + 3000)),
        ):
            shortcut = QShortcut(sequence, self)
            shortcut.activated.connect(lambda action=action: self.shortcut(action))
            self.shortcuts.append(shortcut)
        self.load_take(self.current_name, 0)

    def build_ui(self):
        self.setStyleSheet("""
            QWidget { background: #27252D; color: #F5F2F7; font-size: 14px; }
            QLabel#title { font-size: 23px; font-weight: 600; }
            QLabel#muted { color: #B9B2C2; }
            QLabel#feedback { background: #322F39; padding: 10px; }
            QPushButton, QComboBox { background: #45404C; border: 1px solid #595361; padding: 9px 13px; border-radius: 4px; }
            QPushButton:hover { border-color: #F1CEA0; }
            QPushButton:focus, QComboBox:focus, QPlainTextEdit:focus { border: 1px solid #F1CEA0; }
            QPushButton:disabled { color: #827C8C; }
            QPushButton#mark { background: #F1CEA0; color: #27252D; font-weight: 600; }
            QListWidget, QPlainTextEdit { background: #322F39; border: 1px solid #595361; border-radius: 4px; padding: 6px; }
            QListWidget::item { padding: 9px; }
            QListWidget::item:selected { background: #55516E; color: #F5F2F7; }
            QScrollBar:vertical { background: #322F39; width: 10px; }
            QScrollBar::handle:vertical { background: #595361; min-height: 24px; border-radius: 4px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
            QSplitter::handle { background: #27252D; }
        """)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        title = QLabel("語音試聽與標記")
        title.setObjectName("title")
        subtitle = QLabel(
            "按 M 標記問題；拖曳波形底部的菱形標記點調整位置。評語自動保存。"
        )
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        top = QHBoxLayout()
        top.addWidget(QLabel("試聽版本"))
        self.versions = ClickComboBox()
        self.versions.setObjectName("takeSelector")
        for take in self.bundle.takes:
            label = (
                take["name"]
                .replace("voxcpm2-seed", "VoxCPM2 / seed ")
                .replace("gpt-sovits-seed", "GPT-SoVITS / seed ")
            )
            self.versions.addItem(label, take["name"])
        self.versions.currentIndexChanged.connect(self.switch_take)
        top.addWidget(self.versions, 1)
        top.addWidget(QLabel("切換時對齊同一分段的相對位置"))
        layout.addLayout(top)
        self.feedback = QLabel()
        self.feedback.setWordWrap(True)
        self.feedback.setObjectName("feedback")
        layout.addWidget(self.feedback)
        self.waveform = Waveform()
        self.waveform.setObjectName("waveform")
        layout.addWidget(self.waveform)
        controls = QHBoxLayout()
        self.play = QPushButton()
        icon_button(self.play, "play", "播放（空白鍵）")
        self.play.setObjectName("playPause")
        self.play.clicked.connect(self.toggle_play)
        controls.addWidget(self.play)
        self.skip_buttons = []
        for name, hint, delta in (
            ("back", "倒退 3 秒（←）", -3000),
            ("forward", "前進 3 秒（→）", 3000),
        ):
            button = QPushButton()
            icon_button(button, name, hint)
            button.clicked.connect(
                lambda checked=False, delta=delta: self.seek(
                    self.player.position() + delta
                )
            )
            controls.addWidget(button)
            self.skip_buttons.append(button)
        self.time = QLabel()
        self.time.setFont(QFont("Consolas", 14))
        controls.addWidget(self.time, 1, Qt.AlignmentFlag.AlignCenter)
        self.mark_button = QPushButton()
        icon_button(self.mark_button, "mark", "標記目前位置（M）", "#27252D")
        self.mark_button.setObjectName("mark")
        self.mark_button.clicked.connect(self.mark)
        controls.addWidget(self.mark_button)
        layout.addLayout(controls)
        split = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.addWidget(QLabel("文稿分段 · 點擊定位"))
        self.units = QListWidget()
        self.units.setObjectName("reviewUnits")
        self.units.setWordWrap(True)
        self.units.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.units.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.units.setSpacing(4)
        self.units.itemClicked.connect(
            lambda item: self.seek(
                round(
                    self.bundle.by_name[self.current_name]["segments"][
                        self.units.row(item)
                    ]["start_seconds"]
                    * 1000
                )
            )
        )
        left_layout.addWidget(self.units)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.addWidget(QLabel("目前版本的標記 · 點擊回放"))
        self.markers = QListWidget()
        self.markers.setObjectName("markerList")
        self.markers.setMinimumHeight(70)
        self.markers.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.markers.setWordWrap(True)
        self.markers.currentItemChanged.connect(self.select_marker)
        right_layout.addWidget(self.markers, 1)
        self.kind = ClickComboBox()
        self.kind.setObjectName("issueKind")
        for key, value in KINDS.items():
            self.kind.addItem(value, key)
        self.kind.currentIndexChanged.connect(self.fields_changed)
        right_layout.addWidget(self.kind)
        self.note = QPlainTextEdit()
        self.note.setObjectName("markerNote")
        self.note.setPlaceholderText("先標記位置，再填寫問題，例如：飯糰的發音不對。")
        self.note.setMinimumHeight(60)
        self.note.setMaximumHeight(110)
        self.note.textChanged.connect(self.fields_changed)
        right_layout.addWidget(self.note)
        bottom = QHBoxLayout()
        self.remove_button = QPushButton()
        icon_button(self.remove_button, "delete", "刪除選取標記")
        self.remove_button.clicked.connect(self.remove_marker)
        bottom.addWidget(self.remove_button)
        bottom.addStretch()
        self.note_status = QLabel("尚未選取標記")
        bottom.addWidget(self.note_status)
        right_layout.addLayout(bottom)
        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([620, 420])
        layout.addWidget(split, 1)
        self.status = QLabel("標記會保存在這批音訊的試聽紀錄中；原音檔保持不變。")
        self.status.setWordWrap(True)
        self.status.setObjectName("muted")
        layout.addWidget(self.status)

    def fail(self, message):
        self.last_error = message
        self.status.setText(message)
        self.status.setStyleSheet("color: #EDB1AB")

    def shortcut(self, action):
        if isinstance(
            QApplication.focusWidget(), (QPlainTextEdit, QLineEdit, QComboBox)
        ):
            return
        action()

    def load_take(self, name, position):
        self.waveform.cancel_drag()
        self.ready = False
        self.play.setEnabled(False)
        self.mark_button.setEnabled(False)
        self.player.stop()
        self.current_name = name
        self.pending_position = position
        take = self.bundle.by_name[name]
        self.feedback.setText(
            "先前試聽評語：" + self.bundle.feedback.get(name, "尚無整體試聽評語")
        )
        self.waveform.peaks = self.bundle.peaks[name]
        self.waveform.duration = take["duration_ms"]
        self.waveform.units = take["segments"]
        self.units.clear()
        for unit in take["segments"]:
            text = f"{self.unit_names[unit['segment']]}  {clock(unit['start_seconds'] * 1000)} — {clock(unit['end_seconds'] * 1000)}\n{unit['text']}"
            self.units.addItem(QListWidgetItem(text))
        self.selected_marker = None
        self.refresh_markers()
        self.position_changed(position)
        self.player.setSource(QUrl.fromLocalFile(take["path"]))

    def switch_take(self, index):
        name = self.versions.itemData(index)
        if not self.save_note():
            with QSignalBlocker(self.versions):
                self.versions.setCurrentIndex(self.versions.findData(self.current_name))
            return
        position = self.bundle.corresponding_position(
            self.current_name, name, self.player.position()
        )
        self.load_take(name, position)

    def media_status(self, status):
        if status in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            if not self.ready:
                expected = self.bundle.by_name[self.current_name]["duration_ms"]
                if abs(self.player.duration() - expected) > 20:
                    self.fail("音訊時長與實驗紀錄不符，請確認原始檔案。")
                    return
                self.ready = True
                self.player.setPosition(self.pending_position)
                self.play.setEnabled(True)
                self.mark_button.setEnabled(True)

    def position_changed(self, position):
        take = self.bundle.by_name[self.current_name]
        self.time.setText(clock(position) + " / " + clock(take["duration_ms"]))
        self.waveform.position = position
        self.waveform.update()
        unit = self.bundle.unit_at(self.current_name, position)
        self.units.setCurrentRow(
            next(
                i
                for i, row in enumerate(take["segments"])
                if row["segment"] == unit["segment"]
            )
        )

    def playback_state(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.play.setIcon(action_icon("pause" if playing else "play"))
        hint = "暫停（空白鍵）" if playing else "播放（空白鍵）"
        self.play.setToolTip(hint)
        self.play.setAccessibleName(hint)

    def select_wave_marker(self, identity):
        if not self.ready or not self.save_note():
            self.waveform.cancel_drag()
            return
        self.player.pause()
        for index in range(self.markers.count()):
            item = self.markers.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == identity:
                self.markers.setCurrentItem(item)
                self.select_marker(item, None)
                self.markers.scrollToItem(item)
                return

    def preview_marker(self, position):
        self.seek(position)
        self.note_status.setText("位置預覽 " + clock(position) + " · 放開保存")

    def move_marker(self, identity, position):
        try:
            self.store.move(identity, position)
            self.refresh_markers(identity)
        except (OSError, ValueError, RuntimeError) as error:
            self.refresh_markers(identity)
            self.fail("標記位置未保存，已恢復原位置：" + str(error))

    def seek(self, position):
        if self.ready:
            self.player.setPosition(
                max(
                    0,
                    min(
                        position, self.bundle.by_name[self.current_name]["duration_ms"]
                    ),
                )
            )

    def toggle_play(self):
        if not self.ready:
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            if (
                self.player.position()
                >= self.bundle.by_name[self.current_name]["duration_ms"]
            ):
                self.player.setPosition(0)
            self.player.play()

    def mark(self):
        if not self.ready or not self.save_note():
            return
        self.player.pause()
        try:
            identity = self.store.add(
                self.current_name, int(self.player.position()), self.kind.currentData()
            )
            self.refresh_markers(identity)
            self.note.setFocus()
        except (OSError, ValueError, RuntimeError) as error:
            self.fail("無法保存標記：" + str(error))

    def refresh_markers(self, selected=None):
        with QSignalBlocker(self.markers):
            self.markers.clear()
            rows = sorted(
                (
                    m
                    for m in self.store.data["markers"]
                    if m["take"] == self.current_name
                ),
                key=lambda m: m["time_ms"],
            )
            self.waveform.markers = rows
            for marker in rows:
                item = QListWidgetItem(self.marker_text(marker))
                item.setData(Qt.ItemDataRole.UserRole, marker["id"])
                self.markers.addItem(item)
                if marker["id"] == selected:
                    self.markers.setCurrentItem(item)
        self.select_marker(self.markers.currentItem(), None)
        if self.markers.currentItem():
            self.markers.scrollToItem(self.markers.currentItem())
        self.waveform.update()

    def marker_text(self, marker):
        return (
            f"{clock(marker['time_ms'])}  {self.unit_names[marker['segment']]}  "
            + KINDS[marker["kind"]]
            + ("\n" + marker["note"][:70] if marker["note"] else "")
        )

    def select_marker(self, item, previous):
        identity = item.data(Qt.ItemDataRole.UserRole) if item else None
        if identity != self.selected_marker and not self.save_note():
            with QSignalBlocker(self.markers):
                for index in range(self.markers.count()):
                    row = self.markers.item(index)
                    if row.data(Qt.ItemDataRole.UserRole) == self.selected_marker:
                        self.markers.setCurrentItem(row)
            return
        self.selected_marker = identity
        self.waveform.selected_marker = identity
        self.waveform.update()
        self.loading_fields = True
        self.note.setEnabled(identity is not None)
        self.remove_button.setEnabled(identity is not None)
        if identity is not None:
            marker = next(m for m in self.store.data["markers"] if m["id"] == identity)
            self.kind.setCurrentIndex(self.kind.findData(marker["kind"]))
            self.note.setPlainText(marker["note"])
            self.note_status.setText("已保存 · " + self.unit_names[marker["segment"]])
            self.seek(marker["time_ms"])
        else:
            self.note.clear()
            self.note_status.setText("尚未選取標記")
        self.loading_fields = False

    def fields_changed(self):
        if not self.loading_fields and self.selected_marker:
            self.note_dirty = True
            self.note_status.setText("保存中…")
            self.save_timer.start()

    def save_note(self):
        if self.selected_marker is None or not self.note_dirty:
            return True
        self.save_timer.stop()
        try:
            self.store.edit(
                self.selected_marker, self.kind.currentData(), self.note.toPlainText()
            )
            self.note_dirty = False
            self.note_status.setText("已保存")
            marker = next(
                m for m in self.store.data["markers"] if m["id"] == self.selected_marker
            )
            item = self.markers.currentItem()
            if item and item.data(Qt.ItemDataRole.UserRole) == self.selected_marker:
                item.setText(self.marker_text(marker))
            return True
        except (OSError, ValueError, RuntimeError) as error:
            self.note_status.setText("尚未保存")
            self.fail("評語未保存；請保留文字並重新開啟試聽工具：" + str(error))
            self.save_timer.start(60000)
            return False

    def remove_marker(self):
        if self.selected_marker is None or not self.save_note():
            return
        try:
            self.store.remove(self.selected_marker)
            self.selected_marker = None
            self.refresh_markers()
        except (OSError, ValueError, RuntimeError) as error:
            self.fail("無法刪除標記：" + str(error))

    def closeEvent(self, event):
        if not self.save_note():
            event.ignore()
            return
        self.player.stop()
        super().closeEvent(event)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", type=Path)
    parser.add_argument(
        "--minimized", action="store_true", help="Start without activating the window"
    )
    parser.add_argument(
        "--notes",
        type=Path,
        help="Separate annotation sidecar; defaults inside the experiment",
    )
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setFont(QFont("Microsoft JhengHei", 10))
    notes = (args.notes or args.experiment / "audition-notes.json").resolve()
    notes.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(notes) + ".lock")
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.warning(
            None,
            "試聽紀錄已開啟",
            "另一個視窗正在使用這份試聽紀錄。請回到已開啟的視窗。",
        )
        return 2
    try:
        bundle = AuditionBundle(args.experiment)
        window = AuditionWindow(bundle, AnnotationStore(notes, bundle))
        window.versions.setCurrentIndex(window.versions.findData(bundle.preferred_take))
        if args.minimized:
            window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            window.showMinimized()
        else:
            window.show()
        return app.exec()
    except (OSError, ValueError, KeyError) as error:
        QMessageBox.critical(None, "無法開啟試聽工具", str(error))
        return 2
    finally:
        lock.unlock()


if __name__ == "__main__":
    sys.exit(main())
