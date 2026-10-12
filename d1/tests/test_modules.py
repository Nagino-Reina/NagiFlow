"""Contract substitution and failure evidence through the public D1 dispatcher."""

import ast
import json
from pathlib import Path
import time

from pydantic import ValidationError
import pytest

from nagiflow_d1.contracts import media
from nagiflow_d1.contracts.errors import CommandError
from nagiflow_d1.assets import SnapshotAssetAccess
from nagiflow_d1.core import Store
from nagiflow_d1.jobs import JobLoop
from nagiflow_d1.modules import ModuleRegistry
from media_fixtures import GradientBackend, SolidBackend

ROOT = Path(__file__).resolve().parents[1]


def configured(*backends):
    registry = ModuleRegistry()
    for backend in backends:
        binding = registry.register(backend)
        registry.probe(binding)
    registry.enable(backends[0].manifest.binding)
    return registry


def call(store, operation, arguments=None, **context):
    return store.handle(
        {
            "request_id": "contract",
            "operation": operation,
            "workspace_id": store.workspace_id,
            "arguments": arguments or {},
            **context,
        }
    )


def prepare(store, source):
    project = call(
        store, "project.create", {"name": "Modular"}, idempotency_key="create"
    )["result"]["project_id"]
    asset = call(
        store,
        "asset.import",
        {"path": str(source), "kind": "image"},
        project_id=project,
        expected_revision=0,
        idempotency_key="import",
    )["result"]["asset_id"]
    composition = {
        "width": 16,
        "height": 16,
        "duration": 2,
        "layers": [{"asset_id": asset, "kind": "image", "duration": 2}],
    }
    assert (
        call(
            store,
            "composition.set",
            {"composition": composition},
            project_id=project,
            expected_revision=1,
            idempotency_key="composition",
        )["status"]
        == "ok"
    )
    return {"project_id": project, "expected_revision": 2}, asset


def submit(store, context, key="render"):
    result = call(
        store,
        "preview.render_range",
        {"start": 1, "end": 2},
        idempotency_key=key,
        **context,
    )
    assert result["status"] == "ok", result
    return result


@pytest.mark.parametrize("backend", [SolidBackend, GradientBackend])
def test_same_consumer_uses_independent_finite_and_preview_modules(tmp_path, backend):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed input")
    store = Store(tmp_path / "workspace", [tmp_path], configured(backend()))
    try:
        context, _ = prepare(store, source)
        accepted = submit(store, context)
        row = store.db.execute(
            "SELECT * FROM job WHERE id=?", (accepted["result"]["job_id"],)
        ).fetchone()
        JobLoop(store).execute(row)
        output = call(
            store,
            "job.inspect",
            {"job_id": row["id"]},
            project_id=context["project_id"],
        )["result"]
        assert output["state"] == "succeeded"
        image = Path(output["output"]["path"]).read_bytes()
        opened = call(
            store,
            "preview.open",
            {"quality": "full"},
            idempotency_key="open",
            **context,
        )["result"]
        args = {"session_id": opened["session_id"]}
        frame = call(
            store,
            "preview.frame",
            {**args, "frame": 1},
            project_id=context["project_id"],
        )["result"]
        buffer = Path(frame["buffer"]).read_bytes()
        assert buffer[frame["offset"] : frame["offset"] + frame["video_bytes"]] == image
        released = call(
            store,
            "preview.release",
            {**args, "token": frame["token"]},
            project_id=context["project_id"],
        )
        assert released["result"]["slots_in_use"] == 0
        assert call(store, "preview.close", args, project_id=context["project_id"])[
            "result"
        ]["closed"]
        assert not Path(frame["buffer"]).exists()
    finally:
        store.close()


