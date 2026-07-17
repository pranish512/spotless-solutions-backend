"""add offers table

Revision ID: f2b3c4d5e6f7
Revises: f1a2b3c4d5e6
Create Date: 2026-06-19 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f2b3c4d5e6f7"
down_revision: str | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "offers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index(
        "idx_offers_enabled_sort",
        "offers",
        ["enabled", "sort_order"],
        unique=False,
        schema="public",
    )

    # Seed the two default banner strings so the customer header isn't blank
    # on first run (mirrors the previous localStorage defaults).
    op.execute(
        """
        INSERT INTO public.offers (title, description, enabled, sort_order)
        VALUES
          ('Free shipping on orders over ₹499', 'Secure checkout', true, 1),
          ('Need help?', '+91 1800 123 4567', true, 2)
        """
    )


def downgrade() -> None:
    op.drop_index("idx_offers_enabled_sort", table_name="offers", schema="public")
    op.drop_table("offers", schema="public")
