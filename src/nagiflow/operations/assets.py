"""Assets: every piece of content the tool holds."""

import re
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Self
from uuid import UUID, uuid7

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, func, insert, select, tuple_
from sqlalchemy.orm import Session

from nagiflow.api.problems import ProblemError
from nagiflow.modules.formats import MODEL_FORMATS
from nagiflow.operations import licences
from nagiflow.operations.characters import find_character_in_use
from nagiflow.operations.membership import (
    check_groups_exist,
    group_ids_by_member,
    group_ids_of,
    set_group_ids,
)
from nagiflow.operations.paging import Page, decode_page_token, encode_page_token
from nagiflow.operations.projects import Project, find_project_in_use
from nagiflow.operations.projects import answer as answer_projects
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
from nagiflow.operations.work import Change, Work
from nagiflow.store import files, tables
from nagiflow.store.base import now
from nagiflow.store.startup import Store

AssetKind = Literal["text", "audio", "image", "video", "model", "other"]
Scope = Literal["global", "project", "character"]
AssetOrder = Literal["created_at", "created_at desc", "name", "name desc"]

EXTENSION = re.compile(r"[A-Za-z0-9]{1,16}")


class Asset(BaseModel):
    id: UUID
    kind: AssetKind
    held_as: str
    scope: Scope
    project_id: UUID | None
    character_id: UUID | None
    name: str
    description: str | None
    extension: str | None
    size: int | None
    sha256: str | None
    protected: bool
    removed_at: datetime | None
    purged_at: datetime | None
    source: str | None
    licence_id: UUID | None
    digital_source_type: str | None
    created_at: datetime
    tags: list[str]
    group_ids: list[UUID]
    format: str | None
    licence: licences.Licence | None
    missing: bool
    deletes_at: datetime | None


class AssetSource(BaseModel):
    role: str
    asset: Asset
    purged: bool


class AssetUse(BaseModel):
    project: Project | None
    as_: str = Field(serialization_alias="as")


class TagCount(BaseModel):
    name: str
    asset_count: int


class FormatFile(BaseModel):
    name: str
    description: str


class ModelFormat(BaseModel):
    name: str
    function: str
    files: list[FormatFile]


class UploadTaken(BaseModel):
    id: UUID
    file_name: str


class ModelFile(BaseModel):
    name: str
    upload_id: UUID


def invalid(detail: str) -> ProblemError:
    return ProblemError(422, "invalid_request", "The request is not valid", detail)


def check_placement_shape(
    scope: str, project_id: UUID | None, character_id: UUID | None
) -> None:
    if (scope == "project") != (project_id is not None):
        raise ValueError("project_id is given exactly when scope is project")
    if (scope == "character") != (character_id is not None):
        raise ValueError("character_id is given exactly when scope is character")


class NewAsset(BaseModel):
    name: Name
    kind: AssetKind
    scope: Scope
    project_id: UUID | None = None
    character_id: UUID | None = None
    upload: UploadTaken | None = None
    format: str | None = None
    files: list[ModelFile] | None = None
    description: str | None = None
    source: str | None = None
    licence_id: UUID | None = None
    protected: bool = False
    tags: list[Name] = []
    group_ids: list[UUID] = []

    @model_validator(mode="after")
    def consistent(self) -> Self:
        check_placement_shape(self.scope, self.project_id, self.character_id)
        folder = self.format is not None and self.files is not None
        if (self.upload is not None) == folder or (
            (self.format is None) != (self.files is None)
        ):
            raise ValueError("either upload, or format with files, is needed")
        if folder and self.kind != "model":
            raise ValueError("only a model is held as a folder")
        return self


class AssetUpdate(BaseModel):
    # A member that is left out keeps its value; null clears one that may be
    # empty.
    name: Name = Field(default=None)  # type: ignore[assignment]
    description: str | None = None
    source: str | None = None
    licence_id: UUID | None = None
    protected: bool = Field(default=None)  # type: ignore[assignment]
    scope: Scope = Field(default=None)  # type: ignore[assignment]
    project_id: UUID | None = None
    character_id: UUID | None = None
    tags: list[Name] = Field(default=None)  # type: ignore[assignment]
    group_ids: list[UUID] = Field(default=None)  # type: ignore[assignment]


