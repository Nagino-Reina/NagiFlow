"""Real CLI, authenticated pipe and MCP stdio against one schema-3 writer."""

import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from mcp import ClientSession, StdioServerParameters, stdio_client
import pytest

from nagiflow_d1.contracts import narration as n
from nagiflow_d1.transport import call
from nagiflow_d1.storage import digest_file
from narration_fixtures import PulseSpeechEngine
from test_narration_writer import populate


@pytest.fixture
def running_narration(tmp_path):
    workspace = tmp_path / "全新旁白"
    ready = tmp_path / "ready.json"
    tests = Path(__file__).parent
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(tests.parent), str(tests)])}
    script = (
        "from pathlib import Path; from test_narration_writer import registry; "
        "from nagiflow_d1.transport import serve; "
        f"root=Path({str(tmp_path)!r}); speech,_=registry(root); "
        f"serve(Path({str(workspace)!r}),[root],Path({str(ready)!r}),workspace_schema=3,speech=speech)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", script],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 15
        while not ready.exists():
            if process.poll() is not None or time.monotonic() > deadline:
                process.kill()
                raise RuntimeError(process.communicate(timeout=5))
            time.sleep(0.02)
        yield workspace, json.loads(ready.read_text()), env
    finally:
        if process.poll() is None:
            call(workspace, {"control": "shutdown"})
        out, err = process.communicate(timeout=15)
        assert process.returncode == 0, (out, err)


