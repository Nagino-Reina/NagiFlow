"""The routes of the record of actions, of undo and redo, of removed
content and of the tool's settings."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from nagiflow.api.tasks import Scheduling
from nagiflow.api.working import Working
from nagiflow.operations import actions as ops
from nagiflow.operations import removed, settings
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page

router = APIRouter()
READS = declared(Nature.READS)
CHANGES = declared(Nature.CHANGES)

PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]


@router.get("/api/undo-state", openapi_extra=READS)
def get_undo_state(work: Working, project_id: UUID | None = None) -> ops.UndoState:
    return ops.get_undo_state(work.session, project_id)


@router.get("/api/actions", openapi_extra=READS)
def list_actions(
    work: Working,
    project_id: UUID | None = None,
    outside_projects: bool = False,
    page_size: PageSize = DEFAULT_PAGE_SIZE,
    page_token: str | None = None,
) -> Page[ops.Action]:
    return ops.list_actions(
        work.session, project_id, outside_projects, page_size, page_token
    )


@router.post("/api/actions/{id}/undo", openapi_extra=CHANGES)
def undo_action(work: Working, id: int) -> ops.AppliedAction:
    with work.change("undo_action") as change:
        return ops.undo_action(change, id)


@router.post("/api/actions/{id}/redo", openapi_extra=CHANGES)
def redo_action(work: Working, id: int) -> ops.AppliedAction:
    with work.change("redo_action") as change:
        return ops.redo_action(change, id)


@router.get("/api/removed-items", openapi_extra=READS)
def list_removed_items(work: Working) -> removed.RemovedItems:
    return removed.list_removed_items(work.session)


@router.get("/api/settings", openapi_extra=READS)
def get_settings(work: Working) -> settings.Settings:
    return settings.get_settings(work.session, work.store)


@router.patch("/api/settings", openapi_extra=CHANGES)
def update_settings(
    work: Working, scheduler: Scheduling, body: settings.SettingsUpdate
) -> settings.Settings:
    with work.change("update_settings") as change:
        changed = settings.update_settings(change, work.store, body)
    # The queue may have been paused or resumed.
    scheduler.wake()
    return changed
