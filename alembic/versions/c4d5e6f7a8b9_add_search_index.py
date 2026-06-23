"""add search_index (trigram fuzzy search for products + services) + sync triggers

Revision ID: c4d5e6f7a8b9
Revises: b3c4d5e6f7a8
Create Date: 2026-06-21 11:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c4d5e6f7a8b9"
down_revision: str | None = "b3c4d5e6f7a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Trigram similarity for typo-tolerant search (Gloes -> Gloves, Microfiper -> Microfiber).
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # A denormalized, incrementally-maintained search table common to products + services.
    op.create_table(
        "search_index",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("entity_type", sa.Text(), nullable=False),   # 'product' | 'service'
        sa.Column("ref_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("category_slug", sa.Text(), nullable=True),
        sa.Column("slug", sa.Text(), nullable=True),
        sa.Column("image", sa.Text(), nullable=True),
        sa.Column("price", sa.Integer(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("search_text", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_type", "ref_id", name="uq_search_index_entity_ref"),
        schema="public",
    )
    op.create_index("idx_search_index_active", "search_index", ["active"], schema="public")
    op.execute("CREATE INDEX idx_search_index_name_trgm ON public.search_index USING gin (name gin_trgm_ops)")
    op.execute("CREATE INDEX idx_search_index_text_trgm ON public.search_index USING gin (search_text gin_trgm_ops)")

    # ---- sync functions ----
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.search_index_sync_product() RETURNS trigger AS $$
        DECLARE cat_name text; cat_slug text;
        BEGIN
            IF (TG_OP = 'DELETE') THEN
                DELETE FROM public.search_index WHERE entity_type = 'product' AND ref_id = OLD.id;
                RETURN OLD;
            END IF;
            SELECT c.name, c.slug INTO cat_name, cat_slug FROM public.categories c WHERE c.id = NEW.category_id;
            INSERT INTO public.search_index
                (entity_type, ref_id, name, description, category, category_slug, slug, image, price, active, search_text)
            VALUES
                ('product', NEW.id, NEW.name, NEW.description, cat_name, cat_slug, NEW.slug, NEW.image, NEW.selling_price, NEW.active,
                 lower(coalesce(NEW.name, '') || ' ' || coalesce(NEW.description, '') || ' ' || coalesce(cat_name, '')))
            ON CONFLICT (entity_type, ref_id) DO UPDATE SET
                name = EXCLUDED.name, description = EXCLUDED.description, category = EXCLUDED.category,
                category_slug = EXCLUDED.category_slug, slug = EXCLUDED.slug, image = EXCLUDED.image,
                price = EXCLUDED.price, active = EXCLUDED.active, search_text = EXCLUDED.search_text;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.search_index_sync_service() RETURNS trigger AS $$
        BEGIN
            IF (TG_OP = 'DELETE') THEN
                DELETE FROM public.search_index WHERE entity_type = 'service' AND ref_id = OLD.id;
                RETURN OLD;
            END IF;
            INSERT INTO public.search_index
                (entity_type, ref_id, name, description, category, category_slug, slug, image, price, active, search_text)
            VALUES
                ('service', NEW.id, NEW.name, NEW.description, NULL, NULL, NEW.slug, NEW.image_path, NULL, (NEW.status = 'active'),
                 lower(coalesce(NEW.name, '') || ' ' || coalesce(NEW.description, '')))
            ON CONFLICT (entity_type, ref_id) DO UPDATE SET
                name = EXCLUDED.name, description = EXCLUDED.description, slug = EXCLUDED.slug,
                image = EXCLUDED.image, active = EXCLUDED.active, search_text = EXCLUDED.search_text;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    # Keep denormalized category name fresh when a category is renamed/re-slugged.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.search_index_sync_category() RETURNS trigger AS $$
        BEGIN
            IF (NEW.name IS DISTINCT FROM OLD.name OR NEW.slug IS DISTINCT FROM OLD.slug) THEN
                UPDATE public.search_index si
                SET category = NEW.name, category_slug = NEW.slug,
                    search_text = lower(coalesce(si.name, '') || ' ' || coalesce(si.description, '') || ' ' || coalesce(NEW.name, ''))
                WHERE si.entity_type = 'product'
                  AND si.ref_id IN (SELECT p.id FROM public.products p WHERE p.category_id = NEW.id);
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    # ---- triggers ----
    op.execute(
        "CREATE TRIGGER trg_search_index_product AFTER INSERT OR UPDATE OR DELETE ON public.products "
        "FOR EACH ROW EXECUTE FUNCTION public.search_index_sync_product()"
    )
    op.execute(
        "CREATE TRIGGER trg_search_index_service AFTER INSERT OR UPDATE OR DELETE ON public.services "
        "FOR EACH ROW EXECUTE FUNCTION public.search_index_sync_service()"
    )
    op.execute(
        "CREATE TRIGGER trg_search_index_category AFTER UPDATE ON public.categories "
        "FOR EACH ROW EXECUTE FUNCTION public.search_index_sync_category()"
    )

    # ---- backfill existing rows ----
    op.execute(
        """
        INSERT INTO public.search_index
            (entity_type, ref_id, name, description, category, category_slug, slug, image, price, active, search_text)
        SELECT 'product', p.id, p.name, p.description, c.name, c.slug, p.slug, p.image, p.selling_price, p.active,
               lower(coalesce(p.name, '') || ' ' || coalesce(p.description, '') || ' ' || coalesce(c.name, ''))
        FROM public.products p LEFT JOIN public.categories c ON c.id = p.category_id
        ON CONFLICT (entity_type, ref_id) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO public.search_index
            (entity_type, ref_id, name, description, category, category_slug, slug, image, price, active, search_text)
        SELECT 'service', s.id, s.name, s.description, NULL, NULL, s.slug, s.image_path, NULL, (s.status = 'active'),
               lower(coalesce(s.name, '') || ' ' || coalesce(s.description, ''))
        FROM public.services s
        ON CONFLICT (entity_type, ref_id) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_search_index_category ON public.categories")
    op.execute("DROP TRIGGER IF EXISTS trg_search_index_service ON public.services")
    op.execute("DROP TRIGGER IF EXISTS trg_search_index_product ON public.products")
    op.execute("DROP FUNCTION IF EXISTS public.search_index_sync_category()")
    op.execute("DROP FUNCTION IF EXISTS public.search_index_sync_service()")
    op.execute("DROP FUNCTION IF EXISTS public.search_index_sync_product()")
    op.drop_table("search_index", schema="public")
