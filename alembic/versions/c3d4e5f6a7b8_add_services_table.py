"""add services table and services screen enum value

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-06-17 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c3d4e5f6a7b8"
down_revision: str | None = "b2c3d4e5f6a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ALTER TYPE ... ADD VALUE cannot run in a transaction in older PG, but
    # works in PG12+ when invoked outside an explicit transaction block.
    op.execute("ALTER TYPE public.app_screen ADD VALUE IF NOT EXISTS 'services'")

    op.create_table(
        "services",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("image_path", sa.Text(), nullable=True),
        sa.Column("brochure_path", sa.Text(), nullable=True),
        sa.Column("brochure_original_name", sa.Text(), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM("active", "inactive", name="user_status", schema="public", create_type=False),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("slug"),
        schema="public",
    )
    op.create_index("idx_services_status", "services", ["status"], unique=False, schema="public")
    op.create_index("idx_services_sort_order", "services", ["sort_order"], unique=False, schema="public")
    op.create_index("idx_services_slug", "services", ["slug"], unique=False, schema="public")


def downgrade() -> None:
    op.drop_index("idx_services_slug", table_name="services", schema="public")
    op.drop_index("idx_services_sort_order", table_name="services", schema="public")
    op.drop_index("idx_services_status", table_name="services", schema="public")
    op.drop_table("services", schema="public")
    # Removing an enum value in Postgres is non-trivial (requires recreating
    # the type). Left in place — having an unused value is harmless.