def test_switch_disable_retains_accepted_binding_and_receipt(tmp_path):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    old, newer = SolidBackend(), SolidBackend(version="2.0.0")
    store = Store(tmp_path / "workspace", [tmp_path], configured(old, newer))
    try:
        context, _ = prepare(store, source)
        accepted = submit(store, context)
        opened = call(store, "preview.open", idempotency_key="open", **context)[
            "result"
        ]
        binding = old.manifest.binding.model_dump()
        assert call(store, "module.disable", {"binding": binding})["status"] == "ok"
        assert submit(store, context) == accepted
        blocked = call(
            store,
            "preview.render_range",
            {"start": 1, "end": 2},
            idempotency_key="new",
            **context,
        )
        assert blocked["error"]["code"] == "module_disabled"
        assert (
            call(
                store, "module.enable", {"binding": newer.manifest.binding.model_dump()}
            )["status"]
            == "ok"
        )
        second = submit(store, context, key="second")
        rows = store.db.execute("SELECT * FROM job ORDER BY rowid").fetchall()
        assert json.loads(rows[0]["snapshot"])["module_binding"] == binding
        assert (
            json.loads(rows[1]["snapshot"])["module_binding"]["module_version"]
            == "2.0.0"
        )
        JobLoop(store).execute(rows[0])
        frame = call(
            store,
            "preview.frame",
            {"session_id": opened["session_id"], "frame": 0},
            project_id=context["project_id"],
        )
        assert frame["status"] == "ok"
        assert (
            json.loads(store.db.execute("SELECT snapshot FROM preview").fetchone()[0])[
                "module_binding"
            ]
            == binding
        )
        assert second["result"]["job_id"] != accepted["result"]["job_id"]
    finally:
        store.close()


def test_discovery_does_not_probe_and_incompatible_or_unready_cannot_enable(tmp_path):
    registry = ModuleRegistry()
    future, unready = SolidBackend(major=2), SolidBackend(version="2.0.0", ready=False)
    registry.register(future)
    registry.register(unready)
    store = Store(tmp_path / "workspace", [], registry)
    try:
        assert len(call(store, "module.list")["result"]["modules"]) == 2
        assert future.probe_calls == unready.probe_calls == 0
        inspected = call(
            store, "module.inspect", {"binding": future.manifest.binding.model_dump()}
        )
        assert not inspected["result"]["compatible"]
        assert (
            call(
                store, "module.probe", {"binding": future.manifest.binding.model_dump()}
            )["error"]["code"]
            == "incompatible_module"
        )
        call(store, "module.probe", {"binding": unready.manifest.binding.model_dump()})
        assert (
            call(
                store,
                "module.enable",
                {"binding": unready.manifest.binding.model_dump()},
            )["error"]["code"]
            == "module_unavailable"
        )
        assert (
            call(store, "module.list", workspace_id="other")["error"]["code"]
            == "wrong_workspace"
        )
        with pytest.raises(CommandError, match="already registered"):
            registry.register(unready)
        assert (
            call(
                store,
                "project.create",
                {"name": "No optional media"},
                idempotency_key="p",
            )["status"]
            == "ok"
        )
    finally:
        store.close()


@pytest.mark.parametrize("fault", ["corrupt", "position", "outside"])
def test_bad_outputs_are_not_published(tmp_path, fault):
    class Faulty(SolidBackend):
        def execute(self, request, assets, output_dir, control):
            result = super().execute(request, assets, output_dir, control)
            if fault == "corrupt":
                Path(result.path).write_bytes(b"bad")
            elif fault == "position":
                result = result.model_copy(update={"frame": 0})
            else:
                outside = tmp_path / "unrelated.rgba"
                outside.write_bytes(Path(result.path).read_bytes())
                result = result.model_copy(update={"path": str(outside)})
            return result

    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    store = Store(tmp_path / "workspace", [tmp_path], configured(Faulty()))
    try:
        context, _ = prepare(store, source)
        submit(store, context)
        row = store.db.execute("SELECT * FROM job").fetchone()
        with pytest.raises(CommandError, match="Output|Frame"):
            JobLoop(store).execute(row)
        assert store.db.execute("SELECT output FROM job").fetchone()[0] is None
        assert not (store.workspace / "jobs" / row["id"] / "result.json").exists()
    finally:
        store.close()