class AssetsUpdate(BaseModel):
    ids: list[UUID]
    source: str | None = None
    licence_id: UUID | None = None
    protected: bool = Field(default=None)  # type: ignore[assignment]
    scope: Scope = Field(default=None)  # type: ignore[assignment]
    project_id: UUID | None = None
    character_id: UUID | None = None
    add_tags: list[Name] = []
    remove_tags: list[Name] = []
    add_group_ids: list[UUID] = []
    remove_group_ids: list[UUID] = []


class Assets(BaseModel):
    items: list[Asset]


# --- tags ---


def tags_by_asset(session: Session, ids: Iterable[UUID]) -> dict[UUID, list[str]]:
    found: dict[UUID, list[str]] = {id: [] for id in ids}
    rows = session.execute(
        select(tables.AssetTag.asset_id, tables.Tag.name)
        .join(tables.Tag, tables.Tag.id == tables.AssetTag.tag_id)
        .where(tables.AssetTag.asset_id.in_(list(found)))
        .order_by(tables.Tag.name)
    )
    for asset, name in rows:
        found[asset].append(name)
    return found


def prune_tags(session: Session) -> None:
    """A tag exists while an asset carries it."""
    session.execute(
        delete(tables.Tag).where(tables.Tag.id.not_in(select(tables.AssetTag.tag_id)))
    )


def set_tags(session: Session, asset_id: UUID, names: Iterable[str]) -> None:
    wanted = set(names)
    known = dict(
        session.execute(
            select(tables.Tag.name, tables.Tag.id).where(tables.Tag.name.in_(wanted))
        ).all()
    )
    for name in wanted - set(known):
        tag = tables.Tag(name=name)
        session.add(tag)
        session.flush()
        known[name] = tag.id
    session.execute(delete(tables.AssetTag).where(tables.AssetTag.asset_id == asset_id))
    if wanted:
        session.execute(
            insert(tables.AssetTag),
            [{"asset_id": asset_id, "tag_id": known[name]} for name in wanted],
        )
    prune_tags(session)


def list_tags(session: Session, q: str | None = None) -> Page[TagCount]:
    query = (
        select(tables.Tag.name, func.count(tables.Asset.id))
        .join(tables.AssetTag, tables.AssetTag.tag_id == tables.Tag.id)
        .outerjoin(
            tables.Asset,
            (tables.Asset.id == tables.AssetTag.asset_id)
            & tables.Asset.removed_at.is_(None),
        )
        .group_by(tables.Tag.id)
        .order_by(tables.Tag.name)
    )
    if q:
        query = query.where(tables.Tag.name.startswith(q, autoescape=True))
    return Page(
        items=[
            TagCount(name=name, asset_count=count)
            for name, count in session.execute(query)
        ]
    )


# --- reading ---


def line_of(row: tables.Asset) -> UUID | None:
    """The line of undo an edit of the asset is on."""
    return row.project_id if row.scope == "project" else None


def answer(session: Session, store: Store, rows: list[tables.Asset]) -> list[Asset]:
    ids = [row.id for row in rows]
    period = removal_period(session)
    tags = tags_by_asset(session, ids)
    groups = group_ids_by_member(session, tables.GroupAsset, ids)
    formats = dict(
        session.execute(
            select(tables.Model.asset_id, tables.Model.format).where(
                tables.Model.asset_id.in_(ids)
            )
        ).all()
    )
    licence_ids = {row.licence_id for row in rows if row.licence_id is not None}
    terms = {
        row.id: licences.answer(row)
        for row in session.scalars(
            select(tables.Licence).where(tables.Licence.id.in_(licence_ids))
        )
    }
    return [
        Asset(
            id=row.id,
            kind=row.kind,  # type: ignore[arg-type]
            held_as=row.held_as,
            scope=row.scope,  # type: ignore[arg-type]
            project_id=row.project_id,
            character_id=row.character_id,
            name=row.name,
            description=row.description,
            extension=row.extension,
            size=row.size,
            sha256=row.sha256,
            protected=row.protected,
            removed_at=row.removed_at,
            purged_at=row.purged_at,
            source=row.source,
            licence_id=row.licence_id,
            digital_source_type=row.digital_source_type,
            created_at=row.created_at,
            tags=tags[row.id],
            group_ids=groups[row.id],
            format=formats.get(row.id),
            licence=terms.get(row.licence_id) if row.licence_id else None,
            missing=(
                row.path is not None
                and row.purged_at is None
                and not (store.data_folder / row.path).exists()
            ),
            deletes_at=deletes_at(row.removed_at, period),
        )
        for row in rows
    ]


