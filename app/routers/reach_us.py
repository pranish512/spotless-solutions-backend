from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.schemas.reach_us import ReachUsUpdate
from app.services import reach_us_service
from app.utils.responses import success_response


# Admin reach-us maps to the `settings` screen (the /admin/content/* group).
admin_router = APIRouter(prefix="/admin", tags=["admin reach-us"])
public_router = APIRouter(prefix="/reach-us", tags=["reach-us"])


@admin_router.get(
    "/reach-us",
    dependencies=[Depends(require_permission(AppScreenEnum.reach_us, "read"))],
)
async def get_admin_reach_us(db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Reach Us fetched successfully", await reach_us_service.get_reach_us(db))


@admin_router.put(
    "/reach-us",
    dependencies=[Depends(require_permission(AppScreenEnum.reach_us, "write"))],
)
async def update_reach_us(payload: ReachUsUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Reach Us updated successfully", await reach_us_service.update_reach_us(db, payload))


@public_router.get("")
async def get_public_reach_us(db: AsyncSession = Depends(get_db)) -> dict:
    """Public contact details for the storefront footer + Reach Us page."""
    return success_response("Reach Us fetched successfully", await reach_us_service.get_reach_us(db))