def test_missing_pinned_module_blocks_instead_of_using_new_default(tmp_path):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    workspace = tmp_path / "workspace"
    store = Store(workspace, [tmp_path], configured(SolidBackend()))
    context, _ = prepare(store, source)
    accepted = submit(store, context)
    store.close()
    reopened = Store(workspace, [tmp_path], configured(GradientBackend()))
    runner = JobLoop(reopened)
    runner.start()
    try:
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            state = call(
                reopened,
                "job.inspect",
                {"job_id": accepted["result"]["job_id"]},
                project_id=context["project_id"],
            )["result"]
            if state["state"] == "blocked":
                break
            time.sleep(0.02)
        assert state["state"] == "blocked"
        assert "missing_module" in state["error"]
        assert not (workspace / "jobs").exists()
        assert submit(reopened, context) == accepted
    finally:
        runner.stop()
        reopened.close()


def test_contract_examples_schemas_and_dependency_boundaries():
    expected = {
        "ArtifactResult",
        "AssetReference",
        "FrameDescriptor",
        "MediaSnapshot",
        "ModuleBinding",
        "ModuleManifest",
        "ProbeReport",
        "RenderRequest",
        "ReleaseResult",
    }
    assert {
        path.stem for path in (ROOT / "contracts/schemas").glob("*.json")
    } == expected
    for path in (ROOT / "contracts/schemas").glob("*.json"):
        assert (
            json.loads(path.read_text())
            == getattr(media, path.stem).model_json_schema()
        )
    for example in json.loads((ROOT / "contracts/examples.json").read_text()):
        model = getattr(media, example["model"])
        if example["valid"]:
            model.model_validate_json(json.dumps(example["value"]))
        else:
            with pytest.raises(ValidationError):
                model.model_validate_json(json.dumps(example["value"]))
    paths = list((ROOT / "nagiflow_d1/contracts").glob("*.py"))
    paths += [
        ROOT / "nagiflow_d1" / (name + ".py")
        for name in ("core", "modules", "assets", "jobs", "sessions", "composition")
    ]
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            imports = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            assert all(
                not any(
                    part in name.lower()
                    for part in (
                        "pyside",
                        "fastapi",
                        "torch",
                        "adapters",
                        "native",
                        "bootstrap",
                    )
                )
                for name in imports
            ), path


def test_asset_port_enforces_scope_and_changed_inputs_before_dispatch(tmp_path):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    store = Store(tmp_path / "workspace", [tmp_path], configured(SolidBackend()))
    try:
        context, asset = prepare(store, source)
        submit(store, context)
        row = store.db.execute("SELECT * FROM job").fetchone()
        snapshot = media.MediaSnapshot.model_validate_json(row["snapshot"])
        port = SnapshotAssetAccess(store.workspace, snapshot)
        with pytest.raises(CommandError, match="outside the accepted"):
            port.read("asset_not_in_this_intent")
        wrong = snapshot.model_dump()
        wrong["assets"][0]["project_id"] = "another_project"
        with pytest.raises(ValidationError, match="another project"):
            media.MediaSnapshot.model_validate(wrong)
        Path(port.read(asset).path).write_bytes(b"changed")
        with pytest.raises(CommandError, match="Pinned input"):
            JobLoop(store).execute(row)
        assert not (store.workspace / "jobs").exists()
    finally:
        store.close()


