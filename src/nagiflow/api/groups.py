"""The routes of groups."""

from uuid import UUID

from fastapi import APIRouter

from nagiflow.api.working import Working
from nagiflow.operations import groups as ops
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import Page

router = APIRouter()
CHANGES = declared(Nature.CHANGES)


@router.get("/api/groups", openapi_extra=declared(Nature.READS))
def list_groups(work: Working) -> Page[ops.Group]:
    return ops.list_groups(work.session)


@router.post("/api/groups", status_code=201, openapi_extra=CHANGES)
def create_group(work: Working, body: ops.GroupName) -> ops.Group:
    with work.change("create_group") as change:
        return ops.create_group(change, body)


@router.patch("/api/groups/{id}", openapi_extra=CHANGES)
def update_group(work: Working, id: UUID, body: ops.GroupName) -> ops.Group:
    with work.change("update_group") as change:
        return ops.update_group(change, id, body)


@router.delete("/api/groups/{id}", status_code=204, openapi_extra=CHANGES)
def delete_group(work: Working, id: UUID) -> None:
    with work.change("delete_group") as change:
        ops.delete_group(change, id)
