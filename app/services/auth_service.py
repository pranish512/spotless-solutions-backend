from datetime import datetime, timedelta, timezone
import uuid
from uuid import UUID

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.core.config import get_config
from app.core.logger import logger
from app.models.models import AppRoleEnum, UserStatusEnum
from app.repositories import auth_repository as repo
from app.schemas.auth import LoginRequest, RegisterRequest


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


async def register(db: AsyncSession, payload: RegisterRequest, request: Request) -> dict:
    client_ip = request.client.host if request.client else "unknown"
    email = payload.email.lower()
    logger.info("Customer registration triggered - email=%s ip=%s", email, client_ip)

    existing = await repo.get_user_by_email(db, email)
    if existing:
        logger.error("Customer registration failed - email=%s - Error: Email already exists", email)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    customer_type = await repo.get_customer_user_type(db)
    user = await repo.create_profile(
        db,
        {
            "id": uuid.uuid4(),
            "name": payload.name,
            "email": email,
            "password_hash": hash_password(payload.password),
            "user_type_id": customer_type.id if customer_type else None,
            "status": UserStatusEnum.active,
        },
    )
    await repo.add_role(db, user.id, AppRoleEnum.customer)
    await db.commit()

    created = await repo.get_user_by_id(db, user.id)
    roles = [role.role.value for role in created.roles]
    access_token = create_access_token(str(created.id), roles)
    refresh_token = create_refresh_token(str(created.id))
    config = get_config()
    expires_at = datetime.now(timezone.utc) + timedelta(days=config.refresh_token_expire_days)
    await repo.save_refresh_session(
        db=db,
        user_id=created.id,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at,
        user_agent=request.headers.get("user-agent"),
        ip=client_ip,
    )
    created.last_loggedin = datetime.now(timezone.utc)
    await db.commit()

    logger.info("Customer registered successfully - email=%s user_id=%s ip=%s", created.email, created.id, client_ip)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": config.access_token_expire_minutes * 60,
        "user": serialize_user_access(created),
    }


async def login(db: AsyncSession, payload: LoginRequest, request: Request) -> dict:
    client_ip = request.client.host if request.client else "unknown"
    logger.info("Login triggered - email=%s ip=%s", payload.email, client_ip)

    user = await repo.get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        logger.error(
            "User login failed - email=%s ip=%s - Error: Invalid creds - Invalid email or password",
            payload.email,
            client_ip,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if user.status != UserStatusEnum.active:
        logger.error(
            "User login failed - email=%s user_id=%s ip=%s - Error: Inactive user",
            payload.email,
            user.id,
            client_ip,
        )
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

    # Best-effort guest cart merge — if the client sent an X-Session-Id, fold
    # any active guest cart for that session into the user's cart. Failure here
    # must not break login.
    session_id = request.headers.get("x-session-id")
    if session_id and session_id.strip():
        try:
            from app.services.cart_service import merge_guest_cart_into_user
            await merge_guest_cart_into_user(db, user_id=user.id, session_id=session_id.strip())
            await db.commit()
        except Exception as exc:
            logger.warning(
                "Guest cart merge failed user_id=%s sid=%s err=%s",
                user.id, session_id, exc,
            )
            await db.rollback()

    logger.info(
        "User logged in successfully - email=%s user_id=%s roles=%s ip=%s",
        user.email,
        user.id,
        roles,
        client_ip,
    )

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
        logger.error("Refresh token failed - Error: Invalid refresh token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    session = await repo.get_refresh_session(db, hash_token(refresh_token))
    if not session:
        logger.error("Refresh token failed - user_id=%s - Error: Refresh token expired or revoked", user_id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired or revoked")

    user = await repo.get_user_by_id(db, user_id)
    if not user or user.status != UserStatusEnum.active:
        logger.error("Refresh token failed - user_id=%s - Error: User is not active", user_id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is not active")

    roles = [role.role.value for role in user.roles]
    config = get_config()
    logger.info("Access token refreshed successfully - user_id=%s email=%s roles=%s", user.id, user.email, roles)
    return {
        "access_token": create_access_token(str(user.id), roles),
        "token_type": "bearer",
        "expires_in": config.access_token_expire_minutes * 60,
        "user": serialize_user_access(user),
    }


async def logout(db: AsyncSession, refresh_token: str) -> None:
    await repo.delete_refresh_session(db, hash_token(refresh_token))
    await db.commit()
    logger.info("User logout triggered - refresh session revoked")


async def get_me(db: AsyncSession, user_id: UUID) -> dict:
    user = await repo.get_user_by_id(db, user_id)
    if not user:
        logger.error("Get current user failed - user_id=%s - Error: User not found", user_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    logger.info("Current user fetched successfully - user_id=%s email=%s", user.id, user.email)
    return serialize_user_access(user)
