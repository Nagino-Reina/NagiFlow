"""Owned demonstration lifecycle and original, reproducible teaching assets."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from uuid import uuid4
import wave

from .transport import call


def lesson_assets(directory: Path) -> list[dict]:
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    directory.mkdir(parents=True, exist_ok=True)
    titles = ["看見海洋的節奏", "能量前進，水原地起伏", "當波浪抵達海岸"]
    subtitles = [
        "從一滴水，理解一整片海。",
        "觀察波峰、波谷與水粒子的運動。",
        "深度改變，波浪也跟著改變。",
    ]
    result = []
    for index, (title, subtitle) in enumerate(zip(titles, subtitles)):
        paths = []
        for level in range(9):
            points = [
                (x, 265 + level * 20 + 18 * math.sin(x / 94 + level * 0.3 + index))
                for x in range(960)
            ]
            coords = " ".join(f"{x},{y:.1f}" for x, y in points)
            paths.append(
                f'<polyline points="{coords}" fill="none" stroke="#72becf" stroke-opacity="{0.7 - level * 0.045}" stroke-width="1.5"/>'
            )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540">
<rect width="960" height="540" fill="#153947"/>
<circle cx="785" cy="94" r="37" fill="#dfd4b2"/>
<circle cx="785" cy="94" r="55" fill="none" stroke="#799da3" stroke-opacity=".35"/>
<path d="M640 540 Q650 388 786 358 Q884 342 960 263 V540Z" fill="#284f59"/>
<path d="M760 540 Q730 433 861 399 Q926 384 960 352 V540Z" fill="#547b79"/>
{"".join(paths)}
<circle cx="408" cy="248" r="7" fill="#e6cd8e"/>
<path d="M408 200 V238 M402 207 L408 198 L414 207" fill="none" stroke="#e6cd8e" stroke-width="2"/>
<g font-family="Microsoft JhengHei" fill="#eef2ed">
<text x="55" y="57" font-size="15" fill="#afd4d9">海洋觀察室　／　波浪的形成</text>
<text x="52" y="144" font-size="43" font-weight="600">{title}</text>
<text x="55" y="190" font-size="20" fill="#bfd2d2">{subtitle}</text>
<text x="55" y="489" font-size="13" fill="#91b3ba">NagiFlow　教學影片範例</text>
<text x="856" y="489" font-size="13" fill="#91b3ba">{index + 1} / 3</text>
</g></svg>"""
        image = QImage(960, 540, QImage.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        QSvgRenderer(QByteArray(svg.encode())).render(painter)
        painter.end()
        path = directory / f"ocean-{index + 1}.png"
        if not image.save(str(path)):
            raise RuntimeError("Could not create demonstration illustration")
        result.append(
            {
                "path": str(path),
                "kind": "image",
                "name": ["海洋的節奏", "水粒子的運動", "抵達海岸"][index],
            }
        )
    audio = directory / "ocean-notes.wav"
    with wave.open(str(audio), "wb") as output:
        output.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        data = bytearray()
        for sample in range(12 * 48000):
            t = sample / 48000
            local = t % 2
            envelope = math.exp(-local * 2.8) * min(1, local * 20)
            note = [220, 261.63, 329.63][int(t // 4)]
            value = int(
                2600
                * envelope
                * (
                    math.sin(2 * math.pi * note * t)
                    + 0.35 * math.sin(2 * math.pi * note * 2 * t)
                )
            )
            data.extend(struct.pack("<h", value))
        output.writeframes(data)
    result.append({"path": str(audio), "kind": "audio", "name": "示範音訊"})
    return result


def prepare(workspace: Path) -> str:
    catalog = workspace / "studio-presentation.json"
    if catalog.exists():
        return json.loads(catalog.read_text(encoding="utf-8"))["project_id"]
    ws = call(
        workspace, {"request_id": uuid4().hex, "operation": "workspace.describe"}
    )["result"]["workspace_id"]

    def command(operation, arguments, **context):
        response = call(
            workspace,
            {
                "request_id": uuid4().hex,
                "operation": operation,
                "workspace_id": ws,
                "idempotency_key": uuid4().hex,
                "arguments": arguments,
                **context,
            },
        )
        if response["status"] != "ok":
            raise RuntimeError(str(response["error"]))
        return response["result"]

    project = command("project.create", {"name": "海洋觀察室：波浪的形成"})[
        "project_id"
    ]
    revision, names, layers = 0, {}, []
    for index, asset in enumerate(lesson_assets(workspace / "Import")):
        imported = command(
            "asset.import",
            {"path": asset["path"], "kind": asset["kind"]},
            project_id=project,
            expected_revision=revision,
        )
        revision = imported["revision"]
        identity = imported["asset_id"]
        names[identity] = asset["name"]
        layers.append(
            {
                "asset_id": identity,
                "kind": asset["kind"],
                "start": index * 120 if index < 3 else 0,
                "duration": 120 if index < 3 else 360,
                **({"gain_db": -9.0} if index == 3 else {}),
            }
        )
    command(
        "composition.set",
        {
            "composition": {
                "width": 960,
                "height": 540,
                "duration": 360,
                "layers": layers,
                "captions": [
                    {"text": text, "start": i * 120, "duration": 120, "size": 26}
                    for i, text in enumerate(
                        [
                            "波浪，讓能量穿越海面。",
                            "水粒子起伏，能量持續向前。",
                            "靠近海岸，波浪變慢、變高。",
                        ]
                    )
                ],
            }
        },
        project_id=project,
        expected_revision=revision,
    )
    catalog.write_text(
        json.dumps({"project_id": project, "names": names}, ensure_ascii=False),
        encoding="utf-8",
    )
    return project


def launch(workspace: Path, native: Path, self_test: Path | None = None) -> int:
    from PySide6.QtGui import QGuiApplication
    from .desktop import run

    os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"
    app = QGuiApplication.instance() or QGuiApplication([])
    if os.name == "nt" and app.platformName() == "offscreen":
        from PySide6.QtGui import QFontDatabase

        for name in ("msjh.ttc", "segoeui.ttf"):
            QFontDatabase.addApplicationFont(
                str(Path(os.environ["SystemRoot"]) / "Fonts" / name)
            )
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    # Imports are staged only after a native user selection; the core gets one root.
    base = (
        [sys.executable]
        if getattr(sys, "frozen", False)
        else [sys.executable, "-m", "nagiflow_d1"]
    )
    env = os.environ.copy()
    if not getattr(sys, "frozen", False):
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    ready = workspace.parent / ("ready-" + uuid4().hex + ".json")
    log_path = workspace.parent / "studio-core.log"
    with log_path.open("ab") as log:
        core = subprocess.Popen(
            base
            + [
                "core",
                "--workspace",
                str(workspace),
                "--native",
                str(native.resolve()),
                "--ready",
                str(ready),
                "--import-root",
                str(workspace),
            ],
            env=env,
            stdout=log,
            stderr=log,
            creationflags=flags,
        )
        try:
            deadline = time.monotonic() + 30
            while not ready.exists():
                if core.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("Core startup failed; inspect " + str(log_path))
                time.sleep(0.05)
            project = prepare(workspace)
            return run(workspace, project, 30, studio_test=self_test)
        finally:
            if core.poll() is None:
                try:
                    call(workspace, {"control": "shutdown"}, timeout=40)
                    core.wait(timeout=40)
                except (OSError, ValueError, TimeoutError, subprocess.TimeoutExpired):
                    core.kill()
                    core.wait(timeout=10)
            ready.unlink(missing_ok=True)
