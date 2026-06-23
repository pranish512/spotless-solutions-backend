from datetime import datetime

from pydantic import BaseModel, Field


PAYMENT_METHODS = ("upi", "card", "cod")


class OrderPlace(BaseModel):
    shipping_address_id: str
    billing_address_id: str | None = None
    payment_method: str = Field(default="cod")
    notes: str | None = Field(default=None, max_length=500)


class OrderStatusUpdate(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=500)


class OrderCancelRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class OrderItemOut(BaseModel):
    id: str
    product_id: str | None
    variant_id: str | None
    product_name: str
    sku: str | None
    quantity: int
    unit_price: int
    discount: int
    tax: int
    line_total: int


class OrderStatusHistoryOut(BaseModel):
    id: str
    from_status: str | None
    to_status: str | None
    changed_by: str | None
    note: str | None
    created_at: datetime


class OrderOut(BaseModel):
    id: str
    order_number: str
    user_id: str
    customer_name: str | None = None
    status: str
    subtotal: int
    discount_total: int
    tax_total: int
    shipping_total: int
    grand_total: int
    currency: str
    placed_at: datetime
    dispatched_at: datetime | None = None
    delivered_at: datetime | None = None
    cancelled_at: datetime | None = None
    expected_delivery_at: datetime | None = None
    notes: str | None = None
    shipping_address: dict | None = None
    billing_address: dict | None = None
    items: list[OrderItemOut] = []
    status_history: list[OrderStatusHistoryOut] = []
    payment: dict | None = None
