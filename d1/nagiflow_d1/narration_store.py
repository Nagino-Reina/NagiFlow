"""Schema-3 narration commands owned by the existing single workspace writer."""

import hashlib
import json
from pathlib import Path
from uuid import uuid4

from pydantic import Field, ValidationError

from .contracts import narration as n
from .contracts.errors import CommandError
from .contracts.narration_validation import (
    validate_audio_version,
    validate_generation_input,
    validate_selection,
)
from .core import Request, Store
from .speech import PinnedVoiceAssets, SpeechRegistry
from .storage import canonical

OPERATIONS = {row[0]: row for row in n.OPERATIONS if row[0] in n.PERSISTED_OPERATIONS}
FEATURES = ("narration.v1", "timeline.occurrences.v1")


class NarrationStore(Store):
    schema_version = 3
    required_features = FEATURES

    @staticmethod
    def read_workspace_marker(marker):
        metadata = json.loads(marker.read_text(encoding="utf-8"))
        if metadata.get("schema_version") != 3 or set(
            metadata.get("required_features", [])
        ) != set(FEATURES):
            raise CommandError(
                "unsupported_schema",
                "Use a matching schema/feature writer; no automatic migration",
            )
        return metadata

    def __init__(
        self, workspace, import_roots, modules=None, *, speech=None, grants=None
    ):
        super().__init__(workspace, import_roots, modules)
        self.speech = speech if speech is not None else SpeechRegistry()
        self.grants = (
            grants
            if grants is not None
            else {
                "local-owner": (
                    frozenset(
                        {
                            "project.read",
                            "project.edit",
                            "generation.submit",
                            "quality.review",
                        }
                    ),
                    "human",
                )
            }
        )
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS narration_record(
                project_id TEXT NOT NULL REFERENCES project(id), kind TEXT NOT NULL,
                id TEXT NOT NULL, revision INTEGER NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY(project_id,kind,id,revision));
            CREATE TABLE IF NOT EXISTS narration_segment(
                project_id TEXT NOT NULL REFERENCES project(id), id TEXT NOT NULL,
                script_id TEXT NOT NULL, revision INTEGER NOT NULL, active INTEGER NOT NULL,
                PRIMARY KEY(project_id,id));
            CREATE TABLE IF NOT EXISTS speech_job(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id),
                state TEXT NOT NULL, request TEXT NOT NULL, installation TEXT NOT NULL,
                submission TEXT, candidate_id TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS narration_event(
                sequence INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL,
                job_id TEXT, kind TEXT NOT NULL, payload TEXT NOT NULL);
        """)
        self.db.execute(
            "UPDATE speech_job SET state='unknown' WHERE state IN ('dispatching','running','collecting')"
        )

    def latest(self, project_id, kind, identity, model, *, required=True):
        row = self.db.execute(
            "SELECT payload FROM narration_record WHERE project_id=? AND kind=? AND id=? ORDER BY revision DESC LIMIT 1",
            (project_id, kind, identity),
        ).fetchone()
        if row is None:
            if required:
                raise CommandError(
                    "missing_input", f"No retained {kind} in this project"
                )
            return None
        return model.model_validate_json(row["payload"])

    def exact(self, project_id, kind, ref, model):
        row = self.db.execute(
            "SELECT payload FROM narration_record WHERE project_id=? AND kind=? AND id=? AND revision=?",
            (project_id, kind, ref.id, ref.revision),
        ).fetchone()
        if row is None:
            raise CommandError(
                "missing_input", f"No exact {kind} revision in this project"
            )
        return model.model_validate_json(row["payload"])

    def save(self, project_id, kind, ref, value):
        self.db.execute(
            "INSERT INTO narration_record VALUES(?,?,?,?,?)",
            (
                project_id,
                kind,
                ref.id,
                ref.revision,
                canonical(
                    value.model_dump(mode="json")
                    if hasattr(value, "model_dump")
                    else value
                ),
            ),
        )

    def next_revision(self, project_id, kind, ref, expected):
        row = self.db.execute(
            "SELECT MAX(revision) AS revision FROM narration_record WHERE project_id=? AND kind=? AND id=?",
            (project_id, kind, ref.id),
        ).fetchone()
        if (row["revision"] or 0) != expected or ref.revision != expected + 1:
            raise CommandError(
                "revision_conflict",
                f"Current {kind} revision is {row['revision'] or 0}",
            )

    def current_segment(self, project_id, ref):
        row = self.db.execute(
            "SELECT revision,active FROM narration_segment WHERE project_id=? AND id=?",
            (project_id, ref.id),
        ).fetchone()
        if row is None or not row["active"] or row["revision"] != ref.revision:
            raise CommandError("revision_conflict", "Segment is removed or changed")
        return self.exact(project_id, "segment", ref, n.SegmentRevision)

    def current_voice(self, project_id, ref):
        voice = self.latest(project_id, "voice", ref.id, n.VoiceProfileRevision)
        if voice.profile != ref:
            raise CommandError("revision_conflict", "Voice profile changed")
        return voice

    def voice_assets(self, voice):
        paths = {}
        for reference in voice.references:
            version = reference.audio
            row = self.db.execute(
                "SELECT * FROM asset WHERE id=? AND project_id=? AND kind='audio'",
                (version.asset.id, voice.project_id),
            ).fetchone()
            if (
                row is None
                or version.asset.revision != 1
                or row["sha256"] != version.sha256
            ):
                raise CommandError(
                    "missing_input",
                    "Reference must resolve to a managed project audio version",
                )
            path = Path(row["path"]).resolve(strict=True)
            if not path.is_relative_to(self.workspace / "assets"):
                raise CommandError(
                    "forbidden_path", "Reference escapes managed storage"
                )
            validate_audio_version(path, version)
            paths[version.asset] = (path, row["sha256"])
        return PinnedVoiceAssets(paths)

    def handle(self, body, principal="local-owner"):
        if not isinstance(body, dict):
            return {
                "status": "error",
                "error": {
                    "code": "invalid_request",
                    "message": "Command must be a JSON object",
                },
            }
        operation = body.get("operation")
        if operation not in OPERATIONS:
            if operation in {"job.inspect", "job.wait"}:
                return self.inspect_job(body, principal)
            return super().handle(body, principal)
        try:
            row = OPERATIONS[operation]
            args = row[1].model_validate_json(canonical(body.get("arguments", {})))
            req = n.NarrationCommand.model_validate({**body, "arguments": args})
            grant = self.grants.get(principal)
            if grant is None or row[4] not in grant[0]:
                raise CommandError(
                    "forbidden", "Authenticated connection lacks the operation grant"
                )
            if req.workspace_id != self.workspace_id:
                raise CommandError(
                    "wrong_workspace", "Use the explicit workspace identity"
                )
            with self.mutex:
                project = self.project(req)
                if row[3] == "query":
                    return {
                        "status": "ok",
                        "result": self.execute(req, args, principal).model_dump(
                            mode="json"
                        ),
                    }
                fingerprint = hashlib.sha256(
                    canonical(
                        req.model_dump(
                            mode="json", exclude={"request_id", "idempotency_key"}
                        )
                    ).encode()
                ).hexdigest()
                with self.transaction():
                    prior = self.db.execute(
                        "SELECT hash,result FROM receipt WHERE principal=? AND operation=? AND key=?",
                        (principal, operation, req.idempotency_key),
                    ).fetchone()
                    if prior:
                        if prior["hash"] != fingerprint:
                            raise CommandError(
                                "idempotency_conflict",
                                "Key was already used for different input",
                            )
                        return json.loads(prior["result"])
                    if req.expected_revision != project["revision"]:
                        raise CommandError(
                            "revision_conflict",
                            f"Current project revision is {project['revision']}",
                        )
                    value = self.execute(req, args, principal)
                    result_revision = project["revision"] + (row[5] == "advance")
                    if row[5] == "advance":
                        self.db.execute(
                            "UPDATE project SET revision=? WHERE id=?",
                            (result_revision, req.project_id),
                        )
                    result = {
                        "status": "ok",
                        "receipt_id": "rcpt_" + uuid4().hex,
                        "base_revision": project["revision"],
                        "result_revision": result_revision,
                        "result": value.model_dump(mode="json"),
                    }
                    self.db.execute(
                        "INSERT INTO receipt VALUES(?,?,?,?,?)",
                        (
                            principal,
                            operation,
                            req.idempotency_key,
                            fingerprint,
                            canonical(result),
                        ),
                    )
                    self.db.execute(
                        "INSERT INTO narration_event(project_id,job_id,kind,payload) VALUES(?,?,?,?)",
                        (
                            req.project_id,
                            value.job_id if row[3] == "job" else None,
                            operation,
                            canonical(
                                {
                                    "receipt_id": result["receipt_id"],
                                    "principal": principal,
                                }
                            ),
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

    def query(self, req, args):
        result = super().query(req, args)
        if req.operation == "workspace.describe":
            result.update(schema_version=3, required_features=list(FEATURES))
            result["operations"] = sorted(
                [*result["operations"], *OPERATIONS, "job.wait"]
            )
        elif req.operation == "operations.describe":
            result["narration_request_schema"] = n.NarrationCommand.model_json_schema()
            for (
                name,
                inputs,
                outputs,
                effect,
                permission,
                revision,
            ) in OPERATIONS.values():
                result["operations"][name] = {
                    "arguments": inputs.model_json_schema(),
                    "output": outputs.model_json_schema(),
                    "mutates": effect != "query",
                    "durable_receipt": effect in {"metadata", "job"},
                    "permission": permission,
                    "project_revision": revision,
                    "implemented": True,
                }
            result["operations"]["job.wait"] = {
                "arguments": JobWait.model_json_schema(),
                "mutates": False,
                "durable_receipt": False,
            }
        elif req.operation == "project.summary":
            records = self.db.execute(
                "SELECT kind,id,revision,payload FROM narration_record WHERE project_id=? AND kind IN ('script','scene','voice','selection','review') ORDER BY rowid DESC LIMIT 201",
                (req.project_id,),
            ).fetchall()
            result["narration"] = {
                "revisions": [
                    {"kind": row["kind"], "id": row["id"], "revision": row["revision"]}
                    for row in records[:200]
                ],
                "selection_history": [
                    json.loads(row["payload"])
                    for row in records[:200]
                    if row["kind"] == "selection"
                ],
                "review_decisions": [
                    {
                        key: value
                        for key, value in json.loads(row["payload"]).items()
                        if key != "issues"
                    }
                    for row in records[:200]
                    if row["kind"] == "review"
                ],
                "history_truncated": len(records) > 200,
                "history_policy": "immutable_revisions",
            }
            result["jobs"] = [
                {"id": row["id"], "kind": row["kind"]}
                for row in self.db.execute(
                    "SELECT id,'media' AS kind FROM job WHERE project_id=? "
                    "UNION ALL SELECT id,'speech' AS kind FROM speech_job WHERE project_id=?",
                    (req.project_id, req.project_id),
                )
            ]

        return result

    def execute(self, req, args, principal):
        project_id = req.project_id
        op = req.operation
        if op == "script.inspect":
            return self.latest(project_id, "script", args.script_id, n.ScriptRevision)
        if op == "script.put":
            script = args.script
            self.next_revision(
                project_id, "script", script.script, args.expected_script_revision
            )
            for link in script.segments:
                segment = link.segment
                if segment.pronunciation_revision is not None:
                    raise CommandError(
                        "missing_input",
                        "No retained pronunciation artifact handler is installed",
                    )
                ref = segment.segment
                old = self.latest(
                    project_id, "segment", ref.id, n.SegmentRevision, required=False
                )
                if old and old.script.id != script.script.id:
                    raise CommandError(
                        "scope_mismatch", "Segment identity belongs to another script"
                    )
                if old and ref.revision == old.segment.revision:
                    if old != segment:
                        raise CommandError(
                            "revision_conflict", "Retained segment bytes cannot change"
                        )
                else:
                    self.next_revision(
                        project_id, "segment", ref, old.segment.revision if old else 0
                    )
                    if segment.script != script.script:
                        raise CommandError(
                            "revision_conflict",
                            "Changed segment must pin this script revision",
                        )
                    self.save(project_id, "segment", ref, segment)
                original = (
                    script
                    if segment.script == script.script
                    else self.exact(
                        project_id, "script", segment.script, n.ScriptRevision
                    )
                )
                if (
                    original.source_text[segment.source_start : segment.source_end]
                    != segment.source_text
                ):
                    raise CommandError(
                        "invalid_input", "Original script source mapping differs"
                    )
            self.save(project_id, "script", script.script, script)
            self.db.execute(
                "UPDATE narration_segment SET active=0 WHERE project_id=? AND script_id=?",
                (project_id, script.script.id),
            )
            for link in script.segments:
                self.db.execute(
                    "INSERT INTO narration_segment VALUES(?,?,?,?,1) ON CONFLICT(project_id,id) DO UPDATE SET revision=excluded.revision,active=1",
                    (
                        project_id,
                        link.segment.segment.id,
                        script.script.id,
                        link.segment.segment.revision,
                    ),
                )
            return script
        if op == "scene.inspect":
            return self.latest(project_id, "scene", args.scene_id, n.SceneRevision)
        if op == "scene.put":
            scene = args.scene
            self.next_revision(
                project_id, "scene", scene.scene, args.expected_scene_revision
            )
            for ref in scene.segments:
                self.exact(project_id, "segment", ref, n.SegmentRevision)
            if scene.occurrences or scene.captions:
                raise CommandError(
                    "missing_input",
                    "No retained occurrence/caption; timeline insertion belongs to Session 5",
                )
            self.save(project_id, "scene", scene.scene, scene)
            return scene
        if op == "voice.profile.register":
            voice = args.voice
            self.next_revision(
                project_id, "voice", voice.profile, args.expected_profile_revision
            )
            self.voice_assets(voice)
            installation, _ = self.speech.validate_voice(voice)
            bundle = installation.bundles[voice.model_bundle]
            prior = self.db.execute(
                "SELECT payload FROM narration_record WHERE project_id=? AND kind='bundle' AND id=? AND revision=?",
                (project_id, voice.model_bundle.id, voice.model_bundle.revision),
            ).fetchone()
            if prior and prior["payload"] != canonical(bundle):
                raise CommandError(
                    "incompatible_model", "Retained ModelBundle components changed"
                )
            if not prior:
                self.save(project_id, "bundle", voice.model_bundle, bundle)
            self.save(project_id, "voice", voice.profile, voice)
            return voice
        if op == "voice.profile.inspect":
            voice = self.exact(
                project_id, "voice", args.profile, n.VoiceProfileRevision
            )
            try:
                _, probe = self.speech.validate_voice(voice)
            except CommandError as exc:
                probe = n.GenerationProbe(
                    ready=False, reference_conditioned=False, reason=str(exc)
                )
            return n.VoiceInspection(voice=voice, probe=probe)
        if op == "generation.submit":
            segment = self.current_segment(project_id, args.segment)
            voice = self.current_voice(project_id, args.voice)
            if args.origin_occurrence is not None:
                raise CommandError(
                    "missing_input",
                    "No retained narration occurrence; insertion belongs to Session 5",
                )
            installation, probe = self.speech.validate_voice(voice)
            intent = n.GenerationIntent(
                workspace_id=self.workspace_id,
                project_id=project_id,
                project_revision=req.expected_revision,
                intent_id="intent_" + uuid4().hex,
                segment=segment,
                voice=voice,
            )
            job_id = "speech_" + uuid4().hex
            request = n.GenerationRequest(
                intent=intent,
                job_id=job_id,
                attempt_id="attempt_" + uuid4().hex,
                correlation_id=req.request_id,
                input_sha256=intent.fingerprint(),
            )
            validate_generation_input(
                request,
                installation.manifest,
                probe,
                self.voice_assets(voice),
                project_revision=req.expected_revision,
                segment=args.segment,
                voice=args.voice,
            )
            bundle = installation.bundles[voice.model_bundle]
            prior = self.db.execute(
                "SELECT payload FROM narration_record WHERE project_id=? AND kind='bundle' AND id=? AND revision=?",
                (project_id, voice.model_bundle.id, voice.model_bundle.revision),
            ).fetchone()
            if prior is None or prior["payload"] != canonical(bundle):
                raise CommandError(
                    "incompatible_model",
                    "ModelBundle changed since profile registration",
                )
            pinned = {
                "manifest": installation.manifest.model_dump(mode="json"),
                "bundle": bundle,
            }
            self.db.execute(
                "INSERT INTO speech_job VALUES(?,?, 'queued',?,?,NULL,NULL,NULL)",
                (job_id, project_id, request.model_dump_json(), canonical(pinned)),
            )
            return n.GenerationAccepted(job_id=job_id, intent=intent)
        if op == "candidate.list":
            if args.cursor is not None:
                try:
                    offset = int(args.cursor)
                    if offset < 0 or str(offset) != args.cursor:
                        raise ValueError
                except ValueError as exc:
                    raise CommandError(
                        "invalid_request", "Cursor must be a nonnegative sequence"
                    ) from exc
            else:
                offset = 0
            rows = self.db.execute(
                "SELECT rowid,payload FROM narration_record WHERE project_id=? AND kind='candidate' AND rowid>? ORDER BY rowid",
                (project_id, offset),
            )
            candidates = []
            for row in rows:
                candidate = n.TakeCandidate.model_validate_json(row["payload"])
                if candidate.intent.segment.segment.id == args.segment_id:
                    candidates.append((row["rowid"], candidate))
                    if len(candidates) > args.limit:
                        break
            return n.CandidatePage(
                candidates=tuple(c[1] for c in candidates[: args.limit]),
                next_cursor=str(candidates[args.limit - 1][0])
                if len(candidates) > args.limit
                else None,
            )
        if op == "candidate.review":
            self.latest(project_id, "candidate", args.candidate_id, n.TakeCandidate)
            ref = n.RevisionRef(
                id=review_identity(args.candidate_id),
                revision=args.expected_review_revision + 1,
            )
            self.next_revision(project_id, "review", ref, args.expected_review_revision)
            review = n.CandidateReview(
                review=ref,
                candidate_id=args.candidate_id,
                verdict=args.verdict,
                issues=args.issues,
                quality_authority=self.grants[principal][1],
            )
            self.save(project_id, "review", ref, review)
            return review
        if op == "selection.set":
            self.current_segment(project_id, args.segment)
            self.current_voice(project_id, args.voice)
            candidate = self.latest(
                project_id, "candidate", args.candidate_id, n.TakeCandidate
            )
            ref = n.RevisionRef(
                id="selection_"
                + hashlib.sha256(args.segment.id.encode()).hexdigest()[:32],
                revision=args.expected_selection_revision + 1,
            )
            self.next_revision(
                project_id, "selection", ref, args.expected_selection_revision
            )
            review = self.latest(
                project_id,
                "review",
                review_identity(args.candidate_id),
                n.CandidateReview,
                required=False,
            )
            if args.review is not None and (
                review is None or review.review != args.review
            ):
                raise CommandError(
                    "revision_conflict", "Review changed; inspect current review"
                )
            selection = n.SelectionRevision(
                selection=ref,
                project_id=project_id,
                segment=args.segment,
                voice=args.voice,
                candidate_id=args.candidate_id,
                previous_selection=n.RevisionRef(id=ref.id, revision=ref.revision - 1)
                if ref.revision > 1
                else None,
                policy=args.policy,
                review=args.review,
            )
            validate_selection(
                selection, candidate, review, segment=args.segment, voice=args.voice
            )
            self.save(project_id, "selection", ref, selection)
            return selection
        raise CommandError(
            "unsupported_capability", "Operation has no installed handler"
        )

    def inspect_job(self, body, principal):
        try:
            req = Request.model_validate(body)
            args = JobWait.model_validate(req.arguments)
            grant = self.grants.get(principal)
            if grant is None or "project.read" not in grant[0]:
                raise CommandError("forbidden", "Job inspection requires project.read")
            if req.workspace_id != self.workspace_id:
                raise CommandError(
                    "wrong_workspace", "Use the explicit workspace identity"
                )
            with self.mutex:
                self.project(req)
                row = self.db.execute(
                    "SELECT * FROM speech_job WHERE id=? AND project_id=?",
                    (args.job_id, req.project_id),
                ).fetchone()
                if row is None:
                    if req.operation == "job.inspect":
                        return super().handle(body, principal)
                    raise CommandError("missing_job", "No speech job in this project")
                events = [
                    dict(e)
                    for e in self.db.execute(
                        "SELECT sequence,kind,payload FROM narration_event WHERE job_id=? AND sequence>? ORDER BY sequence LIMIT 100",
                        (args.job_id, args.after_sequence),
                    )
                ]
                for event in events:
                    event["payload"] = json.loads(event["payload"])
                request = n.GenerationRequest.model_validate_json(row["request"])
                return {
                    "status": "ok",
                    "result": {
                        "id": row["id"],
                        "state": row["state"],
                        "attempt_id": request.attempt_id,
                        "input_sha256": request.input_sha256,
                        "segment": request.intent.segment.segment.model_dump(
                            mode="json"
                        ),
                        "voice": request.intent.voice.profile.model_dump(mode="json"),
                        "evidence_kind": "test_only"
                        if json.loads(row["installation"])["manifest"]["execution_mode"]
                        == "test_only"
                        else "engine_output",
                        "candidate_id": row["candidate_id"],
                        "error": row["error"],
                        "events": events,
                    },
                }
        except CommandError as exc:
            return {"status": "error", "error": {"code": exc.code, "message": str(exc)}}
        except ValidationError:
            return {"status": "error", "error": {"code": "invalid_request"}}

    def mutate(self, req, args):
        if (
            req.operation == "composition.set"
            and self.db.execute(
                "SELECT 1 FROM narration_record WHERE project_id=? AND kind IN ('timeline','occurrence','caption') LIMIT 1",
                (req.project_id,),
            ).fetchone()
        ):
            raise CommandError(
                "incompatible_schema",
                "Retained narration sidecars require their timeline compiler; plain media save is disabled",
            )
        return super().mutate(req, args)


class JobWait(n.FrozenModel):
    job_id: n.Identity
    after_sequence: int = Field(default=0, ge=0)


def review_identity(candidate_id):
    return "review_" + hashlib.sha256(candidate_id.encode()).hexdigest()[:32]
