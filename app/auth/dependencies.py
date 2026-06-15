from uuid import UUID
from typing import Literal

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import decode_token
from app.core.logger import logger
from app.db.database import get_db
from app.models.models import AppRoleEnum, AppScreenEnum, UserStatusEnum
from app.repositories.auth_repository import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)
PermissionAction = Literal["read", "write", "delete"]


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    if not credentials:
        logger.error("Authentication failed - Error: Authentication required")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = UUID(payload["sub"])
    except (ValueError, KeyError):
        logger.error("Authentication failed - Error: Invalid access token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")

    user = await get_user_by_id(db, user_id)
    if not user:
        logger.error("Authentication failed - user_id=%s - Error: User not found", user_id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user.status != UserStatusEnum.active:
        logger.error("Authentication failed - user_id=%s - Error: User is inactive", user_id)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is inactive")
    logger.info("Authentication successful - user_id=%s email=%s", user.id, user.email)
    return user


def require_permission(screen: AppScreenEnum, action: PermissionAction):
    """Check screen-level read/write/delete access for protected routes."""

    async def permission_dependency(current_user=Depends(get_current_user)):
        if action not in {"read", "write", "delete"}:
            logger.error("RBAC setup error - screen=%s action=%s - Error: Invalid permission action", screen.value, action)
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Invalid permission action")

        roles = {role.role.value for role in current_user.roles}
        if AppRoleEnum.admin.value in roles:
            logger.info(
                "RBAC access granted - user_id=%s email=%s screen=%s action=%s reason=admin",
                current_user.id,
                current_user.email,
                screen.value,
                action,
            )
            return current_user

        permission = next(
            (
                item
                for item in current_user.screen_permissions
                if item.screen.value == screen.value
            ),
            None,
        )
        allowed = bool(permission and getattr(permission, f"can_{action}", False))
        if not allowed:
            logger.error(
                "RBAC access denied - user_id=%s email=%s roles=%s screen=%s action=%s - Error: Missing permission",
                current_user.id,
                current_user.email,
                sorted(roles),
                screen.value,
                action,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing {screen.value}.{action} permission",
            )

        logger.info(
            "RBAC access granted - user_id=%s email=%s screen=%s action=%s",
            current_user.id,
            current_user.email,
            screen.value,
            action,
        )
        return current_user

    return permission_dependency
