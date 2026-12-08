"""Deleting removed content for good."""

import logging
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import String, cast, delete, func, null, or_, select
from sqlalchemy.orm import Session

from nagiflow.operations import assets
from nagiflow.operations.records import conflict, not_found
from nagiflow.operations.removed import Resource
from nagiflow.operations.work import Work
from nagiflow.store import files, tables
from nagiflow.store.base import now

logger = logging.getLogger(__name__)

TABLES = {
    "projects": ("project", tables.Project),
    "characters": ("character", tables.Character),
    "assets": ("asset", tables.Asset),
}
BATCH = 100


class PurgeItem(BaseModel):
    resource: Resource
    id: UUID


class PurgeRequest(BaseModel):
    items: list[PurgeItem] = []
    all: bool = False


class Purged(BaseModel):
    kept_as_global: list[assets.Asset]


def all_removed(session: Session) -> list[tuple[str, UUID]]:
    found: list[tuple[str, UUID]] = []
    for resource, (_, table) in TABLES.items():
        query = select(table.id).where(table.removed_at.is_not(None))
        if table is tables.Asset:
            query = query.where(tables.Asset.purged_at.is_(None))
        found += [(resource, id) for id in session.scalars(query)]
    return found


def removed_before(session: Session, time: datetime) -> list[tuple[str, UUID]]:
    found: list[tuple[str, UUID]] = []
    for resource, (_, table) in TABLES.items():
        query = select(table.id).where(table.removed_at < time)
        if table is tables.Asset:
            query = query.where(tables.Asset.purged_at.is_(None))
        found += [(resource, id) for id in session.scalars(query)]
    return found


def made_from(session: Session, sources: set[UUID]) -> dict[UUID, set[UUID]]:
    """For each of the assets, the assets made from it."""
    found: dict[UUID, set[UUID]] = {id: set() for id in sources}
    ordered = list(sources)
    for start in range(0, len(ordered), BATCH):
        rows = session.execute(
            select(
                tables.AssetSourceLink.source_asset_id, tables.AssetSourceLink.asset_id
            ).where(
                tables.AssetSourceLink.source_asset_id.in_(
                    ordered[start : start + BATCH]
                )
            )
        )
        for source, made in rows:
            found[source].add(made)
    return found


def forget_in_changes(session: Session, gone: set[UUID]) -> None:
    """Takes the entries of deleted records out of what undo holds."""
    texts = {str(id) for id in gone}
    ordered = sorted(texts)
    text = cast(tables.Action.changes, String)
    for start in range(0, len(ordered), BATCH):
        actions = session.scalars(
            select(tables.Action).where(
                tables.Action.changes.is_not(null()),
                or_(
                    *(func.instr(text, id) > 0 for id in ordered[start : start + BATCH])
                ),
            )
        ).all()
        for action in actions:
            kept = [entry for entry in action.changes if entry["id"] not in texts]
            action.changes = kept or None
    session.flush()


