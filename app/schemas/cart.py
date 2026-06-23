from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    product_id: str
    variant_id: str | None = None
    quantity: int = Field(default=1, gt=0, le=999)


class CartItemUpdate(BaseModel):
    quantity: int | None = Field(default=None, gt=0, le=999)
    variant_id: str | None = None


class CartMergeRequest(BaseModel):
    session_id: str = Field(min_length=1)


class CartItemOut(BaseModel):
    id: str
    product_id: str
    variant_id: str | None
    product_name: str
    product_slug: str | None
    product_image: str | None
    quantity: int
    unit_price: int
    line_total: int


class CartOut(BaseModel):
    id: str
    user_id: str | None
    session_id: str | None
    status: str
    items: list[CartItemOut]
    item_count: int
    subtotal: int
    currency: str = "INR"
