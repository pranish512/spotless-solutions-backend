from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.models import AppRoleEnum, AppScreenEnum, UserStatusEnum


class ScreenPermissionPayload(BaseModel):
    screen: AppScreenEnum
    can_read: bool = False
    can_write: bool = False
    can_delete: bool = False


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = None
    profile_picture: str | None = None
    user_type_id: UUID | None = None
    branch_id: UUID | None = None
    responsibilities: str | None = None
    status: UserStatusEnum = UserStatusEnum.active
    roles: list[AppRoleEnum] = [AppRoleEnum.customer]
    permissions: list[ScreenPermissionPayload] = []


class StaffCreate(UserCreate):
    roles: list[AppRoleEnum] = [AppRoleEnum.staff]


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    phone: str | None = None
    profile_picture: str | None = None
    user_type_id: UUID | None = None
    branch_id: UUID | None = None
    responsibilities: str | None = None
    status: UserStatusEnum | None = None
    roles: list[AppRoleEnum] | None = None
    permissions: list[ScreenPermissionPayload] | None = None


class UserRead(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    phone: str | None
    profile_picture: str | None
    user_type_id: UUID | None
    branch_id: UUID | None
    responsibilities: str | None
    status: UserStatusEnum

    model_config = ConfigDict(from_attributes=True)
