"""Removed content: what waits to be restored or deleted for good."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from nagiflow.operations.settings import deletes_at, removal_period
from nagiflow.store import tables

Resource = Literal["projects", "characters", "assets"]


class RemovedItem(BaseModel):
    resource: Resource
    id: UUID
    name: str
    kind: str | None
    removed_at: datetime
    deletes_at: datetime | None
    size: int
    asks: bool


class RemovedItems(BaseModel):
    items: list[RemovedItem]
    total_size: int


def asset_asks(asset: tables.Asset) -> bool:
    """Whether deleting the asset for good ahead of its period is asked
    about. Every asset is, until a kind of content that is not gets its
    rule from the subsystem that makes it."""
    return True


def sizes_by(session: Session, column: object) -> dict[UUID, int]:
    rows = session.execute(
        select(column, func.coalesce(func.sum(tables.Asset.size), 0))  # type: ignore[call-overload]
        .where(column.is_not(None), tables.Asset.purged_at.is_(None))  # type: ignore[attr-defined]
        .group_by(column)
    )
    return {id: size for id, size in rows}


def list_removed_items(session: Session) -> RemovedItems:
    period = removal_period(session)
    items: list[RemovedItem] = []

    for resource, table, column in (
        ("projects", tables.Project, tables.Asset.project_id),
        ("characters", tables.Character, tables.Asset.character_id),
    ):
        sizes = sizes_by(session, column)
        for row in session.scalars(
            select(table).where(table.removed_at.is_not(None))
        ).all():
            assert row.removed_at is not None
            items.append(
                RemovedItem(
                    resource=resource,  # type: ignore[arg-type]
                    id=row.id,
                    name=row.name,
                    kind=None,
                    removed_at=row.removed_at,
                    deletes_at=deletes_at(row.removed_at, period),
                    size=sizes.get(row.id, 0),
                    asks=True,
                )
            )

    # An asset of a removed project or character is part of that row.
    assets = session.scalars(
        select(tables.Asset)
        .outerjoin(tables.Project, tables.Project.id == tables.Asset.project_id)
        .outerjoin(tables.Character, tables.Character.id == tables.Asset.character_id)
        .where(
            tables.Asset.removed_at.is_not(None),
            tables.Asset.purged_at.is_(None),
            tables.Project.removed_at.is_(None),
            tables.Character.removed_at.is_(None),
        )
    ).all()
    for asset in assets:
        assert asset.removed_at is not None
        items.append(
            RemovedItem(
                resource="assets",
                id=asset.id,
                name=asset.name,
                kind=asset.kind,
                removed_at=asset.removed_at,
                deletes_at=deletes_at(asset.removed_at, period),
                size=asset.size or 0,
                asks=asset_asks(asset),
            )
        )

    items.sort(key=lambda item: item.removed_at, reverse=True)
    return RemovedItems(items=items, total_size=sum(item.size for item in items))
