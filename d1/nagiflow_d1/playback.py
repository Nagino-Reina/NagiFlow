"""Bounded prefetch with the actual Qt audio sink as the presentation clock."""

from collections import deque
import queue
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices


class Playback(QObject):
    frameReady = Signal(object)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, client, parent=None):
        super().__init__(parent)
        self.client = client
        self.timer = QTimer(self)
        self.timer.setInterval(4)
        self.timer.timeout.connect(self.tick)
        self.sink = None
        self.thread = None
        self.stop_event = threading.Event()
        self.frames = queue.Queue(maxsize=3)
        self.pending = deque()
        self.running = False

    def start(self, first=0, muted=False):
        self.stop()
        device = QMediaDevices.defaultAudioOutput()
        fmt = QAudioFormat()
        fmt.setSampleRate(48000)
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.Int16)
        if device.isNull() or not device.isFormatSupported(fmt):
            self.failed.emit(
                "No output device supports the proof's 48 kHz mono PCM; no timer-clock fallback"
            )
            return
        self.first = first
        self.next_audio = first
        self.presented = first - 1
        self.stop_event.clear()
        self.frames = queue.Queue(maxsize=3)
        self.pending.clear()
        self.stats = {
            "clock": "QAudioSink.processedUSecs",
            "device": device.description(),
            "muted": muted,
            "presented_frames": 0,
            "dropped_frames": 0,
            "max_prefetch_frames": 0,
            "max_pending_video_frames": 0,
            "max_clock_offset_frames": 0,
            "producer_error": None,
            "underrun_ticks": 0,
        }
        self.sink = QAudioSink(device, fmt, self)
        self.sink.setBufferSize(9600)
        self.sink.setVolume(0.0 if muted else 0.3)
        self.device = None
        self.running = True
        self.started_at = None
        self.thread = threading.Thread(target=self.prefetch, daemon=True)
        self.thread.start()
        self.timer.start()

    def prefetch(self):
        try:
            for frame in range(self.first, self.client.duration):
                if self.stop_event.is_set():
                    return
                packet = self.client.frame(frame)
                while not self.stop_event.is_set():
                    try:
                        self.frames.put(packet, timeout=0.1)
                        break
                    except queue.Full:
                        continue
        except Exception as exc:
            self.stats["producer_error"] = str(exc)

    def tick(self):
        if not self.running:
            return
        if self.stats["producer_error"]:
            message = self.stats["producer_error"]
            self.stop()
            self.failed.emit(message)
            return
        self.stats["max_prefetch_frames"] = max(
            self.stats["max_prefetch_frames"], self.frames.qsize()
        )
        if self.device is None:
            if self.frames.qsize() < min(2, self.client.duration - self.first):
                return
            self.device = self.sink.start()
            if self.device is None:
                self.stop()
                self.failed.emit("Audio device failed to start")
                return
            self.started_at = time.monotonic()
        while self.sink.bytesFree() >= 3200 and len(self.pending) < 3:
            try:
                packet = self.frames.get_nowait()
            except queue.Empty:
                break
            written = self.device.write(packet["audio"])
            if written != 3200:
                self.stop()
                self.failed.emit(f"Audio sink accepted only {written} bytes")
                return
            self.pending.append(packet)
            self.next_audio += 1
        self.stats["max_pending_video_frames"] = max(
            self.stats["max_pending_video_frames"], len(self.pending)
        )
        processed = self.sink.processedUSecs()
        position = self.first + processed * 30 // 1_000_000
        chosen = None
        while self.pending and self.pending[0]["frame"] <= position:
            if chosen is not None:
                self.stats["dropped_frames"] += 1
            chosen = self.pending.popleft()
        if chosen is not None:
            self.presented = chosen["frame"]
            self.stats["presented_frames"] += 1
            self.stats["max_clock_offset_frames"] = max(
                self.stats["max_clock_offset_frames"], position - self.presented
            )
            self.frameReady.emit(chosen)
        if (
            self.next_audio < self.client.duration
            and not self.pending
            and self.frames.empty()
        ):
            self.stats["underrun_ticks"] += 1
        if position >= self.client.duration:
            result = {
                **self.stats,
                "processed_us": processed,
                "elapsed_seconds": time.monotonic() - self.started_at,
                "audio_buffer_bytes": self.sink.bufferSize(),
            }
            self.stop()
            self.finished.emit(result)

    def stop(self):
        self.running = False
        self.timer.stop()
        self.stop_event.set()
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        if self.thread is not None:
            self.thread.join(timeout=2)
            if self.thread.is_alive():
                raise RuntimeError("Preview producer has not stopped")
            self.thread = None
