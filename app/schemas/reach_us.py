from pydantic import BaseModel, Field


class ReachUsUpdate(BaseModel):
    """All fields optional — partial in-place edits (no separate create/delete)."""

    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=60)
    availability: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=500)
