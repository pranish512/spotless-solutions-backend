from datetime import datetime

from pydantic import BaseModel


class ServiceOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None = None
    image_url: str | None = None
    brochure_url: str | None = None
    brochure_name: str | None = None
    status: str
    sort_order: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
