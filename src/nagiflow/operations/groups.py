"""Groups: named sets of projects and assets."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from nagiflow.operations.membership import group_ids_of
from nagiflow.operations.paging import Page
from nagiflow.operations.records import (
    Name,
    conflict,
    created,
    deleted,
    difference,
    not_found,
    text_time,
    time_text,
)
from nagiflow.operations.work import Change
from nagiflow.store import tables


class Group(BaseModel):
    id: UUID
    name: str
    created_at: datetime
    project_count: int
    asset_count: int


class GroupName(BaseModel):
    name: Name


class GroupEdits:
    """How undo and redo read and set a group."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None:
        row = session.get(tables.Group, id)
        if row is None:
            return None
        return {"name": row.name, "created_at": time_text(row.created_at)}

    def write(self, session: Session, id: UUID, values: dict[str, Any]) -> list[str]:
        row = session.get(tables.Group, id)
        assert row is not None
        if "name" in values:
            if name_taken(session, values["name"], id):
                return ["name"]
            row.name = values["name"]
        return []

    def create(self, session: Session, id: UUID, record: dict[str, Any]) -> bool:
        if name_taken(session, record["name"], id):
            return False
        created_at = text_time(record["created_at"])
        assert created_at is not None
        session.add(tables.Group(id=id, name=record["name"], created_at=created_at))
        return True

    def delete(self, session: Session, id: UUID) -> None:
        session.delete(session.get(tables.Group, id))


EDITS = GroupEdits()


def name_taken(session: Session, name: str, but: UUID | None = None) -> bool:
    other = session.scalar(select(tables.Group.id).where(tables.Group.name == name))
    return other is not None and other != but


def refuse_taken_name(session: Session, name: str, but: UUID | None = None) -> None:
    if name_taken(session, name, but):
        raise conflict(
            "group_name_taken",
            "A group has this name",
            f"The name {name!r} is used by another group",
        )


def find_group(session: Session, id: UUID) -> tables.Group:
    row = session.get(tables.Group, id)
    if row is None:
        raise not_found("group", id)
    return row


def answer(session: Session, rows: list[tables.Group]) -> list[Group]:
    projects = dict(
        session.execute(
            select(tables.GroupProject.group_id, func.count())
            .join(tables.Project, tables.Project.id == tables.GroupProject.project_id)
            .where(tables.Project.removed_at.is_(None))
            .group_by(tables.GroupProject.group_id)
        ).all()
    )
    assets = dict(
        session.execute(
            select(tables.GroupAsset.group_id, func.count())
            .join(tables.Asset, tables.Asset.id == tables.GroupAsset.asset_id)
            .where(tables.Asset.removed_at.is_(None))
            .group_by(tables.GroupAsset.group_id)
        ).all()
    )
    return [
        Group(
            id=row.id,
            name=row.name,
            created_at=row.created_at,
            project_count=projects.get(row.id, 0),
            asset_count=assets.get(row.id, 0),
        )
        for row in rows
    ]


def list_groups(session: Session) -> Page[Group]:
    rows = session.scalars(select(tables.Group).order_by(tables.Group.name)).all()
    return Page(items=answer(session, list(rows)))


def create_group(change: Change, new: GroupName) -> Group:
    session = change.session
    refuse_taken_name(session, new.name)
    row = tables.Group(name=new.name)
    session.add(row)
    session.flush()
    record = EDITS.read(session, row.id)
    assert record is not None
    change.record(
        "groups", [(row.id, row.name)], changes=[created("groups", row.id, record)]
    )
    change.notify("groups", row.id)
    return answer(session, [row])[0]


def update_group(change: Change, id: UUID, update: GroupName) -> Group:
    session = change.session
    row = find_group(session, id)
    refuse_taken_name(session, update.name, id)
    before = EDITS.read(session, id)
    row.name = update.name
    session.flush()
    after = EDITS.read(session, id)
    assert before is not None and after is not None
    entry = difference("groups", id, before, after)
    if entry is not None:
        change.record("groups", [(id, row.name)], changes=[entry])
        change.notify("groups", id)
    return answer(session, [row])[0]


def delete_group(change: Change, id: UUID) -> None:
    session = change.session
    row = find_group(session, id)
    # In the order the changes happen, which undo walks backwards: the
    # members leave the group, then the group goes.
    entries = []
    for resource, members, column in (
        ("projects", tables.GroupProject, tables.GroupProject.project_id),
        ("assets", tables.GroupAsset, tables.GroupAsset.asset_id),
    ):
        for member in session.scalars(
            select(column).where(members.group_id == id).order_by(column)
        ).all():
            before = [str(group) for group in group_ids_of(session, members, member)]
            after = [group for group in before if group != str(id)]
            entry = difference(
                resource, member, {"group_ids": before}, {"group_ids": after}
            )
            assert entry is not None
            entries.append(entry)
            change.notify(resource, member)
    record = EDITS.read(session, id)
    assert record is not None
    entries.append(deleted("groups", id, record))
    name = row.name
    session.delete(row)
    session.flush()
    change.record("groups", [(id, name)], changes=entries)
    change.notify("groups", id)
