"""Failure-boundary proof without requiring a native installation in unit tests."""

import hashlib
import json
from pathlib import Path

import pytest

from nagiflow_d1.core import Store, canonical, digest_file
from nagiflow_d1.jobs import JobLoop, durable_json
from test_modules import configured
from media_fixtures import SolidBackend


@pytest.mark.parametrize(
    "case",
    ["complete", "no_manifest", "changed_output", "wrong_snapshot", "outside_job"],
)
def test_restart_reconciles_only_output_bound_to_original_intent(tmp_path, case):
    workspace = tmp_path / "workspace"
    store = Store(workspace, [])
    snapshot = canonical({"operation": "preview.render_range", "pinned": "original"})
    store.db.execute("INSERT INTO project VALUES('p','Project',0,NULL)")
    store.db.execute(
        "INSERT INTO job VALUES('j','p','collecting',?,NULL,NULL)", (snapshot,)
    )
    folder = workspace / "jobs/j"
    folder.mkdir(parents=True)
    output = folder / "frame.rgba"
    output.write_bytes(b"completed-validated-output")
    result = {
        "path": str(output),
        "sha256": digest_file(output),
        "snapshot_sha256": hashlib.sha256(snapshot.encode()).hexdigest(),
    }
    if case == "wrong_snapshot":
        result["snapshot_sha256"] = "0" * 64
    if case == "outside_job":
        outside = tmp_path / "unrelated.rgba"
        outside.write_bytes(output.read_bytes())
        result["path"] = str(outside)
    if case != "no_manifest":
        durable_json(folder / "result.json", result)
    if case == "changed_output":
        output.write_bytes(b"corrupted")
    store.close()
    reopened = Store(workspace, [])
    try:
        assert reopened.db.execute("SELECT state FROM job").fetchone()[0] == "unknown"
        loop = JobLoop(reopened)
        loop.reconcile()
        state = reopened.db.execute("SELECT state,output FROM job").fetchone()
        assert state["state"] == ("succeeded" if case == "complete" else "unknown")
        if case == "complete":
            assert json.loads(state["output"]) == result
        else:
            assert state["output"] is None
        assert reopened.db.execute("SELECT count(*) FROM job").fetchone()[0] == 1
    finally:
        reopened.close()


def test_job_pins_only_referenced_assets_and_deduplicates_after_revision_changes(
    tmp_path,
):
    source = tmp_path / "source.wav"
    source.write_bytes(b"immutable")
    store = Store(tmp_path / "workspace", [tmp_path], configured(SolidBackend()))

    def call(operation, **kwargs):
        return store.handle(
            {
                "request_id": "r",
                "operation": operation,
                "workspace_id": store.workspace_id,
                **kwargs,
            }
        )

    try:
        project = call(
            "project.create", idempotency_key="p", arguments={"name": "Project"}
        )["result"]["project_id"]
        for revision in range(2):
            imported = call(
                "asset.import",
                project_id=project,
                expected_revision=revision,
                idempotency_key=f"a{revision}",
                arguments={"path": str(source), "kind": "audio"},
            )
        asset = imported["result"]["asset_id"]
        composition = {
            "duration": 30,
            "layers": [{"asset_id": asset, "kind": "audio", "duration": 30}],
        }
        assert (
            call(
                "composition.set",
                project_id=project,
                expected_revision=2,
                idempotency_key="c",
                arguments={"composition": composition},
            )["status"]
            == "ok"
        )
        intent = dict(project_id=project, expected_revision=3, idempotency_key="export")
        first = call("preview.render_range", arguments={"start": 0, "end": 1}, **intent)
        assert (
            call(
                "composition.set",
                project_id=project,
                expected_revision=3,
                idempotency_key="c2",
                arguments={"composition": {**composition, "duration": 60}},
            )["status"]
            == "ok"
        )
        assert (
            call("preview.render_range", arguments={"start": 0, "end": 1}, **intent)
            == first
        )
        snapshot = json.loads(
            store.db.execute("SELECT snapshot FROM job").fetchone()[0]
        )
        assert snapshot["composition"]["duration"] == 30
        assert [item["id"] for item in snapshot["assets"]] == [asset]
        assert Path(snapshot["assets"][0]["path"]).read_bytes() == b"immutable"
    finally:
        store.close()
