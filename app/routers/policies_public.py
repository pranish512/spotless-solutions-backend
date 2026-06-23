from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services import policy_service
from app.utils.responses import success_response


router = APIRouter(prefix="/policies", tags=["policies"])


@router.get("/{slug}")
async def get_public_policy(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    """Public content page by slug — used by the customer-facing policy/about pages."""
    data = await policy_service.get_public_policy(db, slug)
    return success_response("Policy fetched successfully", data)
