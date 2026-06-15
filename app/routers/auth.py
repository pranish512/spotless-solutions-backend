from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshTokenRequest, RegisterRequest
from app.services import auth_service
from app.utils.responses import success_response

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    data = await auth_service.login(db, payload, request)
    return success_response("Login successful", data)


@router.post("/register")
async def register(payload: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    data = await auth_service.register(db, payload, request)
    return success_response("Registration successful", data)


@router.post("/refresh")
async def refresh_token(payload: RefreshTokenRequest, db: AsyncSession = Depends(get_db)) -> dict:
    data = await auth_service.refresh_access_token(db, payload.refresh_token)
    return success_response("Token refreshed successfully", data)


@router.post("/logout")
async def logout(payload: LogoutRequest, db: AsyncSession = Depends(get_db)) -> dict:
    await auth_service.logout(db, payload.refresh_token)
    return success_response("Logout successful")


@router.get("/me")
async def me(current_user=Depends(get_current_user)) -> dict:
    return success_response("User fetched successfully", auth_service.serialize_user_access(current_user))
