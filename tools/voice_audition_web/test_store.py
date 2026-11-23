"""Focused checks of store.py on a temporary copy of one part of a workspace.

Usage: test_store.py WORKSPACE PART_ID [EXPECTED_WAV]
Needs numpy. The workspace is only read. EXPECTED_WAV, when given, is an
assembly of the same part made by another program from the same unit files;
the unadjusted assembly must equal it byte for byte.
"""

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store  # noqa: E402

source = Path(sys.argv[1]).resolve()
part_id = sys.argv[2]
expected = Path(sys.argv[3]) if len(sys.argv) > 3 else None
source_settings = json.loads((source / "audition-web.json").read_text(encoding="utf-8"))
project = json.loads((source / "audition-project.json").read_text(encoding="utf-8"))


def find(nodes):
    for node in nodes:
        if "units" in node and str(node["id"]) == part_id:
            return node
        found = find(node.get("children", []))
        if found:
            return found


chosen = find(project["outline"])
project["outline"] = [{"title": "Outer", "children": [{"title": "Inner", "children": [chosen]}]}]
settings = {"approved": [], "unit_processor": source_settings.get("unit_processor")}
pattern = project.get("audio", "units/{id}.wav")

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "audition-project.json").write_text(json.dumps(project, ensure_ascii=False), encoding="utf-8")
    if settings["unit_processor"]:
        module = settings["unit_processor"].split(":")[0] + ".py"
        shutil.copyfile(source / module, root / module)
    for unit in chosen["units"]:
        target = root / pattern.format(id=unit["id"])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / pattern.format(id=unit["id"]), target)

    workspace = store.Workspace(root, settings)
    assert [part["path"] for part in workspace.parts] == [["Outer", "Inner"]]
    audio, rows, signature = workspace.assemble(part_id)
    units = chosen["units"]
    assert len(rows) == len(units) and rows[0]["start"] == 0
    if expected:
        assert audio == expected.read_bytes(), "assembly differs from the expected file"
        print("assembly equals the expected file")

    first, second = units[1]["id"], units[2]["id"]
    original = store.digest(workspace.unit_path(first))
    assert workspace.entry(first) is None

    # A new take never replaces existing audio before that audio is registered.
    incoming = root / "incoming.wav"
    shutil.copyfile(workspace.unit_path(second), incoming)
    record = {"text": "x", "parameters": {"seed": 1}, "overrides": [], "sha256": store.digest(incoming)}
    take = workspace.add_take(first, incoming, record, "test")
    entry = workspace.entry(first)
    assert take == "001" and entry["selected"] == "000" and not incoming.exists()
    assert store.digest(workspace.take_path(first, "000")) == original == store.digest(workspace.unit_path(first))
    workspace.select(first, "001")
    assert store.digest(workspace.unit_path(first)) == store.digest(workspace.unit_path(second))
    assert store.digest(workspace.take_path(first, "000")) == original
    assert workspace.current(first)["parameters"] == {"seed": 1}
    assert workspace.assemble(part_id)[2] != signature
    workspace.select(first, "000")
    assert workspace.assemble(part_id)[0] == audio

    # Audio changed outside the tool is registered instead of being overwritten.
    shutil.copyfile(workspace.unit_path(units[3]["id"]), workspace.unit_path(first))
    outside = store.digest(workspace.unit_path(first))
    workspace.ensure(first)
    entry = workspace.entry(first)
    assert entry["takes"][-1]["origin"] == "external" and entry["selected"] == entry["takes"][-1]["id"]
    assert store.digest(workspace.take_path(first, entry["selected"])) == outside

    # A take file that no longer matches its record is not put in use.
    workspace.take_path(first, "001").write_bytes(b"damaged")
    try:
        workspace.select(first, "001")
        raise AssertionError("damaged take was selected")
    except ValueError:
        assert store.digest(workspace.unit_path(first)) == outside

    # Gain and pause change the assembly without touching the unit file.
    before = workspace.assemble(part_id)
    workspace.update(second, {"gain_db": 3, "gap_after": 2.0, "note": "n", "unknown": 1})
    after = workspace.assemble(part_id)
    assert after[2] != before[2] and len(after[0]) > len(before[0]) and "unknown" not in workspace.entry(second)

    # Marks are the user's own names: kept names keep their units, removed names leave every unit.
    workspace.set_marks([{"name": "first"}, {"name": "second"}, {"name": "second"}, {"name": " "}])
    ids = [mark["id"] for mark in workspace.state["marks"]]
    assert [mark["name"] for mark in workspace.state["marks"]] == ["first", "second"] and len(set(ids)) == 2
    workspace.update(second, {"marks": ids + ["undefined"]})
    workspace.update(first, {"marks": ids[:1]})
    assert workspace.entry(second)["marks"] == ids
    assert [item["id"] for item in workspace.marked("second")] == [second]
    assert len(workspace.marked()) == 2 and workspace.book()["parts"][0]["marks"] == {ids[0]: 2, ids[1]: 1}
    # Renaming keeps the units of a mark; leaving a mark out takes it off every unit.
    workspace.set_marks([{"id": ids[1], "name": "renamed"}, {"name": "third"}])
    assert workspace.entry(second)["marks"] == ids[1:] and workspace.entry(first)["marks"] == []
    assert [item["id"] for item in workspace.marked("renamed")] == [second] and workspace.marked("second") == []
    assert workspace.state["marks"][0]["id"] == ids[1] and workspace.state["marks"][1]["id"] not in ids
    # A rename to a name already taken is refused, so the mark is not dropped by accident.
    try:
        workspace.set_marks([{"name": "taken"}, {"id": ids[1], "name": "taken"}])
        raise AssertionError("a duplicate name was accepted")
    except ValueError:
        assert workspace.entry(second)["marks"] == ids[1:] and workspace.state["marks"][0]["name"] == "renamed"

    # Waveform data follows the audio: one value per fiftieth of a second, 0 to 100.
    row = workspace.assemble(part_id)[1][1]
    assert abs(len(row["peaks"]) - (row["end"] - row["start"]) * 50) <= 1 and 0 < max(row["peaks"]) <= 100
    wave_of_take = workspace.take_peaks(first, "000")
    assert wave_of_take["peaks"] and abs(len(wave_of_take["peaks"]) - wave_of_take["seconds"] * 50) <= 1

    # The state survives a reload, and an interrupted save leaves the previous file intact.
    reloaded = store.Workspace(root, settings)
    assert reloaded.state == workspace.state
    saved = workspace.state_path.read_bytes()
    replace = os.replace
    os.replace = lambda *paths: (_ for _ in ()).throw(OSError("interrupted"))
    try:
        workspace.update(second, {"note": "lost"})
        raise AssertionError("interrupted save did not fail")
    except OSError:
        pass
    finally:
        os.replace = replace
    assert workspace.state_path.read_bytes() == saved and json.loads(saved)["units"][second]["note"] == "n"

print("store checks passed")
