"""rename profiles add auth fields

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-05-18 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.rename_table("profiles", "user_profiles", schema="public")
    op.add_column("user_profiles", sa.Column("password_hash", sa.Text(), nullable=True), schema="public")
    op.add_column("user_profiles", sa.Column("last_loggedin", sa.DateTime(timezone=True), nullable=True), schema="public")
    op.execute("UPDATE public.user_profiles SET password_hash = 'unusable' WHERE password_hash IS NULL")
    op.alter_column("user_profiles", "password_hash", nullable=False, schema="public")

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_profiles_phone') THEN
                ALTER INDEX public.idx_profiles_phone RENAME TO idx_user_profiles_phone;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_profiles_status') THEN
                ALTER INDEX public.idx_profiles_status RENAME TO idx_user_profiles_status;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_profiles_user_type_id') THEN
                ALTER INDEX public.idx_profiles_user_type_id RENAME TO idx_user_profiles_user_type_id;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_profiles_branch_id') THEN
                ALTER INDEX public.idx_profiles_branch_id RENAME TO idx_user_profiles_branch_id;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_profiles_lower_email') THEN
                ALTER INDEX public.idx_profiles_lower_email RENAME TO idx_user_profiles_lower_email;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='ix_public_profiles_email') THEN
                ALTER INDEX public.ix_public_profiles_email RENAME TO ix_public_user_profiles_email;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "last_loggedin", schema="public")
    op.drop_column("user_profiles", "password_hash", schema="public")
    op.rename_table("user_profiles", "profiles", schema="public")

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_user_profiles_phone') THEN
                ALTER INDEX public.idx_user_profiles_phone RENAME TO idx_profiles_phone;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_user_profiles_status') THEN
                ALTER INDEX public.idx_user_profiles_status RENAME TO idx_profiles_status;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_user_profiles_user_type_id') THEN
                ALTER INDEX public.idx_user_profiles_user_type_id RENAME TO idx_profiles_user_type_id;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_user_profiles_branch_id') THEN
                ALTER INDEX public.idx_user_profiles_branch_id RENAME TO idx_profiles_branch_id;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='idx_user_profiles_lower_email') THEN
                ALTER INDEX public.idx_user_profiles_lower_email RENAME TO idx_profiles_lower_email;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname='public' AND indexname='ix_public_user_profiles_email') THEN
                ALTER INDEX public.ix_public_user_profiles_email RENAME TO ix_public_profiles_email;
            END IF;
        END $$;
        """
    )
