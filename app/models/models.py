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
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


# Files live in spotless-solution-backend/attachment/.
# Database rows store only relative file paths for simple API retrieval.
ATTACHMENT_ROOT = "attachment"
PROFILE_IMAGE_PATH = f"{ATTACHMENT_ROOT}/images/profiles"
CATEGORY_ICON_PATH = f"{ATTACHMENT_ROOT}/icons/categories"
TAG_ICON_PATH = f"{ATTACHMENT_ROOT}/icons/tags"
PRODUCT_IMAGE_PATH = f"{ATTACHMENT_ROOT}/images/products"
PRODUCT_VIDEO_PATH = f"{ATTACHMENT_ROOT}/videos/products"
PRODUCT_DOC_PATH = f"{ATTACHMENT_ROOT}/docs/products"
INVOICE_DOC_PATH = f"{ATTACHMENT_ROOT}/docs/invoices"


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
    variable = "variable"
    bundle = "bundle"


class AppScreenEnum(str, enum.Enum):
    dashboard = "dashboard"
    products = "products"
    categories = "categories"
    tags = "tags"
    users = "users"
    user_types = "user_types"
    branches = "branches"
    staff = "staff"
    services = "services"
    orders = "orders"
    reports = "reports"
    settings = "settings"
    # Content-management screens (previously all lumped under "settings").
    cookies_policy = "cookies_policy"
    about_us = "about_us"
    order_cancellation = "order_cancellation"
    payment_security = "payment_security"
    reach_us = "reach_us"
    offers = "offers"


class CartStatusEnum(str, enum.Enum):
    active = "active"
    ordered = "ordered"
    abandoned = "abandoned"


