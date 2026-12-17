"""The routes of tasks."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from nagiflow.api.working import Working
from nagiflow.operations import tasks as ops
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page
from nagiflow.tasks.scheduler import Scheduler

router = APIRouter()
READS = declared(Nature.READS)
CHANGES = declared(Nature.CHANGES)

PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]
States = Annotated[list[ops.TaskState] | None, Query()]


def get_scheduler(request: Request) -> Scheduler:
    scheduler: Scheduler = request.app.state.scheduler
    return scheduler


Scheduling = Annotated[Scheduler, Depends(get_scheduler)]


@router.get("/api/tasks", openapi_extra=READS)
def list_tasks(
    work: Working,
    scheduler: Scheduling,
    project_id: UUID | None = None,
    state: States = None,
    page_size: PageSize = DEFAULT_PAGE_SIZE,
    page_token: str | None = None,
) -> Page[ops.Task]:
    return ops.list_tasks(
        work.session, scheduler.waits_for, project_id, state, page_size, page_token
    )


@router.post("/api/tasks/clear", openapi_extra=CHANGES)
def clear_tasks(work: Working, body: ops.Clearing) -> ops.Cleared:
    with work.change("clear_tasks") as change:
        return ops.clear_tasks(change, body)


@router.get("/api/tasks/{id}", openapi_extra=READS)
def get_task(work: Working, scheduler: Scheduling, id: UUID) -> ops.Task:
    return ops.get_task(work.session, scheduler.waits_for, id)


@router.get("/api/tasks/{id}/subtasks", openapi_extra=READS)
def list_subtasks(
    work: Working,
    id: UUID,
    state: States = None,
    page_size: PageSize = DEFAULT_PAGE_SIZE,
    page_token: str | None = None,
) -> Page[ops.Subtask]:
    return ops.list_subtasks(work.session, id, state, page_size, page_token)


@router.post("/api/tasks/{id}/cancel", openapi_extra=CHANGES)
def cancel_task(work: Working, scheduler: Scheduling, id: UUID) -> ops.Task:
    with work.change("cancel_task") as change:
        running = ops.cancel_task(change, id)
    if running:
        scheduler.cancel(id)
    return ops.get_task(work.session, scheduler.waits_for, id)


@router.post("/api/tasks/{id}/retry", openapi_extra=CHANGES)
def retry_task(work: Working, scheduler: Scheduling, id: UUID) -> ops.Task:
    with work.change("retry_task") as change:
        ops.retry_task(change, id)
    scheduler.wake()
    return ops.get_task(work.session, scheduler.waits_for, id)


@router.post("/api/tasks/{id}/move", openapi_extra=CHANGES)
def move_task(
    work: Working, scheduler: Scheduling, id: UUID, body: ops.Move
) -> ops.Task:
    with work.change("move_task") as change:
        ops.move_task(change, id, body.to)
    scheduler.wake()
    return ops.get_task(work.session, scheduler.waits_for, id)
