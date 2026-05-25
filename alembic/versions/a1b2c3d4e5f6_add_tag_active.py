"""add tag active

Revision ID: a1b2c3d4e5f6
Revises: 5209bdf99f4c
Create Date: 2026-05-11 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "5209bdf99f4c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tags",
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        schema="public",
    )
    op.create_index("idx_tags_active", "tags", ["active"], schema="public")


def downgrade() -> None:
    op.drop_index("idx_tags_active", table_name="tags", schema="public")
    op.drop_column("tags", "active", schema="public")
