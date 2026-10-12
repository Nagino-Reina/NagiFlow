"""Persistent MLT C API bridge. Loaded only by a separate native-worker process."""

from __future__ import annotations

import ctypes as C
import json
import mmap
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


class Engine:
    def __init__(self, runtime: Path, xml: Path):
        runtime = runtime.resolve()
        self.xml = xml.resolve()
        self.dll_dir = os.add_dll_directory(str(runtime))
        C.windll.kernel32.SetDllDirectoryW(str(runtime))
        os.environ["MLT_DATA"] = str(runtime / "share/mlt")
        os.environ["MLT_REPOSITORY"] = str(runtime / "lib/mlt")
        self.lib = C.CDLL(str(runtime / "libmlt-7.dll"))
        # The MinGW runtime has its own environment table; Python's MSVC putenv
        # does not update it after the DLL has been loaded.
        self.lib.setenv.argtypes = [C.c_char_p, C.c_char_p, C.c_int]
        for key, value in {
            "MLT_DATA": runtime / "share/mlt",
            "MLT_REPOSITORY": runtime / "lib/mlt",
            "FREI0R_PATH": runtime / "lib/frei0r-1",
        }.items():
            self.lib.setenv(key.encode(), str(value).encode("utf-8"), 1)
        p, i, s = C.c_void_p, C.c_int, C.c_char_p
        signatures = {
            "mlt_factory_init": (p, [s]),
            "mlt_factory_close": (None, []),
            "mlt_profile_load_string": (p, [s]),
            "mlt_profile_close": (None, [p]),
            "mlt_factory_producer": (p, [p, s, p]),
            "mlt_producer_seek": (i, [p, i]),
            "mlt_producer_close": (None, [p]),
            "mlt_producer_set_speed": (i, [p, C.c_double]),
            "mlt_service_get_frame": (i, [p, C.POINTER(p), i]),
            "mlt_frame_get_image": (
                i,
                [p, C.POINTER(p), C.POINTER(i), C.POINTER(i), C.POINTER(i), i],
            ),
            "mlt_frame_get_audio": (
                i,
                [
                    p,
                    C.POINTER(p),
                    C.POINTER(i),
                    C.POINTER(i),
                    C.POINTER(i),
                    C.POINTER(i),
                ],
            ),
            "mlt_frame_close": (None, [p]),
        }
        for name, (result, arguments) in signatures.items():
            function = getattr(self.lib, name)
            function.restype, function.argtypes = result, arguments
        profile = ET.parse(xml).getroot().find("profile").attrib
        self.width, self.height = int(profile["width"]), int(profile["height"])
        if not (16 <= self.width <= 1920 and 16 <= self.height <= 1080):
            raise ValueError("Frame dimensions exceed the fixed bridge bounds")
        profile["is_explicit"] = "1"
        repository = self.lib.mlt_factory_init(str(runtime / "lib/mlt").encode("utf-8"))
        if not repository:
            raise RuntimeError("MLT repository initialization failed")
        self.lib.mlt_environment_set.argtypes = [s, s]
        self.lib.mlt_environment_set(b"MLT_APPDIR", str(runtime).encode("utf-8"))
        self.lib.mlt_environment_set(
            b"MLT_DATA", str(runtime / "share/mlt").encode("utf-8")
        )
        # This relocatable build discovers frei0r relative to the host executable.
        # Register it again after setting the correct native-runtime application dir.
        self.frei0r = C.CDLL(str(runtime / "lib/mlt/libmltfrei0r.dll"))
        self.frei0r.mlt_register.argtypes = [p]
        self.frei0r.mlt_register(repository)
        self.profile = self.lib.mlt_profile_load_string(
            "\n".join(f"{k}={v}" for k, v in profile.items()).encode()
        )
        self.producer = None
        self.reset_producer()
        self.previous_position = None

    def reset_producer(self):
        if self.producer:
            self.lib.mlt_producer_close(self.producer)
        self.producer = self.lib.mlt_factory_producer(
            self.profile, b"xml", str(self.xml).encode("utf-8")
        )
        if not self.producer:
            raise RuntimeError("MLT composition could not be opened")
        self.lib.mlt_producer_set_speed(self.producer, 1.0)

    def frame(self, position: int, warmup_from: int) -> tuple[bytes, bytes]:
        # The native XML tractor can return its first decoded video frame after
        # a discontinuous seek. Reopen the tractor and decode from the last
        # relevant layer boundary; sequential playback keeps its one-frame path.
        if not 0 <= warmup_from <= position:
            raise ValueError("Invalid native warmup range")
        if self.previous_position is None or position != self.previous_position + 1:
            if self.previous_position is not None:
                self.reset_producer()
            for lead in range(warmup_from, position):
                self._read_at(lead)
        result = self._read_at(position)
        self.previous_position = position
        return result

    def _read_at(self, position: int) -> tuple[bytes, bytes]:
        self.lib.mlt_producer_seek(self.producer, position)
        frame = C.c_void_p()
        if (
            self.lib.mlt_service_get_frame(self.producer, C.byref(frame), 0)
            or not frame
        ):
            raise RuntimeError("MLT failed to obtain a frame")
        try:
            image = C.c_void_p()
            fmt, width, height = C.c_int(2), C.c_int(self.width), C.c_int(self.height)
            error = self.lib.mlt_frame_get_image(
                frame, C.byref(image), C.byref(fmt), C.byref(width), C.byref(height), 0
            )
            if (
                error
                or not image
                or (fmt.value, width.value, height.value)
                != (2, self.width, self.height)
            ):
                raise RuntimeError("MLT did not supply the requested RGBA frame")
            video = C.string_at(image, self.width * self.height * 4)
            audio = C.c_void_p()
            fmt, rate, channels, samples = (
                C.c_int(1),
                C.c_int(48000),
                C.c_int(1),
                C.c_int(1600),
            )
            error = self.lib.mlt_frame_get_audio(
                frame,
                C.byref(audio),
                C.byref(fmt),
                C.byref(rate),
                C.byref(channels),
                C.byref(samples),
            )
            if (
                error
                or not audio
                or (fmt.value, rate.value, channels.value, samples.value)
                != (1, 48000, 1, 1600)
            ):
                raise RuntimeError("MLT did not supply one frame of 48 kHz mono PCM")
            return video, C.string_at(audio, 3200)
        finally:
            self.lib.mlt_frame_close(frame)

    def close(self):
        self.lib.mlt_producer_close(self.producer)
        self.lib.mlt_profile_close(self.profile)
        self.lib.mlt_factory_close()
        self.dll_dir.close()


def run(runtime: Path, xml: Path, buffer: Path) -> int:
    engine = Engine(runtime, xml)
    size = engine.width * engine.height * 4 + 3200
    try:
        with buffer.open("r+b") as file, mmap.mmap(file.fileno(), size * 3) as shared:
            print(
                json.dumps(
                    {"ready": True, "width": engine.width, "height": engine.height}
                ),
                flush=True,
            )
            for line in sys.stdin:
                request = json.loads(line)
                if request.get("close"):
                    break
                position = request["frame"]
                video, audio = engine.frame(position, request["warmup_from"])
                slot = request["slot"]
                if slot not in (0, 1, 2):
                    raise ValueError("Invalid frame slot")
                shared.seek(size * slot)
                shared.write(video)
                shared.write(audio)
                print(
                    json.dumps(
                        {
                            "frame": position,
                            "video_bytes": len(video),
                            "audio_bytes": len(audio),
                        }
                    ),
                    flush=True,
                )
    finally:
        engine.close()
    return 0
