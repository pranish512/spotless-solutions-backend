"""Branch mdl and field updates

Revision ID: 5209bdf99f4c
Revises: 0001_initial_schema
Create Date: 2026-05-08 18:03:34.769313
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "5209bdf99f4c"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


user_status = postgresql.ENUM("active", "inactive", name="user_status", schema="public", create_type=False)
product_type = postgresql.ENUM("simple", "variable", "bundle", name="product_type", schema="public", create_type=False)
cart_status = postgresql.ENUM("active", "ordered", "abandoned", name="cart_status", schema="public", create_type=False)
order_status = postgresql.ENUM(
    "pending",
    "processing",
    "dispatched",
    "delivered",
    "cancelled",
    "refunded",
    name="order_status",
    schema="public",
    create_type=False,
)
payment_status = postgresql.ENUM(
    "initiated",
    "succeeded",
    "failed",
    "refunded",
    name="payment_status",
    schema="public",
    create_type=False,
)
refund_status = postgresql.ENUM("pending", "processed", "failed", name="refund_status", schema="public", create_type=False)


def upgrade() -> None:
    op.execute("ALTER TYPE public.app_screen ADD VALUE IF NOT EXISTS 'branches'")
    op.execute("ALTER TYPE public.product_type ADD VALUE IF NOT EXISTS 'variable'")
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'cart_status') THEN
                CREATE TYPE public.cart_status AS ENUM ('active', 'ordered', 'abandoned');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_status') THEN
                CREATE TYPE public.order_status AS ENUM (
                    'pending', 'processing', 'dispatched', 'delivered', 'cancelled', 'refunded'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'payment_status') THEN
                CREATE TYPE public.payment_status AS ENUM ('initiated', 'succeeded', 'failed', 'refunded');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'refund_status') THEN
                CREATE TYPE public.refund_status AS ENUM ('pending', 'processed', 'failed');
            END IF;
        END $$;
        """
    )

    op.create_table(
        "branches",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", user_status, server_default=sa.text("'active'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        schema="public",
    )
    op.create_index("idx_branches_status", "branches", ["status"], schema="public")

    op.add_column("user_types", sa.Column("kind", sa.Text(), server_default="customer", nullable=False), schema="public")
    op.add_column("user_types", sa.Column("status", user_status, server_default=sa.text("'active'"), nullable=False), schema="public")
    op.create_check_constraint("ck_user_types_kind", "user_types", "kind IN ('customer', 'staff')", schema="public")
    op.create_index("idx_user_types_status", "user_types", ["status"], schema="public")
    op.alter_column("user_types", "kind", server_default=None, schema="public")

    op.add_column("profiles", sa.Column("branch_id", postgresql.UUID(as_uuid=True), nullable=True), schema="public")
    op.create_index("idx_profiles_branch_id", "profiles", ["branch_id"], schema="public")
    op.create_index("idx_profiles_phone", "profiles", ["phone"], schema="public")
    op.create_index("idx_profiles_status", "profiles", ["status"], schema="public")
    op.create_index("idx_profiles_user_type_id", "profiles", ["user_type_id"], schema="public")
    op.create_index("idx_profiles_lower_email", "profiles", [sa.text("lower(email)")], schema="public")
    op.create_foreign_key(
        "profiles_branch_id_fkey",
        "profiles",
        "branches",
        ["branch_id"],
        ["id"],
        source_schema="public",
        referent_schema="public",
        ondelete="SET NULL",
    )
    op.drop_column("profiles", "branch", schema="public")

    op.add_column("categories", sa.Column("parent_id", postgresql.UUID(as_uuid=True), nullable=True), schema="public")
    op.add_column("categories", sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False), schema="public")
    op.create_index("idx_categories_parent_id", "categories", ["parent_id"], schema="public")
    op.create_index("idx_categories_active_sort_order", "categories", ["active", "sort_order"], schema="public")
    op.create_index("idx_categories_slug", "categories", ["slug"], schema="public")
    op.create_foreign_key(
        "categories_parent_id_fkey",
        "categories",
        "categories",
        ["parent_id"],
        ["id"],
        source_schema="public",
        referent_schema="public",
        ondelete="SET NULL",
    )

    op.add_column("products", sa.Column("avg_rating", sa.Numeric(2, 1), server_default=sa.text("0"), nullable=False), schema="public")
    op.add_column("products", sa.Column("rating_count", sa.Integer(), server_default=sa.text("0"), nullable=False), schema="public")
    op.create_index("idx_products_barcode", "products", ["barcode"], schema="public")
    op.create_index("idx_products_category_active_created", "products", ["category_id", "active", "created_at"], schema="public")
    op.create_index("idx_products_slug", "products", ["slug"], schema="public")
    op.drop_column("products", "volume", schema="public")
    op.drop_column("products", "size", schema="public")

    op.create_table(
        "product_variants",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sku", sa.Text(), nullable=True),
        sa.Column("size", sa.Text(), nullable=True),
        sa.Column("volume", sa.Text(), nullable=True),
        sa.Column("color", sa.Text(), nullable=True),
        sa.Column("selling_price", sa.Integer(), nullable=False),
        sa.Column("quantity_available", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("image", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity_available >= 0", name="ck_product_variants_quantity_available_non_negative"),
        sa.CheckConstraint("selling_price >= 0", name="ck_product_variants_selling_price_non_negative"),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "size", "volume", "color", name="uq_product_variants_options"),
        sa.UniqueConstraint("sku"),
        schema="public",
    )
    op.create_index("idx_product_variants_product_id", "product_variants", ["product_id"], schema="public")

    op.create_table(
        "product_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("alt", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_product_images_product_id", "product_images", ["product_id"], schema="public")

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip", postgresql.INET(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
        schema="public",
    )
    op.create_index("idx_user_sessions_expires_at", "user_sessions", ["expires_at"], schema="public")
    op.create_index("idx_user_sessions_user_id", "user_sessions", ["user_id"], schema="public")

    op.create_table(
        "addresses",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.Text(), nullable=True),
        sa.Column("line1", sa.Text(), nullable=True),
        sa.Column("line2", sa.Text(), nullable=True),
        sa.Column("city", sa.Text(), nullable=True),
        sa.Column("state", sa.Text(), nullable=True),
        sa.Column("pincode", sa.Text(), nullable=True),
        sa.Column("country", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_addresses_user_id", "addresses", ["user_id"], schema="public")
    op.create_index(
        "idx_addresses_one_default_per_user",
        "addresses",
        ["user_id"],
        unique=True,
        schema="public",
        postgresql_where=sa.text("is_default"),
    )

    op.create_table(
        "wishlists",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "product_id", name="uq_wishlists_user_product"),
        schema="public",
    )
    op.create_index("idx_wishlists_user_id", "wishlists", ["user_id"], schema="public")

    op.create_table(
        "carts",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("session_id", sa.Text(), nullable=True),
        sa.Column("status", cart_status, server_default=sa.text("'active'"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
        schema="public",
    )
    op.create_index("idx_carts_session_id", "carts", ["session_id"], schema="public")

    op.create_table(
        "cart_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cart_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
        sa.ForeignKeyConstraint(["cart_id"], ["public.carts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["variant_id"], ["public.product_variants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cart_id", "product_id", "variant_id", name="uq_cart_items_cart_product_variant"),
        schema="public",
    )
    op.create_index("idx_cart_items_cart_id", "cart_items", ["cart_id"], schema="public")

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("order_number", sa.Text(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("billing_address_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("shipping_address_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", order_status, server_default=sa.text("'pending'"), nullable=False),
        sa.Column("subtotal", sa.Integer(), nullable=False),
        sa.Column("discount_total", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("tax_total", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("shipping_total", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("grand_total", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default=sa.text("'INR'"), nullable=False),
        sa.Column("placed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expected_delivery_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("refund_eta_days", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["billing_address_id"], ["public.addresses.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["shipping_address_id"], ["public.addresses.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_number"),
        schema="public",
    )
    op.create_index("idx_orders_order_number", "orders", ["order_number"], schema="public")
    op.create_index("idx_orders_status_placed_at", "orders", ["status", "placed_at"], schema="public")
    op.create_index("idx_orders_user_placed_at", "orders", ["user_id", "placed_at"], schema="public")

    op.create_table(
        "order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("product_name", sa.Text(), nullable=False),
        sa.Column("sku", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Integer(), nullable=False),
        sa.Column("discount", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("tax", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("line_total", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["variant_id"], ["public.product_variants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_order_items_order_id", "order_items", ["order_id"], schema="public")

    op.create_table(
        "order_status_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", order_status, nullable=True),
        sa.Column("to_status", order_status, nullable=True),
        sa.Column("changed_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["changed_by"], ["public.profiles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_order_status_history_order_id", "order_status_history", ["order_id"], schema="public")

    op.create_table(
        "payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.Text(), nullable=True),
        sa.Column("provider_payment_id", sa.Text(), nullable=True),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default=sa.text("'INR'"), nullable=False),
        sa.Column("status", payment_status, server_default=sa.text("'initiated'"), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_response", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_payments_order_id", "payments", ["order_id"], schema="public")
    op.create_index("idx_payments_provider_payment_id", "payments", ["provider_payment_id"], schema="public")
    op.create_index("idx_payments_status", "payments", ["status"], schema="public")

    op.create_table(
        "shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("courier", sa.Text(), nullable=True),
        sa.Column("tracking_number", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_shipments_order_id", "shipments", ["order_id"], schema="public")
    op.create_index("idx_shipments_tracking_number", "shipments", ["tracking_number"], schema="public")

    op.create_table(
        "refunds",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("payment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("status", refund_status, server_default=sa.text("'pending'"), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["payment_id"], ["public.payments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )

    op.create_table(
        "product_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_product_reviews_rating_range"),
        sa.ForeignKeyConstraint(["order_id"], ["public.orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "product_id", "order_id", name="uq_product_reviews_user_product_order"),
        schema="public",
    )
    op.create_index("idx_product_reviews_product_created", "product_reviews", ["product_id", "created_at"], schema="public")

    op.create_table(
        "activity_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entity", sa.Text(), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("diff", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["public.profiles.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_activity_log_actor_created", "activity_log", ["actor_id", "created_at"], schema="public")
    op.create_index("idx_activity_log_entity", "activity_log", ["entity", "entity_id"], schema="public")


def downgrade() -> None:
    op.drop_index("idx_activity_log_entity", table_name="activity_log", schema="public")
    op.drop_index("idx_activity_log_actor_created", table_name="activity_log", schema="public")
    op.drop_table("activity_log", schema="public")
    op.drop_index("idx_product_reviews_product_created", table_name="product_reviews", schema="public")
    op.drop_table("product_reviews", schema="public")
    op.drop_table("refunds", schema="public")
    op.drop_index("idx_shipments_tracking_number", table_name="shipments", schema="public")
    op.drop_index("idx_shipments_order_id", table_name="shipments", schema="public")
    op.drop_table("shipments", schema="public")
    op.drop_index("idx_payments_status", table_name="payments", schema="public")
    op.drop_index("idx_payments_provider_payment_id", table_name="payments", schema="public")
    op.drop_index("idx_payments_order_id", table_name="payments", schema="public")
    op.drop_table("payments", schema="public")
    op.drop_index("idx_order_status_history_order_id", table_name="order_status_history", schema="public")
    op.drop_table("order_status_history", schema="public")
    op.drop_index("idx_order_items_order_id", table_name="order_items", schema="public")
    op.drop_table("order_items", schema="public")
    op.drop_index("idx_orders_user_placed_at", table_name="orders", schema="public")
    op.drop_index("idx_orders_status_placed_at", table_name="orders", schema="public")
    op.drop_index("idx_orders_order_number", table_name="orders", schema="public")
    op.drop_table("orders", schema="public")
    op.drop_index("idx_cart_items_cart_id", table_name="cart_items", schema="public")
    op.drop_table("cart_items", schema="public")
    op.drop_index("idx_carts_session_id", table_name="carts", schema="public")
    op.drop_table("carts", schema="public")
    op.drop_index("idx_wishlists_user_id", table_name="wishlists", schema="public")
    op.drop_table("wishlists", schema="public")
    op.drop_index("idx_addresses_one_default_per_user", table_name="addresses", schema="public")
    op.drop_index("idx_addresses_user_id", table_name="addresses", schema="public")
    op.drop_table("addresses", schema="public")
    op.drop_index("idx_user_sessions_user_id", table_name="user_sessions", schema="public")
    op.drop_index("idx_user_sessions_expires_at", table_name="user_sessions", schema="public")
    op.drop_table("user_sessions", schema="public")
    op.drop_index("idx_product_images_product_id", table_name="product_images", schema="public")
    op.drop_table("product_images", schema="public")
    op.drop_index("idx_product_variants_product_id", table_name="product_variants", schema="public")
    op.drop_table("product_variants", schema="public")

    op.add_column("products", sa.Column("size", sa.Text(), nullable=True), schema="public")
    op.add_column("products", sa.Column("volume", sa.Text(), nullable=True), schema="public")
    op.drop_index("idx_products_slug", table_name="products", schema="public")
    op.drop_index("idx_products_category_active_created", table_name="products", schema="public")
    op.drop_index("idx_products_barcode", table_name="products", schema="public")
    op.drop_column("products", "rating_count", schema="public")
    op.drop_column("products", "avg_rating", schema="public")

    op.drop_constraint("categories_parent_id_fkey", "categories", schema="public", type_="foreignkey")
    op.drop_index("idx_categories_slug", table_name="categories", schema="public")
    op.drop_index("idx_categories_active_sort_order", table_name="categories", schema="public")
    op.drop_index("idx_categories_parent_id", table_name="categories", schema="public")
    op.drop_column("categories", "sort_order", schema="public")
    op.drop_column("categories", "parent_id", schema="public")

    op.add_column("profiles", sa.Column("branch", sa.Text(), nullable=True), schema="public")
    op.drop_constraint("profiles_branch_id_fkey", "profiles", schema="public", type_="foreignkey")
    op.drop_index("idx_profiles_lower_email", table_name="profiles", schema="public")
    op.drop_index("idx_profiles_user_type_id", table_name="profiles", schema="public")
    op.drop_index("idx_profiles_status", table_name="profiles", schema="public")
    op.drop_index("idx_profiles_phone", table_name="profiles", schema="public")
    op.drop_index("idx_profiles_branch_id", table_name="profiles", schema="public")
    op.drop_column("profiles", "branch_id", schema="public")

    op.drop_index("idx_user_types_status", table_name="user_types", schema="public")
    op.drop_constraint("ck_user_types_kind", "user_types", schema="public", type_="check")
    op.drop_column("user_types", "status", schema="public")
    op.drop_column("user_types", "kind", schema="public")
    op.drop_index("idx_branches_status", table_name="branches", schema="public")
    op.drop_table("branches", schema="public")

    bind = op.get_bind()
    refund_status.drop(bind, checkfirst=True)
    payment_status.drop(bind, checkfirst=True)
    order_status.drop(bind, checkfirst=True)
    cart_status.drop(bind, checkfirst=True)
