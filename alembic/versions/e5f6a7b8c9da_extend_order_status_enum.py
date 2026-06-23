"""extend order_status enum with new states

Revision ID: e5f6a7b8c9da
Revises: d4e5f6a7b8c9
Create Date: 2026-06-18 02:00:00
"""

from collections.abc import Sequence

from alembic import op


revision: str = "e5f6a7b8c9da"
down_revision: str | None = "d4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add states needed for the customer/admin order workflow.
    # IF NOT EXISTS keeps the migration idempotent if partially applied.
    op.execute("ALTER TYPE public.order_status ADD VALUE IF NOT EXISTS 'confirmed' AFTER 'pending'")
    op.execute("ALTER TYPE public.order_status ADD VALUE IF NOT EXISTS 'accepted' AFTER 'confirmed'")
    op.execute("ALTER TYPE public.order_status ADD VALUE IF NOT EXISTS 'out_for_delivery' AFTER 'dispatched'")
    op.execute("ALTER TYPE public.order_status ADD VALUE IF NOT EXISTS 'rejected' AFTER 'cancelled'")


def downgrade() -> None:
    # Removing enum values requires recreating the type — left in place; the
    # extra values are harmless if unused.
    pass
