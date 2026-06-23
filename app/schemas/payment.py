from datetime import datetime

from pydantic import BaseModel, Field


PAYMENT_METHODS = ("upi", "card", "cod")
PAYMENT_STATUS_INPUTS = ("pending", "initiated", "success", "succeeded", "failed", "refunded")


class PaymentCreate(BaseModel):
    order_id: str
    method: str = Field(description="upi | card | cod")
    amount: int | None = Field(default=None, ge=0)
    provider_payment_id: str | None = None


class PaymentStatusUpdate(BaseModel):
    status: str
    provider_payment_id: str | None = None
    raw_response: dict | None = None


class PaymentOut(BaseModel):
    id: str
    order_id: str
    provider: str | None
    provider_payment_id: str | None
    amount: int
    currency: str
    status: str
    paid_at: datetime | None = None
    created_at: datetime
