"""Authenticated local named-pipe adapter; JSON only, never unpickle clients."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
from multiprocessing.connection import Client, Listener
from multiprocessing import AuthenticationError
import os
from pathlib import Path
import secrets
import subprocess

from .core import Store, canonical

MAX_MESSAGE = 1024 * 1024


def protect_workspace(workspace: Path) -> None:
    if os.name == "nt":
        result = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            capture_output=True,
            text=True,
            check=True,
        )
        sid = list(csv.reader(result.stdout.strip().splitlines()))[0][-1]
        if not sid.startswith("S-1-"):
            raise RuntimeError("Could not establish the local OS owner")
        subprocess.run(
            [
                "icacls",
                str(workspace),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
            ],
            capture_output=True,
            check=True,
        )
    else:
        workspace.chmod(0o700)


def serve(
    workspace: Path,
    import_roots: list[Path],
    ready: Path | None = None,
    native: Path | None = None,
    workspace_schema: int = 2,
    speech=None,
) -> None:
    """Explicitly started proof core; caller owns its process lifecycle.

    Automatic background startup/idle exit is intentionally not advertised yet.
    D1's entire workspace is granted to this OS owner; no remote/project subgrants.
    """
    if workspace_schema == 3:
        from .narration_store import NarrationStore

        store = NarrationStore(workspace, import_roots, speech=speech)
    elif workspace_schema == 2:
        store = Store(workspace, import_roots)
    else:
        raise ValueError("Unsupported workspace schema")
    connection_file = store.workspace / "connection.json"
    runner = None
    speech_runner = None
    try:
        if native:
            from .bootstrap import configure_media

            configure_media(store.modules, native)
        from .jobs import JobLoop

        runner = JobLoop(store)
        runner.start()
        if workspace_schema == 3:
            from .speech_jobs import SpeechJobs

            speech_runner = SpeechJobs(store)
            speech_runner.start()
        protect_workspace(store.workspace)
        identity = hashlib.sha256(
            str(store.workspace).casefold().encode("utf-8")
        ).hexdigest()[:24]
        address = (
            rf"\\.\pipe\nagiflow-d1-{identity}"
            if os.name == "nt"
            else str(store.workspace / "core.sock")
        )
        family = "AF_PIPE" if os.name == "nt" else "AF_UNIX"
        authkey = secrets.token_bytes(32)
        with Listener(address, family=family, authkey=authkey) as listener:
            connection_file.write_text(
                canonical(
                    {
                        "address": address,
                        "family": family,
                        "key": base64.b64encode(authkey).decode("ascii"),
                    }
                ),
                encoding="utf-8",
            )
            if ready:
                ready.write_text(
                    canonical({"workspace_id": store.workspace_id, "pid": os.getpid()}),
                    encoding="utf-8",
                )
            while True:
                try:
                    connection = listener.accept()
                except (OSError, AuthenticationError):
                    continue
                with connection:
                    try:
                        if not connection.poll(5):
                            continue
                        body = json.loads(connection.recv_bytes(MAX_MESSAGE))
                        # Explicit core lifecycle command, authenticated as the owner.
                        if body == {"control": "shutdown"}:
                            connection.send_bytes(b'{"status":"ok"}')
                            break
                        result = store.handle(body, principal="local-owner")
                        connection.send_bytes(canonical(result).encode("utf-8"))
                    except (ValueError, OSError, EOFError):
                        continue
    finally:
        if speech_runner:
            speech_runner.stop()
        if runner:
            runner.stop()
        connection_file.unlink(missing_ok=True)
        store.close()


def call(workspace: Path, request: dict, timeout: float = 30) -> dict:
    config = json.loads((workspace / "connection.json").read_text(encoding="utf-8"))
    payload = canonical(request).encode("utf-8")
    if len(payload) > MAX_MESSAGE:
        raise ValueError("Control message exceeds 1 MiB")
    with Client(
        config["address"],
        family=config["family"],
        authkey=base64.b64decode(config["key"]),
    ) as connection:
        connection.send_bytes(payload)
        if not connection.poll(timeout):
            raise TimeoutError(
                "Core response timed out; retry the same intent key, not a new mutation"
            )
        return json.loads(connection.recv_bytes(MAX_MESSAGE))
