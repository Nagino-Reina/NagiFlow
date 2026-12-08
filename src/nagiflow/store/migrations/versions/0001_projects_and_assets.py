"""projects and assets

Revision ID: 0001
Revises:
Create Date: 2026-12-08

"""

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None

REMOVED = sa.text("removed_at IS NOT NULL")


def upgrade() -> None:
    op.create_table(
        "character",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("removed_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("name <> ''", name=op.f("ck_character_name_not_empty")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_character")),
    )
    op.create_index(
        "ix_character_removed_at", "character", ["removed_at"], sqlite_where=REMOVED
    )

    op.create_table(
        "group",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("name <> ''", name=op.f("ck_group_name_not_empty")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_group")),
        sa.UniqueConstraint("name", name=op.f("uq_group_name")),
    )

    op.create_table(
        "licence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("spdx_id", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("text_location", sa.String(), nullable=True),
        sa.Column("commercial_use", sa.String(), nullable=False),
        sa.Column("attribution", sa.String(), nullable=False),
        sa.Column("other_conditions", sa.Text(), nullable=True),
        sa.Column("entered_by", sa.String(), nullable=False),
        sa.CheckConstraint(
            "attribution IN ('required', 'not_required', 'unknown')",
            name=op.f("ck_licence_attribution"),
        ),
        sa.CheckConstraint(
            "commercial_use IN ('allowed', 'forbidden', 'conditional', 'unknown')",
            name=op.f("ck_licence_commercial_use"),
        ),
        sa.CheckConstraint(
            "entered_by IN ('module', 'download', 'creator')",
            name=op.f("ck_licence_entered_by"),
        ),
        sa.CheckConstraint(
            "spdx_id IS NOT NULL OR name IS NOT NULL",
            name=op.f("ck_licence_identified"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_licence")),
    )
    op.create_index(op.f("ix_licence_spdx_id"), "licence", ["spdx_id"])

    op.create_table(
        "project",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("removed_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("kind IN ('audiobook')", name=op.f("ck_project_kind")),
        sa.CheckConstraint("name <> ''", name=op.f("ck_project_name_not_empty")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project")),
    )
    op.create_index(
        "ix_project_removed_at", "project", ["removed_at"], sqlite_where=REMOVED
    )

    op.create_table(
        "setting",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_setting")),
    )

    op.create_table(
        "tag",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.CheckConstraint("name <> ''", name=op.f("ck_tag_name_not_empty")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tag")),
        sa.UniqueConstraint("name", name=op.f("uq_tag_name")),
    )

    op.create_table(
        "action",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("operation", sa.String(), nullable=False),
        sa.Column("origin", sa.String(), nullable=False),
        sa.Column("assistant_note", sa.String(), nullable=True),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("changes", sa.JSON(none_as_null=True), nullable=True),
        sa.Column("undone", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("applies_to", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "origin IN ('screen', 'assistant', 'backend')",
            name=op.f("ck_action_origin"),
        ),
        sa.CheckConstraint(
            "applies_to < id", name=op.f("ck_action_applies_to_earlier")
        ),
        sa.ForeignKeyConstraint(
            ["applies_to"], ["action.id"], name=op.f("fk_action_applies_to_action")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["project.id"], name=op.f("fk_action_project_id_project")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_action")),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_action_project_id_id", "action", ["project_id", "id"])

    op.create_table(
        "asset",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("held_as", sa.String(), nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("character_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("path", sa.String(), nullable=True),
        sa.Column("extension", sa.String(), nullable=True),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("sha256", sa.String(), nullable=True),
        sa.Column(
            "protected", sa.Boolean(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column("removed_at", sa.DateTime(), nullable=True),
        sa.Column("purged_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("licence_id", sa.Uuid(), nullable=True),
        sa.Column("digital_source_type", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "(held_as = 'file') = (extension IS NOT NULL)",
            name=op.f("ck_asset_extension_of_file"),
        ),
        sa.CheckConstraint(
            "(held_as = 'records') = (path IS NULL)",
            name=op.f("ck_asset_path_unless_records"),
        ),
        sa.CheckConstraint(
            "(held_as = 'records') = (sha256 IS NULL)",
            name=op.f("ck_asset_sha256_unless_records"),
        ),
        sa.CheckConstraint(
            "(scope = 'character') = (character_id IS NOT NULL)",
            name=op.f("ck_asset_scope_character"),
        ),
        sa.CheckConstraint(
            "(scope = 'project') = (project_id IS NOT NULL)",
            name=op.f("ck_asset_scope_project"),
        ),
        sa.CheckConstraint(
            "held_as IN ('file', 'folder', 'records')", name=op.f("ck_asset_held_as")
        ),
        sa.CheckConstraint(
            "kind IN ('text', 'audio', 'image', 'video', 'model', 'other')",
            name=op.f("ck_asset_kind"),
        ),
        sa.CheckConstraint("name <> ''", name=op.f("ck_asset_name_not_empty")),
        sa.CheckConstraint(
            "scope IN ('global', 'project', 'character')", name=op.f("ck_asset_scope")
        ),
        sa.CheckConstraint(
            "purged_at IS NULL OR removed_at IS NOT NULL",
            name=op.f("ck_asset_purged_when_removed"),
        ),
        sa.ForeignKeyConstraint(
            ["character_id"],
            ["character.id"],
            name=op.f("fk_asset_character_id_character"),
        ),
        sa.ForeignKeyConstraint(
            ["licence_id"], ["licence.id"], name=op.f("fk_asset_licence_id_licence")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["project.id"], name=op.f("fk_asset_project_id_project")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_asset")),
        sa.UniqueConstraint("path", name=op.f("uq_asset_path")),
    )
    op.create_index(op.f("ix_asset_character_id"), "asset", ["character_id"])
    op.create_index(op.f("ix_asset_licence_id"), "asset", ["licence_id"])
    op.create_index(op.f("ix_asset_name"), "asset", ["name"])
    op.create_index(op.f("ix_asset_project_id"), "asset", ["project_id"])
    op.create_index(
        "ix_asset_removed_at", "asset", ["removed_at"], sqlite_where=REMOVED
    )

    op.create_table(
        "group_project",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["group.id"],
            name=op.f("fk_group_project_group_id_group"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["project.id"],
            name=op.f("fk_group_project_project_id_project"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "group_id", "project_id", name=op.f("pk_group_project")
        ),
    )
    op.create_index(
        op.f("ix_group_project_project_id"), "group_project", ["project_id"]
    )

    op.create_table(
        "asset_source_link",
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("source_asset_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("content_revision", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "asset_id <> source_asset_id",
            name=op.f("ck_asset_source_link_not_its_own_source"),
        ),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["asset.id"],
            name=op.f("fk_asset_source_link_asset_id_asset"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_asset_id"],
            ["asset.id"],
            name=op.f("fk_asset_source_link_source_asset_id_asset"),
        ),
        sa.PrimaryKeyConstraint(
            "asset_id", "source_asset_id", "role", name=op.f("pk_asset_source_link")
        ),
    )
    op.create_index(
        op.f("ix_asset_source_link_source_asset_id"),
        "asset_source_link",
        ["source_asset_id"],
    )

    op.create_table(
        "asset_tag",
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("tag_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["asset.id"],
            name=op.f("fk_asset_tag_asset_id_asset"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tag_id"],
            ["tag.id"],
            name=op.f("fk_asset_tag_tag_id_tag"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("asset_id", "tag_id", name=op.f("pk_asset_tag")),
    )
    op.create_index(op.f("ix_asset_tag_tag_id"), "asset_tag", ["tag_id"])

    op.create_table(
        "group_asset",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["asset.id"],
            name=op.f("fk_group_asset_asset_id_asset"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["group.id"],
            name=op.f("fk_group_asset_group_id_group"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("group_id", "asset_id", name=op.f("pk_group_asset")),
    )
    op.create_index(op.f("ix_group_asset_asset_id"), "group_asset", ["asset_id"])

    op.create_table(
        "model",
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("format", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["asset.id"],
            name=op.f("fk_model_asset_id_asset"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("asset_id", name=op.f("pk_model")),
    )


def downgrade() -> None:
    for table in (
        "model",
        "group_asset",
        "asset_tag",
        "asset_source_link",
        "group_project",
        "asset",
        "action",
        "tag",
        "setting",
        "project",
        "licence",
        "group",
        "character",
    ):
        op.drop_table(table)
