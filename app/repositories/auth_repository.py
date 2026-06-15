from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import AppRoleEnum, ProfileModel, UserRoleModel, UserSessionModel, UserTypeModel


async def get_user_by_email(db: AsyncSession, email: str) -> ProfileModel | None:
    result = await db.execute(
        select(ProfileModel)
        .options(
            selectinload(ProfileModel.roles),
            selectinload(ProfileModel.screen_permissions),
            selectinload(ProfileModel.user_type),
            selectinload(ProfileModel.branch),
        )
        .where(func.lower(ProfileModel.email) == email.lower())
    )
    return result.scalar_one_or_none()


async def get_customer_user_type(db: AsyncSession) -> UserTypeModel | None:
    result = await db.execute(
        select(UserTypeModel).where(
            func.lower(UserTypeModel.name) == "customer",
            UserTypeModel.kind == "customer",
        )
    )
    return result.scalar_one_or_none()


async def create_profile(db: AsyncSession, data: dict) -> ProfileModel:
    profile = ProfileModel(**data)
    db.add(profile)
    await db.flush()
    return profile


async def add_role(db: AsyncSession, user_id: UUID, role: AppRoleEnum) -> None:
    db.add(UserRoleModel(user_id=user_id, role=role))


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> ProfileModel | None:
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


async def save_refresh_session(
    db: AsyncSession,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime,
    user_agent: str | None,
    ip: str | None,
) -> None:
    db.add(
        UserSessionModel(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip=ip,
        )
    )


async def get_refresh_session(db: AsyncSession, token_hash: str) -> UserSessionModel | None:
    result = await db.execute(
        select(UserSessionModel).where(
            UserSessionModel.token_hash == token_hash,
            UserSessionModel.expires_at > datetime.now(timezone.utc),
        )
    )
    return result.scalar_one_or_none()


async def delete_refresh_session(db: AsyncSession, token_hash: str) -> None:
    await db.execute(delete(UserSessionModel).where(UserSessionModel.token_hash == token_hash))
