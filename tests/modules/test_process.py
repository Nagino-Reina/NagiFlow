import asyncio
import dataclasses
import json
import subprocess
import sys
import time
import wave
from collections.abc import Callable
from pathlib import Path

import pytest

from nagiflow.modules.declaration import Declaration
from nagiflow.modules.jobs import CREATE_NO_WINDOW
from nagiflow.modules.process import HandshakeMismatch, ModuleEnded, ModuleProcess
from nagiflow.modules.protocol import ErrorCode, ModuleError

FLICKS_PER_SECOND = 705_600_000
QUICK = {"steps": 2, "step_seconds": 0}


def outputs(tmp_path: Path, name: str = "out") -> Path:
    folder = tmp_path / name
    folder.mkdir()
    return folder


async def ready(module: ModuleProcess) -> None:
    await module.initialize()
    await module.load(1024, 1024)


async def all_ended(
    pids: list[int], alive: Callable[[int], bool], limit: float
) -> bool:
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        if not any(alive(pid) for pid in pids):
            return True
        await asyncio.sleep(0.1)
    return False


async def test_run_reports_progress_and_returns_the_file(start_module, tmp_path):
    module = await start_module()
    await module.initialize()
    assert (await module.load(1024, 1024)).mode == "fast"
    progress: list[dict] = []
    result = await module.run(
        "speech_synthesis",
        {"text": "語音合成 hello", "seed": 7, "steps": 3, "step_seconds": 0},
        outputs(tmp_path),
        on_progress=progress.append,
    )
    assert [(p["progress"], p["total"]) for p in progress] == [(1, 3), (2, 3), (3, 3)]
    assert result.settings["seed"] == 7
    (file,) = result.files
    with wave.open(str(file.path)) as audio:
        frames, rate = audio.getnframes(), audio.getframerate()
    assert file.properties == {
        "sampleRate": rate,
        "channels": 1,
        "duration": frames * FLICKS_PER_SECOND // rate,
    }
    assert await module.shutdown() is True
    assert module.returncode == 0


async def test_load_chooses_a_mode_within_the_budget(start_module):
    module = await start_module()
    await module.initialize()
    assert (await module.load(0, 100)).mode == "small"
    with pytest.raises(ModuleError) as caught:
        await module.load(0, 10)
    assert caught.value.code == ErrorCode.OUT_OF_MEMORY


async def test_every_process_of_the_tree_ends_with_the_job(
    start_module, tmp_path, alive
):
    module = await start_module()
    await ready(module)
    await module.run(
        "speech_synthesis",
        {"text": "a", "behaviour": "spawn", **QUICK},
        outputs(tmp_path),
    )
    pids = module.job.process_ids()
    # The launcher, the interpreter it starts, and the module's own child.
    assert module.pid in pids
    assert len(pids) >= 3
    await module.terminate()
    assert await all_ended(pids, alive, 5)


async def test_cancel_is_answered_and_the_module_serves_again(start_module, tmp_path):
    module = await start_module()
    await ready(module)
    cancel = asyncio.Event()
    folder = outputs(tmp_path)
    loop = asyncio.get_running_loop()
    started = loop.time()
    with pytest.raises(ModuleError) as caught:
        await module.run(
            "speech_synthesis",
            {"text": "long", "steps": 50, "step_seconds": 0.1},
            folder,
            on_progress=lambda _: cancel.set(),
            cancel=cancel,
        )
    assert caught.value.code == ErrorCode.CANCELLED
    assert loop.time() - started < 2
    assert not any(folder.iterdir())
    result = await module.run(
        "speech_synthesis", {"text": "again", **QUICK}, outputs(tmp_path, "again")
    )
    assert result.files


async def test_a_run_that_finishes_before_the_cancel_returns_its_result(
    start_module, tmp_path
):
    module = await start_module()
    await ready(module)
    cancel = asyncio.Event()
    result = await module.run(
        "speech_synthesis",
        {"text": "a", "behaviour": "ignore_cancel", "steps": 3, "step_seconds": 0.2},
        outputs(tmp_path),
        on_progress=lambda _: cancel.set(),
        cancel=cancel,
    )
    assert result.files
    assert module.ended is None


async def test_a_module_that_ignores_cancel_is_ended_after_the_limit(
    start_module, tmp_path, alive
):
    module = await start_module(cancel_margin=0.5)
    await ready(module)
    pids = module.job.process_ids()
    cancel = asyncio.Event()
    loop = asyncio.get_running_loop()
    started = loop.time()
    with pytest.raises(ModuleEnded):
        await module.run(
            "speech_synthesis",
            {
                "text": "a",
                "behaviour": "ignore_cancel",
                "steps": 60,
                "step_seconds": 0.5,
            },
            outputs(tmp_path),
            on_progress=lambda _: cancel.set(),
            cancel=cancel,
        )
    # First progress after 0.5 s, then longest_step (1 s) plus the margin (0.5 s).
    assert loop.time() - started < 4
    assert await all_ended(pids, alive, 5)


async def test_ping_is_answered_while_a_run_is_in_progress(start_module, tmp_path):
    module = await start_module()
    await ready(module)
    running = asyncio.Event()
    task = asyncio.create_task(
        module.run(
            "speech_synthesis",
            {"text": "a", "steps": 10, "step_seconds": 0.1},
            outputs(tmp_path),
            on_progress=lambda _: running.set(),
        )
    )
    await running.wait()
    await module.ping(timeout=0.5)
    assert not task.done()
    await task


