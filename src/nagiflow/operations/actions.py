"""The record of actions, and undo and redo on it."""

from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import ColumnElement, null, select
from sqlalchemy.orm import Session

from nagiflow.operations import assets, characters, groups, licences, projects
from nagiflow.operations.paging import (
    Page,
    decode_page_token,
    encode_page_token,
)
from nagiflow.operations.records import conflict, not_found
from nagiflow.operations.work import Change
from nagiflow.store import tables


class Edits(Protocol):
    """How the records of one resource are read and set when an action is
    undone or redone. Values are those of an action's changes."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None: ...

    def write(
        self, session: Session, id: UUID, values: dict[str, Any]
    ) -> list[str]: ...


class WholeRecords(Edits, Protocol):
    """A resource whose records an action creates and deletes."""

    def create(self, session: Session, id: UUID, record: dict[str, Any]) -> bool: ...

    def delete(self, session: Session, id: UUID) -> None: ...


EDITS: dict[str, Edits] = {
    "projects": projects.EDITS,
    "characters": characters.EDITS,
    "groups": groups.EDITS,
    "assets": assets.EDITS,
    "licences": licences.EDITS,
}

# What else shows a member, and has to be read again when it changes.
ALSO_CHANGED = {
    "removed_at": ("removed-items", "groups"),
    "group_ids": ("groups",),
    "tags": ("tags",),
}


class Action(BaseModel):
    id: int
    operation: str
    origin: str
    summary: dict[str, Any]
    undone: bool
    can_undo: bool
    created_at: datetime


class SkippedMember(BaseModel):
    resource: str
    id: UUID
    member: str | None


class AppliedAction(Action):
    skipped: list[SkippedMember]


class UndoState(BaseModel):
    undo: Action | None
    redo: Action | None


def answer(row: tables.Action) -> Action:
    return Action(
        id=row.id,
        operation=row.operation,
        origin=row.origin,
        summary=row.summary,
        undone=row.undone,
        can_undo=row.changes is not None and not row.undone,
        created_at=row.created_at,
    )


def on_line(project_id: UUID | None) -> ColumnElement[bool]:
    if project_id is None:
        return tables.Action.project_id.is_(None)
    return tables.Action.project_id == project_id


def next_undo(session: Session, project_id: UUID | None) -> tables.Action | None:
    return session.scalars(
        select(tables.Action)
        .where(
            on_line(project_id),
            tables.Action.changes.is_not(null()),
            tables.Action.undone.is_(False),
        )
        .order_by(tables.Action.id.desc())
        .limit(1)
    ).first()


def next_redo(session: Session, project_id: UUID | None) -> tables.Action | None:
    last = next_undo(session, project_id)
    return session.scalars(
        select(tables.Action)
        .where(
            on_line(project_id),
            tables.Action.changes.is_not(null()),
            tables.Action.undone.is_(True),
            tables.Action.id > (0 if last is None else last.id),
        )
        .order_by(tables.Action.id)
        .limit(1)
    ).first()


def get_undo_state(session: Session, project_id: UUID | None = None) -> UndoState:
    undo = next_undo(session, project_id)
    redo = next_redo(session, project_id)
    return UndoState(
        undo=None if undo is None else answer(undo),
        redo=None if redo is None else answer(redo),
    )


def list_actions(
    session: Session,
    project_id: UUID | None = None,
    outside_projects: bool = False,
    page_size: int = 100,
    page_token: str | None = None,
) -> Page[Action]:
    query = select(tables.Action)
    if project_id is not None:
        query = query.where(on_line(project_id))
    elif outside_projects:
        query = query.where(on_line(None))
    if page_token is not None:
        (last,) = decode_page_token(page_token, 1)
        query = query.where(tables.Action.id < int(last))
    rows = session.scalars(
        query.order_by(tables.Action.id.desc()).limit(page_size + 1)
    ).all()
    more = len(rows) > page_size
    rows = rows[:page_size]
    return Page(
        items=[answer(row) for row in rows],
        next_page_token=encode_page_token([rows[-1].id]) if more else None,
    )


def apply(
    change: Change, changes: list[dict[str, Any]], undo: bool
) -> list[SkippedMember]:
    """Sets the records of an action back, or forth again. A value is set
    only where the record still has what the action left there."""
    session = change.session
    to, present = ("before", "after") if undo else ("after", "before")
    skipped: list[SkippedMember] = []

    def skip(entry: dict[str, Any], member: str | None) -> None:
        skipped.append(
            SkippedMember(resource=entry["resource"], id=entry["id"], member=member)
        )

    for entry in reversed(changes) if undo else changes:
        resource = entry["resource"]
        edits = EDITS[resource]
        id = UUID(entry["id"])
        wanted, expected = entry[to], entry[present]
        found = edits.read(session, id)
        members: list[str] = []
        if expected is None:
            # The record is to exist again.
            assert hasattr(edits, "create")
            if found is not None or not edits.create(session, id, wanted):
                skip(entry, None)
                continue
        elif wanted is None:
            # The record is to go.
            assert hasattr(edits, "delete")
            if found != expected:
                skip(entry, None)
                continue
            edits.delete(session, id)
        elif found is None:
            for member in wanted:
                skip(entry, member)
            continue
        else:
            values = {}
            for member, value in wanted.items():
                if found[member] == expected[member]:
                    values[member] = value
                else:
                    skip(entry, member)
            refused = edits.write(session, id, values)
            for member in refused:
                skip(entry, member)
            members = [member for member in values if member not in refused]
        session.flush()
        change.notify(resource, id)
        for member in members:
            for other in ALSO_CHANGED.get(member, ()):
                change.notify(other)
    return skipped


def step(change: Change, id: int, undo: bool) -> AppliedAction:
    session = change.session
    row = session.get(tables.Action, id)
    if row is None:
        raise not_found("action", id)
    find = next_undo if undo else next_redo
    following = find(session, row.project_id)
    if following is None or following.id != row.id:
        raise conflict(
            "action_not_next",
            "The action is not the next step",
            f"The action {id} is not the one that would be "
            f"{'undone' if undo else 'redone'} now",
        )
    skipped = apply(change, row.changes, undo)
    row.undone = undo
    session.flush()
    change.record(
        row.summary["resource"],
        [],
        project_id=row.project_id,
        applies_to=row.id,
        summary=row.summary,
    )
    return AppliedAction(**answer(row).model_dump(), skipped=skipped)


def undo_action(change: Change, id: int) -> AppliedAction:
    return step(change, id, undo=True)


def redo_action(change: Change, id: int) -> AppliedAction:
    return step(change, id, undo=False)
