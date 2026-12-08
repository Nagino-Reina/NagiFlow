"""The tables of projects and assets."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID, uuid7

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from nagiflow.store.base import Base, UtcDateTime, now

PROJECT_KINDS = ("audiobook",)
COMMERCIAL_USES = ("allowed", "forbidden", "conditional", "unknown")
ATTRIBUTIONS = ("required", "not_required", "unknown")
LICENCE_SOURCES = ("module", "download", "creator")
ASSET_KINDS = ("text", "audio", "image", "video", "model", "other")
HELD_AS = ("file", "folder", "records")
SCOPES = ("global", "project", "character")
ORIGINS = ("screen", "assistant", "backend")


def one_of(column: str, values: Sequence[str]) -> CheckConstraint:
    listed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({listed})", name=column)


def not_empty(column: str) -> CheckConstraint:
    return CheckConstraint(f"{column} <> ''", name=f"{column}_not_empty")


def removed_index(table: str) -> Index:
    return Index(
        f"ix_{table}_removed_at",
        "removed_at",
        sqlite_where=text("removed_at IS NOT NULL"),
    )


class Project(Base):
    __tablename__ = "project"
    __table_args__ = (
        not_empty("name"),
        one_of("kind", PROJECT_KINDS),
        removed_index("project"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    name: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    removed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)


class Character(Base):
    __tablename__ = "character"
    __table_args__ = (not_empty("name"), removed_index("character"))

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    removed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)


class Licence(Base):
    __tablename__ = "licence"
    __table_args__ = (
        CheckConstraint("spdx_id IS NOT NULL OR name IS NOT NULL", name="identified"),
        one_of("commercial_use", COMMERCIAL_USES),
        one_of("attribution", ATTRIBUTIONS),
        one_of("entered_by", LICENCE_SOURCES),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    spdx_id: Mapped[str | None] = mapped_column(String, index=True)
    name: Mapped[str | None] = mapped_column(String)
    text_location: Mapped[str | None] = mapped_column(String)
    commercial_use: Mapped[str] = mapped_column(String, default="unknown")
    attribution: Mapped[str] = mapped_column(String, default="unknown")
    other_conditions: Mapped[str | None] = mapped_column(Text)
    entered_by: Mapped[str] = mapped_column(String)


class Asset(Base):
    __tablename__ = "asset"
    __table_args__ = (
        not_empty("name"),
        one_of("kind", ASSET_KINDS),
        one_of("held_as", HELD_AS),
        one_of("scope", SCOPES),
        CheckConstraint(
            "(scope = 'project') = (project_id IS NOT NULL)", name="scope_project"
        ),
        CheckConstraint(
            "(scope = 'character') = (character_id IS NOT NULL)",
            name="scope_character",
        ),
        CheckConstraint(
            "(held_as = 'records') = (path IS NULL)", name="path_unless_records"
        ),
        CheckConstraint(
            "(held_as = 'records') = (sha256 IS NULL)", name="sha256_unless_records"
        ),
        CheckConstraint(
            "(held_as = 'file') = (extension IS NOT NULL)", name="extension_of_file"
        ),
        CheckConstraint(
            "purged_at IS NULL OR removed_at IS NOT NULL", name="purged_when_removed"
        ),
        removed_index("asset"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    kind: Mapped[str] = mapped_column(String)
    held_as: Mapped[str] = mapped_column(String)
    scope: Mapped[str] = mapped_column(String)
    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("project.id"), index=True
    )
    character_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("character.id"), index=True
    )
    name: Mapped[str] = mapped_column(String, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    path: Mapped[str | None] = mapped_column(String, unique=True)
    extension: Mapped[str | None] = mapped_column(String)
    size: Mapped[int | None] = mapped_column(Integer)
    sha256: Mapped[str | None] = mapped_column(String)
    protected: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false()
    )
    removed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    purged_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    source: Mapped[str | None] = mapped_column(Text)
    licence_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("licence.id"), index=True
    )
    digital_source_type: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)


class AssetSourceLink(Base):
    __tablename__ = "asset_source_link"
    __table_args__ = (
        CheckConstraint("asset_id <> source_asset_id", name="not_its_own_source"),
    )

    asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("asset.id", ondelete="CASCADE"), primary_key=True
    )
    source_asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("asset.id"), primary_key=True, index=True
    )
    role: Mapped[str] = mapped_column(String, primary_key=True)
    content_revision: Mapped[int | None] = mapped_column(Integer)


class Model(Base):
    __tablename__ = "model"

    asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("asset.id", ondelete="CASCADE"), primary_key=True
    )
    format: Mapped[str] = mapped_column(String)


class Tag(Base):
    __tablename__ = "tag"
    __table_args__ = (not_empty("name"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    name: Mapped[str] = mapped_column(String, unique=True)


class AssetTag(Base):
    __tablename__ = "asset_tag"

    asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("asset.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[UUID] = mapped_column(
        ForeignKey("tag.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Group(Base):
    __tablename__ = "group"
    __table_args__ = (not_empty("name"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    name: Mapped[str] = mapped_column(String, unique=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)


class GroupProject(Base):
    __tablename__ = "group_project"

    group_id: Mapped[UUID] = mapped_column(
        ForeignKey("group.id", ondelete="CASCADE"), primary_key=True
    )
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("project.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class GroupAsset(Base):
    __tablename__ = "group_asset"

    group_id: Mapped[UUID] = mapped_column(
        ForeignKey("group.id", ondelete="CASCADE"), primary_key=True
    )
    asset_id: Mapped[UUID] = mapped_column(
        ForeignKey("asset.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Setting(Base):
    __tablename__ = "setting"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)


class Action(Base):
    __tablename__ = "action"
    __table_args__ = (
        one_of("origin", ORIGINS),
        CheckConstraint("applies_to < id", name="applies_to_earlier"),
        Index("ix_action_project_id_id", "project_id", "id"),
        # An identifier is never given again after its row is deleted: it is
        # also the revision that a source link refers to.
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[UUID | None] = mapped_column(ForeignKey("project.id"))
    operation: Mapped[str] = mapped_column(String)
    origin: Mapped[str] = mapped_column(String)
    assistant_note: Mapped[str | None] = mapped_column(String)
    summary: Mapped[Any] = mapped_column(JSON)
    changes: Mapped[Any | None] = mapped_column(JSON(none_as_null=True))
    undone: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    applies_to: Mapped[int | None] = mapped_column(ForeignKey("action.id"))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
