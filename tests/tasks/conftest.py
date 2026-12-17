import asyncio
import threading
from collections.abc import AsyncIterator, Callable, Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import select

from nagiflow.operations.work import Work
from nagiflow.store import tables
from nagiflow.store.startup import Store, open_store
from nagiflow.tasks import records
from nagiflow.tasks.constants import Timings
from nagiflow.tasks.scheduler import Scheduler

FAST = Timings(
    look_every=0.02,
    freed_memory_wait=0.2,
    freed_memory_read_every=0.01,
    passed_over_limit=timedelta(minutes=10),
    cancel_margin=0.05,
    step_event_every=0.0,
)


class Sent:
    """Collects what would go to the event stream."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.progress: list[tuple[int, dict[str, Any]]] = []
        self.changed: list[tuple[str, str, str | None]] = []

    def send_changed(
        self, operation: str, resource: str, id: str | None = None
    ) -> None:
        with self.lock:
            self.changed.append((operation, resource, id))

    def send_progress(self, id: int, data: dict[str, Any]) -> None:
        with self.lock:
            self.progress.append((id, data))


class Bench:
    """A data folder with a scheduler that can be stopped and started
    again, as the backend is."""

    def __init__(self, store: Store, play: Any) -> None:
        self.store = store
        self.play = play
        self.sent = Sent()
        self.scheduler: Scheduler | None = None

    async def start(
        self, modules: Any = None, readings: Any = None, **timings: Any
    ) -> Scheduler:
        times = Timings(**(FAST.__dict__ | timings))
        self.scheduler = Scheduler(modules, readings, times)
        self.scheduler.register("play", self.play.routine)
        await self.scheduler.start(self.store, self.sent)
        return self.scheduler

    async def stop(self) -> None:
        if self.scheduler is not None:
            await self.scheduler.stop()
            self.scheduler = None

    def work(self) -> Work:
        return Work(self.store, self.sent)

    def add(
        self,
        *subtasks: str | dict[str, Any],
        function: str | None = None,
        project_id: UUID | None = None,
        depends_on: Sequence[UUID] = (),
        kind: str = "play",
    ) -> UUID:
        """A task whose subtasks are named, or given as their whole input."""
        inputs = [
            {"name": subtask} if isinstance(subtask, str) else subtask
            for subtask in subtasks
        ]
        with self.work() as work, work.change("start_play") as change:
            task = records.create_task(
                change,
                kind=kind,
                summary={"resource": "plays", "items": [], "count": 0},
                subtasks=[records.NewSubtask(input) for input in inputs],
                project_id=project_id,
                function=function,
                depends_on=depends_on,
            )
            id = task.id
        if self.scheduler is not None:
            self.scheduler.wake()
        return id

    def task(self, id: UUID) -> tables.Task:
        with self.work() as work:
            row = work.session.get(tables.Task, id)
            assert row is not None
            work.session.expunge(row)
            return row

    def state(self, id: UUID) -> str:
        return self.task(id).state

    def subtasks(self, id: UUID) -> list[tables.Subtask]:
        with self.work() as work:
            rows = list(
                work.session.scalars(
                    select(tables.Subtask)
                    .where(tables.Subtask.task_id == id)
                    .order_by(tables.Subtask.ordinal)
                )
            )
            work.session.expunge_all()
            return rows

    def states(self, id: UUID) -> list[str]:
        return [row.state for row in self.subtasks(id)]

    def events(self, id: UUID, kind: str | None = None) -> list[dict[str, Any]]:
        with self.sent.lock:
            sent = list(self.sent.progress)
        assert [number for number, _ in sent] == sorted(number for number, _ in sent)
        return [
            data["payload"]
            for _, data in sent
            if data["task_id"] == str(id) and kind in (None, data["kind"])
        ]

    async def until(self, condition: Callable[[], Any], timeout: float = 5) -> None:
        async with asyncio.timeout(timeout):
            while not condition():
                await asyncio.sleep(0.01)

    async def ended(self, id: UUID, state: str) -> None:
        await self.until(lambda: self.state(id) in records.ENDED)
        assert self.state(id) == state


@pytest.fixture
async def bench(tmp_path: Path, play: Any) -> AsyncIterator[Bench]:
    store = open_store(tmp_path / "data")
    bench = Bench(store, play)
    try:
        yield bench
    finally:
        await bench.stop()
        store.close()
