from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppRoleEnum, AppScreenEnum, UserStatusEnum
from app.schemas.admin_users import StaffCreate, UserCreate, UserUpdate
from app.services import admin_users_service as service
from app.utils.responses import list_response, success_response

router = APIRouter(prefix="/admin")


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.users, "write"))],
)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_user(db, payload)
    return success_response("User created successfully", data)


@router.get("/users", dependencies=[Depends(require_permission(AppScreenEnum.users, "read"))])
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    status_filter: UserStatusEnum | None = Query(default=None, alias="status"),
    branch_id: UUID | None = None,
    user_type_id: UUID | None = None,
    role: AppRoleEnum | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_users(db, page, limit, search, status_filter, branch_id, user_type_id, role)
    return list_response("Users fetched successfully", total, page, limit, items)


@router.get("/users/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.users, "read"))])
async def get_user(user_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("User fetched successfully", await service.get_user(db, user_id))


@router.put("/users/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.users, "write"))])
async def update_user(user_id: UUID, payload: UserUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_user(db, user_id, payload)
    return success_response("User updated successfully", data)


@router.patch("/users/{user_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.users, "write"))])
async def toggle_user(user_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_user(db, user_id, active)
    return success_response("User status updated successfully", data)


@router.delete("/users/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.users, "delete"))])
async def delete_user(user_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_user(db, user_id)
    return success_response("User deleted successfully")


@router.post(
    "/staff",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.staff, "write"))],
)
async def create_staff(payload: StaffCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_staff(db, payload)
    return success_response("Staff created successfully", data)


@router.get("/staff", dependencies=[Depends(require_permission(AppScreenEnum.staff, "read"))])
async def list_staff(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    status_filter: UserStatusEnum | None = Query(default=None, alias="status"),
    branch_id: UUID | None = None,
    user_type_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_users(
        db,
        page,
        limit,
        search,
        status_filter,
        branch_id,
        user_type_id,
        AppRoleEnum.staff,
        kind="staff",
    )
    return list_response("Staff fetched successfully", total, page, limit, items)


@router.get("/staff/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.staff, "read"))])
async def get_staff(user_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Staff fetched successfully", await service.get_user(db, user_id))


@router.put("/staff/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.staff, "write"))])
async def update_staff(user_id: UUID, payload: UserUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_user(db, user_id, payload)
    return success_response("Staff updated successfully", data)


@router.patch("/staff/{user_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.staff, "write"))])
async def toggle_staff(user_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_user(db, user_id, active)
    return success_response("Staff status updated successfully", data)


@router.delete("/staff/{user_id}", dependencies=[Depends(require_permission(AppScreenEnum.staff, "delete"))])
async def delete_staff(user_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_user(db, user_id)
    return success_response("Staff deleted successfully")
