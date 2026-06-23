from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import UserStatusEnum


class UserTypeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(pattern="^(customer|staff)$")
    description: str | None = None
    status: UserStatusEnum = UserStatusEnum.active


class UserTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    kind: str | None = Field(default=None, pattern="^(customer|staff)$")
    description: str | None = None
    status: UserStatusEnum | None = None


class UserTypeRead(BaseModel):
    id: UUID
    name: str
    kind: str
    description: str | None
    status: UserStatusEnum

    model_config = ConfigDict(from_attributes=True)


class BranchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    status: UserStatusEnum = UserStatusEnum.active


class BranchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    status: UserStatusEnum | None = None


class BranchRead(BaseModel):
    id: UUID
    name: str
    description: str | None
    status: UserStatusEnum

    model_config = ConfigDict(from_attributes=True)


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    icon: str | None = None
    color: str | None = None
    active: bool = True
    show_in_navbar: bool = False


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    icon: str | None = None
    color: str | None = None
    active: bool | None = None
    show_in_navbar: bool | None = None


class TagRead(BaseModel):
    id: UUID
    name: str
    icon: str | None
    color: str | None
    active: bool
    show_in_navbar: bool

    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=1, max_length=180)
    icon: str | None = None
    parent_id: UUID | None = None
    sort_order: int = 0
    active: bool = True


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    slug: str | None = Field(default=None, min_length=1, max_length=180)
    icon: str | None = None
    parent_id: UUID | None = None
    sort_order: int | None = None
    active: bool | None = None


class CategoryRead(BaseModel):
    id: UUID
    name: str
    slug: str
    icon: str | None
    parent_id: UUID | None
    sort_order: int
    active: bool
    products_count: int = 0

    model_config = ConfigDict(from_attributes=True)
