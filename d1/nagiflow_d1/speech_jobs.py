"""Durable speech attempts: dispatch once, reconcile uncertainty, publish once."""

import json
import os
from pathlib import Path
import threading

from .contracts import narration as n
from .contracts.errors import CommandError
from .contracts.narration_validation import validate_collection, validate_submission
from .jobs import ExecutionController
from .storage import canonical, durable_json


class SpeechJobs:
    def __init__(self, store):
        self.store = store
        self.control = ExecutionController()
        self.thread = threading.Thread(
            target=self.run, name="d1-speech-dispatch", daemon=True
        )

    def start(self):
        self.thread.start()

    def stop(self):
        self.control.stop()
        self.thread.join(timeout=35)
        if self.thread.is_alive():
            raise RuntimeError("Speech worker has not stopped; retain writer ownership")

    def event(self, row, state, payload):
        self.store.db.execute(
            "INSERT INTO narration_event(project_id,job_id,kind,payload) VALUES(?,?,?,?)",
            (row["project_id"], row["id"], state, canonical(payload)),
        )

    def state(self, row, state, error=None, submission=None):
        with self.store.mutex, self.store.transaction():
            current = self.store.db.execute(
                "SELECT state,error,submission FROM speech_job WHERE id=?", (row["id"],)
            ).fetchone()
            if current["state"] == "succeeded":
                return
            if (
                current["state"] == state
                and current["error"] == error
                and (
                    submission is None
                    or current["submission"] == submission.model_dump_json()
                )
            ):
                return
            self.store.db.execute(
                "UPDATE speech_job SET state=?,error=?,submission=COALESCE(?,submission) WHERE id=?",
                (
                    state,
                    error,
                    submission.model_dump_json() if submission else None,
                    row["id"],
                ),
            )
            self.event(row, state, {"error": error})

    def publish(self, row, collection):
        request = n.GenerationRequest.model_validate_json(row["request"])
        folder = self.store.workspace / "speech" / request.attempt_id
        artifact = validate_collection(request, collection, folder)
        if row[
            "submission"
        ] and collection.submission != n.GenerationSubmission.model_validate_json(
            row["submission"]
        ):
            raise CommandError(
                "invalid_output", "Collection differs from retained provider submission"
            )
        candidate_id = "candidate_" + request.attempt_id
        version = n.RevisionRef(id="audio_" + request.attempt_id, revision=1)
        pinned = json.loads(row["installation"])
        manifest = n.GenerationManifest.model_validate_json(
            canonical(pinned["manifest"])
        )
        audio = n.AudioVersion(
            asset=version,
            project_id=row["project_id"],
            sha256=artifact.sha256,
            sample_rate=artifact.sample_rate,
            sample_count=artifact.sample_count,
            channels=artifact.channels,
        )
        candidate = n.TakeCandidate(
            candidate_id=candidate_id,
            intent=request.intent,
            submission=collection.submission,
            job_id=row["id"],
            audio=audio,
            evidence_kind="test_only"
            if manifest.execution_mode == "test_only"
            else "engine_output",
        )
        with self.store.mutex, self.store.transaction():
            current = self.store.db.execute(
                "SELECT * FROM speech_job WHERE id=?", (row["id"],)
            ).fetchone()
            if current["candidate_id"]:
                old = self.store.latest(
                    row["project_id"],
                    "candidate",
                    current["candidate_id"],
                    n.TakeCandidate,
                )
                if old != candidate:
                    raise CommandError(
                        "invalid_output",
                        "Attempt already published a different immutable output",
                    )
                return old
            destination = self.store.workspace / "assets" / (version.id + ".wav")
            destination.parent.mkdir(exist_ok=True)
            temporary = destination.with_suffix(".partial")
            with (
                Path(artifact.path).open("rb") as source,
                temporary.open("wb") as target,
            ):
                while block := source.read(1024 * 1024):
                    target.write(block)
                target.flush()
                os.fsync(target.fileno())
            staged = artifact.model_copy(update={"path": str(temporary)})
            validate_collection(
                request,
                collection.model_copy(update={"output": staged}),
                destination.parent,
            )
            os.replace(temporary, destination)
            self.store.db.execute(
                "INSERT INTO asset VALUES(?,?,?,?,?)",
                (
                    version.id,
                    row["project_id"],
                    "audio",
                    str(destination),
                    audio.sha256,
                ),
            )
            self.store.save(
                row["project_id"],
                "candidate",
                n.RevisionRef(id=candidate_id, revision=1),
                candidate,
            )
            self.store.db.execute(
                "UPDATE speech_job SET state='succeeded',candidate_id=?,submission=?,error=NULL WHERE id=?",
                (candidate_id, collection.submission.model_dump_json(), row["id"]),
            )
            self.event(row, "succeeded", {"candidate_id": candidate_id})
        return candidate

    def step(self, job_id=None):
        with self.store.mutex, self.store.transaction():
            rows = self.store.db.execute(
                "SELECT * FROM speech_job WHERE state IN ('queued','running','unknown','blocked')"
                + (" AND id=?" if job_id else "")
                + " ORDER BY rowid",
                (job_id,) if job_id else (),
            ).fetchall()
            if not rows:
                return False
            # Round-robin prevents an unresolved attempt from starving later work.
            index = getattr(self, "index", 0) % len(rows)
            self.index = index + 1
            row = rows[index]
            if row["state"] == "queued":
                self.store.db.execute(
                    "UPDATE speech_job SET state='dispatching' WHERE id=?", (row["id"],)
                )
                self.event(row, "dispatching", {})
        request = n.GenerationRequest.model_validate_json(row["request"])
        folder = self.store.workspace / "speech" / request.attempt_id
        result_file = folder / "collection.json"
        try:
            if result_file.is_file():
                collection = n.GenerationCollection.model_validate_json(
                    result_file.read_text(encoding="utf-8")
                )
                self.publish(row, collection)
                return True
            installation = self.store.speech.resolve(request.intent.voice.binding)
            pinned = json.loads(row["installation"])
            if pinned != {
                "manifest": installation.manifest.model_dump(mode="json"),
                "bundle": installation.bundles.get(request.intent.voice.model_bundle),
            }:
                raise CommandError(
                    "incompatible_model",
                    "Pinned installation/model differs; no dispatch",
                )
            if row["state"] == "queued":
                with self.store.mutex:
                    assets = self.store.voice_assets(request.intent.voice)
                # Validate installed settings again; never re-check current editable source.
                self.store.speech.validate_voice(request.intent.voice)
                folder.mkdir(parents=True, exist_ok=True)
                assets = assets.stage(folder / "inputs")
                submission = installation.engine.submit(
                    request, assets, folder, self.control
                )
                validate_submission(request, submission)
                self.state(row, "running", submission=submission)
            elif row["state"] in {"unknown", "blocked"}:
                if installation.manifest.reconciliation == "unsupported":
                    self.state(
                        row, "unknown", "Installation has no verified attempt lookup"
                    )
                    return True
                collection = installation.engine.reconcile(request)
                if collection.state == "unknown":
                    self.state(row, "unknown", collection.reason)
                    return True
                validate_submission(request, collection.submission)
                if collection.state != "complete":
                    self.state(row, "failed", collection.reason)
                    return True
                validate_collection(request, collection, folder)
                durable_json(result_file, collection.model_dump(mode="json"))
                self.publish(row, collection)
                return True
            else:
                submission = n.GenerationSubmission.model_validate_json(
                    row["submission"]
                )
            status = installation.engine.inspect(submission)
            if status.submission != submission:
                raise CommandError(
                    "invalid_output", "Inspection does not match submission"
                )
            if status.state in {"failed", "cancelled"}:
                self.state(row, status.state, status.reason)
            elif status.state == "unknown":
                self.state(row, "unknown", status.reason)
            elif status.state == "succeeded":
                self.state(row, "collecting")
                collection = installation.engine.collect(submission)
                if collection.submission != submission:
                    raise CommandError(
                        "invalid_output", "Collection does not match submission"
                    )
                validate_collection(request, collection, folder)
                durable_json(result_file, collection.model_dump(mode="json"))
                self.publish(
                    {**dict(row), "submission": submission.model_dump_json()},
                    collection,
                )
        except Exception as exc:
            code = exc.code if isinstance(exc, CommandError) else "unknown_outcome"
            # Exceptions after dispatch cannot establish that external execution stopped.
            state = (
                "failed"
                if code == "invalid_output"
                else "blocked"
                if code in {"capability_unavailable", "incompatible_model"}
                else "unknown"
            )
            self.state(row, state, f"{code}: {exc}"[:1000])
        return True

    def run(self):
        while not self.control.stopping.wait(0.1):
            self.step()
