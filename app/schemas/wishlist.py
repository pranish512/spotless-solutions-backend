from datetime import datetime

from pydantic import BaseModel


class WishlistAdd(BaseModel):
    product_id: str


class WishlistItemOut(BaseModel):
    id: str
    product_id: str
    product_name: str
    product_slug: str | None
    product_image: str | None
    product_price: int | None
    product_actual_price: int | None
    product_active: bool
    created_at: datetime | None = None
