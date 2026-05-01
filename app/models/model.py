import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


# File upload convention:
# Keep actual files in the backend object-storage folder:
#   spotless-solution-backend/attachment/
#
# Store only relative paths in the database, for example:
#   attachment/images/profiles/<user_id>/<filename>
#   attachment/images/products/<product_id>/<filename>
#   attachment/videos/products/<product_id>/<filename>
#   attachment/docs/products/<product_id>/<filename>
#   attachment/icons/categories/<category_id>/<filename>
#   attachment/icons/tags/<tag_id>/<filename>
#
# API logic can later convert these stored paths into public/download URLs.


class AppRole(str, enum.Enum):
    admin = "admin"
    staff = "staff"
    customer = "customer"


class UserStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class ProductType(str, enum.Enum):
    simple = "simple"
    bundle = "bundle"


class AppScreen(str, enum.Enum):
    dashboard = "dashboard"
    products = "products"
    categories = "categories"
    tags = "tags"
    users = "users"
    user_types = "user_types"
    staff = "staff"
    orders = "orders"
    reports = "reports"
    settings = "settings"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(Text)
    profile_picture: Mapped[str | None] = mapped_column(Text)
    branch: Mapped[str | None] = mapped_column(Text)
    responsibilities: Mapped[str | None] = mapped_column(Text)
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, name="user_status", schema="public"),
        nullable=False,
        server_default=text("'active'"),
    )
    user_type_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.user_types.id", ondelete="SET NULL"),
    )

    user_type: Mapped["UserType | None"] = relationship(back_populates="profiles")
    roles: Mapped[list["UserRole"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
    )
    screen_permissions: Mapped[list["UserScreenPermission"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
    )


class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_user_roles_user_id_role"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[AppRole] = mapped_column(
        Enum(AppRole, name="app_role", schema="public"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    profile: Mapped[Profile] = relationship(back_populates="roles")


class UserType(TimestampMixin, Base):
    __tablename__ = "user_types"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)

    profiles: Mapped[list[Profile]] = relationship(back_populates="user_type")


class UserScreenPermission(TimestampMixin, Base):
    __tablename__ = "user_screen_permissions"
    __table_args__ = (
        UniqueConstraint("user_id", "screen", name="uq_user_screen_permissions_user_id_screen"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    screen: Mapped[AppScreen] = mapped_column(
        Enum(AppScreen, name="app_screen", schema="public"),
        nullable=False,
    )
    can_read: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    can_write: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    can_delete: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))

    profile: Mapped[Profile] = relationship(back_populates="screen_permissions")


class Category(TimestampMixin, Base):
    __tablename__ = "categories"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    icon: Mapped[str | None] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Tag(TimestampMixin, Base):
    __tablename__ = "tags"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    icon: Mapped[str | None] = mapped_column(Text)
    color: Mapped[str | None] = mapped_column(Text)

    product_links: Mapped[list["ProductTag"]] = relationship(
        back_populates="tag",
        cascade="all, delete-orphan",
    )


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("gst_percent between 0 and 28", name="ck_products_gst_percent_range"),
        CheckConstraint("actual_price >= 0", name="ck_products_actual_price_non_negative"),
        CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        CheckConstraint("discount_percent between 0 and 100", name="ck_products_discount_percent_range"),
        CheckConstraint("quantity_available >= 0", name="ck_products_quantity_available_non_negative"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    highlights: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]"),
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.categories.id", ondelete="SET NULL"),
        index=True,
    )
    size: Mapped[str | None] = mapped_column(Text)
    volume: Mapped[str | None] = mapped_column(Text)
    sku: Mapped[str | None] = mapped_column(Text, unique=True)
    barcode: Mapped[str | None] = mapped_column(Text)
    manufacturer: Mapped[str | None] = mapped_column(Text)
    hsn: Mapped[str | None] = mapped_column(Text)
    gst_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("18"))
    product_type: Mapped[ProductType] = mapped_column(
        Enum(ProductType, name="product_type", schema="public"),
        nullable=False,
        server_default=text("'simple'"),
    )
    actual_price: Mapped[int] = mapped_column(Integer, nullable=False)
    selling_price: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    image: Mapped[str | None] = mapped_column(Text)
    video_demo: Mapped[str | None] = mapped_column(Text)
    enable_rating: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    show_rating: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        index=True,
        server_default=text("true"),
    )

    category: Mapped[Category | None] = relationship(back_populates="products")
    tag_links: Mapped[list["ProductTag"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )
    bundle_items: Mapped[list["ProductBundleItem"]] = relationship(
        back_populates="bundle",
        cascade="all, delete-orphan",
        foreign_keys="ProductBundleItem.bundle_id",
    )
    included_in_bundles: Mapped[list["ProductBundleItem"]] = relationship(
        back_populates="child_product",
        foreign_keys="ProductBundleItem.child_product_id",
    )


class ProductTag(Base):
    __tablename__ = "product_tags"
    __table_args__ = {"schema": "public"}

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.tags.id", ondelete="CASCADE"),
        primary_key=True,
    )

    product: Mapped[Product] = relationship(back_populates="tag_links")
    tag: Mapped[Tag] = relationship(back_populates="product_links")


class ProductBundleItem(Base):
    __tablename__ = "product_bundle_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_product_bundle_items_quantity_positive"),
        UniqueConstraint("bundle_id", "child_product_id", name="uq_bundle_child_product"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    bundle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="CASCADE"),
        nullable=False,
    )
    child_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))

    bundle: Mapped[Product] = relationship(
        back_populates="bundle_items",
        foreign_keys=[bundle_id],
    )
    child_product: Mapped[Product] = relationship(
        back_populates="included_in_bundles",
        foreign_keys=[child_product_id],
    )
