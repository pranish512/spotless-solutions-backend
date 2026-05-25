"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-05-06 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


app_role = postgresql.ENUM("admin", "staff", "customer", name="app_role", schema="public", create_type=False)
user_status = postgresql.ENUM("active", "inactive", name="user_status", schema="public", create_type=False)
product_type = postgresql.ENUM("simple", "bundle", name="product_type", schema="public", create_type=False)
app_screen = postgresql.ENUM(
    "dashboard",
    "products",
    "categories",
    "tags",
    "users",
    "user_types",
    "staff",
    "orders",
    "reports",
    "settings",
    name="app_screen",
    schema="public",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    bind = op.get_bind()
    app_role.create(bind, checkfirst=True)
    user_status.create(bind, checkfirst=True)
    product_type.create(bind, checkfirst=True)
    app_screen.create(bind, checkfirst=True)

    op.create_table(
        "user_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        schema="public",
    )

    op.create_table(
        "profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("profile_picture", sa.Text(), nullable=True),
        sa.Column("branch", sa.Text(), nullable=True),
        sa.Column("responsibilities", sa.Text(), nullable=True),
        sa.Column("status", user_status, server_default=sa.text("'active'"), nullable=False),
        sa.Column("user_type_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_type_id"], ["public.user_types.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        schema="public",
    )
    op.create_index("ix_public_profiles_email", "profiles", ["email"], unique=False, schema="public")

    op.create_table(
        "user_roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", app_role, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "role", name="uq_user_roles_user_id_role"),
        schema="public",
    )
    op.create_index("ix_public_user_roles_user_id", "user_roles", ["user_id"], unique=False, schema="public")

    op.create_table(
        "user_screen_permissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("screen", app_screen, nullable=False),
        sa.Column("can_read", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("can_write", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("can_delete", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["public.profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "screen", name="uq_user_screen_permissions_user_id_screen"),
        schema="public",
    )
    op.create_index(
        "ix_public_user_screen_permissions_user_id",
        "user_screen_permissions",
        ["user_id"],
        unique=False,
        schema="public",
    )

    op.create_table(
        "categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("icon", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("slug"),
        schema="public",
    )
    op.create_index("ix_public_categories_active", "categories", ["active"], unique=False, schema="public")

    op.create_table(
        "tags",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("icon", sa.Text(), nullable=True),
        sa.Column("color", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        schema="public",
    )

    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("highlights", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("size", sa.Text(), nullable=True),
        sa.Column("volume", sa.Text(), nullable=True),
        sa.Column("sku", sa.Text(), nullable=True),
        sa.Column("barcode", sa.Text(), nullable=True),
        sa.Column("manufacturer", sa.Text(), nullable=True),
        sa.Column("hsn", sa.Text(), nullable=True),
        sa.Column("gst_percent", sa.Integer(), server_default=sa.text("18"), nullable=False),
        sa.Column("product_type", product_type, server_default=sa.text("'simple'"), nullable=False),
        sa.Column("actual_price", sa.Integer(), nullable=False),
        sa.Column("selling_price", sa.Integer(), nullable=False),
        sa.Column("discount_percent", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("quantity_available", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("image", sa.Text(), nullable=True),
        sa.Column("video_demo", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("enable_rating", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("show_rating", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("actual_price >= 0", name="ck_products_actual_price_non_negative"),
        sa.CheckConstraint("discount_percent BETWEEN 0 AND 100", name="ck_products_discount_percent_range"),
        sa.CheckConstraint("gst_percent BETWEEN 0 AND 28", name="ck_products_gst_percent_range"),
        sa.CheckConstraint("quantity_available >= 0", name="ck_products_quantity_available_non_negative"),
        sa.CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        sa.ForeignKeyConstraint(["category_id"], ["public.categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sku"),
        sa.UniqueConstraint("slug"),
        schema="public",
    )
    op.create_index("idx_products_active", "products", ["active"], unique=False, schema="public")
    op.create_index("idx_products_category", "products", ["category_id"], unique=False, schema="public")
    op.create_index("ix_public_products_sku", "products", ["sku"], unique=False, schema="public")

    op.create_table(
        "product_tags",
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tag_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["public.tags.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("product_id", "tag_id"),
        schema="public",
    )

    op.create_table(
        "product_bundle_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("bundle_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("child_product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_product_bundle_items_quantity_positive"),
        sa.ForeignKeyConstraint(["bundle_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["child_product_id"], ["public.products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bundle_id", "child_product_id", name="uq_bundle_child_product"),
        schema="public",
    )

    op.create_table(
        "product_attachments",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_type", sa.String(length=20), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["public.products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index(
        "idx_product_attachments_file_type",
        "product_attachments",
        ["file_type"],
        unique=False,
        schema="public",
    )
    op.create_index(
        "idx_product_attachments_product_id",
        "product_attachments",
        ["product_id"],
        unique=False,
        schema="public",
    )


def downgrade() -> None:
    op.drop_index("idx_product_attachments_product_id", table_name="product_attachments", schema="public")
    op.drop_index("idx_product_attachments_file_type", table_name="product_attachments", schema="public")
    op.drop_table("product_attachments", schema="public")
    op.drop_table("product_bundle_items", schema="public")
    op.drop_table("product_tags", schema="public")
    op.drop_index("ix_public_products_sku", table_name="products", schema="public")
    op.drop_index("idx_products_category", table_name="products", schema="public")
    op.drop_index("idx_products_active", table_name="products", schema="public")
    op.drop_table("products", schema="public")
    op.drop_table("tags", schema="public")
    op.drop_index("ix_public_categories_active", table_name="categories", schema="public")
    op.drop_table("categories", schema="public")
    op.drop_index(
        "ix_public_user_screen_permissions_user_id",
        table_name="user_screen_permissions",
        schema="public",
    )
    op.drop_table("user_screen_permissions", schema="public")
    op.drop_index("ix_public_user_roles_user_id", table_name="user_roles", schema="public")
    op.drop_table("user_roles", schema="public")
    op.drop_index("ix_public_profiles_email", table_name="profiles", schema="public")
    op.drop_table("profiles", schema="public")
    op.drop_table("user_types", schema="public")

    bind = op.get_bind()
    app_screen.drop(bind, checkfirst=True)
    product_type.drop(bind, checkfirst=True)
    user_status.drop(bind, checkfirst=True)
    app_role.drop(bind, checkfirst=True)
