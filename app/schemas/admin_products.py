from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import ProductTypeEnum


class ProductVariantPayload(BaseModel):
    sku: str | None = None
    size: str | None = None
    volume: str | None = None
    color: str | None = None
    selling_price: int = Field(ge=0)
    quantity_available: int = Field(default=0, ge=0)
    image: str | None = None
    active: bool = True


class ProductImagePayload(BaseModel):
    url: str
    alt: str | None = None
    sort_order: int = 0


class BundleItemPayload(BaseModel):
    child_product_id: UUID
    quantity: int = Field(default=1, gt=0)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=220)
    description: str | None = None
    highlights: list[str] = []
    category_id: UUID | None = None
    product_type: ProductTypeEnum = ProductTypeEnum.simple
    sku: str | None = None
    barcode: str | None = None
    manufacturer: str | None = None
    hsn: str | None = None
    gst_percent: int = Field(default=18, ge=0, le=28)
    actual_price: int = Field(ge=0)
    selling_price: int = Field(ge=0)
    discount_percent: int = Field(default=0, ge=0, le=100)
    quantity_available: int = Field(default=0, ge=0)
    image: str | None = None
    video_demo: str | None = None
    enable_rating: bool = True
    show_rating: bool = True
    active: bool = True
    tag_ids: list[UUID] = []
    variants: list[ProductVariantPayload] = []
    images: list[ProductImagePayload] = []
    bundle_items: list[BundleItemPayload] = []


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=220)
    description: str | None = None
    highlights: list[str] | None = None
    category_id: UUID | None = None
    product_type: ProductTypeEnum | None = None
    sku: str | None = None
    barcode: str | None = None
    manufacturer: str | None = None
    hsn: str | None = None
    gst_percent: int | None = Field(default=None, ge=0, le=28)
    actual_price: int | None = Field(default=None, ge=0)
    selling_price: int | None = Field(default=None, ge=0)
    discount_percent: int | None = Field(default=None, ge=0, le=100)
    quantity_available: int | None = Field(default=None, ge=0)
    image: str | None = None
    video_demo: str | None = None
    enable_rating: bool | None = None
    show_rating: bool | None = None
    active: bool | None = None
    tag_ids: list[UUID] | None = None
    variants: list[ProductVariantPayload] | None = None
    images: list[ProductImagePayload] | None = None
    bundle_items: list[BundleItemPayload] | None = None


class ProductRead(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str | None
    highlights: list[str] = []
    category_id: UUID | None
    product_type: ProductTypeEnum
    sku: str | None
    barcode: str | None
    manufacturer: str | None
    hsn: str | None
    gst_percent: int
    actual_price: int
    selling_price: int
    discount_percent: int
    quantity_available: int
    image: str | None
    video_demo: str | None
    enable_rating: bool
    show_rating: bool
    avg_rating: float | None = 0
    rating_count: int = 0
    active: bool

    model_config = ConfigDict(from_attributes=True)
