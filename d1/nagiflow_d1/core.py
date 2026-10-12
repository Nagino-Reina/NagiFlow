"""Small durable command core for D1. No UI, HTTP, or native-media imports."""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import threading
from typing import Literal
from uuid import uuid4

from pydantic import Field, ValidationError

from .composition import Composition, StrictModel, preview_dimensions
from .contracts.errors import CommandError as CommandError
from .contracts.media import MediaSnapshot, ModuleBinding
from .modules import ModuleRegistry
from .sessions import Sessions
from .storage import canonical as canonical, digest_file as digest_file


class Request(StrictModel):
    protocol_version: Literal[1] = 1
    request_id: str = Field(min_length=1, max_length=128)
    operation: str
    workspace_id: str | None = None
    project_id: str | None = None
    expected_revision: int | None = Field(default=None, ge=0)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)
    arguments: dict = Field(default_factory=dict)


class Empty(StrictModel):
    pass


class ModuleIdentity(StrictModel):
    binding: ModuleBinding


class CreateProject(StrictModel):
    name: str = Field(min_length=1, max_length=200)


class ImportAsset(StrictModel):
    path: str
    kind: Literal["video", "image", "audio"]


class SetComposition(StrictModel):
    composition: Composition


class InspectJob(StrictModel):
    job_id: str


class PreviewRange(StrictModel):
    start: int = Field(ge=0)
    end: int = Field(ge=1)


class PreviewOpen(StrictModel):
    quality: Literal["full", "proxy"] = "full"


class PreviewSession(StrictModel):
    session_id: str


class SessionFrame(PreviewSession):
    frame: int = Field(ge=0)


class ReleaseFrame(PreviewSession):
    token: str


SCHEMAS = {
    "workspace.describe": Empty,
    "operations.describe": Empty,
    "project.create": CreateProject,
    "project.summary": Empty,
    "asset.import": ImportAsset,
    "composition.set": SetComposition,
    "export.submit": Empty,
    "preview.render_range": PreviewRange,
    "preview.open": PreviewOpen,
    "preview.frame": SessionFrame,
    "preview.release": ReleaseFrame,
    "preview.heartbeat": PreviewSession,
    "preview.close": PreviewSession,
    "job.inspect": InspectJob,
    "module.list": Empty,
    "module.inspect": ModuleIdentity,
    "module.probe": ModuleIdentity,
    "module.enable": ModuleIdentity,
    "module.disable": ModuleIdentity,
}
MUTATIONS = {
    "project.create",
    "asset.import",
    "composition.set",
    "export.submit",
    "preview.render_range",
    "preview.open",
}
MEDIA_OPERATIONS = {name for name in SCHEMAS if name.startswith("preview.")} | {
    "export.submit"
}
WORKSPACE_SCHEMA_VERSION = 2


