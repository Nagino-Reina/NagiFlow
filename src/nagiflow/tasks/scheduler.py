"""The scheduler: which waiting task runs next, the modules it loads and
ends for them, and the states and progress events of tasks and subtasks."""

import asyncio
import errno
import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select

from nagiflow.modules.process import ModuleEnded
from nagiflow.modules.protocol import ErrorCode, ModuleError
from nagiflow.operations.settings import idle_module_period, queue_paused
from nagiflow.operations.work import Change, Notices, Work
from nagiflow.store import tables
from nagiflow.store.base import now
from nagiflow.store.startup import Store
from nagiflow.tasks import records
from nagiflow.tasks.constants import (
    FAILURES_IN_A_ROW,
    FREED_SHARE,
    ROUTINE_STOP_MARGIN,
    TASKS_WITHOUT_GRAPHICS_MEMORY,
    Timings,
)
from nagiflow.tasks.memory import (
    Budget,
    MemoryReadings,
    ModeNeed,
    NoReadings,
    budget_of,
    fits,
    sent_with_load,
    smallest_need,
    uses_graphics_memory,
)
from nagiflow.tasks.modules import (
    MODULE_MISSING,
    OTHER_TASK,
    QUEUE_PAUSED,
    ModuleHost,
    ModuleProcess,
    ModuleSpec,
    NoModules,
)

logger = logging.getLogger(__name__)

# The name under which the scheduler's own changes are made; they write no
# action and send no notice of a change.
OPERATION = "schedule"

Record = Callable[[Change], UUID | None]


