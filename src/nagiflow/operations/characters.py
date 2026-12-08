"""Characters: figures used in several projects, with assets of their own."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from nagiflow.operations.paging import Page
from nagiflow.operations.records import (
    Name,
    difference,
    name_contains,
    not_found,
    not_removed,
    removed,
    text_time,
    time_text,
)
from nagiflow.operations.settings import deletes_at, removal_period
from nagiflow.operations.work import Change
from nagiflow.store import tables
from nagiflow.store.base import now

CharacterOrder = Literal["name", "name desc", "created_at", "created_at desc"]


class Character(BaseModel):
    id: UUID
    name: str
    created_at: datetime
    removed_at: datetime | None
    deletes_at: datetime | None


class CharacterName(BaseModel):
    name: Name


class CharacterEdits:
    """How undo and redo read and set a character."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None:
        row = session.get(tables.Character, id)
        if row is None:
            return None
        return {"name": row.name, "removed_at": time_text(row.removed_at)}

    def write(self, session: Session, id: UUID, values: dict[str, Any]) -> list[str]:
        row = session.get(tables.Character, id)
        assert row is not None
        if "name" in values:
            row.name = values["name"]
        if "removed_at" in values:
            row.removed_at = text_time(values["removed_at"])
        return []


EDITS = CharacterEdits()


def find_character(session: Session, id: UUID) -> tables.Character:
    row = session.get(tables.Character, id)
    if row is None:
        raise not_found("character", id)
    return row


def find_character_in_use(session: Session, id: UUID) -> tables.Character:
    row = find_character(session, id)
    if row.removed_at is not None:
        raise removed("character", id)
    return row


def answer(session: Session, rows: list[tables.Character]) -> list[Character]:
    period = removal_period(session)
    return [
        Character(
            id=row.id,
            name=row.name,
            created_at=row.created_at,
            removed_at=row.removed_at,
            deletes_at=deletes_at(row.removed_at, period),
        )
        for row in rows
    ]


def list_characters(
    session: Session, q: str | None = None, order_by: CharacterOrder = "name"
) -> Page[Character]:
    query = select(tables.Character).where(tables.Character.removed_at.is_(None))
    if q:
        query = query.where(name_contains(tables.Character.name, q))
    column = (
        tables.Character.name if order_by.startswith("name") else tables.Character.id
    )
    descending = order_by.endswith(" desc")
    query = query.order_by(
        column.desc() if descending else column,
        tables.Character.id.desc() if descending else tables.Character.id,
    )
    return Page(items=answer(session, list(session.scalars(query).all())))


def get_character(session: Session, id: UUID) -> Character:
    return answer(session, [find_character(session, id)])[0]


def create_character(change: Change, new: CharacterName) -> Character:
    row = tables.Character(name=new.name)
    change.session.add(row)
    change.session.flush()
    change.record("characters", [(row.id, row.name)])
    change.notify("characters", row.id)
    return answer(change.session, [row])[0]


def edit(change: Change, row: tables.Character, values: dict[str, Any]) -> bool:
    session = change.session
    before = EDITS.read(session, row.id)
    for member, value in values.items():
        setattr(row, member, value)
    session.flush()
    after = EDITS.read(session, row.id)
    assert before is not None and after is not None
    entry = difference("characters", row.id, before, after)
    if entry is None:
        return False
    change.record("characters", [(row.id, row.name)], changes=[entry])
    change.notify("characters", row.id)
    return True


def update_character(change: Change, id: UUID, update: CharacterName) -> Character:
    row = find_character_in_use(change.session, id)
    edit(change, row, {"name": update.name})
    return answer(change.session, [row])[0]


def delete_character(change: Change, id: UUID) -> None:
    row = find_character_in_use(change.session, id)
    edit(change, row, {"removed_at": now()})
    change.notify("removed-items")


def restore_character(change: Change, id: UUID) -> Character:
    row = find_character(change.session, id)
    if row.removed_at is None:
        raise not_removed("character", id)
    edit(change, row, {"removed_at": None})
    change.notify("removed-items")
    return answer(change.session, [row])[0]
