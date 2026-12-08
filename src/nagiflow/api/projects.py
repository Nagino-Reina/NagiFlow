"""The routes of projects."""

from uuid import UUID

from fastapi import APIRouter

from nagiflow.api.working import Working
from nagiflow.operations import projects as ops
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import Page

router = APIRouter()
READS = declared(Nature.READS)
CHANGES = declared(Nature.CHANGES)


@router.get("/api/projects", openapi_extra=READS)
def list_projects(
    work: Working,
    q: str | None = None,
    group_id: UUID | None = None,
    order_by: ops.ProjectOrder = "created_at desc",
) -> Page[ops.Project]:
    return ops.list_projects(work.session, q, group_id, order_by)


@router.get("/api/projects/{id}", openapi_extra=READS)
def get_project(work: Working, id: UUID) -> ops.Project:
    return ops.get_project(work.session, id)


@router.post("/api/projects", status_code=201, openapi_extra=CHANGES)
def create_project(work: Working, body: ops.NewProject) -> ops.Project:
    with work.change("create_project") as change:
        return ops.create_project(change, body)


@router.patch("/api/projects/{id}", openapi_extra=CHANGES)
def update_project(work: Working, id: UUID, body: ops.ProjectUpdate) -> ops.Project:
    with work.change("update_project") as change:
        return ops.update_project(change, id, body)


@router.delete("/api/projects/{id}", status_code=204, openapi_extra=CHANGES)
def delete_project(work: Working, id: UUID) -> None:
    with work.change("delete_project") as change:
        ops.delete_project(change, id)


@router.post("/api/projects/{id}/restore", openapi_extra=CHANGES)
def restore_project(work: Working, id: UUID) -> ops.Project:
    with work.change("restore_project") as change:
        return ops.restore_project(change, id)