def test_all_session2_operations_cli_mcp_receipt_parity(running_narration, tmp_path):
    workspace, ready, env = running_narration
    records = []

    class Bridge:
        workspace_id = ready["workspace_id"]

        def handle(self, body):
            direct = call(workspace, body)
            command = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "nagiflow_d1",
                    "command",
                    "--workspace",
                    str(workspace),
                ],
                input=json.dumps({**body, "request_id": "cli-" + body["request_id"]}),
                text=True,
                capture_output=True,
                env=env,
                timeout=15,
            )
            assert command.returncode == (0 if direct["status"] == "ok" else 2), (
                command.stderr
            )
            assert json.loads(command.stdout) == direct
            records.append({"request": body, "response": direct})
            return direct

    c, script, voice = populate(Bridge(), tmp_path, PulseSpeechEngine())
    c.call("script.inspect", {"script_id": script.script.id})
    scene = n.SceneRevision(
        scene=n.RevisionRef(id="scene", revision=1),
        project_id=c.project_id,
        segments=(script.segments[0].segment.segment,),
    )
    c.call(
        "scene.put",
        {"scene": scene.model_dump(mode="json"), "expected_scene_revision": 0},
    )
    c.call("scene.inspect", {"scene_id": scene.scene.id})
    c.call("voice.profile.inspect", {"profile": voice.profile.model_dump()})
    accepted = c.call(
        "generation.submit",
        {
            "segment": script.segments[0].segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
        },
    )
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        state = call(workspace, c.body("job.inspect", {"job_id": accepted["job_id"]}))
        if state["result"]["state"] == "succeeded":
            break
        time.sleep(0.05)
    assert state["result"]["state"] == "succeeded", state
    page = c.call(
        "candidate.list", {"segment_id": script.segments[0].segment.segment.id}
    )
    candidate = page["candidates"][0]
    c.call(
        "candidate.review",
        {
            "candidate_id": candidate["candidate_id"],
            "verdict": "issues",
            "issues": ["Synthetic test material"],
            "expected_review_revision": 0,
        },
    )
    c.call(
        "selection.set",
        {
            "candidate_id": candidate["candidate_id"],
            "segment": script.segments[0].segment.segment.model_dump(),
            "voice": voice.profile.model_dump(),
            "expected_selection_revision": 0,
            "policy": "draft",
        },
    )
    c.call("job.inspect", {"job_id": accepted["job_id"]})
    c.call("job.wait", {"job_id": accepted["job_id"], "after_sequence": 0})
    descriptions = call(
        workspace, {"request_id": "discovery", "operation": "operations.describe"}
    )
    assert "narration.replace" not in descriptions["result"]["operations"]

    async def parity():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "nagiflow_d1", "mcp", "--workspace", str(workspace)],
            env=env,
        )
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                tool_names = {t.name for t in tools}
                assert "narration_replace" not in tool_names
                for record in records:
                    body = record["request"]
                    operation = body["operation"]
                    context = {"workspace_id": body["workspace_id"]}
                    if operation != "project.create":
                        context["project_id"] = body["project_id"]
                    if operation in {"project.create", "asset.import"}:
                        context.update(
                            body["arguments"], idempotency_key=body["idempotency_key"]
                        )
                        if operation == "asset.import":
                            context["expected_revision"] = body["expected_revision"]
                    elif operation in {"job.inspect", "job.wait"}:
                        context.update(body["arguments"])
                    else:
                        context["arguments"] = body["arguments"]
                        descriptor = descriptions["result"]["operations"][operation]
                        if descriptor["durable_receipt"]:
                            context.update(
                                expected_revision=body["expected_revision"],
                                idempotency_key=body["idempotency_key"],
                            )
                    result = await session.call_tool(
                        operation.replace(".", "_"), context
                    )
                    wire = result.model_dump(by_alias=True)
                    assert not wire.get("isError"), wire
                    response = wire.get("structuredContent") or json.loads(
                        wire["content"][0]["text"]
                    )
                    assert response == record["response"], (operation, response, record)
                return sorted(tool_names)

    tools = asyncio.run(parity())
    (tmp_path / "transport-evidence.json").write_text(
        json.dumps(
            {
                "operations": [r["request"]["operation"] for r in records],
                "tools": tools,
                "records": records,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    summary = call(workspace, c.body("project.summary"))["result"]
    assert summary["revision"] == c.revision
    assert len(page["candidates"]) == 1
    # Restart with the production bootstrap, which deliberately has no speech double.
    call(workspace, {"control": "shutdown"})
    reopened_ready = tmp_path / "reopened-ready.json"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "nagiflow_d1",
            "core",
            "--workspace",
            str(workspace),
            "--workspace-schema",
            "3",
            "--ready",
            str(reopened_ready),
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 15
        while not reopened_ready.exists():
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.02)
        assert call(
            workspace, c.body("script.inspect", {"script_id": script.script.id})
        )["result"] == script.model_dump(mode="json")
        assert (
            call(
                workspace,
                c.body(
                    "candidate.list",
                    {"segment_id": script.segments[0].segment.segment.id},
                ),
            )["result"]
            == page
        )
        assert (
            call(workspace, c.body("project.summary"))["result"]["narration"]
            == summary["narration"]
        )
        voice_state = call(
            workspace,
            c.body("voice.profile.inspect", {"profile": voice.profile.model_dump()}),
        )["result"]
        assert voice_state["voice"] == voice.model_dump(mode="json")
        assert voice_state["probe"]["ready"] is False
        generation_record = next(
            r for r in records if r["request"]["operation"] == "generation.submit"
        )
        assert (
            call(workspace, generation_record["request"])
            == generation_record["response"]
        )
        (tmp_path / "restart-evidence.json").write_text(
            json.dumps(
                {
                    "schema3_reopened": True,
                    "retained_candidates_and_selection": True,
                    "replayed_submission_receipt_without_engine": True,
                    "production_speech_unavailable": True,
                }
            ),
            encoding="utf-8",
        )
    finally:
        if process.poll() is None:
            call(workspace, {"control": "shutdown"})
        out, err = process.communicate(timeout=15)
        assert process.returncode == 0, (out, err)


def test_matching_schema2_package_on_new_fixture_and_schema3_refusal(tmp_path):
    root = Path(__file__).resolve().parents[2]
    binary = root / ".logs/reina-theme/2026-10-07/package-03/NagiFlowD1/NagiFlowD1.exe"
    if not binary.is_file():
        pytest.skip(
            "Matching schema-2 package is required for the optional same-host binary proof"
        )
    workspace = tmp_path / "new-schema2-only"
    ready = tmp_path / "old-ready.json"
    process = subprocess.Popen(
        [str(binary), "core", "--workspace", str(workspace), "--ready", str(ready)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 20
        while not ready.exists():
            assert process.poll() is None
            assert time.monotonic() < deadline
            time.sleep(0.05)
        body = {
            "request_id": "old",
            "operation": "project.create",
            "workspace_id": json.loads(ready.read_text())["workspace_id"],
            "idempotency_key": "old",
            "arguments": {"name": "New matching-binary fixture"},
        }
        created = call(workspace, body)
        assert created["status"] == "ok"
        assert (
            json.loads((workspace / "d1-workspace.json").read_text())["schema_version"]
            == 2
        )
    finally:
        if process.poll() is None:
            call(workspace, {"control": "shutdown"})
        out, err = process.communicate(timeout=20)
        assert process.returncode == 0, (out, err)
    # Reopen the same new fixture with its retained matching executable.
    ready.unlink()
    process = subprocess.Popen(
        [str(binary), "core", "--workspace", str(workspace), "--ready", str(ready)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 20
        while not ready.exists():
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
        assert call(workspace, body) == created
    finally:
        if process.poll() is None:
            call(workspace, {"control": "shutdown"})
        out, err = process.communicate(timeout=20)
        assert process.returncode == 0, (out, err)
    from nagiflow_d1.narration_store import NarrationStore

    new = tmp_path / "new-schema3-only"
    store = NarrationStore(new, [])
    store.close()
    hashes = {p.name: digest_file(p) for p in new.iterdir() if p.is_file()}
    result = subprocess.run(
        [str(binary), "core", "--workspace", str(new)], capture_output=True, timeout=20
    )
    assert result.returncode != 0
    assert {p.name: digest_file(p) for p in new.iterdir() if p.is_file()} == hashes
    (tmp_path / "matching-binary-evidence.json").write_text(
        json.dumps(
            {
                "binary": str(binary),
                "sha256": digest_file(binary),
                "schema2_reopen_same_receipt": True,
                "schema3_refused_without_changes": True,
            }
        ),
        encoding="utf-8",
    )
