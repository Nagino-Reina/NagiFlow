"""What the tests of tasks share: a kind of work that exists only in tests,
and stand-ins for the graphics card and for the modules."""

import asyncio
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from nagiflow.modules.process import ModuleEnded, RunResult
from nagiflow.modules.protocol import ErrorCode, ModuleError
from nagiflow.operations.work import Change, Work
from nagiflow.store import tables
from nagiflow.store.startup import Store
from nagiflow.tasks.memory import ModeNeed
from nagiflow.tasks.modules import ModuleChoice, ModuleSpec, Started
from nagiflow.tasks.scheduler import (
    Record,
    SubtaskCancelled,
    SubtaskError,
    SubtaskRun,
)

PLAY = "play"


class Play:
    """The kind of work of the tests. The input of a subtask is an object
    with `name` and `do`, which says how the subtask behaves."""

    def __init__(self) -> None:
        self.ran: list[str] = []
        self.failing: set[str] = set()
        self.gates: dict[str, threading.Event] = {}
        self.troubled: set[str] = set()

    def gate(self, name: str) -> threading.Event:
        return self.gates.setdefault(name, threading.Event())

    def running(self, name: str) -> bool:
        return name in self.ran and not self.gate(name).is_set()

    async def routine(self, run: SubtaskRun) -> Record | None:
        name = run.input["name"]
        do = run.input.get("do", "ok")
        self.ran.append(name)
        if do == "block":
            while not self.gate(name).is_set():
                if run.cancel.is_set():
                    raise SubtaskCancelled
                await asyncio.sleep(0.005)
        elif do == "finish_late":
            # Finishes although it was cancelled meanwhile.
            while not self.gate(name).is_set():
                await asyncio.sleep(0.005)
        elif do == "deaf":
            await asyncio.Event().wait()
        elif do == "steps":
            for step in range(1, 4):
                run.progress({"progress": step, "total": 3, "message": f"step {step}"})
                await asyncio.sleep(run.input.get("pause", 0))
            run.log("done")
        elif do == "out_of_memory":
            if name not in self.troubled or run.input.get("always"):
                self.troubled.add(name)
                raise ModuleError(ErrorCode.OUT_OF_MEMORY, "out of memory")
        elif do == "module_ends":
            if name not in self.troubled or run.input.get("always"):
                self.troubled.add(name)
                assert run.module is not None
                run.module.ended = "the module closed its standard output"  # type: ignore[misc]
                raise ModuleEnded("the module closed its standard output")
        elif do == "engine_fails":
            raise ModuleError(
                ErrorCode.ENGINE_FAILED, "the engine failed", {"detail": "no voice"}
            )
        elif do == "disk_full":
            raise OSError(28, "No space left on device")
        if do == "fail" or name in self.failing:
            raise SubtaskError("bad_input", f"{name} cannot be done")
        if do == "no_result":
            return None

        def record(change: Change) -> UUID:
            if do == "bad_record":
                change.session.add(
                    tables.Asset(name="lost", kind="text", held_as="records")
                )
                change.session.flush()
            asset = tables.Asset(
                name=name, kind="text", held_as="records", scope="global"
            )
            change.session.add(asset)
            change.session.flush()
            return asset.id

        return record


class FakeReadings:
    """A graphics card of 8 GiB whose used memory is what other programs
    hold and what the loaded stand-in modules hold."""

    def __init__(self) -> None:
        self.total = 8192
        self.other = 0
        self.held: dict[str, int] = {}
        self.readable = True
        self.system: int | None = 32768

    def graphics_used(self) -> int | None:
        if not self.readable:
            return None
        return self.other + sum(self.held.values())

    def graphics_free(self) -> int | None:
        used = self.graphics_used()
        return None if used is None else self.total - used

    def system_available(self) -> int | None:
        return self.system


class FakeProcess:
    def __init__(self) -> None:
        self.ended: str | None = None

    async def run(
        self,
        function: str,
        parameters: dict[str, Any],
        output_folder: Path,
        *,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
        cancel: asyncio.Event | None = None,
    ) -> RunResult:
        raise NotImplementedError


class FakeModules:
    """Modules that hold memory on the stand-in card without a process."""

    def __init__(self, readings: FakeReadings) -> None:
        self.readings = readings
        self.by_function: dict[str, ModuleSpec | str] = {}
        self.known: dict[UUID, ModuleSpec] = {}
        # What a module really takes, where it differs from its figure.
        self.takes: dict[str, int] = {}
        self.load_errors: dict[str, list[Exception]] = {}
        self.logs: dict[str, str] = {}
        self.loads: list[tuple[str, int, int]] = []
        self.stops: list[str] = []

    def choose(self, session: Session, task: tables.Task) -> ModuleChoice:
        if task.module_id is not None:
            return ModuleChoice(self.known[task.module_id])
        assert task.function is not None
        found = self.by_function.get(task.function)
        if found is None or isinstance(found, str):
            return ModuleChoice(waits_for=found)
        return ModuleChoice(found)

    async def load(
        self, module: ModuleSpec, graphics_memory: int, system_memory: int
    ) -> Started:
        self.loads.append((module.name, graphics_memory, system_memory))
        errors = self.load_errors.get(module.name)
        if errors:
            raise errors.pop(0)
        mode = next(
            (m for m in module.modes if m.graphics_memory <= graphics_memory), None
        )
        if mode is None:
            raise ModuleError(ErrorCode.OUT_OF_MEMORY, "no way of running fits")
        self.readings.held[module.name] = self.takes.get(
            module.name, mode.graphics_memory
        )
        return Started(FakeProcess(), mode.name)

    async def stop(self, module: ModuleSpec) -> None:
        self.stops.append(module.name)
        self.readings.held.pop(module.name, None)

    def last_log(self, module: ModuleSpec) -> str | None:
        return self.logs.get(module.name)


def add_module(
    store: Store,
    modules: FakeModules,
    name: str,
    function: str,
    *modes: tuple[str, int, int],
    longest_step: float = 0.0,
) -> ModuleSpec:
    """A module with its row, offered for a function."""
    with Work(store) as work, work.change("scan_modules") as change:
        licence = tables.Licence(spdx_id="MIT", entered_by="module")
        change.session.add(licence)
        change.session.flush()
        row = tables.Module(
            name=name,
            version="1.0.0",
            folder=f"modules/{name}",
            licence_id=licence.id,
            protocol_version="2026-12-05",
            declaration_sha256="0" * 64,
        )
        change.session.add(row)
        change.session.flush()
        spec = ModuleSpec(
            row.id, name, tuple(ModeNeed(*mode) for mode in modes), longest_step
        )
    modules.by_function[function] = spec
    modules.known[spec.id] = spec
    return spec


@pytest.fixture
def play() -> Play:
    return Play()


@pytest.fixture
def readings() -> FakeReadings:
    return FakeReadings()


@pytest.fixture
def modules(readings: FakeReadings) -> FakeModules:
    return FakeModules(readings)


@pytest.fixture
def module_adder() -> Callable[..., ModuleSpec]:
    return add_module
