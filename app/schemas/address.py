from datetime import datetime

from pydantic import BaseModel, Field


class AddressCreate(BaseModel):
    label: str | None = Field(default="Home", max_length=64)
    full_name: str | None = Field(default=None, max_length=255)
    line1: str | None = Field(default=None, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=128)
    state: str | None = Field(default=None, max_length=128)
    pincode: str | None = Field(default=None, max_length=20)
    country: str | None = Field(default="India", max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    is_default: bool = False


class AddressUpdate(BaseModel):
    label: str | None = None
    full_name: str | None = None
    line1: str | None = None
    line2: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None
    country: str | None = None
    phone: str | None = None
    is_default: bool | None = None


class AddressOut(BaseModel):
    id: str
    label: str | None
    full_name: str | None
    line1: str | None
    line2: str | None
    city: str | None
    state: str | None
    pincode: str | None
    country: str | None
    phone: str | None
    is_default: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None
