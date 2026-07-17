"""extend app_screen enum with content-management screens

Adds one specific screen per content-management page so RBAC can grant
edit rights to a single policy without unlocking every other admin setting.
Merges the two prior heads (add_offers + add_search_index) into a single
head so alembic upgrade head is unambiguous going forward.

Revision ID: a3b4c5d6e7f8
Revises: f2b3c4d5e6f7, c4d5e6f7a8b9
Create Date: 2026-07-17 00:00:00
"""

from collections.abc import Sequence

from alembic import op


revision: str = "a3b4c5d6e7f8"
# Multi-parent merge: both prior heads now flow through this migration.
down_revision: str | Sequence[str] | None = ("f2b3c4d5e6f7", "c4d5e6f7a8b9")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


NEW_VALUES = (
    "cookies_policy",
    "about_us",
    "order_cancellation",
    "payment_security",
    "reach_us",
    "offers",
)


def upgrade() -> None:
    # ALTER TYPE ... ADD VALUE runs outside a transaction on some Postgres
    # versions; IF NOT EXISTS keeps the migration idempotent across restarts.
    for value in NEW_VALUES:
        op.execute(f"ALTER TYPE public.app_screen ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    # Removing enum values in Postgres requires recreating the type. Leaving
    # them in place is safe — unused values never break the schema.
    pass
