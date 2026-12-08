"""The routes of characters."""

from uuid import UUID

from fastapi import APIRouter

from nagiflow.api.working import Working
from nagiflow.operations import characters as ops
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.paging import Page

router = APIRouter()
READS = declared(Nature.READS)
CHANGES = declared(Nature.CHANGES)


@router.get("/api/characters", openapi_extra=READS)
def list_characters(
    work: Working, q: str | None = None, order_by: ops.CharacterOrder = "name"
) -> Page[ops.Character]:
    return ops.list_characters(work.session, q, order_by)


@router.get("/api/characters/{id}", openapi_extra=READS)
def get_character(work: Working, id: UUID) -> ops.Character:
    return ops.get_character(work.session, id)


@router.post("/api/characters", status_code=201, openapi_extra=CHANGES)
def create_character(work: Working, body: ops.CharacterName) -> ops.Character:
    with work.change("create_character") as change:
        return ops.create_character(change, body)


@router.patch("/api/characters/{id}", openapi_extra=CHANGES)
def update_character(work: Working, id: UUID, body: ops.CharacterName) -> ops.Character:
    with work.change("update_character") as change:
        return ops.update_character(change, id, body)


@router.delete("/api/characters/{id}", status_code=204, openapi_extra=CHANGES)
def delete_character(work: Working, id: UUID) -> None:
    with work.change("delete_character") as change:
        ops.delete_character(change, id)


@router.post("/api/characters/{id}/restore", openapi_extra=CHANGES)
def restore_character(work: Working, id: UUID) -> ops.Character:
    with work.change("restore_character") as change:
        return ops.restore_character(change, id)
