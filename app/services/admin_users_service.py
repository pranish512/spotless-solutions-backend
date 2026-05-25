import uuid
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AppRoleEnum, UserStatusEnum
from app.repositories import admin_users_repository as repo
from app.schemas.admin_users import StaffCreate, UserCreate, UserRead, UserUpdate
from app.auth.security import hash_password


def _profile_data(payload: UserCreate | StaffCreate | UserUpdate) -> dict:
    data = payload.model_dump(exclude={"roles", "permissions", "password"}, exclude_unset=True)
    if getattr(payload, "password", None):
        data["password_hash"] = hash_password(payload.password)
    return data


def _serialize_user(user) -> dict:
    data = UserRead.model_validate(user).model_dump(mode="json")
    data["roles"] = [role.role.value for role in user.roles]
    data["permissions"] = [
        {
            "screen": permission.screen.value,
            "can_read": permission.can_read,
            "can_write": permission.can_write,
            "can_delete": permission.can_delete,
        }
        for permission in user.screen_permissions
    ]
    return data


async def create_user(db: AsyncSession, payload: UserCreate | StaffCreate) -> dict:
    data = _profile_data(payload)
    data["id"] = uuid.uuid4()
    data["email"] = data["email"].lower()
    user = await repo.create_profile(db, data)
    await repo.replace_roles(db, user.id, payload.roles)
    await repo.replace_permissions(db, user.id, [item.model_dump() for item in payload.permissions])
    await db.commit()
    created = await repo.get_profile(db, user.id)
    return _serialize_user(created)


async def list_users(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    status_filter: UserStatusEnum | None,
    branch_id: UUID | None,
    user_type_id: UUID | None,
    role: AppRoleEnum | None,
    kind: str | None = None,
) -> tuple[int, list[dict]]:
    total, users = await repo.list_profiles(db, page, limit, search, status_filter, branch_id, user_type_id, role, kind)
    return total, [_serialize_user(user) for user in users]


async def get_user(db: AsyncSession, user_id: UUID) -> dict:
    user = await repo.get_profile(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _serialize_user(user)


async def update_user(db: AsyncSession, user_id: UUID, payload: UserUpdate) -> dict:
    user = await repo.get_profile(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    for key, value in _profile_data(payload).items():
        if key == "email":
            value = value.lower()
        setattr(user, key, value)
    if payload.roles is not None:
        await repo.replace_roles(db, user_id, payload.roles)
    if payload.permissions is not None:
        await repo.replace_permissions(db, user_id, [item.model_dump() for item in payload.permissions])
    await db.commit()
    updated = await repo.get_profile(db, user_id)
    return _serialize_user(updated)


async def delete_user(db: AsyncSession, user_id: UUID) -> None:
    user = await repo.get_profile(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await repo.delete_profile(db, user)
    await db.commit()


async def toggle_user(db: AsyncSession, user_id: UUID, active: bool) -> dict:
    status_value = UserStatusEnum.active if active else UserStatusEnum.inactive
    return await update_user(db, user_id, UserUpdate(status=status_value))


async def create_staff(db: AsyncSession, payload: StaffCreate) -> dict:
    if AppRoleEnum.staff not in payload.roles:
        payload.roles.append(AppRoleEnum.staff)
    return await create_user(db, payload)
