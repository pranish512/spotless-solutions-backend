from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.services import dashboard_service
from app.utils.responses import success_response


router = APIRouter(prefix="/admin")


@router.get(
    "/dashboard",
    dependencies=[Depends(require_permission(AppScreenEnum.dashboard, "read"))],
)
async def get_dashboard(db: AsyncSession = Depends(get_db)) -> dict:
    data = await dashboard_service.get_dashboard(db)
    return success_response("Dashboard fetched successfully", data)
