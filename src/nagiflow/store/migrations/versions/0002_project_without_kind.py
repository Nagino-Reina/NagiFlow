"""project without kind

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10

"""

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    with op.batch_alter_table("project") as batch:
        batch.drop_constraint(op.f("ck_project_kind"), type_="check")
        batch.drop_column("kind")


def downgrade() -> None:
    with op.batch_alter_table("project") as batch:
        batch.add_column(
            sa.Column("kind", sa.String(), nullable=False, server_default="audiobook")
        )
        batch.create_check_constraint(op.f("ck_project_kind"), "kind IN ('audiobook')")