async def test_a_second_request_during_a_run_is_busy(start_module, tmp_path):
    module = await start_module()
    await ready(module)
    running = asyncio.Event()
    task = asyncio.create_task(
        module.run(
            "speech_synthesis",
            {"text": "a", "steps": 10, "step_seconds": 0.05},
            outputs(tmp_path),
            on_progress=lambda _: running.set(),
        )
    )
    await running.wait()
    with pytest.raises(ModuleError) as caught:
        await module.request(
            "run",
            {
                "function": "speech_synthesis",
                "parameters": {"text": "b"},
                "outputFolder": str(outputs(tmp_path, "second")),
            },
        )
    assert caught.value.code == ErrorCode.BUSY
    await task


async def test_run_before_load_is_not_loaded(start_module, tmp_path):
    module = await start_module()
    await module.initialize()
    with pytest.raises(ModuleError) as caught:
        await module.run("speech_synthesis", {"text": "a"}, outputs(tmp_path))
    assert caught.value.code == ErrorCode.NOT_LOADED


async def test_an_unknown_protocol_version_is_refused(start_module):
    module = await start_module()
    with pytest.raises(ModuleError) as caught:
        await module.request("initialize", {"protocolVersion": "1999-01-01"})
    assert caught.value.code == ErrorCode.UNSUPPORTED_PROTOCOL_VERSION
    assert caught.value.data == {"supported": ["2026-12-05"], "requested": "1999-01-01"}


async def test_an_answer_that_differs_from_the_declaration_ends_the_module(
    start_module, tone: Declaration
):
    module = await start_module(dataclasses.replace(tone, version="9.9.9"))
    with pytest.raises(HandshakeMismatch):
        await module.initialize()
    assert module.ended is not None


async def test_lack_of_memory_is_reported_and_the_module_serves_again(
    start_module, tmp_path
):
    module = await start_module()
    await ready(module)
    with pytest.raises(ModuleError) as caught:
        await module.run(
            "speech_synthesis",
            {"text": "a", "behaviour": "out_of_memory"},
            outputs(tmp_path),
        )
    assert caught.value.code == ErrorCode.OUT_OF_MEMORY
    await module.ping()


async def test_prints_of_the_engine_do_not_reach_the_messages(start_module, tmp_path):
    module = await start_module()
    await ready(module)
    result = await module.run(
        "speech_synthesis",
        {"text": "a", "behaviour": "print", **QUICK},
        outputs(tmp_path),
    )
    assert result.files
    await module.ping()
    assert module.ended is None


async def test_a_crash_fails_the_request_and_leaves_no_process(
    start_module, tmp_path, alive
):
    module = await start_module()
    await ready(module)
    pids = module.job.process_ids()
    with pytest.raises(ModuleEnded):
        await module.run(
            "speech_synthesis", {"text": "a", "behaviour": "crash"}, outputs(tmp_path)
        )
    assert await all_ended(pids, alive, 5)
    with pytest.raises(ModuleEnded):
        await module.ping()


@pytest.mark.parametrize("behaviour", ["long_line", "not_json"])
async def test_a_broken_line_ends_the_module(
    start_module, tone: Declaration, tmp_path, alive, behaviour
):
    module = await start_module(
        dataclasses.replace(tone, start=("misbehave.py", behaviour))
    )
    await ready(module)
    pids = module.job.process_ids()
    with pytest.raises(ModuleEnded):
        await module.run("speech_synthesis", {"text": "a"}, outputs(tmp_path))
    assert await all_ended(pids, alive, 5)


async def test_shutdown_ends_a_module_that_does_not_exit(
    start_module, tone: Declaration, alive
):
    module = await start_module(
        dataclasses.replace(tone, start=("misbehave.py", "hang_on_shutdown"))
    )
    await ready(module)
    pids = module.job.process_ids()
    loop = asyncio.get_running_loop()
    started = loop.time()
    assert await module.shutdown(timeout=1) is False
    assert loop.time() - started < 3
    assert await all_ended(pids, alive, 5)


HOLDER = """
import asyncio, json, os, sys
from pathlib import Path
from nagiflow.modules import environment
from nagiflow.modules.declaration import read_declaration
from nagiflow.modules.process import ModuleProcess

async def main():
    folder = Path(sys.argv[1])
    module = await ModuleProcess.start(
        read_declaration(folder), environment.interpreter(folder), Path(sys.argv[2])
    )
    await module.initialize()
    print(json.dumps({"holder": os.getpid(), "pids": module.job.process_ids()}), flush=True)
    await asyncio.sleep(120)

asyncio.run(main())
"""


async def test_the_module_ends_when_the_backend_is_killed(
    tone_folder, tmp_path, alive, kill
):
    script = tmp_path / "holder.py"
    script.write_text(HOLDER, encoding="utf-8")
    holder = await asyncio.to_thread(
        subprocess.Popen,
        [sys.executable, str(script), str(tone_folder), str(tmp_path / "holder.log")],
        stdout=subprocess.PIPE,
        creationflags=CREATE_NO_WINDOW,
    )
    try:
        line = await asyncio.wait_for(asyncio.to_thread(holder.stdout.readline), 30)
        started = json.loads(line)
        assert all(alive(pid) for pid in started["pids"])
        kill(started["holder"])
        assert await all_ended(started["pids"], alive, 5)
    finally:
        holder.kill()
        holder.wait(10)
