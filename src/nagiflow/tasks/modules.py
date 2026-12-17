"""What the scheduler asks of whoever knows the installed modules: which
module runs a task, and starting and ending its process."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from nagiflow.modules.process import RunResult
from nagiflow.store import tables
from nagiflow.tasks.memory import ModeNeed

# Why a waiting task cannot start (`waits_for` of a task).
MODULE_NOT_INSTALLED = "module_not_installed"
MODULE_NEEDS_SETTING = "module_needs_setting"
MODULE_NOT_USABLE = "module_not_usable"
MODULE_MISSING = "module_missing"
OTHER_TASK = "other_task"
QUEUE_PAUSED = "queue_paused"


@dataclass(frozen=True)
class ModuleSpec:
    """A module as the scheduler sees it."""

    id: UUID  # Of its row in `module`.
    name: str
    modes: tuple[ModeNeed, ...]  # As declared.
    longest_step: float  # Seconds.


@dataclass(frozen=True)
class ModuleChoice:
    """The module that runs a task, or the reason the task has to wait."""

    module: ModuleSpec | None = None
    waits_for: str | None = None


class ModuleProcess(Protocol):
    """A started module, as `nagiflow.modules.process.ModuleProcess` is."""

    @property
    def ended(self) -> str | None: ...

    async def run(
        self,
        function: str,
        parameters: dict[str, Any],
        output_folder: Path,
        *,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
        cancel: asyncio.Event | None = None,
    ) -> RunResult: ...


@dataclass(frozen=True)
class Started:
    process: ModuleProcess
    mode: str  # The way of running the module chose in `load`.


class ModuleHost(Protocol):
    def choose(self, session: Session, task: tables.Task) -> ModuleChoice:
        """The module for a task that names a function: the one of
        `task.module_id` when it was chosen before, otherwise the one the
        defaults give. Called from a worker thread."""
        ...

    async def load(
        self, module: ModuleSpec, graphics_memory: int, system_memory: int
    ) -> Started:
        """Starts the module's process, initializes it and sends `load` with
        the budget in MiB. Raises what the module answered or why it ended."""
        ...

    async def stop(self, module: ModuleSpec) -> None:
        """Ends the module's process, also one that has ended by itself."""
        ...

    def last_log(self, module: ModuleSpec) -> str | None:
        """The last lines the module wrote to its log, for the reason of a
        subtask that failed because the process ended."""
        ...


class NoModules:
    """The host of a backend that knows no module: every task that names a
    function waits."""

    def choose(self, session: Session, task: tables.Task) -> ModuleChoice:
        return ModuleChoice(waits_for=MODULE_NOT_INSTALLED)

    async def load(
        self, module: ModuleSpec, graphics_memory: int, system_memory: int
    ) -> Started:
        raise RuntimeError("no module can be started")

    async def stop(self, module: ModuleSpec) -> None:
        pass

    def last_log(self, module: ModuleSpec) -> str | None:
        return None