def find_asset(session: Session, id: UUID) -> tables.Asset:
    row = session.get(tables.Asset, id)
    if row is None:
        raise not_found("asset", id)
    return row


def find_asset_in_use(session: Session, id: UUID) -> tables.Asset:
    row = find_asset(session, id)
    if row.purged_at is not None:
        raise not_found("asset", id)
    if row.removed_at is not None:
        raise removed("asset", id)
    return row


def get_asset(session: Session, store: Store, id: UUID) -> Asset:
    return answer(session, store, [find_asset(session, id)])[0]


def list_assets(
    session: Session,
    store: Store,
    *,
    scope: Scope | None = None,
    project_id: UUID | None = None,
    character_id: UUID | None = None,
    kind: AssetKind | None = None,
    tags: list[str] | None = None,
    group_id: UUID | None = None,
    q: str | None = None,
    order_by: AssetOrder = "created_at desc",
    page_size: int = 100,
    page_token: str | None = None,
) -> Page[Asset]:
    asset = tables.Asset
    query = (
        select(asset)
        .outerjoin(tables.Project, tables.Project.id == asset.project_id)
        .outerjoin(tables.Character, tables.Character.id == asset.character_id)
        .where(
            asset.removed_at.is_(None),
            tables.Project.removed_at.is_(None),
            tables.Character.removed_at.is_(None),
        )
    )
    if scope is not None:
        query = query.where(asset.scope == scope)
    if project_id is not None:
        query = query.where(asset.project_id == project_id)
    if character_id is not None:
        query = query.where(asset.character_id == character_id)
    if kind is not None:
        query = query.where(asset.kind == kind)
    for tag in tags or []:
        query = query.where(
            asset.id.in_(
                select(tables.AssetTag.asset_id)
                .join(tables.Tag, tables.Tag.id == tables.AssetTag.tag_id)
                .where(tables.Tag.name == tag)
            )
        )
    if group_id is not None:
        query = query.where(
            asset.id.in_(
                select(tables.GroupAsset.asset_id).where(
                    tables.GroupAsset.group_id == group_id
                )
            )
        )
    if q:
        query = query.where(name_contains(asset.name, q))

    # The identifier begins with the time of creation and orders the same
    # way; it also settles the order of equal names.
    by_name = order_by.startswith("name")
    descending = order_by.endswith(" desc")
    position = tuple_(asset.name, asset.id) if by_name else tuple_(asset.id)
    if page_token is not None:
        last = decode_page_token(page_token, 2 if by_name else 1)
        try:
            last[-1] = UUID(last[-1])
        except ValueError, TypeError, AttributeError:
            raise invalid("page_token is not one this list gave") from None
        after = tuple_(*last)
        query = query.where(position < after if descending else position > after)
    columns = [asset.name, asset.id] if by_name else [asset.id]
    query = query.order_by(
        *(column.desc() if descending else column for column in columns)
    )
    rows = list(session.scalars(query.limit(page_size + 1)).all())
    more = len(rows) > page_size
    rows = rows[:page_size]
    token = None
    if more:
        end = rows[-1]
        token = encode_page_token([end.name, str(end.id)] if by_name else [str(end.id)])
    return Page(items=answer(session, store, rows), next_page_token=token)


def list_asset_sources(session: Session, store: Store, id: UUID) -> Page[AssetSource]:
    find_asset(session, id)
    links = session.execute(
        select(tables.AssetSourceLink.role, tables.Asset)
        .join(tables.Asset, tables.Asset.id == tables.AssetSourceLink.source_asset_id)
        .where(tables.AssetSourceLink.asset_id == id)
        .order_by(tables.AssetSourceLink.role, tables.Asset.id)
    ).all()
    answered = answer(session, store, [row for _, row in links])
    return Page(
        items=[
            AssetSource(role=role, asset=asset, purged=asset.purged_at is not None)
            for (role, _), asset in zip(links, answered, strict=True)
        ]
    )