def purge(
    work: Work,
    items: list[tuple[str, UUID]],
    operation: str = "purge_removed_items",
) -> Purged:
    """Deletes the given removed items for good: the records first, and the
    files once the records are committed."""
    store = work.store
    with work.change(operation) as change:
        session = change.session
        owners: dict[str, set[UUID]] = {"projects": set(), "characters": set()}
        listed: set[UUID] = set()
        named: list[tuple[UUID, str]] = []
        for resource, id in dict.fromkeys(items):
            noun, table = TABLES[resource]
            row = session.get(table, id)
            if row is None or getattr(row, "purged_at", None) is not None:
                raise not_found(noun, id)
            if row.removed_at is None:
                raise conflict(
                    "item_not_removed",
                    "The item is not removed",
                    f"The {noun} {id} is in use; only what is removed can be "
                    "deleted for good",
                )
            named.append((id, row.name))
            if resource == "assets":
                listed.add(id)
            else:
                owners[resource].add(id)

        owned = {
            row.id: row
            for row in session.scalars(
                select(tables.Asset).where(
                    or_(
                        tables.Asset.project_id.in_(owners["projects"]),
                        tables.Asset.character_id.in_(owners["characters"]),
                    )
                )
            )
        }
        rows = dict(owned)
        for id in listed:
            rows[id] = session.get_one(tables.Asset, id)
        users = made_from(session, set(rows))

        # An asset of a deleted project or character that is in use, and that
        # something staying behind was made from, stays whole.
        spared: set[UUID] = set()
        while True:
            more = {
                id
                for id, row in owned.items()
                if id not in spared
                and id not in listed
                and row.removed_at is None
                and any(user not in rows or user in spared for user in users[id])
            }
            if not more:
                break
            spared |= more
        doomed = set(rows) - spared

        # The record of a deleted asset stays while a record that stays
        # refers to it.
        kept_rows: set[UUID] = set()
        while True:
            more = {
                id
                for id in doomed - kept_rows
                if any(user not in doomed or user in kept_rows for user in users[id])
            }
            if not more:
                break
            kept_rows |= more

        at = now()
        paths: list[str] = []
        for id in doomed:
            row = rows[id]
            if row.path is not None and row.purged_at is None:
                paths.append(row.path)
        for id in spared | kept_rows:
            row = rows[id]
            row.scope = "global"
            row.project_id = None
            row.character_id = None
            if id in kept_rows:
                row.removed_at = row.removed_at or at
                row.purged_at = row.purged_at or at
        session.flush()
        for start in range(0, len(kept_rows), BATCH):
            batch = sorted(kept_rows)[start : start + BATCH]
            session.execute(
                delete(tables.AssetTag).where(tables.AssetTag.asset_id.in_(batch))
            )
            session.execute(
                delete(tables.GroupAsset).where(tables.GroupAsset.asset_id.in_(batch))
            )
        gone = doomed - kept_rows
        batches = [
            sorted(gone)[start : start + BATCH] for start in range(0, len(gone), BATCH)
        ]
        # What they were made from first: one of them may be the source of
        # another, in a later batch.
        for batch in batches:
            session.execute(
                delete(tables.AssetSourceLink).where(
                    tables.AssetSourceLink.asset_id.in_(batch)
                )
            )
        for batch in batches:
            session.execute(delete(tables.Asset).where(tables.Asset.id.in_(batch)))
        session.expire_all()

        # A record kept only for what was made from it goes with the last
        # asset made from it.
        while True:
            orphans = session.scalars(
                select(tables.Asset.id).where(
                    tables.Asset.purged_at.is_not(None),
                    tables.Asset.id.not_in(
                        select(tables.AssetSourceLink.source_asset_id)
                    ),
                )
            ).all()
            if not orphans:
                break
            session.execute(delete(tables.Asset).where(tables.Asset.id.in_(orphans)))
            gone |= set(orphans)
        assets.prune_tags(session)

        if owners["projects"]:
            session.execute(
                delete(tables.Action).where(
                    tables.Action.project_id.in_(owners["projects"])
                )
            )
            session.execute(
                delete(tables.Project).where(tables.Project.id.in_(owners["projects"]))
            )
        if owners["characters"]:
            session.execute(
                delete(tables.Character).where(
                    tables.Character.id.in_(owners["characters"])
                )
            )
        forget_in_changes(session, doomed | owners["projects"] | owners["characters"])

        change.record("removed-items", named)
        for resource in ("assets", "projects", "characters", "removed-items"):
            change.notify(resource)
        change.notify("tags")
        change.notify("groups")
        kept = assets.answer(
            session,
            store,
            list(
                session.scalars(
                    select(tables.Asset)
                    .where(tables.Asset.id.in_(spared))
                    .order_by(tables.Asset.id)
                )
            ),
        )

    for path in paths:
        try:
            files.delete(store.data_folder / path)
        except OSError:
            # The next start deletes what is left of it.
            logger.exception("Could not delete %s", path)
    return Purged(kept_as_global=kept)


def purge_removed_items(work: Work, request: PurgeRequest) -> Purged:
    items = (
        all_removed(work.session)
        if request.all
        else [(item.resource, item.id) for item in request.items]
    )
    return purge(work, items)
