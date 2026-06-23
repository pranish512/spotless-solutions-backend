"""add show_in_navbar to tags

Revision ID: a2b3c4d5e6f7
Revises: f1a2b3c4d5e6
Create Date: 2026-06-21 09:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "a2b3c4d5e6f7"
down_revision: str | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tags",
        sa.Column("show_in_navbar", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        schema="public",
    )
    op.create_index("idx_tags_show_in_navbar", "tags", ["show_in_navbar"], unique=False, schema="public")

    # Seed: flag up to 3 oldest active tags so the customer navbar isn't empty.
    op.execute(
        """
        UPDATE public.tags SET show_in_navbar = true
        WHERE id IN (
            SELECT id FROM public.tags WHERE active = true ORDER BY created_at ASC LIMIT 3
        )
        """
    )


def downgrade() -> None:
    op.drop_index("idx_tags_show_in_navbar", table_name="tags", schema="public")
    op.drop_column("tags", "show_in_navbar", schema="public")