def list_asset_uses(session: Session, id: UUID) -> Page[AssetUse]:
    find_asset(session, id)
    made = session.scalars(
        select(tables.Asset)
        .join(
            tables.AssetSourceLink,
            tables.AssetSourceLink.asset_id == tables.Asset.id,
        )
        .where(
            tables.AssetSourceLink.source_asset_id == id,
            tables.Asset.purged_at.is_(None),
        )
        .order_by(tables.Asset.id)
    ).all()
    project_ids = {row.project_id for row in made if row.project_id is not None}
    projects = {
        project.id: project
        for project in answer_projects(
            session,
            list(
                session.scalars(
                    select(tables.Project).where(tables.Project.id.in_(project_ids))
                )
            ),
        )
    }
    return Page(
        items=[
            AssetUse(
                project=projects[row.project_id] if row.project_id else None,
                as_="source",
            )
            for row in made
        ]
    )


def list_model_formats() -> Page[ModelFormat]:
    return Page(
        items=[
            ModelFormat(
                name=format.name,
                function=format.function,
                files=[
                    FormatFile(name=file.name, description=file.description)
                    for file in format.files
                ],
            )
            for format in MODEL_FORMATS.values()
        ]
    )


def content_of(session: Session, store: Store, id: UUID) -> tuple[tables.Asset, Path]:
    row = find_asset(session, id)
    path = None if row.path is None else store.data_folder / row.path
    if path is None or row.purged_at is not None or not path.exists():
        raise ProblemError(
            404,
            "asset_content_missing",
            "The asset has no content to read",
            f"The asset {id} is held as records, was deleted for good, "
            "or its file was not found",
        )
    return row, path


# --- changing ---


