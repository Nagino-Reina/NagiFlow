"""Run Session 3's visible Windows proof on a new schema-3 synthetic workspace."""

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "tests"))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from nagiflow_d1.demo import prepare  # noqa: E402
from nagiflow_d1.narration_store import NarrationStore  # noqa: E402
from nagiflow_d1.storage import digest_file  # noqa: E402
from nagiflow_d1.transport import call  # noqa: E402
from nagiflow_d1.contracts import narration as n  # noqa: E402
from narration_fixtures import fixture_intent  # noqa: E402
from test_narration_contracts import reference_file  # noqa: E402
from test_narration_writer import Client, complete, registry, submit  # noqa: E402


def seed(workspace, project):
    root = workspace.parent
    speech, engine = registry(root)
    store = NarrationStore(workspace, [root], speech=speech)
    try:
        client = Client(store)
        client.project_id = project
        client.revision = client.call("project.summary")["revision"]
        source = reference_file(root)
        asset = client.call("asset.import", {"path": str(source), "kind": "audio"})[
            "asset_id"
        ]
        intent = fixture_intent(engine.manifest.binding, digest_file(source))
        segment = intent.segment.model_copy(
            update={
                "source_text": "Synthetic ocean narration.",
                "source_end": len("Synthetic ocean narration."),
                "spoken_text": "Synthetic ocean narration.",
                "display_text": "Synthetic fixture; no human speech.",
            }
        )
        script = n.ScriptRevision(
            script=segment.script,
            project_id=project,
            source_text=segment.source_text,
            segments=(
                n.ScriptSegmentLink(
                    segment=segment, source_start=0, source_end=len(segment.source_text)
                ),
            ),
        )
        client.call(
            "script.put",
            {"script": script.model_dump(mode="json"), "expected_script_revision": 0},
        )
        reference = intent.voice.references[0]
        audio = reference.audio.model_copy(
            update={"project_id": project, "asset": n.RevisionRef(id=asset, revision=1)}
        )
        voice = intent.voice.model_copy(
            update={
                "project_id": project,
                "references": (reference.model_copy(update={"audio": audio}),),
            }
        )
        client.call(
            "voice.profile.register",
            {"voice": voice.model_dump(mode="json"), "expected_profile_revision": 0},
        )
        old = complete(store, submit(client, script, voice))
        changed = deepcopy(script.model_dump(mode="json"))
        changed["script"]["revision"] = 2
        changed["segments"][0]["segment"]["segment"]["revision"] = 2
        changed["segments"][0]["segment"]["script"] = changed["script"]
        changed["segments"][0]["segment"]["spoken_text"] = (
            "Updated synthetic ocean narration."
        )
        client.call("script.put", {"script": changed, "expected_script_revision": 1})
        script = n.ScriptRevision.model_validate_json(json.dumps(changed))
        current = complete(store, submit(client, script, voice))
        (root / "synthetic-fixture.json").write_text(
            json.dumps(
                {
                    "project_id": project,
                    "schema": 3,
                    "evidence_kind": "test_only",
                    "reference": "Non-private PCM fixture; no human recording",
                    "candidates": [old.candidate_id, current.candidate_id],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    finally:
        store.close()


def core_start(workspace, native, log):
    ready = workspace.parent / "core-ready.json"
    ready.unlink(missing_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parent)
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "nagiflow_d1",
            "core",
            "--workspace",
            str(workspace),
            "--workspace-schema",
            "3",
            "--native",
            str(native),
            "--import-root",
            str(workspace),
            "--ready",
            str(ready),
        ],
        env=env,
        stdout=log,
        stderr=log,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    deadline = time.monotonic() + 30
    while not ready.exists():
        if process.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError("Core failed to start; inspect proof log")
        time.sleep(0.05)
    return process


def stop(process, workspace):
    if process.poll() is None:
        call(workspace, {"control": "shutdown"}, timeout=40)
        process.wait(timeout=40)
    if process.returncode != 0:
        raise RuntimeError(f"Proof core exited {process.returncode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--reopen", action="store_true")
    parser.add_argument("--manual", action="store_true")
    args = parser.parse_args()
    root, native = args.output.resolve(), args.native.resolve()
    if not args.reopen:
        root.mkdir(parents=True, exist_ok=False)
    fixture = root / "synthetic-fixture.json"
    if args.reopen and not fixture.is_file():
        raise ValueError(
            "Reopen requires this proof's explicit synthetic fixture marker"
        )
    workspace = root / "Workspace"
    workspace.mkdir(exist_ok=True)
    os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"
    app = QGuiApplication.instance() or QGuiApplication([])
    if app.platformName() != "windows":
        raise RuntimeError("This acceptance requires a visible Windows platform")
    with (root / "core.log").open("ab") as log:
        process = core_start(workspace, native, log)
        try:
            if not args.reopen:
                project = prepare(workspace)
                stop(process, workspace)
                seed(workspace, project)
                process = core_start(workspace, native, log)
            else:
                project = json.loads(fixture.read_text(encoding="utf-8"))["project_id"]
            from nagiflow_d1 import desktop

            if args.reopen and not args.manual:
                original = desktop.Workspaces

                def reopened(editor, parent):
                    model = original(editor, parent)

                    def verify():
                        try:
                            assert model.page == 2
                            assert (
                                model.draft["spoken"]
                                == "retained uncommitted narration after reopen"
                            )
                            assert (
                                editor.draftText == "uncommitted editor caption fixture"
                            )
                            assert model.scrollState["author"] == 120
                            assert model.state.get("origin")
                            assert model.project == project
                            assert not model.voice["probe"]["ready"]
                            assert model.summary["narration"]["selection_history"]
                            window = next(w for w in app.allWindows() if w.isVisible())
                            pending = [window.contentItem()]
                            controls = {}
                            while pending:
                                item = pending.pop()
                                controls[item.objectName()] = item
                                pending.extend(item.childItems())
                            assert (
                                controls["spokenText"].property("text")
                                == model.draft["spoken"]
                            )
                            assert (
                                abs(
                                    controls["authorScroll"]
                                    .property("contentItem")
                                    .property("contentY")
                                    - 120
                                )
                                < 1
                            )
                            window.grabWindow().save(str(root / "reopened-window.png"))
                            (root / "reopen-result.json").write_text(
                                json.dumps(
                                    {
                                        "status": "passed",
                                        "platform": app.platformName(),
                                        "project_id": project,
                                        "checks": [
                                            "writer_restart",
                                            "saved_script_selection",
                                            "editor_and_narration_drafts",
                                            "origin_page_scroll",
                                            "missing_engine_preserves_data",
                                        ],
                                    },
                                    indent=2,
                                ),
                                encoding="utf-8",
                            )
                            app.exit(0)
                        except BaseException as exc:
                            (root / "reopen-result.json").write_text(
                                json.dumps({"status": "failed", "error": str(exc)}),
                                encoding="utf-8",
                            )
                            app.exit(2)

                    QTimer.singleShot(3000, verify)
                    return model

                desktop.Workspaces = reopened
            return desktop.run(
                workspace,
                project,
                30,
                workspace_test=None if args.reopen else root / "check",
            )
        finally:
            stop(process, workspace)


if __name__ == "__main__":
    raise SystemExit(main())
