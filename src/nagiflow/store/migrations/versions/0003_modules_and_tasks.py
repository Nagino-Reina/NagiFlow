"""modules and tasks

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10

"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None

STATES = "state IN ('waiting', 'running', 'finished', 'cancelled', 'failed')"


def upgrade() -> None:
    op.create_table(
        "function_default",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("function", sa.String(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("module_name", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["project.id"],
            name=op.f("fk_function_default_project_id_project"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_function_default")),
        sa.UniqueConstraint(
            "function", "project_id", name=op.f("uq_function_default_function")
        ),
    )
    op.create_index(
        "ix_function_default_function",
        "function_default",
        ["function"],
        unique=True,
        sqlite_where=sa.text("project_id IS NULL"),
    )

    op.create_table(
        "module",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("folder", sa.String(), nullable=False),
        sa.Column("licence_id", sa.Uuid(), nullable=False),
        sa.Column("engine_licence_id", sa.Uuid(), nullable=True),
        sa.Column("protocol_version", sa.String(), nullable=False),
        sa.Column("declaration_sha256", sa.String(), nullable=False),
        sa.Column("interpreter_path", sa.String(), nullable=True),
        sa.Column("settings", sa.JSON(none_as_null=True), nullable=True),
        sa.Column("environment_built_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["engine_licence_id"],
            ["licence.id"],
            name=op.f("fk_module_engine_licence_id_licence"),
        ),
        sa.ForeignKeyConstraint(
            ["licence_id"], ["licence.id"], name=op.f("fk_module_licence_id_licence")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_module")),
        sa.UniqueConstraint("name", "version", name=op.f("uq_module_name")),
    )

    op.create_table(
        "module_memory",
        sa.Column("module_id", sa.Uuid(), nullable=False),
        sa.Column("mode", sa.String(), nullable=False),
        sa.Column("graphics_memory", sa.Integer(), nullable=True),
        sa.Column("system_memory", sa.Integer(), nullable=True),
        sa.Column("measured_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["module_id"],
            ["module.id"],
            name=op.f("fk_module_memory_module_id_module"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("module_id", "mode", name=op.f("pk_module_memory")),
    )

    op.create_table(
        "task",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("operation", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("function", sa.String(), nullable=True),
        sa.Column("module_id", sa.Uuid(), nullable=True),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "placed_by_creator",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("passed_over_since", sa.DateTime(), nullable=True),
        sa.Column("cleared_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(STATES, name=op.f("ck_task_state")),
        sa.ForeignKeyConstraint(
            ["module_id"], ["module.id"], name=op.f("fk_task_module_id_module")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["project.id"],
            name=op.f("fk_task_project_id_project"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_task")),
    )
    op.create_index(op.f("ix_task_project_id"), "task", ["project_id"])
    op.create_index("ix_task_state_position", "task", ["state", "position"])

    op.create_table(
        "subtask",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("segment_id", sa.Uuid(), nullable=True),
        sa.Column("input", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=True),
        sa.Column("error", sa.JSON(none_as_null=True), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(STATES, name=op.f("ck_subtask_state")),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["asset.id"],
            name=op.f("fk_subtask_asset_id_asset"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["task.id"],
            name=op.f("fk_subtask_task_id_task"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_subtask")),
        sa.UniqueConstraint("task_id", "ordinal", name=op.f("uq_subtask_task_id")),
    )
    op.create_index(op.f("ix_subtask_asset_id"), "subtask", ["asset_id"])

    op.create_table(
        "task_dependency",
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("depends_on", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "task_id <> depends_on", name=op.f("ck_task_dependency_not_on_itself")
        ),
        sa.ForeignKeyConstraint(
            ["depends_on"],
            ["task.id"],
            name=op.f("fk_task_dependency_depends_on_task"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["task.id"],
            name=op.f("fk_task_dependency_task_id_task"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "task_id", "depends_on", name=op.f("pk_task_dependency")
        ),
    )
    op.create_index(
        op.f("ix_task_dependency_depends_on"), "task_dependency", ["depends_on"]
    )

    op.create_table(
        "progress_event",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("subtask_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('task', 'step', 'log')", name=op.f("ck_progress_event_kind")
        ),
        sa.ForeignKeyConstraint(
            ["subtask_id"],
            ["subtask.id"],
            name=op.f("fk_progress_event_subtask_id_subtask"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["task.id"],
            name=op.f("fk_progress_event_task_id_task"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_progress_event")),
        sqlite_autoincrement=True,
    )
    op.create_index(op.f("ix_progress_event_task_id"), "progress_event", ["task_id"])


def downgrade() -> None:
    for table in (
        "progress_event",
        "task_dependency",
        "subtask",
        "task",
        "module_memory",
        "module",
        "function_default",
    ):
        op.drop_table(table)
