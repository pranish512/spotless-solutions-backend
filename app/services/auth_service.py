from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_password,
)
from app.core.config import get_config
from app.models.models import UserStatusEnum
from app.repositories import auth_repository as repo
from app.schemas.auth import LoginRequest


def serialize_user_access(user) -> dict:
    roles = [role.role.value for role in user.roles]
    permissions = [
        {
            "screen": permission.screen.value,
            "can_read": permission.can_read,
            "can_write": permission.can_write,
            "can_delete": permission.can_delete,
        }
        for permission in user.screen_permissions
    ]
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "profile_picture": user.profile_picture,
        "status": user.status.value,
        "user_type": {
            "id": str(user.user_type.id),
            "name": user.user_type.name,
            "kind": user.user_type.kind,
        }
        if user.user_type
        else None,
        "branch": {
            "id": str(user.branch.id),
            "name": user.branch.name,
        }
        if user.branch
        else None,
        "roles": roles,
        "permissions": permissions,
    }


async def login(db: AsyncSession, payload: LoginRequest, request: Request) -> dict:
    user = await repo.get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if user.status != UserStatusEnum.active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is inactive")

    roles = [role.role.value for role in user.roles]
    access_token = create_access_token(str(user.id), roles)
    refresh_token = create_refresh_token(str(user.id))
    config = get_config()
    expires_at = datetime.now(timezone.utc) + timedelta(days=config.refresh_token_expire_days)
    await repo.save_refresh_session(
        db=db,
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at,
        user_agent=request.headers.get("user-agent"),
        ip=request.client.host if request.client else None,
    )
    user.last_loggedin = datetime.now(timezone.utc)
    await db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": config.access_token_expire_minutes * 60,
        "user": serialize_user_access(user),
    }


async def refresh_access_token(db: AsyncSession, refresh_token: str) -> dict:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id = UUID(payload["sub"])
    except (ValueError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    session = await repo.get_refresh_session(db, hash_token(refresh_token))
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired or revoked")

    user = await repo.get_user_by_id(db, user_id)
    if not user or user.status != UserStatusEnum.active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is not active")

    roles = [role.role.value for role in user.roles]
    config = get_config()
    return {
        "access_token": create_access_token(str(user.id), roles),
        "token_type": "bearer",
        "expires_in": config.access_token_expire_minutes * 60,
        "user": serialize_user_access(user),
    }


async def logout(db: AsyncSession, refresh_token: str) -> None:
    await repo.delete_refresh_session(db, hash_token(refresh_token))
    await db.commit()


async def get_me(db: AsyncSession, user_id: UUID) -> dict:
    user = await repo.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return serialize_user_access(user)