class AssetEdits:
    """How undo and redo read and set an asset."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None:
        row = session.get(tables.Asset, id)
        if row is None or row.purged_at is not None:
            return None
        return {
            "name": row.name,
            "description": row.description,
            "source": row.source,
            "licence_id": None if row.licence_id is None else str(row.licence_id),
            "protected": row.protected,
            "placement": {
                "scope": row.scope,
                "project_id": None if row.project_id is None else str(row.project_id),
                "character_id": (
                    None if row.character_id is None else str(row.character_id)
                ),
            },
            "tags": tags_by_asset(session, [id])[id],
            "group_ids": [
                str(group) for group in group_ids_of(session, tables.GroupAsset, id)
            ],
            "removed_at": time_text(row.removed_at),
        }

    def write(self, session: Session, id: UUID, values: dict[str, Any]) -> list[str]:
        row = session.get(tables.Asset, id)
        assert row is not None
        refused = []
        values = dict(values)
        licence = values.get("licence_id")
        if licence and session.get(tables.Licence, UUID(licence)) is None:
            refused.append("licence_id")
            del values["licence_id"]
        placement = values.get("placement")
        if placement and (
            (
                placement["project_id"]
                and session.get(tables.Project, UUID(placement["project_id"])) is None
            )
            or (
                placement["character_id"]
                and session.get(tables.Character, UUID(placement["character_id"]))
                is None
            )
        ):
            refused.append("placement")
            del values["placement"]
        set_members(session, row, values)
        return refused


EDITS = AssetEdits()


def set_members(session: Session, row: tables.Asset, values: dict[str, Any]) -> None:
    """Sets members of an asset from their values in the record of changes."""
    for member in ("name", "description", "source", "protected"):
        if member in values:
            setattr(row, member, values[member])
    if "licence_id" in values:
        licence = values["licence_id"]
        row.licence_id = None if licence is None else UUID(licence)
    if "placement" in values:
        placement = values["placement"]
        row.scope = placement["scope"]
        row.project_id = (
            None if placement["project_id"] is None else UUID(placement["project_id"])
        )
        row.character_id = (
            None
            if placement["character_id"] is None
            else UUID(placement["character_id"])
        )
    if "removed_at" in values:
        row.removed_at = text_time(values["removed_at"])
    session.flush()
    if "tags" in values:
        set_tags(session, row.id, values["tags"])
    if "group_ids" in values:
        set_group_ids(
            session,
            tables.GroupAsset,
            row.id,
            [UUID(group) for group in values["group_ids"]],
        )


def edit(change: Change, edits: list[tuple[tables.Asset, dict[str, Any]]]) -> None:
    """Sets the given values on each asset and records the change: one
    action for each line of undo the assets are on."""
    session = change.session
    lines: dict[UUID | None, list[tuple[tables.Asset, dict[str, Any]]]] = {}
    for row, values in edits:
        line = line_of(row)
        before = EDITS.read(session, row.id)
        set_members(session, row, values)
        after = EDITS.read(session, row.id)
        assert before is not None and after is not None
        entry = difference("assets", row.id, before, after)
        if entry is None:
            continue
        lines.setdefault(line, []).append((row, entry))
        change.notify("assets", row.id)
        for member, others in (
            ("tags", ("tags",)),
            ("group_ids", ("groups",)),
            ("removed_at", ("removed-items", "tags", "groups")),
        ):
            if member in entry["after"]:
                for other in others:
                    change.notify(other)
    for line, changed in lines.items():
        change.record(
            "assets",
            [(row.id, row.name) for row, _ in changed],
            project_id=line,
            changes=[entry for _, entry in changed],
        )


def check_placement(
    session: Session, scope: str, project_id: UUID | None, character_id: UUID | None
) -> None:
    try:
        check_placement_shape(scope, project_id, character_id)
    except ValueError as error:
        raise invalid(str(error)) from None
    if project_id is not None:
        find_project_in_use(session, project_id)
    if character_id is not None:
        find_character_in_use(session, character_id)


def placement_value(
    scope: str, project_id: UUID | None, character_id: UUID | None
) -> dict[str, Any]:
    return {
        "scope": scope,
        "project_id": None if project_id is None else str(project_id),
        "character_id": None if character_id is None else str(character_id),
    }


def shared_values(
    session: Session, update: AssetUpdate | AssetsUpdate
) -> dict[str, Any]:
    """The members that one asset and several are changed by alike."""
    given = update.model_fields_set
    values: dict[str, Any] = {}
    if "source" in given:
        values["source"] = update.source
    if "protected" in given:
        values["protected"] = update.protected
    if "licence_id" in given:
        if update.licence_id is not None:
            licences.find_licence(session, update.licence_id)
        values["licence_id"] = (
            None if update.licence_id is None else str(update.licence_id)
        )
    if "scope" in given:
        check_placement(session, update.scope, update.project_id, update.character_id)
        values["placement"] = placement_value(
            update.scope, update.project_id, update.character_id
        )
    elif given & {"project_id", "character_id"}:
        raise invalid("project_id and character_id are given together with scope")
    return values


def update_asset(change: Change, store: Store, id: UUID, update: AssetUpdate) -> Asset:
    session = change.session
    row = find_asset_in_use(session, id)
    given = update.model_fields_set
    values = shared_values(session, update)
    if "name" in given:
        values["name"] = update.name
    if "description" in given:
        values["description"] = update.description
    if "tags" in given:
        values["tags"] = sorted(set(update.tags))
    if "group_ids" in given:
        check_groups_exist(session, update.group_ids)
        values["group_ids"] = sorted(str(group) for group in set(update.group_ids))
    edit(change, [(row, values)])
    return answer(session, store, [row])[0]


def update_assets(change: Change, store: Store, update: AssetsUpdate) -> Assets:
    session = change.session
    rows = [find_asset_in_use(session, id) for id in dict.fromkeys(update.ids)]
    shared = shared_values(session, update)
    check_groups_exist(session, update.add_group_ids)
    edits = []
    for row in rows:
        values = dict(shared)
        if update.add_tags or update.remove_tags:
            tags = set(tags_by_asset(session, [row.id])[row.id])
            values["tags"] = sorted(
                (tags | set(update.add_tags)) - set(update.remove_tags)
            )
        if update.add_group_ids or update.remove_group_ids:
            groups = set(group_ids_of(session, tables.GroupAsset, row.id))
            groups = (groups | set(update.add_group_ids)) - set(update.remove_group_ids)
            values["group_ids"] = sorted(str(group) for group in groups)
        edits.append((row, values))
    edit(change, edits)
    return Assets(items=answer(session, store, rows))


def delete_asset(change: Change, id: UUID) -> None:
    row = find_asset_in_use(change.session, id)
    edit(change, [(row, {"removed_at": time_text(now())})])


def delete_assets(change: Change, ids: list[UUID]) -> None:
    rows = [find_asset_in_use(change.session, id) for id in dict.fromkeys(ids)]
    at = time_text(now())
    edit(change, [(row, {"removed_at": at}) for row in rows])


def restore_asset(change: Change, store: Store, id: UUID) -> Asset:
    row = find_asset(change.session, id)
    if row.purged_at is not None:
        raise not_found("asset", id)
    if row.removed_at is None:
        raise not_removed("asset", id)
    edit(change, [(row, {"removed_at": None})])
    return answer(change.session, store, [row])[0]


def upload_not_found(id: UUID) -> ProblemError:
    return ProblemError(404, "upload_not_found", "Upload not found", f"No upload {id}")


def create_asset(work: Work, new: NewAsset) -> Asset:
    """Puts the uploads in their place under `assets/`, then writes the
    record, so that a record never refers to a file that is not there."""
    store = work.store
    session = work.session
    check_placement(session, new.scope, new.project_id, new.character_id)
    if new.licence_id is not None:
        licences.find_licence(session, new.licence_id)
    check_groups_exist(session, new.group_ids)

    id = uuid7()
    created_at = now()
    if new.upload is not None:
        upload = store.received.get(new.upload.id)
        if upload is None:
            raise upload_not_found(new.upload.id)
        suffix = Path(new.upload.file_name).suffix.removeprefix(".")
        extension: str | None = suffix.lower() if EXTENSION.fullmatch(suffix) else ""
        location = files.asset_location(id, created_at, extension)
        held_as, size, sha256 = "file", upload.size, upload.sha256
        moves = [(upload.id, store.data_folder / location)]
    else:
        assert new.format is not None and new.files is not None
        format = MODEL_FORMATS.get(new.format)
        if format is None:
            raise invalid(f"{new.format!r} is not a model format of several files")
        listed = {file.name for file in format.files}
        given = [file.name for file in new.files]
        if set(given) != listed or len(given) != len(listed):
            missing = sorted(listed - set(given))
            surplus = sorted(set(given) - listed)
            raise ProblemError(
                422,
                "model_files_mismatch",
                "The files are not those the format lists",
                f"missing: {', '.join(missing) or 'none'}; "
                f"not of the format: {', '.join(surplus) or 'none'}",
            )
        uploads = {}
        for file in new.files:
            taken = store.received.get(file.upload_id)
            if taken is None:
                raise upload_not_found(file.upload_id)
            uploads[file.name] = taken
        extension = None
        location = files.asset_location(id, created_at, None)
        held_as = "folder"
        size = sum(taken.size for taken in uploads.values())
        sha256 = files.hash_listing(
            {name: taken.sha256 for name, taken in uploads.items()}
        )
        moves = [
            (taken.id, store.data_folder / location / name)
            for name, taken in uploads.items()
        ]

    placed: list[tuple[UUID, Path]] = []
    try:
        for upload_id, target in moves:
            files.move(store.uploads / str(upload_id), target)
            placed.append((upload_id, target))
        with work.change("create_asset") as change:
            check_placement(session, new.scope, new.project_id, new.character_id)
            row = tables.Asset(
                id=id,
                kind=new.kind,
                held_as=held_as,
                scope=new.scope,
                project_id=new.project_id,
                character_id=new.character_id,
                name=new.name,
                description=new.description,
                path=location,
                extension=extension,
                size=size,
                sha256=sha256,
                protected=new.protected,
                source=new.source,
                licence_id=new.licence_id,
                created_at=created_at,
            )
            session.add(row)
            session.flush()
            if new.format is not None:
                session.add(tables.Model(asset_id=id, format=new.format))
            if new.tags:
                set_tags(session, id, new.tags)
                change.notify("tags")
            if new.group_ids:
                set_group_ids(session, tables.GroupAsset, id, new.group_ids)
                change.notify("groups")
            session.flush()
            change.record("assets", [(id, row.name)], project_id=line_of(row))
            change.notify("assets", id)
            created = answer(session, store, [row])[0]
    except BaseException:
        # The uploads go back, so that the import can be tried again.
        for upload_id, target in reversed(placed):
            files.move(target, store.uploads / str(upload_id))
        if held_as == "folder":
            files.delete(store.data_folder / location)
        raise
    for upload_id, _ in moves:
        store.received.pop(upload_id, None)
    return created
