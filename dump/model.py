import enum

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


# ============================================================================
# ATTACHMENT STORAGE PATHS
# ============================================================================
#
# Actual image/video/document files should live under:
#   spotless-solution-backend/attachment/
#
# Store only relative paths in DB columns, for example:
#   attachment/images/profiles/<user_id>/<filename>
#   attachment/images/products/<product_id>/<filename>
#   attachment/videos/products/<product_id>/<filename>
#   attachment/docs/products/<product_id>/<filename>
#   attachment/icons/categories/<category_id>/<filename>
#   attachment/icons/tags/<tag_id>/<filename>
#
# API logic can later use these constants to build consistent upload paths.

ATTACHMENT_ROOT = "attachment"
PROFILE_IMAGE_PATH = f"{ATTACHMENT_ROOT}/images/profiles"
PRODUCT_IMAGE_PATH = f"{ATTACHMENT_ROOT}/images/products"
PRODUCT_VIDEO_PATH = f"{ATTACHMENT_ROOT}/videos/products"
PRODUCT_DOC_PATH = f"{ATTACHMENT_ROOT}/docs/products"
CATEGORY_ICON_PATH = f"{ATTACHMENT_ROOT}/icons/categories"
TAG_ICON_PATH = f"{ATTACHMENT_ROOT}/icons/tags"


# ============================================================================
# ENUMS
# ============================================================================


class AppRoleEnum(str, enum.Enum):
    admin = "admin"
    staff = "staff"
    customer = "customer"


