"""Which groups a project or an asset is in."""

from collections.abc import Iterable
from typing import Any
from uuid import UUID

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from nagiflow.operations.records import not_found
from nagiflow.store import tables

Members = type[tables.GroupProject] | type[tables.GroupAsset]


def member_column(members: Members) -> Any:
    if members is tables.GroupProject:
        return tables.GroupProject.project_id
    return tables.GroupAsset.asset_id


def group_ids_of(session: Session, members: Members, id: UUID) -> list[UUID]:
    return sorted(
        session.scalars(
            select(members.group_id).where(member_column(members) == id)
        ).all()
    )


def group_ids_by_member(
    session: Session, members: Members, ids: Iterable[UUID]
) -> dict[UUID, list[UUID]]:
    column = member_column(members)
    found: dict[UUID, list[UUID]] = {id: [] for id in ids}
    rows = session.execute(
        select(column, members.group_id)
        .where(column.in_(list(found)))
        .order_by(members.group_id)
    )
    for member, group in rows:
        found[member].append(group)
    return found


def check_groups_exist(session: Session, ids: Iterable[UUID]) -> None:
    wanted = set(ids)
    found = set(
        session.scalars(select(tables.Group.id).where(tables.Group.id.in_(wanted)))
    )
    for id in wanted - found:
        raise not_found("group", id)


def set_group_ids(
    session: Session, members: Members, id: UUID, ids: Iterable[UUID]
) -> None:
    """Puts the record in exactly these groups, leaving out any that no
    longer exists."""
    column = member_column(members)
    wanted = set(
        session.scalars(select(tables.Group.id).where(tables.Group.id.in_(set(ids))))
    )
    present = set(group_ids_of(session, members, id))
    if present - wanted:
        session.execute(
            delete(members).where(column == id, members.group_id.in_(present - wanted))
        )
    if wanted - present:
        session.execute(
            insert(members),
            [{"group_id": group, column.key: id} for group in wanted - present],
        )
