import json
import base64
from multiprocessing import AuthenticationError
from multiprocessing.connection import Client
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from nagiflow_d1.transport import call


@pytest.fixture
def running_core(tmp_path):
    workspace = tmp_path / "工作空間"
    ready = tmp_path / "ready.json"
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "nagiflow_d1",
            "core",
            "--workspace",
            str(workspace),
            "--ready",
            str(ready),
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 10
        while not ready.exists():
            if process.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Core did not become ready")
            time.sleep(0.02)
        yield workspace, json.loads(ready.read_text()), env
    finally:
        if process.poll() is None:
            try:
                call(workspace, {"control": "shutdown"}, timeout=2)
                process.wait(timeout=5)
            except (OSError, ValueError, TimeoutError, subprocess.TimeoutExpired):
                process.kill()
        out, err = process.communicate(timeout=5)
        assert process.returncode == 0, (out, err)


def test_cli_and_pipe_share_receipts_and_reject_spoofed_actor(running_core):
    workspace, ready, env = running_core
    body = {
        "protocol_version": 1,
        "request_id": "pipe",
        "operation": "project.create",
        "workspace_id": ready["workspace_id"],
        "idempotency_key": "same-intent",
        "arguments": {"name": "CJK project"},
    }
    direct = call(workspace, body)
    assert direct["status"] == "ok"
    cli = subprocess.run(
        [sys.executable, "-m", "nagiflow_d1", "command", "--workspace", str(workspace)],
        input=json.dumps({**body, "request_id": "cli"}),
        text=True,
        capture_output=True,
        env=env,
        timeout=10,
    )
    assert cli.returncode == 0, cli.stderr
    assert json.loads(cli.stdout) == direct
    spoofed = call(workspace, {**body, "actor": "admin"})
    assert spoofed["error"]["code"] == "invalid_request"


def test_bad_auth_and_malformed_messages_do_not_stop_core(running_core):
    workspace, _, _ = running_core
    config = json.loads((workspace / "connection.json").read_text(encoding="utf-8"))
    with pytest.raises(AuthenticationError):
        Client(config["address"], family=config["family"], authkey=b"wrong-key")
    with Client(
        config["address"],
        family=config["family"],
        authkey=base64.b64decode(config["key"]),
    ) as client:
        client.send_bytes(b"not-json")
        assert client.poll(5)
        with pytest.raises((EOFError, OSError)):
            client.recv_bytes()
    describe = call(
        workspace, {"request_id": "healthy", "operation": "workspace.describe"}
    )
    assert describe["status"] == "ok"
    assert "export.submit" not in describe["result"]["operations"]
    disabled = call(
        workspace,
        {
            "request_id": "no-runtime",
            "operation": "export.submit",
            "workspace_id": describe["result"]["workspace_id"],
            "idempotency_key": "unsupported",
        },
    )
    assert disabled["error"]["code"] == "unsupported_capability"


def test_module_discovery_matches_cli_with_no_optional_runtime(running_core):
    workspace, ready, env = running_core
    body = {
        "request_id": "modules",
        "operation": "module.list",
        "workspace_id": ready["workspace_id"],
    }
    direct = call(workspace, body)
    cli = subprocess.run(
        [sys.executable, "-m", "nagiflow_d1", "command", "--workspace", str(workspace)],
        input=json.dumps(body),
        text=True,
        capture_output=True,
        env=env,
        timeout=10,
    )
    assert cli.returncode == 0, cli.stderr
    assert (
        json.loads(cli.stdout) == direct == {"status": "ok", "result": {"modules": []}}
    )
