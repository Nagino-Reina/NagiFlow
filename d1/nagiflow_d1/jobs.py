"""Finite execution orchestration; modules never receive the workspace writer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import threading

from .assets import SnapshotAssetAccess, validate_artifact
from .contracts.errors import CommandError
from .contracts.media import ArtifactResult, MediaSnapshot, RenderRequest
from .core import Store
from .storage import canonical, digest_file, durable_json as durable_json


class ExecutionController:
    """Owned-process control with no store, registry or writer reference."""

    def __init__(self):
        self.stopping = threading.Event()
        self.process = None
        self.lock = threading.Lock()

    @property
    def cancel_requested(self) -> bool:
        return self.stopping.is_set()

    def track_process(self, process):
        with self.lock:
            self.process = process
            if self.stopping.is_set() and process.poll() is None:
                process.kill()

    def stop(self):
        with self.lock:
            self.stopping.set()
            if self.process is not None and self.process.poll() is None:
                self.process.kill()

    def clear(self):
        with self.lock:
            self.process = None


class JobLoop:
    def __init__(self, store: Store):
        self.store = store
        self.control = ExecutionController()
        self.stopping = self.control.stopping
        self.thread = threading.Thread(
            target=self.run, name="d1-media-dispatch", daemon=True
        )

    def start(self):
        self.reconcile()
        self.thread.start()

    def stop(self):
        self.control.stop()
        self.thread.join(timeout=35)
        if self.thread.is_alive():
            raise RuntimeError("Owned media work has not stopped")

    def publish(self, job_id: str, result: dict):
        with self.store.mutex, self.store.transaction():
            self.store.db.execute(
                "UPDATE job SET state='succeeded',output=?,error=NULL WHERE id=?",
                (canonical(result), job_id),
            )

    def reconcile(self):
        with self.store.mutex:
            rows = self.store.db.execute(
                "SELECT * FROM job WHERE state='unknown'"
            ).fetchall()
        for row in rows:
            folder = self.store.workspace / "jobs" / row["id"]
            manifest = folder / "result.json"
            if not manifest.is_file():
                continue
            try:
                result = json.loads(manifest.read_text(encoding="utf-8"))
                output = Path(result["path"]).resolve(strict=True)
                if (
                    output.parent != folder.resolve()
                    or result["snapshot_sha256"]
                    != hashlib.sha256(row["snapshot"].encode("utf-8")).hexdigest()
                ):
                    continue
                snapshot = json.loads(row["snapshot"])
                if "module_binding" in snapshot or "media_contract_version" in snapshot:
                    pinned = MediaSnapshot.model_validate(snapshot)
                    if (
                        result.get("module_binding")
                        != pinned.module_binding.model_dump()
                    ):
                        continue
                    artifact = ArtifactResult.model_validate(
                        {
                            key: value
                            for key, value in result.items()
                            if key not in {"snapshot_sha256", "module_binding"}
                        }
                    )
                    validate_artifact(
                        artifact, RenderRequest.from_snapshot(pinned, row["id"]), folder
                    )
                if digest_file(output) == result["sha256"]:
                    self.publish(row["id"], result)
            except (OSError, ValueError, KeyError, TypeError, CommandError):
                continue

    def run(self):
        while not self.stopping.wait(0.05):
            with self.store.mutex, self.store.transaction():
                for identifier in self.store.sessions.expire_idle():
                    self.store.db.execute(
                        "UPDATE preview SET state='expired' WHERE id=?", (identifier,)
                    )
                row = self.store.db.execute(
                    "SELECT * FROM job WHERE state='queued' ORDER BY rowid LIMIT 1"
                ).fetchone()
                if row is None:
                    continue
                self.store.db.execute(
                    "UPDATE job SET state='running' WHERE id=?", (row["id"],)
                )
            try:
                self.execute(row)
            except Exception as exc:
                unavailable = isinstance(exc, CommandError) and exc.code in {
                    "missing_module",
                    "incompatible_module",
                    "module_unavailable",
                    "unsupported_capability",
                    "incompatible_snapshot",
                }
                unknown = self.stopping.is_set() or (
                    isinstance(exc, CommandError) and exc.code == "unknown_execution"
                )
                code = exc.code if isinstance(exc, CommandError) else "execution_error"
                with self.store.mutex, self.store.transaction():
                    self.store.db.execute(
                        "UPDATE job SET state=?,error=? WHERE id=?",
                        (
                            "unknown"
                            if unknown
                            else "blocked"
                            if unavailable
                            else "failed",
                            f"{code}: {exc}"[:3000],
                            row["id"],
                        ),
                    )
            finally:
                self.control.clear()

    def execute(self, row):
        try:
            snapshot = MediaSnapshot.model_validate_json(row["snapshot"])
        except ValueError as exc:
            raise CommandError(
                "incompatible_snapshot", "Snapshot cannot be executed by this contract"
            ) from exc
        if (snapshot.workspace_id, snapshot.project_id) != (
            self.store.workspace_id,
            row["project_id"],
        ):
            raise CommandError(
                "wrong_scope", "Snapshot differs from its durable job scope"
            )
        request = RenderRequest.from_snapshot(snapshot, row["id"])
        module = self.store.modules.resolve_pinned(
            snapshot.module_binding, snapshot.operation
        )
        inputs = SnapshotAssetAccess(self.store.workspace, snapshot)
        inputs.validate_inputs()
        folder = self.store.workspace / "jobs" / row["id"]
        folder.mkdir(parents=True, exist_ok=False)
        output = module.execute(
            request.model_copy(deep=True), inputs, folder, self.control
        )
        artifact = validate_artifact(output, request, folder)
        result = {
            **artifact.model_dump(exclude_none=True),
            "snapshot_sha256": hashlib.sha256(
                row["snapshot"].encode("utf-8")
            ).hexdigest(),
            "module_binding": snapshot.module_binding.model_dump(),
        }
        with self.store.mutex, self.store.transaction():
            self.store.db.execute(
                "UPDATE job SET state='collecting' WHERE id=?", (row["id"],)
            )
        durable_json(folder / "result.json", result)
        self.publish(row["id"], result)
