from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services import admin_services_service as service
from app.utils.responses import list_response, success_response


router = APIRouter()


@router.get("")
async def list_public_services(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Public catalog — active services only."""
    result = await service.list_services(
        db, page=page, limit=limit, search=search, active_only=True
    )
    return list_response(
        "Services fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.get("/{slug}")
async def get_public_service(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    """Public detail by slug — only active services are returned."""
    data = await service.get_service_by_slug(db, slug)
    return success_response("Service fetched successfully", data)
