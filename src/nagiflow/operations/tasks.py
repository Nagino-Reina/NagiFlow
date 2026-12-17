"""Tasks: reading the list, cancelling, trying again, moving and clearing."""

from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, model_validator
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from nagiflow.api.problems import ProblemError
from nagiflow.operations.paging import (
    Page,
    decode_page_token,
    encode_page_token,
)
from nagiflow.operations.records import conflict, not_found
from nagiflow.operations.work import Change
from nagiflow.store import tables
from nagiflow.store.base import now
from nagiflow.tasks import records

TaskState = Literal["waiting", "running", "finished", "cancelled", "failed"]
WaitsFor = Literal[
    "module_not_installed",
    "module_needs_setting",
    "module_not_usable",
    "module_missing",
    "other_task",
    "queue_paused",
]
MoveTo = Literal["first", "up", "down"]

# Gives the reason a waiting task cannot start, as the scheduler found it.
Waits = Callable[[UUID], str | None]


class Task(BaseModel):
    id: UUID
    project_id: UUID | None
    operation: str
    kind: str
    function: str | None
    module_id: UUID | None
    summary: dict[str, Any]
    state: TaskState
    reason: str | None
    position: int
    placed_by_creator: bool
    passed_over_since: datetime | None
    cleared_at: datetime | None
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    project_name: str | None
    module_name: str | None
    done: int
    failed: int
    total: int
    waits_for: WaitsFor | None


class SubtaskFailure(BaseModel):
    code: str
    message: str


class Subtask(BaseModel):
    id: UUID
    task_id: UUID
    ordinal: int
    segment_id: UUID | None
    state: TaskState
    attempts: int
    asset_id: UUID | None
    error: SubtaskFailure | None
    started_at: datetime | None
    ended_at: datetime | None


class Move(BaseModel):
    to: MoveTo


class Clearing(BaseModel):
    ids: list[UUID] | None = None
    ended: bool = False

    @model_validator(mode="after")
    def one_of_the_two(self) -> Self:
        if (self.ids is None) == (not self.ended):
            raise ValueError("give either ids or ended set to true")
        return self


class Cleared(BaseModel):
    cleared: int


def task_ended(id: UUID) -> Exception:
    return conflict("task_ended", "Task has ended", f"The task {id} has ended")


def task_not_ended(id: UUID) -> Exception:
    return conflict(
        "task_not_ended", "Task has not ended", f"The task {id} waits or runs"
    )


def find_task(session: Session, id: UUID) -> tables.Task:
    row = session.get(tables.Task, id)
    if row is None:
        raise not_found("task", id)
    return row


def named(task: tables.Task) -> tuple[UUID, str]:
    """A task in the summary of an action, by what it is about."""
    items = task.summary.get("items") if isinstance(task.summary, dict) else None
    if items and isinstance(items[0], dict) and items[0].get("name"):
        return task.id, str(items[0]["name"])
    return task.id, task.kind


def answer(session: Session, waits: Waits, rows: Sequence[tables.Task]) -> list[Task]:
    counts = records.counts_by_task(session, [row.id for row in rows])
    projects = dict(
        session.execute(
            select(tables.Project.id, tables.Project.name).where(
                tables.Project.id.in_({row.project_id for row in rows})
            )
        ).all()
    )
    modules = dict(
        session.execute(
            select(tables.Module.id, tables.Module.name).where(
                tables.Module.id.in_({row.module_id for row in rows})
            )
        ).all()
    )
    return [
        Task(
            id=row.id,
            project_id=row.project_id,
            operation=row.operation,
            kind=row.kind,
            function=row.function,
            module_id=row.module_id,
            summary=row.summary,
            state=row.state,  # type: ignore[arg-type]
            reason=row.reason,
            position=row.position,
            placed_by_creator=row.placed_by_creator,
            passed_over_since=row.passed_over_since,
            cleared_at=row.cleared_at,
            created_at=row.created_at,
            started_at=row.started_at,
            ended_at=row.ended_at,
            project_name=projects.get(row.project_id),
            module_name=modules.get(row.module_id),
            done=counts[row.id].done,
            failed=counts[row.id].failed,
            total=counts[row.id].total,
            waits_for=waits(row.id) if row.state == "waiting" else None,  # type: ignore[arg-type]
        )
        for row in rows
    ]


def page_position(page_token: str | None) -> int:
    """The number a page token of these lists holds; 0 without a token."""
    if page_token is None:
        return 0
    (position,) = decode_page_token(page_token, 1)
    if not isinstance(position, int) or position < 0:
        raise ProblemError(
            422,
            "invalid_request",
            "The request is not valid",
            "page_token is not one this list gave",
        )
    return position


