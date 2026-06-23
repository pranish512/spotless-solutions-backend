"""address full_name + cart lifecycle uniqueness

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-06-18 01:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: str | None = "c3d4e5f6a7b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Addresses
    op.add_column(
        "addresses",
        sa.Column("full_name", sa.Text(), nullable=True),
        schema="public",
    )

    # Carts
    op.add_column(
        "carts",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        schema="public",
    )
    op.execute("UPDATE public.carts SET created_at = updated_at WHERE created_at IS NULL")

    op.execute("ALTER TABLE public.carts DROP CONSTRAINT IF EXISTS carts_user_id_key")

    op.create_index(
        "idx_carts_user_id", "carts", ["user_id"], unique=False, schema="public"
    )
    op.create_index(
        "uq_carts_active_per_user",
        "carts",
        ["user_id"],
        unique=True,
        schema="public",
        postgresql_where=sa.text("status = 'active' AND user_id IS NOT NULL"),
    )
    op.create_index(
        "uq_carts_active_per_guest_session",
        "carts",
        ["session_id"],
        unique=True,
        schema="public",
        postgresql_where=sa.text(
            "status = 'active' AND user_id IS NULL AND session_id IS NOT NULL"
        ),
    )


def downgrade() -> None:
    op.drop_index("uq_carts_active_per_guest_session", table_name="carts", schema="public")
    op.drop_index("uq_carts_active_per_user", table_name="carts", schema="public")
    op.drop_index("idx_carts_user_id", table_name="carts", schema="public")
    op.create_unique_constraint("carts_user_id_key", "carts", ["user_id"], schema="public")
    op.drop_column("carts", "created_at", schema="public")
    op.drop_column("addresses", "full_name", schema="public")
