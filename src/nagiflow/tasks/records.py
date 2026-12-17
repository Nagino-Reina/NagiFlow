"""The rows of tasks: creating a task, counting its subtasks, and the
changes of state that an operation and the scheduler both make."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from nagiflow.operations.work import Change
from nagiflow.store import tables
from nagiflow.store.base import now

ENDED = ("finished", "cancelled", "failed")

# Why the tool cancelled or stopped a task (`task.reason`).
OTHER_TASK_FAILED = "other_task_failed"
OTHER_TASK_CANCELLED = "other_task_cancelled"
PROJECT_REMOVED = "project_removed"
FAILURES_IN_A_ROW = "failures_in_a_row"
INSUFFICIENT_MEMORY = "insufficient_memory"
MODULE_FAILED = "module_failed"
UNKNOWN_KIND = "unknown_kind"


@dataclass(frozen=True)
class NewSubtask:
    input: Any
    segment_id: UUID | None = None


@dataclass(frozen=True)
class Counts:
    done: int
    failed: int
    total: int


def counts_by_task(session: Session, ids: Sequence[UUID]) -> dict[UUID, Counts]:
    found = {id: {"finished": 0, "failed": 0, "total": 0} for id in ids}
    rows = session.execute(
        select(tables.Subtask.task_id, tables.Subtask.state, func.count())
        .where(tables.Subtask.task_id.in_(ids))
        .group_by(tables.Subtask.task_id, tables.Subtask.state)
    )
    for task_id, state, number in rows:
        found[task_id]["total"] += number
        if state in found[task_id]:
            found[task_id][state] += number
    return {
        id: Counts(numbers["finished"], numbers["failed"], numbers["total"])
        for id, numbers in found.items()
    }


def announce(change: Change, task: tables.Task, **more: Any) -> None:
    """Writes the progress event of kind `task` with the task as it is."""
    change.session.flush()
    counts = counts_by_task(change.session, [task.id])[task.id]
    payload = {
        "state": task.state,
        "done": counts.done,
        "failed": counts.failed,
        "total": counts.total,
        "reason": task.reason,
    }
    subtask_id = more.pop("subtask_id", None)
    change.progress(task.id, "task", payload | more, subtask_id)


def next_position(session: Session) -> int:
    last = session.scalar(select(func.max(tables.Task.position)))
    return 1 if last is None else last + 1


def create_task(
    change: Change,
    *,
    kind: str,
    summary: dict[str, Any],
    subtasks: Sequence[NewSubtask],
    project_id: UUID | None = None,
    function: str | None = None,
    depends_on: Sequence[UUID] = (),
) -> tables.Task:
    """Creates a waiting task with its subtasks, placed last. Called by the
    operation that starts long work, inside its change."""
    session = change.session
    task = tables.Task(
        project_id=project_id,
        operation=change.operation,
        kind=kind,
        function=function,
        summary=summary,
        state="waiting",
        position=next_position(session),
    )
    session.add(task)
    session.flush()
    for ordinal, new in enumerate(subtasks, start=1):
        session.add(
            tables.Subtask(
                task_id=task.id,
                ordinal=ordinal,
                segment_id=new.segment_id,
                input=new.input,
                state="waiting",
                attempts=0,
            )
        )
    for other in depends_on:
        session.add(tables.TaskDependency(task_id=task.id, depends_on=other))
    announce(change, task)
    return task


def end_subtasks_not_run(session: Session, task_id: UUID) -> None:
    """The subtasks that were never started are counted as not run."""
    session.execute(
        update(tables.Subtask)
        .where(tables.Subtask.task_id == task_id, tables.Subtask.state == "waiting")
        .values(state="cancelled", ended_at=now())
    )


def cancel_waiting(change: Change, task: tables.Task, reason: str | None) -> None:
    end_subtasks_not_run(change.session, task.id)
    task.state = "cancelled"
    task.reason = reason
    task.ended_at = now()
    announce(change, task)
