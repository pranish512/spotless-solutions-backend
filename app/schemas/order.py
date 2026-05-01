from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class OrderBase(BaseModel):
    customer_name: str
    customer_email: EmailStr
    service_type: str
    notes: str | None = None


class OrderCreate(OrderBase):
    pass


class OrderRead(OrderBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