def list_tasks(
    session: Session,
    waits: Waits,
    project_id: UUID | None,
    states: Sequence[str] | None,
    page_size: int,
    page_token: str | None = None,
) -> Page[Task]:
    """The running tasks, then the waiting in their order, then the ended
    with the latest first."""
    task = tables.Task
    under_way = task.state.in_(("running", "waiting"))
    query = select(task).where(task.cleared_at.is_(None))
    if project_id is not None:
        query = query.where(task.project_id == project_id)
    if states:
        query = query.where(task.state.in_(states))
    offset = page_position(page_token)
    # The list changes while it is read, so a page continues from a number
    # of rows and not from a row.
    rows = session.scalars(
        query.order_by(
            case((task.state == "running", 0), (task.state == "waiting", 1), else_=2),
            case((under_way, task.position)),
            task.ended_at.desc(),
            task.id,
        )
        .offset(offset)
        .limit(page_size + 1)
    ).all()
    token = None
    if len(rows) > page_size:
        rows = rows[:page_size]
        token = encode_page_token([offset + page_size])
    return Page(items=answer(session, waits, rows), next_page_token=token)


def get_task(session: Session, waits: Waits, id: UUID) -> Task:
    return answer(session, waits, [find_task(session, id)])[0]


def list_subtasks(
    session: Session,
    id: UUID,
    states: Sequence[str] | None,
    page_size: int,
    page_token: str | None = None,
) -> Page[Subtask]:
    find_task(session, id)
    query = select(tables.Subtask).where(tables.Subtask.task_id == id)
    if states:
        query = query.where(tables.Subtask.state.in_(states))
    query = query.where(tables.Subtask.ordinal > page_position(page_token))
    rows = session.scalars(
        query.order_by(tables.Subtask.ordinal).limit(page_size + 1)
    ).all()
    token = None
    if len(rows) > page_size:
        rows = rows[:page_size]
        token = encode_page_token([rows[-1].ordinal])
    return Page(
        items=[Subtask.model_validate(row, from_attributes=True) for row in rows],
        next_page_token=token,
    )


def record(change: Change, tasks: Sequence[tables.Task]) -> None:
    projects = {task.project_id for task in tasks}
    change.record(
        "tasks",
        [named(task) for task in tasks],
        project_id=next(iter(projects)) if len(projects) == 1 else None,
    )


def cancel_task(change: Change, id: UUID) -> bool:
    """Cancels a waiting task in the change. For a running task it returns
    true: the scheduler is then told, and the task's progress event reports
    the end."""
    task = find_task(change.session, id)
    if task.state in records.ENDED:
        raise task_ended(id)
    record(change, [task])
    if task.state == "running":
        return True
    records.cancel_waiting(change, task, None)
    return False


def retry_task(change: Change, id: UUID) -> None:
    session = change.session
    task = find_task(session, id)
    if task.state not in records.ENDED:
        raise task_not_ended(id)
    again = session.scalars(
        select(tables.Subtask).where(
            tables.Subtask.task_id == id,
            tables.Subtask.state.in_(("failed", "cancelled")),
        )
    ).all()
    if not again:
        raise conflict(
            "task_nothing_to_retry",
            "Task has nothing to try again",
            f"Every subtask of the task {id} is finished",
        )
    for subtask in again:
        subtask.state = "waiting"
        subtask.error = None
        subtask.started_at = None
        subtask.ended_at = None
    task.state = "waiting"
    task.reason = None
    task.position = records.next_position(session)
    task.placed_by_creator = False
    task.passed_over_since = None
    task.cleared_at = None
    task.started_at = None
    task.ended_at = None
    record(change, [task])
    records.announce(change, task)


def move_task(change: Change, id: UUID, to: MoveTo) -> None:
    session = change.session
    task = find_task(session, id)
    if task.state != "waiting":
        raise conflict(
            "task_not_waiting", "Task is not waiting", f"The task {id} is {task.state}"
        )
    waiting = session.scalars(
        select(tables.Task)
        .where(tables.Task.state == "waiting")
        .order_by(tables.Task.position, tables.Task.id)
    ).all()
    place = waiting.index(task)
    moved = [task]
    if to == "first":
        if place > 0:
            task.position = waiting[0].position - 1
    else:
        other = place - 1 if to == "up" else place + 1
        if not 0 <= other < len(waiting):
            return
        neighbour = waiting[other]
        task.position, neighbour.position = neighbour.position, task.position
        moved.append(neighbour)
    task.placed_by_creator = True
    record(change, [task])
    for row in moved:
        records.announce(change, row)


def clear_tasks(change: Change, clearing: Clearing) -> Cleared:
    session = change.session
    if clearing.ids is not None:
        rows = [find_task(session, id) for id in dict.fromkeys(clearing.ids)]
        for row in rows:
            if row.state not in records.ENDED:
                raise task_not_ended(row.id)
        rows = [row for row in rows if row.cleared_at is None]
    else:
        rows = list(
            session.scalars(
                select(tables.Task).where(
                    tables.Task.state.in_(("finished", "cancelled")),
                    tables.Task.cleared_at.is_(None),
                )
            )
        )
    if rows:
        at = now()
        for row in rows:
            row.cleared_at = at
            records.announce(change, row, cleared=True)
        record(change, rows)
    return Cleared(cleared=len(rows))