class SubtaskError(Exception):
    """Raised by a routine to fail its subtask with a code and a message."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class SubtaskCancelled(Exception):
    """Raised by a routine that stopped because it was cancelled."""


class ModuleBusy(Exception):
    pass


@dataclass
class SubtaskRun:
    """What a routine is given to run one subtask."""

    store: Store
    task_id: UUID
    subtask_id: UUID
    ordinal: int
    project_id: UUID | None
    function: str | None
    input: Any
    # The loaded module of the task, for a task that names a function.
    module: ModuleProcess | None
    # Set when the task is cancelled; passed on to the module's `run`.
    cancel: asyncio.Event
    # Takes the parameters of a module's progress notification.
    progress: Callable[[dict[str, Any]], None]
    log: Callable[[str], None]


# Runs one subtask. The file of its result is in the data folder when it
# returns; what it returns writes the records of the result and gives the
# asset, inside the change that marks the subtask finished.
Routine = Callable[[SubtaskRun], Awaitable[Record | None]]


@dataclass
class Loaded:
    """A module whose process holds its models."""

    module: ModuleSpec
    process: ModuleProcess
    mode: str
    graphics_memory: int  # MiB, the figure held for the way of running.
    system_memory: int
    budget: int | None  # MiB of graphics memory it was given, when read.
    used_before: int | None  # The card's used memory before its `load`.
    alone: bool  # No other module was loaded since before its `load`.
    last_used: datetime
    task_id: UUID | None = None

    @property
    def idle_since(self) -> datetime | None:
        return None if self.task_id is not None else self.last_used


@dataclass(frozen=True)
class _Candidate:
    task_id: UUID
    operation: str
    kind: str
    function: str | None
    project_id: UUID | None
    module: ModuleSpec | None
    needs: tuple[ModeNeed, ...]
    forced: bool
    passed_over: bool

    @property
    def graphics(self) -> bool:
        return uses_graphics_memory(self.needs)


@dataclass
class _Running:
    work: _Candidate
    cancel: asyncio.Event
    cancel_reason: str | None = None
    runner: asyncio.Task[None] | None = None


@dataclass(frozen=True)
class _Snapshot:
    loaded: frozenset[str]
    graphics_loaded: bool
    busy: frozenset[str]
    graphics_running: bool
    side_running: int
    waits: dict[UUID, str]


@dataclass
class _Plan:
    starts: list[_Candidate] = field(default_factory=list)
    cancels: dict[UUID, str] = field(default_factory=dict)
    waits: dict[UUID, str] = field(default_factory=dict)
    idle_period: timedelta | None = None


@dataclass(frozen=True)
class _Begun:
    id: UUID
    ordinal: int
    input: Any


class _NoRoom(Exception):
    pass


_PAUSED = object()


def error_of(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message}


def module_error(exc: ModuleError) -> dict[str, str]:
    try:
        code = ErrorCode(exc.code).name.lower()
    except ValueError:
        code = str(exc.code)
    detail = exc.data.get("detail") if isinstance(exc.data, dict) else None
    message = f"{exc.message}: {detail}" if detail else exc.message
    return error_of(code, message)


def needs_of(session: Any, module: ModuleSpec) -> tuple[ModeNeed, ...]:
    """The needs of a module's ways of running: the figure measured on this
    computer where there is one, the declared figure otherwise."""
    measured = {
        row.mode: row
        for row in session.scalars(
            select(tables.ModuleMemory).where(
                tables.ModuleMemory.module_id == module.id
            )
        )
    }
    needs = []
    for mode in module.modes:
        row = measured.get(mode.name)
        needs.append(
            ModeNeed(
                mode.name,
                mode.graphics_memory
                if row is None or row.graphics_memory is None
                else row.graphics_memory,
                mode.system_memory
                if row is None or row.system_memory is None
                else row.system_memory,
            )
        )
    return tuple(needs)


def pick(
    ordered: Sequence[_Candidate],
    loaded: frozenset[str],
    budget: Callable[[], Budget],
    graphics_loaded: bool,
) -> _Candidate | None:
    """Which of the waiting tasks that can start runs next (04 section 4.2).
    A task passed over for longer than the limit counts as placed by the
    creator."""
    if not ordered:
        return None
    if ordered[0].forced:
        return ordered[0]
    free = []
    for candidate in ordered:
        if candidate.forced:
            break
        free.append(candidate)
    for candidate in free:
        if candidate.module is None or candidate.module.name in loaded:
            return candidate
    room = budget()
    for candidate in free:
        if fits(candidate.needs, room, others_loaded=graphics_loaded):
            return candidate
    return ordered[0]


class Scheduler:
    """Runs the waiting tasks. Its `modules` and `readings` are set before it
    starts; a kind of work registers its routine before its first task."""

    def __init__(
        self,
        modules: ModuleHost | None = None,
        readings: MemoryReadings | None = None,
        timings: Timings | None = None,
    ) -> None:
        self.modules: ModuleHost = modules or NoModules()
        self.readings: MemoryReadings = readings or NoReadings()
        self.timings = timings or Timings()
        # The loaded modules by name, for whoever shows them.
        self.loaded: dict[str, Loaded] = {}
        self._routines: dict[str, Routine] = {}
        self._store: Store | None = None
        self._notices: Notices | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._wake = asyncio.Event()
        self._main: asyncio.Task[None] | None = None
        self._running: dict[UUID, _Running] = {}
        self._early_cancels: dict[UUID, str | None] = {}
        self._waits: dict[UUID, str] = {}

    def register(self, kind: str, routine: Routine) -> None:
        self._routines[kind] = routine

    # What operations ask.

    def waits_for(self, task_id: UUID) -> str | None:
        """Why a waiting task cannot start, as the scheduler last found."""
        return self._waits.get(task_id)

    def wake(self) -> None:
        """Has the scheduler look at the queue now. From any thread."""
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._wake.set)

    def cancel(self, task_id: UUID, reason: str | None = None) -> None:
        """Cancels a running task. From any thread."""
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._cancel_now, task_id, reason)

    async def stop_module(self, name: str) -> None:
        """Ends an idle module to free its memory at once."""
        entry = self.loaded[name]
        if entry.task_id is not None:
            raise ModuleBusy(name)
        await self._end_module(entry, wait=False)

    # Starting and stopping.

    async def start(self, store: Store, notices: Notices | None = None) -> None:
        self._store = store
        self._notices = notices
        self._loop = asyncio.get_running_loop()
        self._wake = asyncio.Event()
        await asyncio.to_thread(self._recover)
        self._main = asyncio.create_task(self._look_forever())

    async def stop(self) -> None:
        """Stops without changing any row: what was running is found
        running by the next start, as after the process was ended."""
        tasks = [self._main] if self._main is not None else []
        tasks += [
            running.runner
            for running in self._running.values()
            if running.runner is not None
        ]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._main = None
        self._running.clear()
        for entry in list(self.loaded.values()):
            try:
                await self.modules.stop(entry.module)
            except Exception:
                logger.exception("Module %s did not stop", entry.module.name)
        self.loaded.clear()
        self._loop = None

    def _work(self) -> Work:
        assert self._store is not None
        return Work(self._store, self._notices, origin="backend")

    def _recover(self) -> None:
        with self._work() as work, work.change(OPERATION) as change:
            session = change.session
            for row in session.scalars(
                select(tables.Subtask).where(tables.Subtask.state == "running")
            ):
                row.state = "waiting"
                row.started_at = None
            for task in session.scalars(
                select(tables.Task).where(tables.Task.state == "running")
            ):
                task.state = "waiting"
            session.execute(
                delete(tables.ProgressEvent).where(
                    tables.ProgressEvent.task_id.in_(
                        select(tables.Task.id).where(
                            tables.Task.state.in_(records.ENDED)
                        )
                    )
                )
            )

    # Looking at the queue.

    async def _look_forever(self) -> None:
        while True:
            self._wake.clear()
            try:
                await self._look()
            except Exception:
                logger.exception("The scheduler failed while looking at the queue")
            try:
                async with asyncio.timeout(self.timings.look_every):
                    await self._wake.wait()
            except TimeoutError:
                pass

    async def _look(self) -> None:
        running = self._running.values()
        snapshot = _Snapshot(
            loaded=frozenset(self.loaded),
            graphics_loaded=any(e.graphics_memory > 0 for e in self.loaded.values()),
            busy=frozenset(
                r.work.module.name for r in running if r.work.module is not None
            ),
            graphics_running=any(r.work.graphics for r in running),
            side_running=sum(1 for r in running if not r.work.graphics),
            waits=dict(self._waits),
        )
        plan = await asyncio.to_thread(self._review, snapshot)
        self._waits = plan.waits
        for task_id, reason in plan.cancels.items():
            self._cancel_now(task_id, reason)
        for candidate in plan.starts:
            started = _Running(candidate, asyncio.Event())
            if candidate.task_id in self._early_cancels:
                started.cancel_reason = self._early_cancels.pop(candidate.task_id)
                started.cancel.set()
            self._running[candidate.task_id] = started
            started.runner = asyncio.create_task(self._run_task(started))
        if plan.idle_period is not None:
            await self._end_idle_modules(plan.idle_period)

    async def _end_idle_modules(
        self, period: timedelta, at: datetime | None = None
    ) -> None:
        at = at or now()
        for entry in list(self.loaded.values()):
            if entry.task_id is None and at - entry.last_used >= period:
                await self._end_module(entry, wait=False)

    def _review(self, snapshot: _Snapshot) -> _Plan:
        plan = _Plan()
        with self._work() as work, work.change(OPERATION) as change:
            session = change.session
            current = now()
            session.execute(
                delete(tables.ProgressEvent).where(
                    tables.ProgressEvent.task_id.in_(
                        select(tables.Task.id).where(
                            tables.Task.ended_at
                            < current - self.timings.progress_events_kept
                        )
                    )
                )
            )
            paused = queue_paused(session)
            plan.idle_period = idle_module_period(session)
            for task_id in session.scalars(
                select(tables.Task.id)
                .join(tables.Project, tables.Project.id == tables.Task.project_id)
                .where(
                    tables.Task.state == "running",
                    tables.Project.removed_at.is_not(None),
                )
            ):
                plan.cancels[task_id] = records.PROJECT_REMOVED

            waiting = session.scalars(
                select(tables.Task)
                .where(tables.Task.state == "waiting")
                .order_by(tables.Task.position, tables.Task.id)
            ).all()
            if not waiting:
                return plan
            ids = [task.id for task in waiting]
            removed = set(
                session.scalars(
                    select(tables.Project.id).where(
                        tables.Project.removed_at.is_not(None),
                        tables.Project.id.in_(
                            {task.project_id for task in waiting if task.project_id}
                        ),
                    )
                )
            )
            awaited: dict[UUID, list[str]] = {}
            for task_id, state in session.execute(
                select(tables.TaskDependency.task_id, tables.Task.state)
                .join(tables.Task, tables.Task.id == tables.TaskDependency.depends_on)
                .where(tables.TaskDependency.task_id.in_(ids))
            ):
                awaited.setdefault(task_id, []).append(state)

            rows: dict[UUID, tables.Task] = {}
            candidates: list[_Candidate] = []
            for task in waiting:
                states = awaited.get(task.id, [])
                if task.project_id in removed:
                    records.cancel_waiting(change, task, records.PROJECT_REMOVED)
                    continue
                if "failed" in states:
                    records.cancel_waiting(change, task, records.OTHER_TASK_FAILED)
                    continue
                if "cancelled" in states:
                    records.cancel_waiting(change, task, records.OTHER_TASK_CANCELLED)
                    continue
                waits = None
                module = None
                needs: tuple[ModeNeed, ...] = ()
                if any(state != "finished" for state in states):
                    waits = OTHER_TASK
                elif task.function is not None:
                    choice = self.modules.choose(session, task)
                    if choice.module is None:
                        waits = choice.waits_for or MODULE_MISSING
                    else:
                        module = choice.module
                        needs = needs_of(session, module)
                if waits is None and paused:
                    waits = QUEUE_PAUSED
                if waits != snapshot.waits.get(task.id):
                    records.announce(change, task, reason=waits)
                if waits is not None:
                    plan.waits[task.id] = waits
                    continue
                passed = task.passed_over_since
                rows[task.id] = task
                candidates.append(
                    _Candidate(
                        task_id=task.id,
                        operation=task.operation,
                        kind=task.kind,
                        function=task.function,
                        project_id=task.project_id,
                        module=module,
                        needs=needs,
                        forced=task.placed_by_creator
                        or (
                            passed is not None
                            and current - passed >= self.timings.passed_over_limit
                        ),
                        passed_over=passed is not None,
                    )
                )

            room: list[Budget] = []

            def budget() -> Budget:
                if not room:
                    room.append(budget_of(self.readings))
                return room[0]

            def take(chosen: _Candidate, ordered: Sequence[_Candidate]) -> None:
                for earlier in ordered:
                    if earlier is chosen:
                        break
                    if not earlier.passed_over:
                        rows[earlier.task_id].passed_over_since = current
                task = rows[chosen.task_id]
                task.state = "running"
                task.started_at = current
                task.ended_at = None
                task.passed_over_since = None
                if chosen.module is not None:
                    task.module_id = chosen.module.id
                records.announce(change, task)
                plan.starts.append(chosen)

            if not snapshot.graphics_running:
                lane = [c for c in candidates if c.graphics]
                chosen = pick(lane, snapshot.loaded, budget, snapshot.graphics_loaded)
                if chosen is not None:
                    take(chosen, lane)
            busy = set(snapshot.busy)
            slots = TASKS_WITHOUT_GRAPHICS_MEMORY - snapshot.side_running
            while slots > 0:
                lane = [
                    c
                    for c in candidates
                    if not c.graphics
                    and c not in plan.starts
                    and (c.module is None or c.module.name not in busy)
                ]
                chosen = pick(lane, snapshot.loaded, budget, snapshot.graphics_loaded)
                if chosen is None:
                    break
                take(chosen, lane)
                if chosen.module is not None:
                    busy.add(chosen.module.name)
                slots -= 1
        return plan

    def _cancel_now(self, task_id: UUID, reason: str | None) -> None:
        running = self._running.get(task_id)
        if running is None:
            # Taken in the look that is under way; its runner finds this.
            self._early_cancels[task_id] = reason
        elif not running.cancel.is_set():
            running.cancel_reason = reason
            running.cancel.set()

    # Running one task.

    async def _run_task(self, running: _Running) -> None:
        work = running.work
        entry: Loaded | None = None
        try:
            stop: tuple[str, dict[str, str] | None] | None = None
            routine = self._routines.get(work.kind)
            if routine is None:
                message = f"No routine is registered for the kind {work.kind}"
                stop = (records.UNKNOWN_KIND, error_of(records.UNKNOWN_KIND, message))
            loaded_before = False
            restarted = False
            failures = 0
            while stop is None and routine is not None and not running.cancel.is_set():
                if work.module is not None and (
                    entry is None or entry.process.ended is not None
                ):
                    if entry is not None:
                        await self._forget(entry)
                        entry = None
                    if loaded_before and restarted:
                        stop = (records.MODULE_FAILED, None)
                        break
                    restarted = loaded_before
                    try:
                        entry = await self._acquire(running)
                    except _NoRoom as exc:
                        stop = (
                            records.INSUFFICIENT_MEMORY,
                            error_of(records.INSUFFICIENT_MEMORY, str(exc)),
                        )
                        break
                    # Whatever kept the module from loading is the reason
                    # the task shows.
                    except Exception as exc:  # noqa: BLE001
                        logger.warning(
                            "Module %s could not be loaded: %s", work.module.name, exc
                        )
                        text = str(exc) or type(exc).__name__
                        stop = (
                            records.MODULE_FAILED,
                            error_of(records.MODULE_FAILED, text),
                        )
                        break
                    loaded_before = True
                begun = await asyncio.to_thread(self._begin_subtask, work)
                if begun is None:
                    break
                if begun is _PAUSED:
                    await self._sleep_unless_cancelled(running)
                    continue
                assert isinstance(begun, _Begun)
                state = await self._run_subtask(running, routine, entry, begun)
                if state == "failed":
                    failures += 1
                    if failures >= FAILURES_IN_A_ROW:
                        stop = (records.FAILURES_IN_A_ROW, None)
                elif state == "finished":
                    failures = 0
            await asyncio.to_thread(self._end_task, running, stop)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("The task %s could not be run", work.task_id)
            failed = (
                "internal_error",
                error_of("internal_error", "The backend failed while running the task"),
            )
            try:
                await asyncio.to_thread(self._end_task, running, failed)
            except Exception:
                logger.exception("The task %s could not be ended", work.task_id)
        finally:
            if entry is not None and self.loaded.get(entry.module.name) is entry:
                entry.task_id = None
                entry.last_used = now()
                self._modules_changed()
            if self._running.get(work.task_id) is running:
                del self._running[work.task_id]
            self._wake.set()

    async def _sleep_unless_cancelled(self, running: _Running) -> None:
        try:
            async with asyncio.timeout(self.timings.look_every):
                await running.cancel.wait()
        except TimeoutError:
            pass

    def _begin_subtask(self, work: _Candidate) -> object:
        with self._work() as worker, worker.change(OPERATION) as change:
            session = change.session
            if queue_paused(session):
                return _PAUSED
            row = session.scalars(
                select(tables.Subtask)
                .where(
                    tables.Subtask.task_id == work.task_id,
                    tables.Subtask.state == "waiting",
                )
                .order_by(tables.Subtask.ordinal)
                .limit(1)
            ).first()
            if row is None:
                return None
            row.state = "running"
            row.attempts += 1
            row.started_at = now()
            row.ended_at = None
            row.error = None
            return _Begun(row.id, row.ordinal, row.input)

    def _end_subtask(
        self,
        work: _Candidate,
        subtask_id: UUID,
        state: str,
        error: dict[str, str] | None = None,
        record: Record | None = None,
    ) -> None:
        # A result is written under the name of the operation that created
        # the task, which its notices of a change then carry.
        with self._work() as worker, worker.change(work.operation) as change:
            session = change.session
            row = session.get(tables.Subtask, subtask_id)
            task = session.get(tables.Task, work.task_id)
            assert row is not None and task is not None
            if record is not None:
                row.asset_id = record(change)
            row.state = state
            row.error = error
            row.ended_at = now()
            more: dict[str, Any] = {"subtask_id": row.id}
            if error is not None:
                more["error"] = error
            records.announce(change, task, **more)

    def _end_task(
        self, running: _Running, stop: tuple[str, dict[str, str] | None] | None
    ) -> None:
        with self._work() as worker, worker.change(OPERATION) as change:
            session = change.session
            task = session.get(tables.Task, running.work.task_id)
            assert task is not None
            if stop is not None and stop[1] is not None:
                first = session.scalars(
                    select(tables.Subtask)
                    .where(
                        tables.Subtask.task_id == task.id,
                        tables.Subtask.state == "waiting",
                    )
                    .order_by(tables.Subtask.ordinal)
                    .limit(1)
                ).first()
                if first is not None:
                    first.state = "failed"
                    first.error = stop[1]
                    first.ended_at = now()
            if stop is not None or running.cancel.is_set():
                session.flush()
                records.end_subtasks_not_run(session, task.id)
            session.flush()
            states = set(
                session.scalars(
                    select(tables.Subtask.state)
                    .where(tables.Subtask.task_id == task.id)
                    .distinct()
                )
            )
            if stop is not None:
                task.state = "failed"
                task.reason = stop[0]
            elif "cancelled" in states:
                task.state = "cancelled"
                task.reason = running.cancel_reason
            elif "failed" in states:
                task.state = "failed"
                task.reason = None
            else:
                task.state = "finished"
                task.reason = None
            task.ended_at = now()
            records.announce(change, task)

    def _write_event(
        self, task_id: UUID, subtask_id: UUID, kind: str, payload: dict[str, Any]
    ) -> None:
        with self._work() as worker, worker.change(OPERATION) as change:
            change.progress(task_id, kind, payload, subtask_id)

    def _count_attempt(self, subtask_id: UUID) -> None:
        with self._work() as worker, worker.change(OPERATION) as change:
            row = change.session.get(tables.Subtask, subtask_id)
            assert row is not None
            row.attempts += 1

    async def _run_subtask(
        self, running: _Running, routine: Routine, entry: Loaded | None, begun: _Begun
    ) -> str:
        """Runs one subtask to its end and returns the state it ended in."""
        assert self._store is not None and self._loop is not None
        work = running.work
        loop = self._loop
        # Each event is written after the one before it, and all of them
        # before the event that reports the end of the subtask.
        written: list[asyncio.Task[None]] = []
        last_step = [-self.timings.step_event_every]

        def write(kind: str, payload: dict[str, Any]) -> None:
            previous = written[-1] if written else None

            async def after() -> None:
                if previous is not None:
                    await asyncio.gather(previous, return_exceptions=True)
                await asyncio.to_thread(
                    self._write_event, work.task_id, begun.id, kind, payload
                )

            written.append(loop.create_task(after()))

        def log(text: str) -> None:
            write("log", {"text": text})

        def progress(sent: dict[str, Any]) -> None:
            message = sent.get("message")
            if isinstance(message, str) and message:
                log(message)
            if loop.time() - last_step[0] < self.timings.step_event_every:
                return
            last_step[0] = loop.time()
            payload = {"ordinal": begun.ordinal}
            for member in ("progress", "total", "section", "sections"):
                payload[member] = sent.get(member)
            write("step", payload)
            if entry is not None:
                self._measure(entry)

        run = SubtaskRun(
            store=self._store,
            task_id=work.task_id,
            subtask_id=begun.id,
            ordinal=begun.ordinal,
            project_id=work.project_id,
            function=work.function,
            input=begun.input,
            module=None if entry is None else entry.process,
            cancel=running.cancel,
            progress=progress,
            log=log,
        )
        retried = False
        while True:
            record: Record | None = None
            error: dict[str, str] | None = None
            try:
                record = await self._await_routine(running, routine(run))
            except ModuleError as exc:
                if (
                    exc.code == ErrorCode.OUT_OF_MEMORY
                    and entry is not None
                    and not retried
                    and not running.cancel.is_set()
                ):
                    retried = True
                    await self._after_out_of_memory(entry)
                    await asyncio.to_thread(self._count_attempt, begun.id)
                    continue
                error = module_error(exc)
            except ModuleEnded as exc:
                text = str(exc)
                last = self.modules.last_log(work.module) if work.module else None
                error = error_of("module_ended", f"{text}\n{last}" if last else text)
            except SubtaskError as exc:
                error = error_of(exc.code, exc.message)
            except SubtaskCancelled:
                error = error_of("cancelled", "The subtask was cancelled")
            except OSError as exc:
                code = (
                    "insufficient_storage"
                    if exc.errno == errno.ENOSPC
                    else "internal_error"
                )
                error = error_of(code, str(exc))
            except Exception as exc:
                logger.exception("The subtask %s failed", begun.id)
                error = error_of("internal_error", f"{type(exc).__name__}: {exc}")
            break

        await asyncio.gather(*written, return_exceptions=True)
        if entry is not None and entry.process.ended is None:
            self._measure(entry)
        if error is None:
            try:
                await asyncio.to_thread(
                    self._end_subtask, work, begun.id, "finished", None, record
                )
            except Exception as exc:
                logger.exception("The result of the subtask %s was not kept", begun.id)
                error = error_of("internal_error", f"{type(exc).__name__}: {exc}")
            else:
                return "finished"
        # Whatever a routine answers after a cancellation, short of a
        # result, the creator asked for the subtask to stop.
        if running.cancel.is_set():
            await asyncio.to_thread(self._end_subtask, work, begun.id, "cancelled")
            return "cancelled"
        await asyncio.to_thread(self._end_subtask, work, begun.id, "failed", error)
        return "failed"

    async def _await_routine(
        self, running: _Running, started: Awaitable[Record | None]
    ) -> Record | None:
        """Waits for a routine. One that has not ended in the time allowed
        after a cancellation is abandoned."""
        routine = asyncio.ensure_future(started)
        cancelled = asyncio.ensure_future(running.cancel.wait())
        try:
            await asyncio.wait(
                {routine, cancelled}, return_when=asyncio.FIRST_COMPLETED
            )
            if not routine.done():
                module = running.work.module
                limit = (
                    (0.0 if module is None else module.longest_step)
                    + self.timings.cancel_margin
                    + ROUTINE_STOP_MARGIN
                )
                await asyncio.wait({routine}, timeout=limit)
                if not routine.done():
                    routine.cancel()
                    await asyncio.gather(routine, return_exceptions=True)
                    raise SubtaskCancelled
            return routine.result()
        except asyncio.CancelledError:
            routine.cancel()
            raise
        finally:
            cancelled.cancel()

    # Modules and their memory.

    def _modules_changed(self) -> None:
        if self._notices is not None:
            self._notices.send_changed(OPERATION, "modules", None)

    async def _acquire(self, running: _Running) -> Loaded:
        """The loaded module of a task, loaded now unless it is, after idle
        modules were ended for as long as it did not fit."""
        module = running.work.module
        assert module is not None
        needs = running.work.needs
        entry = self.loaded.get(module.name)
        if entry is not None and entry.process.ended is not None:
            await self._forget(entry)
            entry = None
        if entry is None:
            entry = await self._load(module, needs)
        entry.task_id = running.work.task_id
        self._modules_changed()
        return entry

    def _graphics_loaded(self) -> bool:
        return any(entry.graphics_memory > 0 for entry in self.loaded.values())

    async def _load(self, module: ModuleSpec, needs: Sequence[ModeNeed]) -> Loaded:
        again = True
        while True:
            budget = budget_of(self.readings)
            while not fits(needs, budget, others_loaded=self._graphics_loaded()):
                if not await self._end_idle_longest():
                    least = smallest_need(needs)
                    raise _NoRoom(
                        f"The module {module.name} needs {least.graphics_memory} MiB"
                        f" of graphics memory and {least.system_memory} MiB of"
                        f" system memory; with every other module ended,"
                        f" {budget.describe()}"
                    )
                budget = budget_of(self.readings)
            used_before = self.readings.graphics_used()
            alone = not self.loaded
            graphics, system = sent_with_load(needs, budget)
            try:
                started = await self.modules.load(module, graphics, system)
            except ModuleError as exc:
                if exc.code != ErrorCode.OUT_OF_MEMORY or not again:
                    raise
                # Once more with the other modules ended.
                again = False
                while await self._end_idle_longest():
                    pass
                continue
            break
        need = next((n for n in needs if n.name == started.mode), smallest_need(needs))
        for other in self.loaded.values():
            other.alone = False
        entry = Loaded(
            module=module,
            process=started.process,
            mode=started.mode,
            graphics_memory=need.graphics_memory,
            system_memory=need.system_memory,
            budget=budget.graphics_memory,
            used_before=used_before,
            alone=alone,
            last_used=now(),
        )
        self.loaded[module.name] = entry
        return entry

    async def _end_idle_longest(self) -> bool:
        """Ends the idle module used longest ago; false when none is idle."""
        idle = [entry for entry in self.loaded.values() if entry.task_id is None]
        if not idle:
            return False
        await self._end_module(min(idle, key=lambda entry: entry.last_used), wait=True)
        return True

    async def _forget(self, entry: Loaded) -> None:
        """Drops a module whose process has ended by itself."""
        if self.loaded.get(entry.module.name) is entry:
            del self.loaded[entry.module.name]
        try:
            await self.modules.stop(entry.module)
        except Exception:
            logger.exception("Module %s did not stop", entry.module.name)
        self._modules_changed()

    async def _end_module(self, entry: Loaded, *, wait: bool) -> None:
        """Ends a module, then waits for the card to show its memory as
        free, since the figure lags."""
        before = self.readings.graphics_free() if wait else None
        await self._forget(entry)
        if before is None or entry.graphics_memory <= 0:
            return
        assert self._loop is not None
        deadline = self._loop.time() + self.timings.freed_memory_wait
        while self._loop.time() < deadline:
            free = self.readings.graphics_free()
            if free is None or free - before >= FREED_SHARE * entry.graphics_memory:
                return
            await asyncio.sleep(self.timings.freed_memory_read_every)

    def _measure(self, entry: Loaded) -> None:
        """Keeps the rise of the card's used memory since before the
        module's `load` as its figure when it exceeds the one held. It is
        the module's alone only while no other module is loaded."""
        if not entry.alone or len(self.loaded) != 1 or entry.used_before is None:
            return
        used = self.readings.graphics_used()
        if used is None or used - entry.used_before <= entry.graphics_memory:
            return
        self._raise_figure(entry, used - entry.used_before)

    def _raise_figure(self, entry: Loaded, graphics_memory: int) -> None:
        entry.graphics_memory = graphics_memory
        assert self._loop is not None
        keeping = self._loop.run_in_executor(
            None, self._keep_measured, entry.module.id, entry.mode, graphics_memory
        )
        keeping.add_done_callback(_log_failure)

    def _keep_measured(self, module_id: UUID, mode: str, graphics_memory: int) -> None:
        with self._work() as worker, worker.change(OPERATION) as change:
            row = change.session.get(tables.ModuleMemory, (module_id, mode))
            if row is None:
                row = tables.ModuleMemory(module_id=module_id, mode=mode)
                change.session.add(row)
            if row.graphics_memory is None or row.graphics_memory < graphics_memory:
                row.graphics_memory = graphics_memory
                row.measured_at = now()

    async def _after_out_of_memory(self, entry: Loaded) -> None:
        """A module that ran out of memory inside its budget needs more than
        its figure says: the figure becomes what it was given, and the
        other modules are ended before the subtask runs once more."""
        for other in list(self.loaded.values()):
            if other is not entry and other.task_id is None:
                await self._end_module(other, wait=True)
        if entry.budget is not None and entry.budget > entry.graphics_memory:
            self._raise_figure(entry, entry.budget)


def _log_failure(done: asyncio.Future[None]) -> None:
    if not done.cancelled() and done.exception() is not None:
        logger.error("A measured figure was not kept", exc_info=done.exception())