class UserStatusEnum(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class ProductTypeEnum(str, enum.Enum):
    simple = "simple"
    bundle = "bundle"


class AppScreenEnum(str, enum.Enum):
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


AppRole = Enum(AppRoleEnum, name="app_role", schema="public")
UserStatus = Enum(UserStatusEnum, name="user_status", schema="public")
ProductType = Enum(ProductTypeEnum, name="product_type", schema="public")
AppScreen = Enum(AppScreenEnum, name="app_screen", schema="public")


# ============================================================================
# USER / RBAC LAYER
# ============================================================================


class ProfileModel(Base):
    __tablename__ = "profiles"
    __table_args__ = {"schema": "public"}

    id = Column(
        UUID(as_uuid=True),
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    name = Column(Text, nullable=False)
    email = Column(Text, unique=True, nullable=False, index=True)
    phone = Column(Text, nullable=True)
    profile_picture = Column(Text, nullable=True)  # attachment/images/profiles/<user_id>/<filename>
    branch = Column(Text, nullable=True)
    responsibilities = Column(Text, nullable=True)
    status = Column(UserStatus, nullable=False, server_default=text("'active'"))
    user_type_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.user_types.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user_type = relationship("UserTypeModel", back_populates="profiles")
    roles = relationship("UserRoleModel", back_populates="profile", cascade="all, delete-orphan")
    screen_permissions = relationship(
        "UserScreenPermissionModel",
        back_populates="profile",
        cascade="all, delete-orphan",
    )


class UserRoleModel(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_user_roles_user_id_role"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(AppRole, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    profile = relationship("ProfileModel", back_populates="roles")


class UserTypeModel(Base):
    __tablename__ = "user_types"
    __table_args__ = {"schema": "public"}

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profiles = relationship("ProfileModel", back_populates="user_type")


class UserScreenPermissionModel(Base):
    __tablename__ = "user_screen_permissions"
    __table_args__ = (
        UniqueConstraint("user_id", "screen", name="uq_user_screen_permissions_user_id_screen"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    screen = Column(AppScreen, nullable=False)
    can_read = Column(Boolean, nullable=False, server_default=text("false"))
    can_write = Column(Boolean, nullable=False, server_default=text("false"))
    can_delete = Column(Boolean, nullable=False, server_default=text("false"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profile = relationship("ProfileModel", back_populates="screen_permissions")


# ============================================================================
# CATALOG LAYER
# ============================================================================


class CategoryModel(Base):
    __tablename__ = "categories"
    __table_args__ = {"schema": "public"}

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    slug = Column(Text, unique=True, nullable=False)
    icon = Column(Text, nullable=True)  # attachment/icons/categories/<category_id>/<filename>
    active = Column(Boolean, nullable=False, server_default=text("true"), index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    products = relationship("ProductModel", back_populates="category")


class TagModel(Base):
    __tablename__ = "tags"
    __table_args__ = {"schema": "public"}

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    icon = Column(Text, nullable=True)  # attachment/icons/tags/<tag_id>/<filename>
    color = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    product_tags = relationship("ProductTagModel", back_populates="tag", cascade="all, delete-orphan")


class ProductModel(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("gst_percent BETWEEN 0 AND 28", name="ck_products_gst_percent_range"),
        CheckConstraint("actual_price >= 0", name="ck_products_actual_price_non_negative"),
        CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        CheckConstraint("discount_percent BETWEEN 0 AND 100", name="ck_products_discount_percent_range"),
        CheckConstraint("quantity_available >= 0", name="ck_products_quantity_available_non_negative"),
        Index("idx_products_category", "category_id"),
        Index("idx_products_active", "active"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, nullable=False)
    slug = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    highlights = Column(ARRAY(Text), nullable=False, server_default=text("'{}'::text[]"))
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    size = Column(Text, nullable=True)
    volume = Column(Text, nullable=True)
    sku = Column(Text, unique=True, nullable=True, index=True)
    barcode = Column(Text, nullable=True)
    manufacturer = Column(Text, nullable=True)
    hsn = Column(Text, nullable=True)
    gst_percent = Column(Integer, nullable=False, server_default=text("18"))
    product_type = Column(ProductType, nullable=False, server_default=text("'simple'"))
    actual_price = Column(Integer, nullable=False)
    selling_price = Column(Integer, nullable=False)
    discount_percent = Column(Integer, nullable=False, server_default=text("0"))
    quantity_available = Column(Integer, nullable=False, server_default=text("0"))
    image = Column(Text, nullable=True)  # attachment/images/products/<product_id>/<filename>
    video_demo = Column(Text, nullable=True)  # attachment/videos/products/<product_id>/<filename>
    active = Column(Boolean, nullable=False, server_default=text("true"))
    enable_rating = Column(Boolean, nullable=False, server_default=text("true"))
    show_rating = Column(Boolean, nullable=False, server_default=text("true"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    category = relationship("CategoryModel", back_populates="products")
    product_tags = relationship("ProductTagModel", back_populates="product", cascade="all, delete-orphan")
    bundle_items = relationship(
        "ProductBundleItemModel",
        back_populates="bundle",
        cascade="all, delete-orphan",
        foreign_keys="ProductBundleItemModel.bundle_id",
    )
    included_in_bundles = relationship(
        "ProductBundleItemModel",
        back_populates="child_product",
        foreign_keys="ProductBundleItemModel.child_product_id",
    )
    attachments = relationship("ProductAttachmentModel", back_populates="product", cascade="all, delete-orphan")


class ProductTagModel(Base):
    __tablename__ = "product_tags"
    __table_args__ = {"schema": "public"}

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.tags.id", ondelete="CASCADE"),
        primary_key=True,
    )

    product = relationship("ProductModel", back_populates="product_tags")
    tag = relationship("TagModel", back_populates="product_tags")


class ProductBundleItemModel(Base):
    __tablename__ = "product_bundle_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_product_bundle_items_quantity_positive"),
        UniqueConstraint("bundle_id", "child_product_id", name="uq_bundle_child_product"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    bundle_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="CASCADE"),
        nullable=False,
    )
    child_product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity = Column(Integer, nullable=False, server_default=text("1"))

    bundle = relationship("ProductModel", back_populates="bundle_items", foreign_keys=[bundle_id])
    child_product = relationship(
        "ProductModel",
        back_populates="included_in_bundles",
        foreign_keys=[child_product_id],
    )


# ============================================================================
# ATTACHMENT LAYER
# ============================================================================


class ProductAttachmentModel(Base):
    __tablename__ = "product_attachments"
    __table_args__ = (
        Index("idx_product_attachments_product_id", "product_id"),
        Index("idx_product_attachments_file_type", "file_type"),
        {"schema": "public"},
    )

    type_image = "image"
    type_video = "video"
    type_doc = "doc"

    file_type_choices = {
        type_image: "image",
        type_video: "video",
        type_doc: "doc",
    }

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.products.id", ondelete="CASCADE"),
        nullable=False,
    )
    file_type = Column(String(20), nullable=False)
    file_path = Column(Text, nullable=False)
    original_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    product = relationship("ProductModel", back_populates="attachments")
