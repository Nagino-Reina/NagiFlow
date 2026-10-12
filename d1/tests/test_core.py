import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from nagiflow_d1.core import CommandError, Store


def request(store, operation, **kwargs):
    return {
        "protocol_version": 1,
        "request_id": "test",
        "operation": operation,
        "workspace_id": store.workspace_id,
        **kwargs,
    }


def create(store, key="create"):
    body = request(
        store, "project.create", arguments={"name": "Proof"}, idempotency_key=key
    )
    return body, store.handle(body)


def test_receipt_survives_restart_and_rejects_changed_intent(tmp_path):
    workspace = tmp_path / "workspace"
    first = Store(workspace, [])
    assert (
        json.loads((workspace / "d1-workspace.json").read_text())["schema_version"] == 2
    )
    body, original = create(first)
    first.close()
    second = Store(workspace, [])
    try:
        assert second.handle({**body, "request_id": "retry"}) == original
        changed = second.handle({**body, "arguments": {"name": "Different"}})
        assert changed["error"]["code"] == "idempotency_conflict"
        assert second.db.execute("SELECT count(*) FROM project").fetchone()[0] == 1
    finally:
        second.close()


def test_second_writer_and_legacy_workspace_are_rejected(tmp_path):
    store = Store(tmp_path / "proof", [])
    try:
        with pytest.raises(CommandError, match="already owns"):
            Store(store.workspace, [])
    finally:
        store.close()
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "user-data.db").write_bytes(b"keep")
    with pytest.raises(CommandError, match="legacy"):
        Store(legacy, [])
    assert (legacy / "user-data.db").read_bytes() == b"keep"


@pytest.mark.parametrize("version", [1, 3])
def test_incompatible_workspace_is_rejected_before_any_write(tmp_path, version):
    workspace = tmp_path / "incompatible"
    workspace.mkdir()
    marker = workspace / "d1-workspace.json"
    marker.write_text(
        json.dumps({"schema_version": version, "workspace_id": "ws_previous"}),
        encoding="utf-8",
    )
    (workspace / "d1.sqlite").write_bytes(b"preserved-database")
    before = {path.name: path.read_bytes() for path in workspace.iterdir()}
    with pytest.raises(CommandError, match="matching binary"):
        Store(workspace, [])
    assert {path.name: path.read_bytes() for path in workspace.iterdir()} == before


def test_scope_revision_and_snapshot_isolation(tmp_path):
    assets = tmp_path / "inputs"
    assets.mkdir()
    source = assets / "sample.wav"
    source.write_bytes(b"fixed-source")
    store = Store(tmp_path / "proof", [assets])
    try:
        _, created = create(store)
        project = created["result"]["project_id"]
        body = request(
            store,
            "asset.import",
            project_id=project,
            expected_revision=0,
            idempotency_key="import",
            arguments={"path": str(source), "kind": "audio"},
        )
        imported = store.handle(body)
        assert imported["status"] == "ok"
        source.write_bytes(b"source-changed")
        managed = Path(store.db.execute("SELECT path FROM asset").fetchone()[0])
        assert managed.read_bytes() == b"fixed-source"
        assert (
            store.handle({**body, "idempotency_key": "stale"})["error"]["code"]
            == "revision_conflict"
        )
        assert store.handle(body, principal="untrusted")["error"]["code"] == "forbidden"
        assert (
            store.handle({**body, "workspace_id": "other"})["error"]["code"]
            == "wrong_workspace"
        )
        forbidden = store.handle(
            {
                **body,
                "expected_revision": 1,
                "idempotency_key": "outside",
                "arguments": {"path": str(managed), "kind": "audio"},
            }
        )
        assert forbidden["error"]["code"] == "forbidden_path"
    finally:
        store.close()


@pytest.mark.parametrize("phase,committed", [("before_commit", 0), ("after_commit", 1)])
def test_command_survives_process_death_at_commit_boundary(tmp_path, phase, committed):
    workspace = tmp_path / "proof"
    store = Store(workspace, [])
    body = request(
        store, "project.create", idempotency_key="crash", arguments={"name": "Durable"}
    )
    store.close()
    script = """
import json, os, sys
from pathlib import Path
from nagiflow_d1.core import Store
store = Store(Path(sys.argv[1]), [])
setattr(store, sys.argv[3], lambda: os._exit(78))
store.handle(json.loads(sys.argv[2]))
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    result = subprocess.run(
        [sys.executable, "-c", script, str(workspace), json.dumps(body), phase],
        env=env,
        timeout=15,
    )
    assert result.returncode == 78
    reopened = Store(workspace, [])
    try:
        assert (
            reopened.db.execute("SELECT count(*) FROM project").fetchone()[0]
            == committed
        )
        assert (
            reopened.db.execute("SELECT count(*) FROM receipt").fetchone()[0]
            == committed
        )
        assert reopened.handle(body)["status"] == "ok"
        assert reopened.db.execute("SELECT count(*) FROM project").fetchone()[0] == 1
        assert reopened.db.execute("SELECT count(*) FROM receipt").fetchone()[0] == 1
    finally:
        reopened.close()