class OrderStatusEnum(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    accepted = "accepted"
    processing = "processing"
    dispatched = "dispatched"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    cancelled = "cancelled"
    rejected = "rejected"
    refunded = "refunded"


class PaymentStatusEnum(str, enum.Enum):
    initiated = "initiated"
    succeeded = "succeeded"
    failed = "failed"
    refunded = "refunded"


class RefundStatusEnum(str, enum.Enum):
    pending = "pending"
    processed = "processed"
    failed = "failed"


AppRole = Enum(AppRoleEnum, name="app_role", schema="public")
UserStatus = Enum(UserStatusEnum, name="user_status", schema="public")
ProductType = Enum(ProductTypeEnum, name="product_type", schema="public")
AppScreen = Enum(AppScreenEnum, name="app_screen", schema="public")
CartStatus = Enum(CartStatusEnum, name="cart_status", schema="public")
OrderStatus = Enum(OrderStatusEnum, name="order_status", schema="public")
PaymentStatus = Enum(PaymentStatusEnum, name="payment_status", schema="public")
RefundStatus = Enum(RefundStatusEnum, name="refund_status", schema="public")


# ============================================================================
# AUTH, RBAC, AND MASTERS
# ============================================================================


class BranchModel(Base):
    __tablename__ = "branches"
    __table_args__ = (
        Index("idx_branches_status", "status"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(UserStatus, nullable=False, server_default=text("'active'"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profiles = relationship("ProfileModel", back_populates="branch")


class UserTypeModel(Base):
    __tablename__ = "user_types"
    __table_args__ = (
        CheckConstraint("kind IN ('customer', 'staff')", name="ck_user_types_kind"),
        Index("idx_user_types_status", "status"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    kind = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(UserStatus, nullable=False, server_default=text("'active'"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profiles = relationship("ProfileModel", back_populates="user_type")


class ProfileModel(Base):
    __tablename__ = "user_profiles"
    __table_args__ = (
        Index("idx_user_profiles_phone", "phone"),
        Index("idx_user_profiles_status", "status"),
        Index("idx_user_profiles_user_type_id", "user_type_id"),
        Index("idx_user_profiles_branch_id", "branch_id"),
        Index("idx_user_profiles_lower_email", text("lower(email)")),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True)
    name = Column(Text, nullable=False)
    email = Column(Text, unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    phone = Column(Text, nullable=True)
    profile_picture = Column(Text, nullable=True)
    user_type_id = Column(UUID(as_uuid=True), ForeignKey("public.user_types.id", ondelete="SET NULL"), nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("public.branches.id", ondelete="SET NULL"), nullable=True)
    responsibilities = Column(Text, nullable=True)
    status = Column(UserStatus, nullable=False, server_default=text("'active'"))
    last_loggedin = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user_type = relationship("UserTypeModel", back_populates="profiles")
    branch = relationship("BranchModel", back_populates="profiles")
    roles = relationship("UserRoleModel", back_populates="profile", cascade="all, delete-orphan")
    screen_permissions = relationship("UserScreenPermissionModel", back_populates="profile", cascade="all, delete-orphan")
    sessions = relationship("UserSessionModel", back_populates="profile", cascade="all, delete-orphan")
    addresses = relationship("AddressModel", back_populates="profile", cascade="all, delete-orphan")
    wishlist_items = relationship("WishlistModel", back_populates="profile", cascade="all, delete-orphan")
    cart = relationship("CartModel", back_populates="profile", uselist=False)
    orders = relationship("OrderModel", back_populates="profile")
    reviews = relationship("ProductReviewModel", back_populates="profile", cascade="all, delete-orphan")


class UserRoleModel(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_user_roles_user_id_role"),
        Index("idx_user_roles_user_id", "user_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    role = Column(AppRole, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    profile = relationship("ProfileModel", back_populates="roles")


class UserScreenPermissionModel(Base):
    __tablename__ = "user_screen_permissions"
    __table_args__ = (
        UniqueConstraint("user_id", "screen", name="uq_user_screen_permissions_user_id_screen"),
        Index("idx_user_screen_permissions_user_id", "user_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    screen = Column(AppScreen, nullable=False)
    can_read = Column(Boolean, nullable=False, server_default=text("false"))
    can_write = Column(Boolean, nullable=False, server_default=text("false"))
    can_delete = Column(Boolean, nullable=False, server_default=text("false"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profile = relationship("ProfileModel", back_populates="screen_permissions")


class UserSessionModel(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (
        Index("idx_user_sessions_user_id", "user_id"),
        Index("idx_user_sessions_expires_at", "expires_at"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(Text, unique=True, nullable=False)
    user_agent = Column(Text, nullable=True)
    ip = Column(INET, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    profile = relationship("ProfileModel", back_populates="sessions")


# ============================================================================
# CONTENT — OFFERS (promotional top-banner strip)
# ============================================================================


class OfferModel(Base):
    __tablename__ = "offers"
    __table_args__ = (
        Index("idx_offers_enabled_sort", "enabled", "sort_order"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    enabled = Column(Boolean, nullable=False, server_default=text("true"))
    sort_order = Column(Integer, nullable=False, server_default=text("0"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


# ============================================================================
# SERVICES
# ============================================================================


class ServiceModel(Base):
    __tablename__ = "services"
    __table_args__ = (
        Index("idx_services_status", "status"),
        Index("idx_services_sort_order", "sort_order"),
        Index("idx_services_slug", "slug"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    slug = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    image_path = Column(Text, nullable=True)
    brochure_path = Column(Text, nullable=True)
    brochure_original_name = Column(Text, nullable=True)
    status = Column(UserStatus, nullable=False, server_default=text("'active'"))
    sort_order = Column(Integer, nullable=False, server_default=text("0"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


# ============================================================================
# CATALOG
# ============================================================================


class CategoryModel(Base):
    __tablename__ = "categories"
    __table_args__ = (
        Index("idx_categories_parent_id", "parent_id"),
        Index("idx_categories_active_sort_order", "active", "sort_order"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    slug = Column(Text, unique=True, nullable=False, index=True)
    icon = Column(Text, nullable=True)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("public.categories.id", ondelete="SET NULL"), nullable=True)
    sort_order = Column(Integer, nullable=False, server_default=text("0"))
    active = Column(Boolean, nullable=False, server_default=text("true"), index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    parent = relationship("CategoryModel", remote_side=[id], back_populates="children")
    children = relationship("CategoryModel", back_populates="parent")
    products = relationship("ProductModel", back_populates="category")


class TagModel(Base):
    __tablename__ = "tags"
    __table_args__ = (
        Index("idx_tags_active", "active"),
        Index("idx_tags_show_in_navbar", "show_in_navbar"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, unique=True, nullable=False)
    icon = Column(Text, nullable=True)
    color = Column(Text, nullable=True)
    active = Column(Boolean, nullable=False, server_default=text("true"))
    # Up to 3 active tags flagged here surface in the customer navbar/footer.
    show_in_navbar = Column(Boolean, nullable=False, server_default=text("false"))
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
        Index("idx_products_category_active_created", "category_id", "active", "created_at"),
        Index("idx_products_active", "active"),
        Index("idx_products_slug", "slug"),
        Index("idx_products_barcode", "barcode"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, nullable=False)
    slug = Column(Text, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    highlights = Column(ARRAY(Text), nullable=False, server_default=text("'{}'::text[]"))
    category_id = Column(UUID(as_uuid=True), ForeignKey("public.categories.id", ondelete="SET NULL"), nullable=True)
    product_type = Column(ProductType, nullable=False, server_default=text("'simple'"))
    sku = Column(Text, unique=True, nullable=True, index=True)
    barcode = Column(Text, nullable=True)
    manufacturer = Column(Text, nullable=True)
    hsn = Column(Text, nullable=True)
    gst_percent = Column(Integer, nullable=False, server_default=text("18"))
    actual_price = Column(Integer, nullable=False)
    selling_price = Column(Integer, nullable=False)
    discount_percent = Column(Integer, nullable=False, server_default=text("0"))
    quantity_available = Column(Integer, nullable=False, server_default=text("0"))
    image = Column(Text, nullable=True)
    video_demo = Column(Text, nullable=True)
    enable_rating = Column(Boolean, nullable=False, server_default=text("true"))
    show_rating = Column(Boolean, nullable=False, server_default=text("true"))
    avg_rating = Column(Numeric(2, 1), nullable=False, server_default=text("0"))
    rating_count = Column(Integer, nullable=False, server_default=text("0"))
    active = Column(Boolean, nullable=False, server_default=text("true"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    category = relationship("CategoryModel", back_populates="products")
    variants = relationship("ProductVariantModel", back_populates="product", cascade="all, delete-orphan")
    images = relationship("ProductImageModel", back_populates="product", cascade="all, delete-orphan")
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
    wishlist_items = relationship("WishlistModel", back_populates="product", cascade="all, delete-orphan")
    cart_items = relationship("CartItemModel", back_populates="product")
    order_items = relationship("OrderItemModel", back_populates="product")
    reviews = relationship("ProductReviewModel", back_populates="product", cascade="all, delete-orphan")


class ProductVariantModel(Base):
    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("quantity_available >= 0", name="ck_product_variants_quantity_available_non_negative"),
        CheckConstraint("selling_price >= 0", name="ck_product_variants_selling_price_non_negative"),
        UniqueConstraint("product_id", "size", "volume", "color", name="uq_product_variants_options"),
        Index("idx_product_variants_product_id", "product_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    sku = Column(Text, unique=True, nullable=True)
    size = Column(Text, nullable=True)
    volume = Column(Text, nullable=True)
    color = Column(Text, nullable=True)
    selling_price = Column(Integer, nullable=False)
    quantity_available = Column(Integer, nullable=False, server_default=text("0"))
    image = Column(Text, nullable=True)
    active = Column(Boolean, nullable=False, server_default=text("true"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    product = relationship("ProductModel", back_populates="variants")
    cart_items = relationship("CartItemModel", back_populates="variant")
    order_items = relationship("OrderItemModel", back_populates="variant")


class ProductImageModel(Base):
    __tablename__ = "product_images"
    __table_args__ = (
        Index("idx_product_images_product_id", "product_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    url = Column(Text, nullable=False)
    alt = Column(Text, nullable=True)
    sort_order = Column(Integer, nullable=False, server_default=text("0"))

    product = relationship("ProductModel", back_populates="images")


class ProductTagModel(Base):
    __tablename__ = "product_tags"
    __table_args__ = {"schema": "public"}

    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(UUID(as_uuid=True), ForeignKey("public.tags.id", ondelete="CASCADE"), primary_key=True)

    product = relationship("ProductModel", back_populates="product_tags")
    tag = relationship("TagModel", back_populates="product_tags")


class ProductBundleItemModel(Base):
    __tablename__ = "product_bundle_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_product_bundle_items_quantity_positive"),
        CheckConstraint("bundle_id <> child_product_id", name="ck_product_bundle_items_no_self_reference"),
        UniqueConstraint("bundle_id", "child_product_id", name="uq_bundle_child_product"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    bundle_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    child_product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="RESTRICT"), nullable=False)
    quantity = Column(Integer, nullable=False, server_default=text("1"))

    bundle = relationship("ProductModel", back_populates="bundle_items", foreign_keys=[bundle_id])
    child_product = relationship("ProductModel", back_populates="included_in_bundles", foreign_keys=[child_product_id])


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
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_path = Column(Text, nullable=False)
    original_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    product = relationship("ProductModel", back_populates="attachments")


# ============================================================================
# CUSTOMER, CART, AND CHECKOUT
# ============================================================================


class AddressModel(Base):
    __tablename__ = "addresses"
    __table_args__ = (
        Index("idx_addresses_user_id", "user_id"),
        Index("idx_addresses_one_default_per_user", "user_id", unique=True, postgresql_where=text("is_default")),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    label = Column(Text, nullable=True)
    full_name = Column(Text, nullable=True)
    line1 = Column(Text, nullable=True)
    line2 = Column(Text, nullable=True)
    city = Column(Text, nullable=True)
    state = Column(Text, nullable=True)
    pincode = Column(Text, nullable=True)
    country = Column(Text, nullable=True)
    phone = Column(Text, nullable=True)
    is_default = Column(Boolean, nullable=False, server_default=text("false"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profile = relationship("ProfileModel", back_populates="addresses")
    billing_orders = relationship("OrderModel", back_populates="billing_address", foreign_keys="OrderModel.billing_address_id")
    shipping_orders = relationship("OrderModel", back_populates="shipping_address", foreign_keys="OrderModel.shipping_address_id")


class WishlistModel(Base):
    __tablename__ = "wishlists"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_wishlists_user_product"),
        Index("idx_wishlists_user_id", "user_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    profile = relationship("ProfileModel", back_populates="wishlist_items")
    product = relationship("ProductModel", back_populates="wishlist_items")


class CartModel(Base):
    __tablename__ = "carts"
    __table_args__ = (
        Index("idx_carts_session_id", "session_id"),
        Index("idx_carts_user_id", "user_id"),
        Index(
            "uq_carts_active_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active' AND user_id IS NOT NULL"),
        ),
        Index(
            "uq_carts_active_per_guest_session",
            "session_id",
            unique=True,
            postgresql_where=text("status = 'active' AND user_id IS NULL AND session_id IS NOT NULL"),
        ),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(Text, nullable=True)
    status = Column(CartStatus, nullable=False, server_default=text("'active'"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profile = relationship("ProfileModel", back_populates="cart")
    items = relationship("CartItemModel", back_populates="cart", cascade="all, delete-orphan")


class CartItemModel(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
        UniqueConstraint("cart_id", "product_id", "variant_id", name="uq_cart_items_cart_product_variant"),
        Index("idx_cart_items_cart_id", "cart_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    cart_id = Column(UUID(as_uuid=True), ForeignKey("public.carts.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="RESTRICT"), nullable=False)
    variant_id = Column(UUID(as_uuid=True), ForeignKey("public.product_variants.id", ondelete="RESTRICT"), nullable=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    cart = relationship("CartModel", back_populates="items")
    product = relationship("ProductModel", back_populates="cart_items")
    variant = relationship("ProductVariantModel", back_populates="cart_items")


# ============================================================================
# ORDERS, PAYMENTS, AND REVIEWS
# ============================================================================


class OrderModel(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("idx_orders_order_number", "order_number"),
        Index("idx_orders_user_placed_at", "user_id", "placed_at"),
        Index("idx_orders_status_placed_at", "status", "placed_at"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    order_number = Column(Text, unique=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="RESTRICT"), nullable=False)
    billing_address_id = Column(UUID(as_uuid=True), ForeignKey("public.addresses.id", ondelete="SET NULL"), nullable=True)
    shipping_address_id = Column(UUID(as_uuid=True), ForeignKey("public.addresses.id", ondelete="SET NULL"), nullable=True)
    status = Column(OrderStatus, nullable=False, server_default=text("'pending'"))
    subtotal = Column(Integer, nullable=False)
    discount_total = Column(Integer, nullable=False, server_default=text("0"))
    tax_total = Column(Integer, nullable=False, server_default=text("0"))
    shipping_total = Column(Integer, nullable=False, server_default=text("0"))
    grand_total = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False, server_default=text("'INR'"))
    placed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    dispatched_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    expected_delivery_at = Column(DateTime(timezone=True), nullable=True)
    refund_eta_days = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    profile = relationship("ProfileModel", back_populates="orders")
    billing_address = relationship("AddressModel", back_populates="billing_orders", foreign_keys=[billing_address_id])
    shipping_address = relationship("AddressModel", back_populates="shipping_orders", foreign_keys=[shipping_address_id])
    items = relationship("OrderItemModel", back_populates="order", cascade="all, delete-orphan")
    status_history = relationship("OrderStatusHistoryModel", back_populates="order", cascade="all, delete-orphan")
    shipments = relationship("ShipmentModel", back_populates="order", cascade="all, delete-orphan")
    payments = relationship("PaymentModel", back_populates="order")
    refunds = relationship("RefundModel", back_populates="order")
    reviews = relationship("ProductReviewModel", back_populates="order")


class OrderItemModel(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        Index("idx_order_items_order_id", "order_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="RESTRICT"), nullable=True)
    variant_id = Column(UUID(as_uuid=True), ForeignKey("public.product_variants.id", ondelete="RESTRICT"), nullable=True)
    product_name = Column(Text, nullable=False)
    sku = Column(Text, nullable=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    discount = Column(Integer, nullable=False, server_default=text("0"))
    tax = Column(Integer, nullable=False, server_default=text("0"))
    line_total = Column(Integer, nullable=False)

    order = relationship("OrderModel", back_populates="items")
    product = relationship("ProductModel", back_populates="order_items")
    variant = relationship("ProductVariantModel", back_populates="order_items")


class OrderStatusHistoryModel(Base):
    __tablename__ = "order_status_history"
    __table_args__ = (
        Index("idx_order_status_history_order_id", "order_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="CASCADE"), nullable=False)
    from_status = Column(OrderStatus, nullable=True)
    to_status = Column(OrderStatus, nullable=True)
    changed_by = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="SET NULL"), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    order = relationship("OrderModel", back_populates="status_history")


class ShipmentModel(Base):
    __tablename__ = "shipments"
    __table_args__ = (
        Index("idx_shipments_order_id", "order_id"),
        Index("idx_shipments_tracking_number", "tracking_number"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="CASCADE"), nullable=False)
    courier = Column(Text, nullable=True)
    tracking_number = Column(Text, nullable=True)
    status = Column(Text, nullable=True)
    dispatched_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    order = relationship("OrderModel", back_populates="shipments")


class PaymentModel(Base):
    __tablename__ = "payments"
    __table_args__ = (
        Index("idx_payments_order_id", "order_id"),
        Index("idx_payments_provider_payment_id", "provider_payment_id"),
        Index("idx_payments_status", "status"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="RESTRICT"), nullable=False)
    provider = Column(Text, nullable=True)
    provider_payment_id = Column(Text, nullable=True)
    amount = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False, server_default=text("'INR'"))
    status = Column(PaymentStatus, nullable=False, server_default=text("'initiated'"))
    paid_at = Column(DateTime(timezone=True), nullable=True)
    raw_response = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    order = relationship("OrderModel", back_populates="payments")
    refunds = relationship("RefundModel", back_populates="payment")


class RefundModel(Base):
    __tablename__ = "refunds"
    __table_args__ = {"schema": "public"}

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    payment_id = Column(UUID(as_uuid=True), ForeignKey("public.payments.id", ondelete="RESTRICT"), nullable=False)
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="RESTRICT"), nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(RefundStatus, nullable=False, server_default=text("'pending'"))
    processed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    payment = relationship("PaymentModel", back_populates="refunds")
    order = relationship("OrderModel", back_populates="refunds")


class ProductReviewModel(Base):
    __tablename__ = "product_reviews"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_product_reviews_rating_range"),
        UniqueConstraint("user_id", "product_id", "order_id", name="uq_product_reviews_user_product_order"),
        Index("idx_product_reviews_product_created", "product_id", "created_at"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    product_id = Column(UUID(as_uuid=True), ForeignKey("public.products.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(UUID(as_uuid=True), ForeignKey("public.orders.id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    title = Column(Text, nullable=True)
    body = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    product = relationship("ProductModel", back_populates="reviews")
    profile = relationship("ProfileModel", back_populates="reviews")
    order = relationship("OrderModel", back_populates="reviews")


class ActivityLogModel(Base):
    __tablename__ = "activity_log"
    __table_args__ = (
        Index("idx_activity_log_actor_created", "actor_id", "created_at"),
        Index("idx_activity_log_entity", "entity", "entity_id"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    actor_id = Column(UUID(as_uuid=True), ForeignKey("public.user_profiles.id", ondelete="SET NULL"), nullable=True)
    entity = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(Text, nullable=False)
    diff = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


# ============================================================================
# CMS / CONTENT PAGES
# ============================================================================


class PolicyModel(Base):
    """Single-record content pages keyed by slug (cookies-policy, about-us,
    order-cancellation-policy, payment-and-security). `images` holds object-storage
    relative paths for the About Us slideshow; other policies leave it empty."""

    __tablename__ = "policies"
    __table_args__ = (
        Index("idx_policies_slug", "slug"),
        {"schema": "public"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    slug = Column(Text, unique=True, nullable=False)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=True)
    images = Column(ARRAY(Text), nullable=False, server_default=text("'{}'::text[]"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class ReachUsModel(Base):
    """Single-record contact details shown on the public Reach Us page + footer."""

    __tablename__ = "reach_us"
    __table_args__ = ({"schema": "public"},)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    email = Column(Text, nullable=True)
    phone = Column(Text, nullable=True)
    availability = Column(Text, nullable=True)
    location = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