@pytest.mark.parametrize("case", ["complete", "binding", "role", "hash"])
def test_new_completion_reconciles_only_original_binding_and_validated_role(
    tmp_path, case
):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    workspace = tmp_path / "workspace"
    store = Store(workspace, [tmp_path], configured(SolidBackend()))
    try:
        context, _ = prepare(store, source)
        accepted = submit(store, context)
        row = store.db.execute("SELECT * FROM job").fetchone()
        JobLoop(store).execute(row)
        manifest = workspace / "jobs" / row["id"] / "result.json"
        result = json.loads(manifest.read_text())
        if case == "binding":
            result["module_binding"]["module_version"] = "9.0.0"
        elif case == "role":
            result["role"] = "model_weights"
        elif case == "hash":
            result["sha256"] = "0" * 64
        manifest.write_text(json.dumps(result))
        store.db.execute("UPDATE job SET state='collecting',output=NULL")
    finally:
        store.close()
    reopened = Store(workspace, [tmp_path])
    try:
        loop = JobLoop(reopened)
        loop.reconcile()
        loop.reconcile()
        job = call(
            reopened,
            "job.inspect",
            {"job_id": accepted["result"]["job_id"]},
            project_id=context["project_id"],
        )["result"]
        assert job["state"] == ("succeeded" if case == "complete" else "unknown")
        assert (job["output"] is not None) == (case == "complete")
        assert reopened.db.execute("SELECT count(*) FROM job").fetchone()[0] == 1
    finally:
        reopened.close()


def test_probed_capability_cannot_exceed_manifest():
    backend = SolidBackend()
    backend.probe = lambda: media.ProbeReport(ready=True, operations=("export.submit",))
    registry = ModuleRegistry()
    binding = registry.register(backend)
    report = registry.probe(binding)
    assert not report["ready"]
    assert "undeclared" in report["reason"]
    with pytest.raises(CommandError, match="successful explicit probe"):
        registry.enable(binding)


def test_bad_preview_descriptor_closes_handle_and_keeps_outside_content(tmp_path):
    outside = tmp_path / "unrelated.bin"
    outside.write_bytes(bytes(4224))

    class WrongBuffer(SolidBackend):
        def open_preview(self, request, assets, output_dir):
            handle = super().open_preview(request, assets, output_dir)
            original = handle.frame
            handle.frame = lambda position: original(position).model_copy(
                update={"buffer": str(outside)}
            )
            return handle

    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    store = Store(tmp_path / "workspace", [tmp_path], configured(WrongBuffer()))
    try:
        context, _ = prepare(store, source)
        opened = call(store, "preview.open", idempotency_key="open", **context)[
            "result"
        ]
        result = call(
            store,
            "preview.frame",
            {"session_id": opened["session_id"], "frame": 0},
            project_id=context["project_id"],
        )
        assert result["error"]["code"] == "invalid_output"
        assert not store.sessions.active
        assert store.db.execute("SELECT state FROM preview").fetchone()[0] == "failed"
        assert outside.read_bytes() == bytes(4224)
    finally:
        store.close()


def test_preview_heartbeat_is_scoped_and_preserves_idle_session(tmp_path):
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    store = Store(tmp_path / "workspace", [tmp_path], configured(SolidBackend()))
    try:
        context, _ = prepare(store, source)
        opened = call(store, "preview.open", idempotency_key="open", **context)[
            "result"
        ]
        args = {"session_id": opened["session_id"]}
        call(
            store,
            "preview.frame",
            {**args, "frame": 0},
            project_id=context["project_id"],
        )
        active = store.sessions.active[opened["session_id"]]
        active.last_access = time.monotonic() - 16
        result = call(
            store, "preview.heartbeat", args, project_id=context["project_id"]
        )
        assert result["result"]["alive"]
        assert not store.sessions.expire_idle()
        other = call(
            store, "project.create", {"name": "Other"}, idempotency_key="other"
        )["result"]["project_id"]
        wrong = call(store, "preview.heartbeat", args, project_id=other)
        assert wrong["error"]["code"] == "missing_preview"
        call(store, "preview.close", args, project_id=context["project_id"])
        assert (
            call(store, "preview.heartbeat", args, project_id=context["project_id"])[
                "error"
            ]["code"]
            == "preview_expired"
        )
    finally:
        store.close()
