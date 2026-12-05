"""Test module: 'speaks' a sine tone whose length follows the text.

The parameter behaviour makes it fail in the ways the backend must survive.
"""

import json
import math
import os
import random
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

import nagiflow_module as nm

HERE = Path(__file__).resolve().parent
SAMPLE_RATE = 16000
FLICKS_PER_SECOND = 705_600_000
SECONDS_PER_CHARACTER = 0.05


class Tone(nm.Module):
    name = "tone"
    version = "1.0.0"

    def __init__(self) -> None:
        declaration = json.loads((HERE / "module.json").read_text(encoding="utf-8"))
        self.modes = declaration["modes"]
        self.children: list[subprocess.Popen] = []

    def load(self, budget: dict) -> str:
        for mode in self.modes:
            if (
                mode["graphics_memory"] <= budget["graphicsMemory"]
                and mode["system_memory"] <= budget["systemMemory"]
            ):
                return mode["name"]
        raise nm.ModuleError(
            nm.ErrorCode.OUT_OF_MEMORY, "No mode fits the budget", budget
        )

    def run(self, request, function, parameters, output_folder):
        if function != "speech_synthesis":
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS, f"Unknown function {function}"
            )
        text = parameters.get("text")
        if not isinstance(text, str) or not text:
            raise nm.ModuleError(nm.ErrorCode.INVALID_PARAMS, "text is required")
        behaviour = parameters.get("behaviour", "normal")
        steps = int(parameters.get("steps", 5))
        step_seconds = float(parameters.get("step_seconds", 0.2))
        speed = float(parameters.get("speed", 1.0))
        seed = parameters.get("seed")
        if seed is None:
            seed = random.SystemRandom().randrange(2**31)

        if behaviour == "out_of_memory":
            raise MemoryError("simulated lack of memory")
        if behaviour == "crash":
            os._exit(3)
        if behaviour == "print":
            # U+5F00 has no code in Windows code page 950.
            print("LEAK print 开")
            sys.__stdout__.write("LEAK sys.__stdout__\n")
            sys.__stdout__.flush()
            os.write(1, b"LEAK os.write(1)\n")
        if behaviour == "spawn":
            self.children.append(
                subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
            )

        for step in range(1, steps + 1):
            if behaviour != "ignore_cancel":
                request.check_cancelled()
            time.sleep(step_seconds)
            request.progress(step, steps)

        frames = int(SAMPLE_RATE * SECONDS_PER_CHARACTER * len(text) / speed)
        pitch = 220 + seed % 440
        samples = b"".join(
            struct.pack(
                "<h", int(8000 * math.sin(2 * math.pi * pitch * i / SAMPLE_RATE))
            )
            for i in range(frames)
        )
        with wave.open(str(Path(output_folder) / "speech.wav"), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(SAMPLE_RATE)
            audio.writeframes(samples)
        settings = dict(parameters, seed=seed, speed=speed)
        if self.settings:
            settings["module_settings"] = self.settings
        return {
            "files": [
                {
                    "path": "speech.wav",
                    "properties": {
                        "sampleRate": SAMPLE_RATE,
                        "channels": 1,
                        "duration": frames * FLICKS_PER_SECOND // SAMPLE_RATE,
                    },
                }
            ],
            "settings": settings,
        }


if __name__ == "__main__":
    nm.serve(Tone())
