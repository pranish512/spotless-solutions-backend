from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services import search_service
from app.utils.responses import success_response


router = APIRouter(prefix="/search", tags=["search"])


@router.get("")
async def search(
    q: str = Query(default="", description="search term"),
    limit: int = Query(8, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Public fuzzy search across products + services (with category)."""
    data = await search_service.search(db, q, limit)
    return success_response("Search results fetched successfully", data)
