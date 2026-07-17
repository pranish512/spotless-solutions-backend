from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    AppRoleEnum,
    ProfileModel,
    UserRoleModel,
    UserScreenPermissionModel,
    UserStatusEnum,
    UserTypeModel,
)


def _page_offset(page: int, limit: int) -> int:
    return (page - 1) * limit


async def create_profile(db: AsyncSession, data: dict) -> ProfileModel:
    profile = ProfileModel(**data)
    db.add(profile)
    await db.flush()
    return profile


async def get_profile(db: AsyncSession, user_id: UUID) -> ProfileModel | None:
    result = await db.execute(
        select(ProfileModel)
        .options(
            selectinload(ProfileModel.roles),
            selectinload(ProfileModel.screen_permissions),
            selectinload(ProfileModel.user_type),
            selectinload(ProfileModel.branch),
        )
        .where(ProfileModel.id == user_id)
    )
    return result.scalar_one_or_none()


async def list_profiles(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    status: UserStatusEnum | None,
    branch_id: UUID | None,
    user_type_id: UUID | None,
    role: AppRoleEnum | None,
    kind: str | None,
) -> tuple[int, list[ProfileModel]]:
    # Eager-load every relationship _serialize_user touches (roles +
    # screen_permissions). Missing screen_permissions here caused a MissingGreenlet
    # lazy-load during serialization (the list 500'd while single-user get worked).
    query = select(ProfileModel).options(
        selectinload(ProfileModel.roles),
        selectinload(ProfileModel.user_type),
        selectinload(ProfileModel.screen_permissions),
    )
    count_query = select(func.count()).select_from(ProfileModel)
    filters = []
    if kind:
        query = query.join(UserTypeModel, ProfileModel.user_type_id == UserTypeModel.id)
        count_query = count_query.join(UserTypeModel, ProfileModel.user_type_id == UserTypeModel.id)
        filters.append(UserTypeModel.kind == kind)
    if role:
        query = query.join(UserRoleModel, ProfileModel.id == UserRoleModel.user_id)
        count_query = count_query.join(UserRoleModel, ProfileModel.id == UserRoleModel.user_id)
        filters.append(UserRoleModel.role == role)
    if search:
        filters.append(or_(ProfileModel.name.ilike(f"%{search}%"), ProfileModel.email.ilike(f"%{search}%")))
    if status:
        filters.append(ProfileModel.status == status)
    if branch_id:
        filters.append(ProfileModel.branch_id == branch_id)
    if user_type_id:
        filters.append(ProfileModel.user_type_id == user_type_id)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(query.order_by(ProfileModel.created_at.desc()).offset(_page_offset(page, limit)).limit(limit))
    return total or 0, list(result.scalars().unique().all())


async def replace_roles(db: AsyncSession, user_id: UUID, roles: list[AppRoleEnum]) -> None:
    # Bulk DELETE + explicit flush so the old rows are actually gone from the
    # DB before we queue the INSERTs. Without the flush, SQLAlchemy's autoflush
    # ordering can issue the INSERT first and violate the (user_id, role)
    # unique constraint whenever the new set overlaps with the existing one
    # (e.g. keeping the same "customer" role on update).
    await db.execute(delete(UserRoleModel).where(UserRoleModel.user_id == user_id))
    await db.flush()
    # Dedupe the incoming roles to survive a caller sending duplicates.
    for role in list(dict.fromkeys(roles)):
        db.add(UserRoleModel(user_id=user_id, role=role))


async def replace_permissions(db: AsyncSession, user_id: UUID, permissions: list[dict]) -> None:
    # Same flush-first pattern as replace_roles — the (user_id, screen) unique
    # constraint would otherwise trip when a permission carries over unchanged.
    await db.execute(
        delete(UserScreenPermissionModel).where(UserScreenPermissionModel.user_id == user_id)
    )
    await db.flush()
    # Dedupe by screen so a duplicated screen entry in the payload can't fire
    # the same unique-violation on insert.
    seen: set[str] = set()
    for permission in permissions:
        screen_key = str(permission.get("screen"))
        if screen_key in seen:
            continue
        seen.add(screen_key)
        db.add(UserScreenPermissionModel(user_id=user_id, **permission))


async def delete_profile(db: AsyncSession, profile: ProfileModel) -> None:
    await db.delete(profile)
