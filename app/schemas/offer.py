from datetime import datetime

from pydantic import BaseModel, Field


class OfferCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=500)
    enabled: bool = True
    sort_order: int = Field(default=0, ge=0)


class OfferUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=500)
    enabled: bool | None = None
    sort_order: int | None = Field(default=None, ge=0)


class OfferOut(BaseModel):
    id: str
    title: str
    description: str | None = None
    enabled: bool
    sort_order: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
