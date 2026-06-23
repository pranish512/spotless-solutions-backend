"""add policies (CMS content pages) table

Revision ID: f1a2b3c4d5e6
Revises: e5f6a7b8c9da
Create Date: 2026-06-20 21:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "e5f6a7b8c9da"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column(
            "images",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
        schema="public",
    )
    op.create_index("idx_policies_slug", "policies", ["slug"], unique=False, schema="public")

    # Seed the four fixed content pages so the public GET works before any edit.
    op.execute(
        """
        INSERT INTO public.policies (slug, title, content)
        VALUES
            ('cookies-policy', 'Cookies Policy', NULL),
            ('about-us', 'About Us', NULL),
            ('order-cancellation-policy', 'Order Cancellation Policy', NULL),
            ('payment-and-security', 'Payment and Security', NULL)
        ON CONFLICT (slug) DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_index("idx_policies_slug", table_name="policies", schema="public")
    op.drop_table("policies", schema="public")