class Store:
    schema_version = WORKSPACE_SCHEMA_VERSION
    required_features: tuple[str, ...] = ()

    def __init__(
        self,
        workspace: Path,
        import_roots: list[Path],
        modules: ModuleRegistry | None = None,
    ):
        self.workspace = workspace.resolve()
        self.import_roots = [path.resolve(strict=True) for path in import_roots]
        self.workspace.mkdir(parents=True, exist_ok=True)
        marker = self.workspace / "d1-workspace.json"
        if not marker.exists() and any(self.workspace.iterdir()):
            raise CommandError(
                "unsafe_workspace", "Use a new empty D1 workspace, not legacy data"
            )
        if marker.exists():
            self.read_workspace_marker(marker)
        self.lock = (self.workspace / "writer.lock").open("a+b")
        self.lock.seek(0)
        self.lock.write(b"0")
        self.lock.flush()
        self.lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise CommandError(
                "workspace_busy", "A core already owns this workspace"
            ) from None
        try:
            if not marker.exists():
                self.workspace_id = "ws_" + uuid4().hex
                marker.write_text(
                    canonical(
                        {
                            "schema_version": self.schema_version,
                            **(
                                {"required_features": list(self.required_features)}
                                if self.required_features
                                else {}
                            ),
                            "workspace_id": self.workspace_id,
                        }
                    ),
                    encoding="utf-8",
                )
            else:
                metadata = self.read_workspace_marker(marker)
                self.workspace_id = metadata["workspace_id"]
            self.db = sqlite3.connect(
                self.workspace / "d1.sqlite",
                isolation_level=None,
                check_same_thread=False,
            )
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS project(id TEXT PRIMARY KEY, name TEXT NOT NULL, revision INTEGER NOT NULL, composition TEXT);
                CREATE TABLE IF NOT EXISTS asset(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), kind TEXT NOT NULL, path TEXT NOT NULL, sha256 TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS receipt(principal TEXT NOT NULL, operation TEXT NOT NULL, key TEXT NOT NULL, hash TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(principal, operation, key));
                CREATE TABLE IF NOT EXISTS job(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), state TEXT NOT NULL, snapshot TEXT NOT NULL, output TEXT, error TEXT);
                CREATE TABLE IF NOT EXISTS preview(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), state TEXT NOT NULL, snapshot TEXT NOT NULL);
            """)
            # A restart must not blindly repeat a potentially accepted native job.
            self.db.execute(
                "UPDATE job SET state='unknown' WHERE state IN ('running','collecting')"
            )
            self.db.execute("UPDATE preview SET state='expired' WHERE state='open'")
            self.mutex = threading.RLock()
            self.modules = modules if modules is not None else ModuleRegistry()
            self.sessions = Sessions(self.workspace, self.modules)
            self.after_commit = (
                None  # injected only by crash tests, not a public operation
            )
            self.before_commit = None
        except BaseException:
            self.lock.close()
            raise

    @staticmethod
    def read_workspace_marker(marker: Path) -> dict:
        metadata = json.loads(marker.read_text(encoding="utf-8"))
        if metadata["schema_version"] != WORKSPACE_SCHEMA_VERSION:
            raise CommandError(
                "unsupported_schema",
                "Unsupported proof workspace version; use a matching binary or a new workspace",
            )
        return metadata

    def close(self):
        self.sessions.stop()
        self.db.close()
        self.lock.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def project(self, request: Request) -> sqlite3.Row:
        row = self.db.execute(
            "SELECT * FROM project WHERE id=?", (request.project_id,)
        ).fetchone()
        if row is None:
            raise CommandError(
                "missing_project", "An explicit existing project_id is required"
            )
        return row

    def handle(self, body: dict, principal: str = "local-owner") -> dict:
        """principal is supplied by the authenticated transport, never request JSON."""
        try:
            req = Request.model_validate(body)
            if principal != "local-owner":
                raise CommandError(
                    "forbidden", "This proof grants only the local workspace owner"
                )
            if req.operation not in SCHEMAS:
                raise CommandError(
                    "unsupported_capability", "Operation not implemented by D1"
                )
            args = SCHEMAS[req.operation].model_validate(req.arguments)
            if (
                req.operation not in {"workspace.describe", "operations.describe"}
                and req.workspace_id != self.workspace_id
            ):
                raise CommandError(
                    "wrong_workspace", "Use the explicit workspace identity"
                )
            with self.mutex:
                if req.operation not in MUTATIONS:
                    return {"status": "ok", "result": self.query(req, args)}
                if req.idempotency_key is None:
                    raise CommandError(
                        "missing_idempotency_key", "Mutations need an intent key"
                    )
                intent = req.model_dump(exclude={"request_id", "idempotency_key"})
                intent_hash = hashlib.sha256(
                    canonical(intent).encode("utf-8")
                ).hexdigest()
                with self.transaction():
                    prior = self.db.execute(
                        "SELECT hash,result FROM receipt WHERE principal=? AND operation=? AND key=?",
                        (principal, req.operation, req.idempotency_key),
                    ).fetchone()
                    if prior:
                        if prior["hash"] != intent_hash:
                            raise CommandError(
                                "idempotency_conflict",
                                "Key was used for different input",
                            )
                        return json.loads(prior["result"])
                    if req.operation in {
                        "preview.open",
                        "preview.render_range",
                        "export.submit",
                    }:
                        self.modules.admit(req.operation)
                    if req.operation != "project.create":
                        project = self.project(req)
                        if req.expected_revision != project["revision"]:
                            raise CommandError(
                                "revision_conflict",
                                f"Current revision is {project['revision']}",
                            )
                    result = {
                        "status": "ok",
                        "receipt_id": "rcpt_" + uuid4().hex,
                        "result": self.mutate(req, args),
                    }
                    self.db.execute(
                        "INSERT INTO receipt VALUES(?,?,?,?,?)",
                        (
                            principal,
                            req.operation,
                            req.idempotency_key,
                            intent_hash,
                            canonical(result),
                        ),
                    )
                    if self.before_commit:
                        self.before_commit()
                if self.after_commit:
                    self.after_commit()
                return result
        except CommandError as exc:
            return {"status": "error", "error": {"code": exc.code, "message": str(exc)}}
        except ValidationError as exc:
            return {
                "status": "error",
                "error": {
                    "code": "invalid_request",
                    "issues": exc.errors(
                        include_input=False, include_url=False, include_context=False
                    ),
                },
            }
        except OSError as exc:
            return {
                "status": "error",
                "error": {"code": "storage_error", "message": str(exc)},
            }

    def query(self, req: Request, args: StrictModel) -> dict:
        available = {
            name: model
            for name, model in SCHEMAS.items()
            if name not in MEDIA_OPERATIONS
            or (
                self.modules.available(name)
                if name in {"preview.open", "preview.render_range", "export.submit"}
                else self.modules.available("preview.open")
            )
        }
        if req.operation == "workspace.describe":
            return {
                "workspace_id": self.workspace_id,
                "protocol_version": 1,
                "principal": "local-owner",
                "operations": sorted(available),
            }
        if req.operation == "operations.describe":
            return {
                "request_schema": Request.model_json_schema(),
                "operations": {
                    name: {
                        "arguments": model.model_json_schema(),
                        "mutates": name in MUTATIONS
                        or name
                        in {
                            "preview.frame",
                            "preview.release",
                            "preview.close",
                            "module.probe",
                            "module.enable",
                            "module.disable",
                        },
                        "durable_receipt": name in MUTATIONS,
                    }
                    for name, model in available.items()
                },
            }
        if req.operation == "module.list":
            return {"modules": self.modules.list()}
        if req.operation.startswith("module."):
            method = req.operation.split(".")[1]
            return (
                self.modules.describe
                if method == "inspect"
                else getattr(self.modules, method)
            )(args.binding)
        project = self.project(req)
        if req.operation in {
            "preview.frame",
            "preview.release",
            "preview.close",
            "preview.heartbeat",
        }:
            session = self.db.execute(
                "SELECT * FROM preview WHERE id=? AND project_id=?",
                (args.session_id, req.project_id),
            ).fetchone()
            if session is None:
                raise CommandError(
                    "missing_preview", "Preview does not belong to this project"
                )
            if req.operation == "preview.close":
                result = self.sessions.close(args.session_id)
                self.db.execute(
                    "UPDATE preview SET state='closed' WHERE id=?", (args.session_id,)
                )
                return result
            if session["state"] != "open":
                raise CommandError(
                    "preview_expired",
                    "Open a new preview session after close, failure or core restart",
                )
            try:
                if req.operation == "preview.heartbeat":
                    return self.sessions.heartbeat(session["id"])
                if req.operation == "preview.release":
                    return self.sessions.release(args.session_id, args.token)
                return self.sessions.frame(session, args.frame)
            except CommandError as exc:
                if exc.code == "invalid_output":
                    self.sessions.close(args.session_id)
                    self.db.execute(
                        "UPDATE preview SET state='failed' WHERE id=?",
                        (args.session_id,),
                    )
                raise
            except (OSError, ValueError, RuntimeError, TimeoutError) as exc:
                self.sessions.close(args.session_id)
                self.db.execute(
                    "UPDATE preview SET state='failed' WHERE id=?", (args.session_id,)
                )
                raise CommandError("native_error", str(exc)) from exc
        if req.operation == "project.summary":
            return {
                "id": project["id"],
                "name": project["name"],
                "revision": project["revision"],
                "composition": json.loads(project["composition"])
                if project["composition"]
                else None,
                "assets": [
                    dict(row)
                    for row in self.db.execute(
                        "SELECT id,kind,path,sha256 FROM asset WHERE project_id=?",
                        (req.project_id,),
                    )
                ],
            }
        job = self.db.execute(
            "SELECT id,state,output,error FROM job WHERE id=? AND project_id=?",
            (args.job_id, req.project_id),
        ).fetchone()
        if job is None:
            raise CommandError("missing_job", "Job does not belong to this project")
        result = dict(job)
        if result["output"]:
            result["output"] = json.loads(result["output"])
        return result

    def mutate(self, req: Request, args: StrictModel) -> dict:
        if req.operation == "project.create":
            project_id = "project_" + uuid4().hex
            self.db.execute(
                "INSERT INTO project VALUES(?,?,0,NULL)", (project_id, args.name)
            )
            return {"project_id": project_id, "revision": 0}
        if req.operation == "asset.import":
            path = Path(args.path).resolve(strict=True)
            if not any(path.is_relative_to(root) for root in self.import_roots):
                raise CommandError(
                    "forbidden_path", "Import is outside the granted roots"
                )
            if not path.is_file() or path.stat().st_size > 64 * 1024 * 1024:
                raise CommandError(
                    "unsupported_input", "D1 imports are files up to 64 MiB"
                )
            accepted = {"video": {".mkv"}, "audio": {".wav"}, "image": {".png", ".ppm"}}
            if path.suffix.lower() not in accepted[args.kind]:
                raise CommandError(
                    "unsupported_input", "Format is outside the fixed proof subset"
                )
            asset_id = "asset_" + uuid4().hex
            destination = self.workspace / "assets" / (asset_id + path.suffix.lower())
            destination.parent.mkdir(exist_ok=True)
            # Immutable managed copy; a failed transaction may leave an unreferenced
            # file, never a success receipt for partial content.
            with path.open("rb") as source, destination.open("xb") as target:
                while block := source.read(1024 * 1024):
                    target.write(block)
                target.flush()
                os.fsync(target.fileno())
            self.db.execute(
                "INSERT INTO asset VALUES(?,?,?,?,?)",
                (
                    asset_id,
                    req.project_id,
                    args.kind,
                    str(destination),
                    digest_file(destination),
                ),
            )
            result = {"asset_id": asset_id, "validation": "content_hash_only"}
        elif req.operation == "composition.set":
            assets = {
                row["id"]: row["kind"]
                for row in self.db.execute(
                    "SELECT id,kind FROM asset WHERE project_id=?", (req.project_id,)
                )
            }
            for layer in args.composition.layers:
                if assets.get(layer.asset_id) != layer.kind:
                    raise CommandError(
                        "missing_asset",
                        "Layer must reference this project's matching asset kind",
                    )
            self.db.execute(
                "UPDATE project SET composition=? WHERE id=?",
                (canonical(args.composition.model_dump()), req.project_id),
            )
            result = {"composition": args.composition.model_dump()}
        elif req.operation in {"export.submit", "preview.render_range", "preview.open"}:
            project = self.project(req)
            if not project["composition"]:
                raise CommandError(
                    "missing_composition", "Set a composition before export"
                )
            if req.operation == "preview.render_range" and (
                args.end != args.start + 1
                or args.end > json.loads(project["composition"])["duration"]
            ):
                raise CommandError(
                    "unsupported_range",
                    "This D1 preview supports one in-range frame per job",
                )
            job_id = "job_" + uuid4().hex
            referenced_assets = {
                layer["asset_id"]
                for layer in json.loads(project["composition"])["layers"]
            }
            snapshot = {
                "media_contract_version": 1,
                "workspace_id": self.workspace_id,
                "project_id": req.project_id,
                "module_binding": self.modules.admit(req.operation).model_dump(),
                "operation": req.operation,
                "arguments": args.model_dump(),
                "composition": json.loads(project["composition"]),
                "revision": project["revision"],
                "assets": [
                    dict(row)
                    for row in self.db.execute(
                        "SELECT * FROM asset WHERE project_id=?", (req.project_id,)
                    )
                    if row["id"] in referenced_assets
                ],
            }
            MediaSnapshot.model_validate(snapshot)
            if req.operation == "preview.open":
                session_id = "preview_" + uuid4().hex
                self.db.execute(
                    "INSERT INTO preview VALUES(?,?,'open',?)",
                    (session_id, req.project_id, canonical(snapshot)),
                )
                width, height = preview_dimensions(
                    Composition.model_validate(snapshot["composition"]), args.quality
                )
                return {
                    "session_id": session_id,
                    "revision": project["revision"],
                    "duration": snapshot["composition"]["duration"],
                    "quality": args.quality,
                    "width": width,
                    "height": height,
                }
            self.db.execute(
                "INSERT INTO job VALUES(?,?,?, ?,NULL,NULL)",
                (job_id, req.project_id, "queued", canonical(snapshot)),
            )
            return {
                "job_id": job_id,
                "state": "queued",
                "revision": project["revision"],
            }
        else:
            raise CommandError("unsupported_capability", "Mutation handler missing")
        self.db.execute(
            "UPDATE project SET revision=revision+1 WHERE id=?", (req.project_id,)
        )
        return {
            **result,
            "project_id": req.project_id,
            "revision": req.expected_revision + 1,
        }
