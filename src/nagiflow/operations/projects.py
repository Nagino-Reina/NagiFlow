"""Projects."""

from datetime import datetime, timedelta
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from nagiflow.operations.membership import (
    check_groups_exist,
    group_ids_by_member,
    group_ids_of,
    set_group_ids,
)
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

ProjectOrder = Literal["name", "name desc", "created_at", "created_at desc"]


class Project(BaseModel):
    id: UUID
    name: str
    kind: str
    created_at: datetime
    removed_at: datetime | None
    group_ids: list[UUID]
    deletes_at: datetime | None


class NewProject(BaseModel):
    name: Name
    kind: Literal["audiobook"] = "audiobook"
    group_ids: list[UUID] = []


class ProjectUpdate(BaseModel):
    # A member that is left out keeps its value; none of them can be cleared.
    name: Name = Field(default=None)  # type: ignore[assignment]
    group_ids: list[UUID] = Field(default=None)  # type: ignore[assignment]


class ProjectEdits:
    """How undo and redo read and set a project."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None:
        row = session.get(tables.Project, id)
        if row is None:
            return None
        return {
            "name": row.name,
            "removed_at": time_text(row.removed_at),
            "group_ids": [
                str(group) for group in group_ids_of(session, tables.GroupProject, id)
            ],
        }

    def write(self, session: Session, id: UUID, values: dict[str, Any]) -> list[str]:
        row = session.get(tables.Project, id)
        assert row is not None
        if "name" in values:
            row.name = values["name"]
        if "removed_at" in values:
            row.removed_at = text_time(values["removed_at"])
        if "group_ids" in values:
            set_group_ids(
                session,
                tables.GroupProject,
                id,
                [UUID(group) for group in values["group_ids"]],
            )
        return []


EDITS = ProjectEdits()


def find_project(session: Session, id: UUID) -> tables.Project:
    row = session.get(tables.Project, id)
    if row is None:
        raise not_found("project", id)
    return row


def find_project_in_use(session: Session, id: UUID) -> tables.Project:
    row = find_project(session, id)
    if row.removed_at is not None:
        raise removed("project", id)
    return row


def answer(session: Session, rows: list[tables.Project]) -> list[Project]:
    period: timedelta | None = removal_period(session)
    groups = group_ids_by_member(session, tables.GroupProject, [row.id for row in rows])
    return [
        Project(
            id=row.id,
            name=row.name,
            kind=row.kind,
            created_at=row.created_at,
            removed_at=row.removed_at,
            group_ids=groups[row.id],
            deletes_at=deletes_at(row.removed_at, period),
        )
        for row in rows
    ]


def list_projects(
    session: Session,
    q: str | None = None,
    group_id: UUID | None = None,
    order_by: ProjectOrder = "created_at desc",
) -> Page[Project]:
    query = select(tables.Project).where(tables.Project.removed_at.is_(None))
    if q:
        query = query.where(name_contains(tables.Project.name, q))
    if group_id is not None:
        query = query.join(
            tables.GroupProject, tables.GroupProject.project_id == tables.Project.id
        ).where(tables.GroupProject.group_id == group_id)
    # The identifier begins with the time of creation and orders the same way.
    column = tables.Project.name if order_by.startswith("name") else tables.Project.id
    descending = order_by.endswith(" desc")
    query = query.order_by(
        column.desc() if descending else column,
        tables.Project.id.desc() if descending else tables.Project.id,
    )
    return Page(items=answer(session, list(session.scalars(query).all())))


def get_project(session: Session, id: UUID) -> Project:
    return answer(session, [find_project(session, id)])[0]


def create_project(change: Change, new: NewProject) -> Project:
    session = change.session
    check_groups_exist(session, new.group_ids)
    row = tables.Project(name=new.name, kind=new.kind)
    session.add(row)
    session.flush()
    if new.group_ids:
        set_group_ids(session, tables.GroupProject, row.id, new.group_ids)
        change.notify("groups")
    change.record("projects", [(row.id, row.name)])
    change.notify("projects", row.id)
    return answer(session, [row])[0]


def update_project(change: Change, id: UUID, update: ProjectUpdate) -> Project:
    session = change.session
    row = find_project_in_use(session, id)
    before = EDITS.read(session, id)
    if "name" in update.model_fields_set:
        row.name = update.name
    if "group_ids" in update.model_fields_set:
        check_groups_exist(session, update.group_ids)
        set_group_ids(session, tables.GroupProject, id, update.group_ids)
    session.flush()
    after = EDITS.read(session, id)
    assert before is not None and after is not None
    entry = difference("projects", id, before, after)
    if entry is not None:
        change.record("projects", [(id, row.name)], changes=[entry])
        change.notify("projects", id)
        if "group_ids" in entry["after"]:
            change.notify("groups")
    return answer(session, [row])[0]


def set_removed(change: Change, row: tables.Project, at: datetime | None) -> None:
    session = change.session
    before = EDITS.read(session, row.id)
    row.removed_at = at
    session.flush()
    after = EDITS.read(session, row.id)
    assert before is not None and after is not None
    entry = difference("projects", row.id, before, after)
    assert entry is not None
    change.record("projects", [(row.id, row.name)], changes=[entry])
    change.notify("projects", row.id)
    change.notify("removed-items")
    # The counts of a group leave out what is removed.
    change.notify("groups")


def delete_project(change: Change, id: UUID) -> None:
    set_removed(change, find_project_in_use(change.session, id), now())


def restore_project(change: Change, id: UUID) -> Project:
    row = find_project(change.session, id)
    if row.removed_at is None:
        raise not_removed("project", id)
    set_removed(change, row, None)
    return answer(change.session, [row])[0]
